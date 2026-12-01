import re
import threading
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.ai.image_search import clear_visual_cache, search_by_image_and_text
from app.ai.recommender import (
    _availability_from_map,
    _get_booked_counts_map,
    calculate_rental_price,
    check_product_availability,
    recommend_complete_outfit,
    recommend_products,
    recommend_smart_alternatives,
)
from app.ai.size_recommender import recommend_size
from app.ai.stylist_agent import run_stylist_agent
from app.auth import (
    create_access_token,
    get_current_user,
    get_optional_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.config import BASE_DIR, DATABASE_URL, STATIC_DIR
from app.database import Base, SessionLocal, engine, get_db
from app.image_gen import generate_garment_image
from app.models import Booking, Product, Review, SessionInteraction, User, WishlistItem
from app.schemas import (
    BookingCreate,
    ConstraintSearchRequest,
    ProductCreate,
    ReviewCreate,
    SessionFeedbackRequest,
    SizeRecommendRequest,
    StylistChatRequest,
    UserLogin,
    UserMeasurementsUpdate,
    UserRegister,
)
from app.seed import run_seed


_INIT_LOCK = threading.Lock()
_INITIALIZED = False


def ensure_initialized() -> None:
    """Create tables and seed catalog once per worker (supports both ASGI lifespan and Vercel serverless)."""
    global _INITIALIZED
    if _INITIALIZED:
        return
    with _INIT_LOCK:
        if _INITIALIZED:
            return
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            run_seed(db)
        finally:
            db.close()
        _INITIALIZED = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_initialized()
    yield


app = FastAPI(
    title="StyleRent AI Fashion Rental & Outfit Recommendation API",
    version="1.0.0",
    description="AMMR-inspired Fashion Rental platform with Constraint-Aware, Complete Outfit, Size AI, Mixed-Modality Image Search, and Smart Alternatives.",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _serverless_init_middleware(request: Request, call_next):
    ensure_initialized()
    return await call_next(request)


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/api/health")
def health_check():
    db_kind = "postgresql" if "postgresql" in DATABASE_URL else ("mysql" if "mysql" in DATABASE_URL else "sqlite")
    return {"status": "ok", "service": "StyleRent AI API", "database": db_kind}


# ==================== 1. USER MANAGEMENT & AUTH ====================

@app.post("/api/auth/register")
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="customer",
        preferred_style=payload.preferred_style or "Traditional",
        height_cm=payload.height_cm or 165.0,
        weight_kg=payload.weight_kg or 58.0,
        bust_cm=payload.bust_cm or 88.0,
        waist_cm=payload.waist_cm or 72.0,
        hip_cm=payload.hip_cm or 96.0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.email, user.role)
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/api/auth/login")
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user.id, user.email, user.role)
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.get("/api/users/me")
def get_me(user: User = Depends(get_current_user)):
    return user


@app.put("/api/users/me/measurements")
def update_measurements(
    payload: UserMeasurementsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for field, val in payload.model_dump(exclude_none=True).items():
        setattr(user, field, val)
    db.commit()
    db.refresh(user)
    return user


# ==================== 2. PRODUCTS & INVENTORY ====================

@app.get("/api/products")
def list_products(
    include_accessories: bool = True,
    category: Optional[str] = None,
    occasion: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 36,
    db: Session = Depends(get_db),
):
    from sqlalchemy import func, or_

    q = db.query(Product)
    if not include_accessories:
        q = q.filter(Product.is_accessory == False)  # noqa: E712
    if category and category != "All":
        q = q.filter(Product.category == category)
    if occasion and occasion != "All":
        q = q.filter(Product.occasion == occasion)
    if search and search.strip():
        pat = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Product.name.ilike(pat),
                Product.brand.ilike(pat),
                Product.color.ilike(pat),
                Product.sub_category.ilike(pat),
                Product.fabric.ilike(pat),
            )
        )

    total = q.count()
    limit = max(1, min(limit, 100))
    page = max(1, page)
    total_pages = max(1, (total + limit - 1) // limit)
    items = (
        q.order_by(Product.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    cat_rows = db.query(Product.category, func.count(Product.id)).group_by(Product.category).all()
    category_counts = {cat: cnt for cat, cnt in cat_rows}

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "category_counts": category_counts,
    }


@app.get("/api/products/{product_id}")
def get_product(
    product_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    is_avail, remaining = check_product_availability(
        db, product, start_date=start_date, end_date=end_date
    )
    reviews = (
        db.query(Review)
        .filter(Review.product_id == product_id)
        .order_by(Review.created_at.desc())
        .all()
    )
    return {
        "product": product,
        "is_available": is_avail,
        "remaining_stock": remaining,
        "reviews": [
            {
                "id": r.id,
                "user_name": r.user.name if r.user else "Customer",
                "rating": r.rating,
                "fit_feedback": r.fit_feedback,
                "comment": r.comment,
                "created_at": r.created_at,
            }
            for r in reviews
        ],
    }


@app.post("/api/products", status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    slug_base = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    slug = slug_base
    idx = 1
    while db.query(Product).filter(Product.slug == slug).first():
        slug = f"{slug_base}-{idx}"
        idx += 1

    filename = f"{slug}.png"
    generate_garment_image(
        filename=filename,
        sub_category=payload.sub_category,
        color_hex=payload.color_hex,
        pattern=str((payload.attributes or {}).get("pattern", "plain")),
    )
    product = Product(
        name=payload.name,
        slug=slug,
        category=payload.category,
        sub_category=payload.sub_category,
        occasion=payload.occasion,
        style=payload.style,
        color=payload.color,
        color_hex=payload.color_hex,
        brand=payload.brand,
        fabric=payload.fabric,
        rental_price_3d=payload.rental_price_3d,
        retail_price=payload.retail_price,
        deposit_amount=payload.deposit_amount,
        available_sizes=payload.available_sizes,
        size_stock=payload.size_stock,
        attributes=payload.attributes,
        is_accessory=payload.is_accessory,
        outfit_pair_tags=payload.outfit_pair_tags,
        image_url=f"/static/images/{filename}",
        description=payload.description or f"{payload.style} {payload.color} {payload.sub_category}",
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    clear_visual_cache()
    return product


# ==================== 3 & 4. CONSTRAINT-AWARE RECOMMENDATION ====================

@app.post("/api/recommendations/search")
def constraint_search(
    payload: ConstraintSearchRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    start_dt = payload.start_date or (date.today() + timedelta(days=1))
    end_dt = payload.end_date or (start_dt + timedelta(days=payload.rental_days))
    return recommend_products(
        db=db,
        user=user,
        query=payload.query or "",
        occasion=payload.occasion,
        category=payload.category,
        size=payload.size,
        color=payload.color,
        style=payload.style,
        min_budget=payload.min_budget,
        max_budget=payload.max_budget,
        rental_days=payload.rental_days,
        start_date=start_dt,
        end_date=end_dt,
        session_id=payload.session_id or "default",
        include_accessories=payload.include_accessories,
        limit=payload.limit,
    )


# ==================== 5. AI-BASED SIZE RECOMMENDATION ====================

@app.post("/api/recommendations/size")
def size_recommendation(
    payload: SizeRecommendRequest,
    db: Session = Depends(get_db),
):
    available_sizes = None
    garment_fit = "regular"
    fit_bias = 0.0
    if payload.product_id:
        product = db.query(Product).filter(Product.id == payload.product_id).first()
        if product:
            available_sizes = product.available_sizes
            garment_fit = (product.attributes or {}).get("fit", "regular")
            reviews = db.query(Review).filter(Review.product_id == product.id).all()
            if reviews:
                fit_map = {"tight": 1.0, "perfect": 0.0, "loose": -1.0}
                fit_bias = sum(fit_map.get(r.fit_feedback, 0.0) for r in reviews) / len(reviews)

    return recommend_size(
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        bust_cm=payload.bust_cm,
        waist_cm=payload.waist_cm,
        hip_cm=payload.hip_cm,
        fit_preference=payload.fit_preference,
        available_sizes=available_sizes,
        garment_fit=garment_fit,
        product_fit_bias=fit_bias,
    )


# ==================== 6. COMPLETE OUTFIT RECOMMENDATION ====================

@app.get("/api/recommendations/outfit")
def complete_outfit(
    product_id: Optional[int] = None,
    occasion: Optional[str] = None,
    rental_days: int = 3,
    db: Session = Depends(get_db),
):
    return recommend_complete_outfit(
        db=db,
        product_id=product_id,
        occasion=occasion,
        rental_days=rental_days,
    )


# ==================== 7. IMAGE-BASED + MIXED-MODALITY FASHION SEARCH ====================

@app.post("/api/recommendations/image-search")
async def image_fashion_search(
    image: UploadFile = File(...),
    text_delta: str = Form(""),
    rental_days: int = Form(3),
    start_date: Optional[date] = Form(None),
    db: Session = Depends(get_db),
):
    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty")

    products = db.query(Product).filter(Product.is_accessory == False).all()  # noqa: E712
    st_dt = start_date or (date.today() + timedelta(days=1))
    end_dt = st_dt + timedelta(days=rental_days)
    booked_map = _get_booked_counts_map(db, start_date=st_dt, end_date=end_dt)

    def _avail(p: Product) -> bool:
        ok, _ = _availability_from_map(p, booked_map.get(p.id, {}))
        return ok

    search_out = search_by_image_and_text(
        image_bytes=image_bytes,
        products=products,
        text_delta=text_delta,
        availability_fn=_avail,
        top_k=8,
    )

    formatted = []
    for _, product, meta in search_out["results"]:
        formatted.append(
            {
                "product": product,
                "score": meta["score"],
                "is_available": meta["is_available"],
                "effective_price": calculate_rental_price(product.rental_price_3d, rental_days),
                "matched_constraints": meta["matched_constraints"],
                "warnings": meta["warnings"],
                "rationale": meta["rationale"],
            }
        )

    return {
        "parsed_intent": search_out["parsed_intent"],
        "subspace_weights": search_out["subspace_weights"],
        "items": formatted,
    }


# ==================== 8. SMART ALTERNATIVE RECOMMENDATION ====================

@app.get("/api/recommendations/alternatives/{product_id}")
def smart_alternatives(
    product_id: int,
    max_budget: Optional[float] = None,
    size: Optional[str] = None,
    start_date: Optional[date] = None,
    rental_days: int = 3,
    db: Session = Depends(get_db),
):
    st_dt = start_date or (date.today() + timedelta(days=1))
    end_dt = st_dt + timedelta(days=rental_days)
    return recommend_smart_alternatives(
        db=db,
        product_id=product_id,
        max_budget=max_budget,
        size=size,
        start_date=st_dt,
        end_date=end_dt,
        rental_days=rental_days,
    )


# ==================== 9 & 10. AVAILABILITY & RENTAL BOOKING ====================

@app.get("/api/bookings")
def list_my_bookings(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bookings = (
        db.query(Booking)
        .filter(Booking.user_id == user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )
    return [
        {
            "id": b.id,
            "user_id": b.user_id,
            "product_id": b.product_id,
            "size": b.size,
            "start_date": b.start_date,
            "end_date": b.end_date,
            "duration_days": b.duration_days,
            "total_price": b.total_price,
            "status": b.status,
            "occasion_note": b.occasion_note,
            "created_at": b.created_at,
            "product": b.product,
        }
        for b in bookings
    ]


@app.post("/api/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if payload.size not in (product.available_sizes or []):
        raise HTTPException(
            status_code=400,
            detail=f"Size {payload.size} is not available for {product.name}",
        )

    end_date = payload.start_date + timedelta(days=payload.duration_days)
    is_avail, remaining = check_product_availability(
        db, product, size=payload.size, start_date=payload.start_date, end_date=end_date
    )
    if not is_avail:
        raise HTTPException(
            status_code=409,
            detail=f"{product.name} (Size {payload.size}) is already booked for {payload.start_date} to {end_date}. Try Smart Alternatives!",
        )

    total_price = calculate_rental_price(product.rental_price_3d, payload.duration_days)
    booking = Booking(
        user_id=user.id,
        product_id=product.id,
        size=payload.size,
        start_date=payload.start_date,
        end_date=end_date,
        duration_days=payload.duration_days,
        total_price=total_price,
        status="confirmed",
        occasion_note=payload.occasion_note or "",
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return {
        "booking": booking,
        "product": product,
        "remaining_stock": remaining,
        "co2_saved_kg": product.sustainability_co2_saved_kg,
    }


@app.post("/api/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to cancel this booking")
    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return {"status": "cancelled", "booking_id": booking.id}


# ==================== 11. WISHLIST, REVIEWS, FEEDBACK & DUAL MEMORY ====================

@app.get("/api/wishlist")
def get_wishlist(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(WishlistItem)
        .filter(WishlistItem.user_id == user.id)
        .order_by(WishlistItem.created_at.desc())
        .all()
    )
    return [it.product for it in items if it.product]


@app.post("/api/wishlist/{product_id}")
def toggle_wishlist(
    product_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(WishlistItem)
        .filter(WishlistItem.user_id == user.id, WishlistItem.product_id == product_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"wishlisted": False, "product_id": product_id}
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    db.add(WishlistItem(user_id=user.id, product_id=product_id))
    db.commit()
    return {"wishlisted": True, "product_id": product_id}


@app.post("/api/reviews", status_code=status.HTTP_201_CREATED)
def submit_review(
    payload: ReviewCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    review = Review(
        user_id=user.id,
        product_id=payload.product_id,
        rating=payload.rating,
        fit_feedback=payload.fit_feedback,
        comment=payload.comment,
    )
    db.add(review)
    db.commit()

    # Recompute product rating
    all_revs = db.query(Review).filter(Review.product_id == product.id).all()
    avg_new = sum(r.rating for r in all_revs) / len(all_revs)
    product.rating = round((product.rating * product.review_count + payload.rating) / (product.review_count + 1), 1)
    product.review_count += 1
    db.commit()
    return {"review_id": review.id, "new_rating": product.rating, "avg_review": round(avg_new, 2)}


@app.post("/api/session/feedback")
def record_session_feedback(
    payload: SessionFeedbackRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """AMMR Dual Memory endpoint: lets user like or reject an item to adapt session rankings."""
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    attrs = {"color": product.color, "style": product.style, "sub_category": product.sub_category}
    interaction = SessionInteraction(
        user_id=user.id if user else None,
        session_id=payload.session_id,
        action_type=payload.action_type,
        product_id=product.id,
        liked_attributes=attrs if payload.action_type == "like" else {},
        rejected_attributes=attrs if payload.action_type == "reject" else {},
    )
    db.add(interaction)
    db.commit()
    return {"recorded": True, "action_type": payload.action_type, "attributes": attrs}


# ==================== AGENTIC STYLIST CHAT (AMMR PLANNER) ====================

@app.post("/api/stylist/chat")
def stylist_chat(
    payload: StylistChatRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return run_stylist_agent(
        db=db,
        message=payload.message,
        user=user,
        session_id=payload.session_id,
        history=payload.history,
        rental_days=payload.rental_days,
    )


# ==================== ADMIN DASHBOARD REPORTS (SLIDE 10) ====================

@app.get("/api/admin/reports")
def admin_reports(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    products = db.query(Product).all()
    bookings = db.query(Booking).order_by(Booking.created_at.desc()).all()
    users_count = db.query(User).count()

    confirmed = [b for b in bookings if b.status in ("confirmed", "completed")]
    total_revenue = sum(b.total_price for b in confirmed)
    total_co2_saved = sum(
        (b.product.sustainability_co2_saved_kg if b.product else 12.0) for b in confirmed
    )

    by_occasion = {}
    for b in confirmed:
        occ = b.product.occasion if b.product else "Other"
        by_occasion[occ] = by_occasion.get(occ, 0) + 1

    return {
        "total_products": len(products),
        "total_users": users_count,
        "total_bookings": len(bookings),
        "active_bookings": len([b for b in bookings if b.status == "confirmed"]),
        "total_revenue": round(total_revenue, 0),
        "total_co2_saved_kg": round(total_co2_saved, 1),
        "bookings_by_occasion": by_occasion,
        "recent_bookings": [
            {
                "id": b.id,
                "user_name": b.user.name if b.user else "Guest",
                "product_name": b.product.name if b.product else "Item",
                "size": b.size,
                "start_date": b.start_date,
                "end_date": b.end_date,
                "total_price": b.total_price,
                "status": b.status,
            }
            for b in bookings[:15]
        ],
    }


FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
else:
    @app.get("/")
    def root_info():
        return {
            "message": "StyleRent FastAPI backend is running.",
            "api_docs": "/docs",
            "frontend_dev_url": "http://127.0.0.1:5173",
        }
