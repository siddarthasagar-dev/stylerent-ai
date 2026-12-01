from datetime import datetime, date
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), default="customer", nullable=False)

    # Style preferences
    preferred_style = Column(String(64), default="Traditional")
    preferred_colors = Column(JSON, default=list)
    preferred_occasions = Column(JSON, default=list)

    # Body measurements for AI-Based Size Recommendation
    height_cm = Column(Float, default=165.0)
    weight_kg = Column(Float, default=58.0)
    bust_cm = Column(Float, default=88.0)
    waist_cm = Column(Float, default=72.0)
    hip_cm = Column(Float, default=96.0)
    fit_preference = Column(String(32), default="regular")  # slim, regular, relaxed

    created_at = Column(DateTime, default=datetime.utcnow)

    bookings = relationship("Booking", back_populates="user", cascade="all, delete-orphan")
    wishlist = relationship("WishlistItem", back_populates="user", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="user", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(180), nullable=False, index=True)
    slug = Column(String(180), unique=True, nullable=False, index=True)
    category = Column(String(64), nullable=False, index=True)  # Dresses, Ethnic, Footwear, Accessories
    sub_category = Column(String(64), nullable=False)  # Lehenga, Saree, Gown, Suit, Heels, Jewelry, Clutch, Top
    occasion = Column(String(64), nullable=False, index=True)  # Wedding, Party, Festive, Formal, Casual
    style = Column(String(64), nullable=False, index=True)  # Traditional, Contemporary, Minimalist, Royal, Bohemian
    color = Column(String(64), nullable=False, index=True)
    color_hex = Column(String(16), nullable=False)
    brand = Column(String(100), nullable=False)
    fabric = Column(String(80), nullable=False)

    rental_price_3d = Column(Float, nullable=False)  # Base price for 3 days in INR
    retail_price = Column(Float, nullable=False)
    deposit_amount = Column(Float, default=1000.0)

    available_sizes = Column(JSON, default=list)  # e.g. ["XS", "S", "M", "L", "XL"]
    size_stock = Column(JSON, default=dict)       # e.g. {"S": 2, "M": 3, "L": 1}
    attributes = Column(JSON, default=dict)       # e.g. {"sleeve": "full", "pattern": "embroidered", "fit": "regular"}

    is_accessory = Column(Boolean, default=False)
    outfit_pair_tags = Column(JSON, default=list)  # Tags used for Complete Outfit Recommendation
    image_url = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)

    rating = Column(Float, default=4.5)
    review_count = Column(Integer, default=0)
    sustainability_co2_saved_kg = Column(Float, default=14.5)
    created_at = Column(DateTime, default=datetime.utcnow)

    bookings = relationship("Booking", back_populates="product", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    size = Column(String(16), nullable=False)
    start_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date, nullable=False, index=True)
    duration_days = Column(Integer, nullable=False)
    total_price = Column(Float, nullable=False)
    status = Column(String(32), default="confirmed", nullable=False)  # confirmed, cancelled, completed
    occasion_note = Column(String(120), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="bookings")
    product = relationship("Product", back_populates="bookings")


class WishlistItem(Base):
    __tablename__ = "wishlist_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="wishlist")
    product = relationship("Product")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    rating = Column(Float, nullable=False)
    fit_feedback = Column(String(32), default="perfect")  # tight, perfect, loose
    comment = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="reviews")
    product = relationship("Product", back_populates="reviews")


class SessionInteraction(Base):
    """AMMR Dual Memory (User Session): tracks likes, rejections, and attribute feedback."""
    __tablename__ = "session_interactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    session_id = Column(String(64), nullable=False, index=True)
    action_type = Column(String(32), nullable=False)  # view, book, wishlist, reject, search
    product_id = Column(Integer, nullable=True)
    query_text = Column(String(255), default="")
    liked_attributes = Column(JSON, default=dict)
    rejected_attributes = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
