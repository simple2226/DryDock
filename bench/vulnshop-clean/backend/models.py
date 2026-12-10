import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field


def _now() -> str:
    return datetime.now(UTC).isoformat()


class RegisterIn(BaseModel):
    email: str
    password: str
    name: str


class LoginIn(BaseModel):
    email: str
    password: str


class ResetRequestIn(BaseModel):
    email: str


class ResetConfirmIn(BaseModel):
    token: str
    new_password: str


class CouponRedeemIn(BaseModel):
    code: str


class ProfileUpdate(BaseModel):
    name: str | None = None


class ProductCreate(BaseModel):
    name: str
    price: float
    category: str
    description: str = ""
    published: bool = True


class OrderItem(BaseModel):
    product_id: str
    quantity: int = 1


class OrderCreate(BaseModel):
    items: list[OrderItem]


class AddressIn(BaseModel):
    line1: str
    city: str
    zip: str


class ReviewCreate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    rating: int
    text: str = ""
    created_at: str = Field(default_factory=_now)


class CheckoutIn(BaseModel):
    order_id: str
