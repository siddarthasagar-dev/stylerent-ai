from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class UserRegister(BaseModel):
    name: str
    email: str
    password: str
    preferred_style: Optional[str] = "Traditional"
    height_cm: Optional[float] = 165.0
    weight_kg: Optional[float] = 58.0
    bust_cm: Optional[float] = 88.0
    waist_cm: Optional[float] = 72.0
    hip_cm: Optional[float] = 96.0


class UserLogin(BaseModel):
    email: str
    password: str


class UserMeasurementsUpdate(BaseModel):
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    bust_cm: Optional[float] = None
    waist_cm: Optional[float] = None
    hip_cm: Optional[float] = None
    fit_preference: Optional[str] = None
    preferred_style: Optional[str] = None
    preferred_colors: Optional[List[str]] = None
    preferred_occasions: Optional[List[str]] = None


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    preferred_style: str
    preferred_colors: List[str]
    preferred_occasions: List[str]
    height_cm: float
    weight_kg: float
    bust_cm: float
    waist_cm: float
    hip_cm: float
    fit_preference: str

    model_config = ConfigDict(from_attributes=True)


class ProductCreate(BaseModel):
    name: str
    category: str
    sub_category: str
    occasion: str
    style: str
    color: str
    color_hex: str = "#8B1E3F"
    brand: str
    fabric: str
    rental_price_3d: float
    retail_price: float
    deposit_amount: float = 1000.0
    available_sizes: List[str] = ["S", "M", "L"]
    size_stock: Dict[str, int] = {"S": 2, "M": 2, "L": 2}
    attributes: Dict[str, Any] = {}
    is_accessory: bool = False
    outfit_pair_tags: List[str] = []
    image_url: str = "/static/images/default.png"
    description: str = ""


class ProductOut(BaseModel):
    id: int
    name: str
    slug: str
    category: str
    sub_category: str
    occasion: str
    style: str
    color: str
    color_hex: str
    brand: str
    fabric: str
    rental_price_3d: float
    retail_price: float
    deposit_amount: float
    available_sizes: List[str]
    size_stock: Dict[str, int]
    attributes: Dict[str, Any]
    is_accessory: bool
    outfit_pair_tags: List[str]
    image_url: str
    description: str
    rating: float
    review_count: int
    sustainability_co2_saved_kg: float

    model_config = ConfigDict(from_attributes=True)


class RecommendationItem(BaseModel):
    product: ProductOut
    score: float
    is_available: bool
    effective_price: float
    recommended_size: Optional[str] = None
    rationale: str
    matched_constraints: List[str] = []
    warnings: List[str] = []


class ConstraintSearchRequest(BaseModel):
    query: Optional[str] = ""
    occasion: Optional[str] = None
    category: Optional[str] = None
    size: Optional[str] = None
    color: Optional[str] = None
    style: Optional[str] = None
    min_budget: Optional[float] = None
    max_budget: Optional[float] = None
    rental_days: int = 3
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    session_id: Optional[str] = "default"
    include_accessories: bool = False
    limit: int = Field(24, ge=1, le=100)


class SizeRecommendRequest(BaseModel):
    height_cm: float = Field(..., ge=130, le=220)
    weight_kg: float = Field(..., ge=35, le=160)
    bust_cm: float = Field(..., ge=65, le=145)
    waist_cm: float = Field(..., ge=50, le=135)
    hip_cm: float = Field(..., ge=70, le=150)
    fit_preference: str = "regular"
    product_id: Optional[int] = None


class BookingCreate(BaseModel):
    product_id: int
    size: str
    start_date: date
    duration_days: int = Field(3, ge=1, le=30)
    occasion_note: Optional[str] = ""


class BookingOut(BaseModel):
    id: int
    user_id: int
    product_id: int
    size: str
    start_date: date
    end_date: date
    duration_days: int
    total_price: float
    status: str
    occasion_note: str
    created_at: datetime
    product: Optional[ProductOut] = None

    model_config = ConfigDict(from_attributes=True)


class ReviewCreate(BaseModel):
    product_id: int
    rating: float = Field(..., ge=1.0, le=5.0)
    fit_feedback: str = "perfect"
    comment: str = ""


class StylistChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    history: List[Dict[str, str]] = []
    rental_days: int = 3


class SessionFeedbackRequest(BaseModel):
    session_id: str = "default"
    product_id: int
    action_type: str  # "reject" or "like"
