from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.ai.query_analyzer import analyze_query
from app.ai.size_recommender import recommend_size
from app.models import Booking, Product, Review, SessionInteraction, User


def calculate_rental_price(base_price_3d: float, rental_days: int) -> float:
    """Compute rental price based on 3-day base rate."""
    if rental_days <= 0:
        rental_days = 3
    if rental_days <= 3:
        factor = 0.72 if rental_days == 1 else (0.86 if rental_days == 2 else 1.0)
        return round(base_price_3d * factor, 0)
    extra_days = rental_days - 3
    return round(base_price_3d * (1.0 + extra_days * 0.25), 0)


def _get_booked_counts_map(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Dict[int, Dict[str, int]]:
    """Single bulk query returning {product_id: {size: booked_count}} for overlapping confirmed bookings."""
    if start_date is None:
        start_date = date.today() + timedelta(days=1)
    if end_date is None:
        end_date = start_date + timedelta(days=3)

    rows = (
        db.query(Booking.product_id, Booking.size)
        .filter(
            Booking.status == "confirmed",
            Booking.start_date <= end_date,
            Booking.end_date >= start_date,
        )
        .all()
    )
    booked: Dict[int, Dict[str, int]] = {}
    for pid, sz in rows:
        bucket = booked.setdefault(pid, {})
        bucket[sz] = bucket.get(sz, 0) + 1
    return booked


def _availability_from_map(
    product: Product,
    booked_for_product: Dict[str, int],
    size: Optional[str] = None,
) -> Tuple[bool, Dict[str, int]]:
    stock_map: Dict[str, int] = dict(product.size_stock or {})
    if not stock_map:
        stock_map = {sz: 1 for sz in (product.available_sizes or ["M"])}

    remaining = {
        sz: max(0, cnt - booked_for_product.get(sz, 0))
        for sz, cnt in stock_map.items()
    }
    if size:
        return remaining.get(size, 0) > 0, remaining
    return any(cnt > 0 for cnt in remaining.values()), remaining


def check_product_availability(
    db: Session,
    product: Product,
    size: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Tuple[bool, Dict[str, int]]:
    """Check real-time stock across overlapping confirmed bookings for a single product."""
    if start_date is None:
        start_date = date.today() + timedelta(days=1)
    if end_date is None:
        end_date = start_date + timedelta(days=3)

    overlapping = (
        db.query(Booking.size)
        .filter(
            Booking.product_id == product.id,
            Booking.status == "confirmed",
            Booking.start_date <= end_date,
            Booking.end_date >= start_date,
        )
        .all()
    )
    booked: Dict[str, int] = {}
    for (sz,) in overlapping:
        booked[sz] = booked.get(sz, 0) + 1
    return _availability_from_map(product, booked, size=size)


def _get_all_fit_biases(db: Session) -> Dict[int, float]:
    """Single bulk query computing mean fit bias per product from reviews."""
    rows = db.query(Review.product_id, Review.fit_feedback).all()
    mapping = {"tight": 1.0, "perfect": 0.0, "loose": -1.0}
    sums: Dict[int, float] = {}
    counts: Dict[int, int] = {}
    for pid, fb in rows:
        sums[pid] = sums.get(pid, 0.0) + mapping.get(fb, 0.0)
        counts[pid] = counts.get(pid, 0) + 1
    return {pid: sums[pid] / counts[pid] for pid in sums}


def _get_session_memory_weights(
    db: Session, user_id: Optional[int], session_id: str
) -> Tuple[Dict[str, int], Dict[str, int]]:
    """Aggregate AMMR Dual Memory (User Session) liked & rejected attributes."""
    q = db.query(SessionInteraction)
    if user_id:
        q = q.filter(
            (SessionInteraction.user_id == user_id)
            | (SessionInteraction.session_id == session_id)
        )
    else:
        q = q.filter(SessionInteraction.session_id == session_id)

    interactions = q.order_by(SessionInteraction.created_at.desc()).limit(30).all()
    liked: Dict[str, int] = {}
    rejected: Dict[str, int] = {}
    for item in interactions:
        for k, v in (item.liked_attributes or {}).items():
            key = f"{k}:{v}".lower()
            liked[key] = liked.get(key, 0) + 1
        for k, v in (item.rejected_attributes or {}).items():
            key = f"{k}:{v}".lower()
            rejected[key] = rejected.get(key, 0) + 1
    return liked, rejected


def recommend_products(
    db: Session,
    user: Optional[User] = None,
    query: str = "",
    occasion: Optional[str] = None,
    category: Optional[str] = None,
    size: Optional[str] = None,
    color: Optional[str] = None,
    style: Optional[str] = None,
    min_budget: Optional[float] = None,
    max_budget: Optional[float] = None,
    rental_days: int = 3,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    session_id: str = "default",
    include_accessories: bool = False,
    limit: int = 24,
) -> Dict[str, Any]:
    """
    Constraint-Aware Recommendation + AMMR Query Analysis + Dual Memory + Attribute Guard.
    Optimized with bulk SQL availability & review maps for 3,500+ product catalogs.
    """
    intent = analyze_query(query or "")

    eff_occasion = occasion or intent.occasion
    eff_category = category or intent.category
    eff_size = size or intent.size
    eff_color = color or intent.color
    eff_style = style or intent.style
    eff_min_budget = min_budget if min_budget is not None else intent.min_budget
    eff_max_budget = max_budget if max_budget is not None else intent.max_budget

    predicted_size = None
    if user:
        size_res = recommend_size(
            height_cm=user.height_cm,
            weight_kg=user.weight_kg,
            bust_cm=user.bust_cm,
            waist_cm=user.waist_cm,
            hip_cm=user.hip_cm,
            fit_preference=user.fit_preference,
        )
        predicted_size = size_res["recommended_size"]

    liked_mem, rejected_mem = _get_session_memory_weights(
        db, user.id if user else None, session_id
    )
    booked_map = _get_booked_counts_map(db, start_date=start_date, end_date=end_date)
    fit_bias_map = _get_all_fit_biases(db)

    products_q = db.query(Product)
    if not include_accessories and not eff_category:
        products_q = products_q.filter(Product.is_accessory == False)  # noqa: E712
    all_products = products_q.all()

    scored_results: List[Dict[str, Any]] = []
    for p in all_products:
        eff_price = calculate_rental_price(p.rental_price_3d, rental_days)
        target_size_for_check = eff_size or predicted_size
        is_avail, remaining = _availability_from_map(
            p, booked_map.get(p.id, {}), size=target_size_for_check
        )

        # Base personalization + rating score (small boost for signature catalog items)
        score = 0.35 + (p.rating - 4.0) * 0.08 + (0.04 if p.id <= 32 else 0.0)
        matched: List[str] = []
        warnings: List[str] = []

        if eff_occasion and eff_occasion != "All":
            if p.occasion.lower() == eff_occasion.lower():
                score += 0.22
                matched.append(f"Occasion: {p.occasion}")
            else:
                score -= 0.16

        if eff_category and eff_category != "All":
            if p.category.lower() == eff_category.lower():
                score += 0.20
                matched.append(f"Category: {p.category}")
            else:
                score -= 0.25

        if eff_style and eff_style != "All":
            if p.style.lower() == eff_style.lower():
                score += 0.16
                matched.append(f"Style: {p.style}")
            else:
                score -= 0.10

        if eff_color and eff_color != "All":
            if p.color.lower() == eff_color.lower():
                score += 0.22
                matched.append(f"Color: {p.color}")
            else:
                score -= 0.18

        if eff_size and eff_size != "All":
            if eff_size in (p.available_sizes or []):
                score += 0.12
                if remaining.get(eff_size, 0) > 0:
                    matched.append(f"Size {eff_size} in stock")
                else:
                    score -= 0.20
                    warnings.append(f"Size {eff_size} booked for dates")
            else:
                score -= 0.30
                warnings.append(f"Size {eff_size} not carried")

        if eff_max_budget is not None:
            if eff_price <= eff_max_budget:
                score += 0.14
                matched.append(f"Within ₹{int(eff_max_budget)}")
            else:
                score -= 0.28
                warnings.append(f"Over budget (₹{int(eff_price)})")

        if eff_min_budget is not None and eff_price < eff_min_budget:
            score -= 0.10

        if intent.keywords or intent.desired_attributes or intent.negated_attributes:
            blob = (
                f"{p.name} {p.sub_category} {p.fabric} {p.brand} {p.description} "
                f"{' '.join(str(v) for v in (p.attributes or {}).values())}"
            ).lower()

            for kw in intent.keywords:
                if kw in blob:
                    score += 0.12
                    matched.append(f"Matches '{kw}'")

            for attr in intent.desired_attributes:
                if attr in blob:
                    score += 0.12
                    matched.append(f"Has {attr}")

            for neg_attr in intent.negated_attributes:
                if neg_attr in blob:
                    score -= 0.45
                    warnings.append(f"Excluded '{neg_attr}'")

        if intent.negated_colors and p.color in intent.negated_colors:
            score -= 0.45
            warnings.append(f"Excluded color {p.color}")

        if user:
            if p.style.lower() == (user.preferred_style or "").lower():
                score += 0.06
            if p.color in (user.preferred_colors or []):
                score += 0.06
                matched.append("Matches your color profile")
            if p.occasion in (user.preferred_occasions or []):
                score += 0.05

        for mem_key, cnt in liked_mem.items():
            attr_k, attr_v = mem_key.split(":", 1)
            if str(getattr(p, attr_k, "")).lower() == attr_v:
                score += min(0.12, 0.04 * cnt)
        for mem_key, cnt in rejected_mem.items():
            attr_k, attr_v = mem_key.split(":", 1)
            if str(getattr(p, attr_k, "")).lower() == attr_v:
                score -= min(0.25, 0.08 * cnt)
                warnings.append(f"Down-ranked from session feedback ({attr_v})")

        if is_avail:
            score += 0.10
        else:
            score -= 0.22
            if "booked" not in " ".join(warnings).lower():
                warnings.append("Unavailable on selected dates")

        clamped_score = round(max(0.0, min(0.99, score)), 3)
        scored_results.append(
            {
                "product": p,
                "score": clamped_score,
                "is_available": is_avail,
                "effective_price": eff_price,
                "matched_constraints": matched,
                "warnings": warnings,
                "remaining_stock": remaining,
            }
        )

    scored_results.sort(key=lambda x: x["score"], reverse=True)
    top_slice = scored_results[:limit]

    # Compute per-product Size AI & detailed rationale only for returned top slice
    for item in top_slice:
        p = item["product"]
        item_rec_size = None
        if user and not p.is_accessory:
            sz_out = recommend_size(
                height_cm=user.height_cm,
                weight_kg=user.weight_kg,
                bust_cm=user.bust_cm,
                waist_cm=user.waist_cm,
                hip_cm=user.hip_cm,
                fit_preference=user.fit_preference,
                available_sizes=p.available_sizes,
                garment_fit=(p.attributes or {}).get("fit", "regular"),
                product_fit_bias=fit_bias_map.get(p.id, 0.0),
            )
            item_rec_size = sz_out["recommended_size"]
        item["recommended_size"] = item_rec_size
        rationale = (
            f"Recommended for {p.occasion} ({p.style} {p.sub_category}): "
            + (", ".join(item["matched_constraints"]) if item["matched_constraints"] else "strong catalog rating and style versatility")
            + "."
        )
        if item["warnings"]:
            rationale += " Note: " + "; ".join(item["warnings"]) + "."
        item["rationale"] = rationale

    return {
        "parsed_intent": {
            "occasion": eff_occasion,
            "category": eff_category,
            "size": eff_size,
            "color": eff_color,
            "style": eff_style,
            "min_budget": eff_min_budget,
            "max_budget": eff_max_budget,
            "negated_attributes": intent.negated_attributes,
            "negated_colors": intent.negated_colors,
            "mapped_colloquialisms": intent.mapped_colloquialisms,
        },
        "total": len(scored_results),
        "items": top_slice,
    }


def recommend_complete_outfit(
    db: Session,
    product_id: Optional[int] = None,
    occasion: Optional[str] = None,
    rental_days: int = 3,
) -> Dict[str, Any]:
    """
    Complete Outfit Recommendation:
    Pairs a hero garment with complementary Blouse/Layer, Jewelry, Clutch/Bag, and Footwear.
    """
    if product_id:
        hero = db.query(Product).filter(Product.id == product_id).first()
    else:
        q = db.query(Product).filter(Product.is_accessory == False)  # noqa: E712
        if occasion:
            q = q.filter(Product.occasion == occasion)
        hero = q.order_by(Product.rating.desc()).first()

    if not hero:
        return {"hero": None, "pieces": [], "total_bundle_price": 0, "rationale": "No items found."}

    booked_map = _get_booked_counts_map(db)
    accessories = db.query(Product).filter(Product.is_accessory == True).all()  # noqa: E712
    hero_tags = set(t.lower() for t in (hero.outfit_pair_tags or []))

    slot_buckets: Dict[str, List[Tuple[float, Product]]] = {
        "layer_or_blouse": [],
        "jewelry": [],
        "clutch": [],
        "footwear": [],
    }

    for acc in accessories:
        sub = acc.sub_category.lower()
        if sub in ("blouse", "dupatta", "shawl", "top"):
            slot = "layer_or_blouse"
        elif sub in ("jewelry", "earrings", "choker", "watch"):
            slot = "jewelry"
        elif sub in ("clutch", "potli", "bag"):
            slot = "clutch"
        else:
            slot = "footwear"

        sim = 0.30
        if acc.occasion.lower() == hero.occasion.lower():
            sim += 0.25
        if acc.style.lower() == hero.style.lower():
            sim += 0.20
        acc_tags = set(t.lower() for t in (acc.outfit_pair_tags or []))
        overlap = len(hero_tags & acc_tags)
        sim += min(0.25, overlap * 0.12)
        if acc.color.lower() in (hero.color.lower(), "gold", "silver", "ivory", "black"):
            sim += 0.10

        is_avail, _ = _availability_from_map(acc, booked_map.get(acc.id, {}))
        if is_avail:
            sim += 0.10
        slot_buckets[slot].append((sim, acc))

    chosen_pieces: List[Dict[str, Any]] = []
    for slot, candidates in slot_buckets.items():
        if not candidates:
            continue
        candidates.sort(key=lambda x: x[0], reverse=True)
        best_score, best_item = candidates[0]
        price = calculate_rental_price(best_item.rental_price_3d, rental_days)
        chosen_pieces.append(
            {
                "slot": slot.replace("_", " ").title(),
                "product": best_item,
                "compatibility_score": round(min(0.99, best_score), 2),
                "effective_price": price,
                "rationale": f"Pairs with {hero.name} ({best_item.style} aesthetic, {best_item.color} accent).",
            }
        )

    hero_price = calculate_rental_price(hero.rental_price_3d, rental_days)
    total_bundle = hero_price + sum(p["effective_price"] for p in chosen_pieces)
    discounted_bundle = round(total_bundle * 0.90, 0)
    co2_saved = round(
        hero.sustainability_co2_saved_kg
        + sum(p["product"].sustainability_co2_saved_kg for p in chosen_pieces),
        1,
    )

    return {
        "hero": hero,
        "hero_price": hero_price,
        "pieces": chosen_pieces,
        "total_bundle_price": total_bundle,
        "discounted_bundle_price": discounted_bundle,
        "co2_saved_kg": co2_saved,
        "rationale": (
            f"Curated complete {hero.occasion} look around {hero.name} "
            f"with harmonizing {hero.style.lower()} accessories and 10% bundle discount."
        ),
    }


def recommend_smart_alternatives(
    db: Session,
    product_id: int,
    max_budget: Optional[float] = None,
    size: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    rental_days: int = 3,
    top_k: int = 4,
) -> Dict[str, Any]:
    """
    Smart Alternative Recommendation:
    Suggests available, in-budget, similar-style items when the selected item is
    booked, missing the user's size, or over budget.
    """
    target = db.query(Product).filter(Product.id == product_id).first()
    if not target:
        return {"original": None, "reason": "Product not found", "alternatives": []}

    booked_map = _get_booked_counts_map(db, start_date=start_date, end_date=end_date)
    target_price = calculate_rental_price(target.rental_price_3d, rental_days)
    is_avail, _ = _availability_from_map(target, booked_map.get(target.id, {}), size=size)

    reasons = []
    if not is_avail:
        reasons.append("selected dates/size are currently booked")
    if size and size not in (target.available_sizes or []):
        reasons.append(f"size {size} is unavailable")
    if max_budget is not None and target_price > max_budget:
        reasons.append(f"price ₹{int(target_price)} exceeds your ₹{int(max_budget)} budget")
    reason_summary = ", ".join(reasons) if reasons else "exploring similar style & budget options"

    candidates = (
        db.query(Product)
        .filter(Product.id != target.id, Product.is_accessory == target.is_accessory)
        .all()
    )

    ranked: List[Tuple[float, Dict[str, Any]]] = []
    for c in candidates:
        c_avail, _ = _availability_from_map(c, booked_map.get(c.id, {}), size=size)
        if not c_avail:
            continue
        if size and size not in (c.available_sizes or []):
            continue

        c_price = calculate_rental_price(c.rental_price_3d, rental_days)
        if max_budget is not None and c_price > max_budget:
            continue

        sim = 0.25
        why = []
        if c.occasion == target.occasion:
            sim += 0.25
            why.append(f"same {c.occasion} occasion")
        if c.category == target.category:
            sim += 0.20
        if c.sub_category == target.sub_category:
            sim += 0.15
            why.append(f"similar {c.sub_category} silhouette")
        if c.style == target.style:
            sim += 0.12
            why.append(f"{c.style} style")
        if c.color == target.color:
            sim += 0.08
            why.append(f"matching {c.color} palette")

        savings = target_price - c_price
        if savings > 0:
            sim += 0.10
            why.append(f"saves ₹{int(savings)}")

        rationale = f"Available alternative for {target.name}: " + (", ".join(why) if why else "high stylistic compatibility") + "."
        ranked.append(
            (
                sim,
                {
                    "product": c,
                    "score": round(min(0.99, sim), 3),
                    "is_available": True,
                    "effective_price": c_price,
                    "savings_vs_original": max(0.0, savings),
                    "rationale": rationale,
                    "matched_constraints": why,
                    "warnings": [],
                },
            )
        )

    ranked.sort(key=lambda x: x[0], reverse=True)
    return {
        "original": target,
        "original_price": target_price,
        "reason": reason_summary,
        "alternatives": [item for _, item in ranked[:top_k]],
    }
