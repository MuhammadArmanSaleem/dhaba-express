"""What comes in and what goes out, with Pydantic. (Milestone 2)

Table models (models.py) stay inside the app. These schemas are the public shape
of our API: they check every request and decide every answer.

Docs: https://pydantic.dev/docs/validation/latest/concepts/models/
      https://pydantic.dev/docs/validation/latest/concepts/fields/
      https://pydantic.dev/docs/validation/latest/concepts/validators/
Test: uv run pytest tests/test_2_schemas.py -x
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

OrderStatus = Literal["placed", "paying", "paid", "cooking", "delivered", "failed", "cancelled"]
FINAL_STATUSES = ("delivered", "failed", "cancelled")


class UserCreate(BaseModel):
    """Validated and normalized registration input."""
    username: str = Field(min_length=3, max_length=20, pattern=r"^[a-z0-9_]+$")
    password: str = Field(min_length=8, max_length=64)

    @field_validator("username", mode="before")
    @classmethod
    def clean_username(cls, value: str) -> str:
        return value.strip().lower()


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class DishPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price: int
    spicy: bool


class MenuFilter(BaseModel):
    """Validated optional menu filters."""
    model_config = ConfigDict(extra="forbid")
    max_price: int | None = Field(default=None, ge=1)
    spicy: bool | None = None
    search: str | None = Field(default=None, max_length=30)


class OrderItemIn(BaseModel):
    dish_id: int = Field(ge=1)
    quantity: int = Field(default=1, ge=1, le=20)


class OrderCreate(BaseModel):
    """Validated order input."""
    items: list[OrderItemIn] = Field(min_length=1, max_length=10)
    address: str = Field(min_length=10, max_length=200)
    note: str | None = Field(default=None, max_length=200)

    @field_validator("address", mode="before")
    @classmethod
    def clean_address(cls, value: str) -> str:
        return value.strip()

    @field_validator("items")
    @classmethod
    def unique_dishes(cls, items: list[OrderItemIn]) -> list[OrderItemIn]:
        if len({item.dish_id for item in items}) != len(items):
            raise ValueError("Each dish can appear only once")
        return items


class OrderItemPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    dish_id: int
    dish_name: str
    quantity: int
    unit_price: int
    line_total: int


class OrderPublic(BaseModel):
    """Public order response with a derived item count."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: OrderStatus
    total: int
    address: str
    note: str | None
    delivery_minutes: int | None
    created_at: datetime
    items: list[OrderItemPublic]

    @computed_field
    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)


class StatusEvent(BaseModel):
    order_id: int
    status: OrderStatus
    delivery_minutes: int | None = None


class CookStarted(BaseModel):
    waiting: int


class SalesReport(BaseModel):
    orders: int
    by_status: dict[str, int]
    revenue: int
    best_seller: str | None
