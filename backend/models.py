# server side data validation
from datetime import date
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

class Payment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    amount: float
    date: str
    subscription_id: str  # Legătura către abonament

class SubscriptionBase(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")
    serviceName: str = Field(min_length=1)
    category: str = Field(min_length=1)
    monthlyCost: float = Field(gt=0, allow_inf_nan=False)
    billingCycle: str = Field(pattern="^(Monthly|Annual|Weekly)$")
    nextPayment: str
    valueRating: int = Field(ge=1, le=5)

    @field_validator("serviceName", "category", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Value must be text")
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value

    @field_validator("nextPayment")
    @classmethod
    def validate_next_payment(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Date must use YYYY-MM-DD format") from exc
        if parsed.isoformat() != value:
            raise ValueError("Date must use YYYY-MM-DD format")
        return value

class SubscriptionCreate(SubscriptionBase):
    pass

class SubscriptionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    serviceName: Optional[str] = Field(None, min_length=1)
    category: Optional[str] = Field(None, min_length=1)
    monthlyCost: Optional[float] = Field(None, gt=0, allow_inf_nan=False)
    billingCycle: Optional[str] = Field(None, pattern="^(Monthly|Annual|Weekly)$")
    nextPayment: Optional[str] = None
    valueRating: Optional[int] = Field(None, ge=1, le=5)

    @field_validator(
        "serviceName",
        "category",
        "monthlyCost",
        "billingCycle",
        "nextPayment",
        "valueRating",
        mode="before",
    )
    @classmethod
    def reject_explicit_nulls(cls, value: object) -> object:
        if value is None:
            raise ValueError("Fields cannot be null")
        return value

    @field_validator("serviceName", "category", mode="before")
    @classmethod
    def strip_updated_text(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Value must be text")
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value

    @field_validator("nextPayment")
    @classmethod
    def validate_updated_next_payment(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Date must use YYYY-MM-DD format") from exc
        if parsed.isoformat() != value:
            raise ValueError("Date must use YYYY-MM-DD format")
        return value

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "SubscriptionUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one subscription field must be provided")
        return self

class Subscription(SubscriptionBase):
    id: str
    # Gold: Relația 1-to-many (Un abonament are o listă de plăți)
    payments: List[Payment] = []
