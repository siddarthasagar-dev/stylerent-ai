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


def check_product_availability(
    db: Session,
    product: Product,
    size: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Tuple[bool, Dict[str, int]]:
    """
    Check real-time stock across overlapping confirmed bookings.
    Returns (is_available, remaining_stock_per_size).
    """
    stock_map: Dict[str, int] = dict(product.size_stock or {})
    if not stock_map:
        stock_map = {sz: 1 for sz in (product.available_sizes or ["M"])}

    if start_date is None:
        start_date = date.today() + timedelta(days=1)
    if end_date is None:
        end_date = start_date + timedelta(days=3)

    overlapping = (
        db.query(Booking)
        .filter(
            Booking.product_id == product.id,
            Booking.status == "confirmed",
            Booking.start_date <= end_date,
            Booking.end_date >= start_date,
        )
        .all()
    )

    remaining = dict(stock_map)
    for b in overlapping:
        if b.size in remaining:
            remaining[b.size] = max(0, remaining[b.size] - 1)

    if size:
        return remaining.get(size, 0) > 0, remaining
    return any(cnt > 0 for cnt in remaining.values()), remaining


def _get_product_fit_bias(db: Session, product_id: int) -> float:
    reviews = db.query(Review).filter(Review.product_id == product_id).all()
    if not reviews:
        return 0.0
    mapping = {"tight": 1.0, "perfect": 0.0, "loose": -1.0}
    vals = [mapping.get(r.fit_feedback, 0.0) for r in reviews]
    return sum(vals) / len(vals)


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
) -> Dict[str, Any]:
    """
    Constraint-Aware Recommendation + AMMR Query Analysis + Dual Memory + Attribute Guard.
    """
    intent = analyze_query(query or "")

    eff_occasion = occasion or intent.occasion
    eff_category = category or intent.category
    eff_size = size or intent.size
    eff_color = color or intent.color
    eff_style = style or intent.style
    eff_min_budget = min_budget if min_budget is not None else intent.min_budget
    eff_max_budget = max_budget if max_budget is not None else intent.max_budget

    # If user is logged in and has no explicit size filter, predict their size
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

    products_q = db.query(Product)
    if not include_accessories and not eff_category:
        products_q = products_q.filter(Product.is_accessory == False)  # noqa: E712
    all_products = products_q.all()

    scored_results: List[Dict[str, Any]] = []
    for p in all_products:
        eff_price = calculate_rental_price(p.rental_price_3d, rental_days)
        target_size_for_check = eff_size or predicted_size
        is_avail, remaining = check_product_availability(
            db, p, size=target_size_for_check, start_date=start_date, end_date=end_date
        )

        # Base personalization + rating score
        score = 0.35 + (p.rating - 4.0) * 0.08
        matched: List[str] = []
        warnings: List[str] = []

        # Hard & Soft Constraint Scoring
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

        # AMMR Attribute Guard: keywords, desired attributes, and NEGATION handling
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

        # User Profile Personalization
        if user:
            if p.style.lower() == (user.preferred_style or "").lower():
                score += 0.06
            if p.color in (user.preferred_colors or []):
                score += 0.06
                matched.append("Matches your color profile")
            if p.occasion in (user.preferred_occasions or []):
                score += 0.05

        # AMMR Dual Memory adaptation (boost liked / penalize rejected attributes)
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

        # Per-product AI size recommendation if user is present
        item_rec_size = None
        if user and not p.is_accessory:
            fit_bias = _get_product_fit_bias(db, p.id)
            sz_out = recommend_size(
                height_cm=user.height_cm,
                weight_kg=user.weight_kg,
                bust_cm=user.bust_cm,
                waist_cm=user.waist_cm,
                hip_cm=user.hip_cm,
                fit_preference=user.fit_preference,
                available_sizes=p.available_sizes,
                garment_fit=(p.attributes or {}).get("fit", "regular"),
                product_fit_bias=fit_bias,
            )
            item_rec_size = sz_out["recommended_size"]

        clamped_score = round(max(0.0, min(0.99, score)), 3)
        rationale = (
            f"Recommended for {p.occasion} ({p.style} {p.sub_category}): "
            + (", ".join(matched) if matched else "strong catalog rating and style versatility")
            + "."
        )
        if warnings:
            rationale += " Note: " + "; ".join(warnings) + "."

        scored_results.append(
            {
                "product": p,
                "score": clamped_score,
                "is_available": is_avail,
                "effective_price": eff_price,
                "recommended_size": item_rec_size,
                "rationale": rationale,
                "matched_constraints": matched,
                "warnings": warnings,
                "remaining_stock": remaining,
            }
        )

    scored_results.sort(key=lambda x: x["score"], reverse=True)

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
        "items": scored_results,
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

    accessories = db.query(Product).filter(Product.is_accessory == True).all()  # noqa: E712
    hero_tags = set(t.lower() for t in (hero.outfit_pair_tags or []))

    # Group best accessory per slot: top/blouse/layer, jewelry, clutch, footwear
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
        elif sub in ("jewelry", "earrings", "choker"):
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

        is_avail, _ = check_product_availability(db, acc)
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
    discounted_bundle = round(total_bundle * 0.90, 0)  # 10% complete-outfit bundle savings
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

    target_price = calculate_rental_price(target.rental_price_3d, rental_days)
    is_avail, _ = check_product_availability(
        db, target, size=size, start_date=start_date, end_date=end_date
    )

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
        c_avail, _ = check_product_availability(
            db, c, size=size, start_date=start_date, end_date=end_date
        )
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
