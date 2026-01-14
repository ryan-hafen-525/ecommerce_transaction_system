"""Pydantic models for request/response validation."""

from pydantic import BaseModel


class Product(BaseModel):
    """Product response model."""

    product_id: int
    sku: str
    product_name: str
    category: str
    price: float


class ProductDetail(Product):
    """Detailed product response with cost info."""

    cost: float
    is_active: bool


class LoginRequest(BaseModel):
    """Login request with email."""

    email: str


class LoginResponse(BaseModel):
    """Login response with customer info."""

    customer_id: int
    full_name: str
    email: str


class CartItem(BaseModel):
    """Single item in the cart."""

    product_id: int
    qty: int


class CheckoutRequest(BaseModel):
    """Checkout request with customer and cart items."""

    customer_id: int
    items: list[CartItem]


class CheckoutResponse(BaseModel):
    """Checkout response with order details."""

    order_id: int
    order_total: float
    message: str


class RecommendationsResponse(BaseModel):
    """Recommendations response with product list."""

    customer_id: int
    products: list[Product]
    source: str  # "personalized" or "bestsellers"


class RetrainResponse(BaseModel):
    """Response from retrain endpoint."""

    success: bool
    message: str
    customers_updated: int


class ScheduleInfo(BaseModel):
    """Schedule configuration details."""

    hour: int
    minute: int
    timezone: str


class SchedulerStatusResponse(BaseModel):
    """Response model for scheduler status endpoint."""

    running: bool
    enabled: bool
    next_run_time: str | None
    last_run_time: str | None
    last_run_success: bool | None
    last_run_message: str | None
    schedule: ScheduleInfo
