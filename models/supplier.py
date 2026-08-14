from typing import Optional
import re

from sqlmodel import SQLModel, Field
from pydantic import field_validator


class Supplier(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    name: str = Field(unique=True, index=True)
    contact_person: str
    email: str = Field(unique=True, index=True)
    phone: str
    is_active: bool = True

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

        if not re.match(pattern, v):
            raise ValueError("Invalid email format")

        return v.lower()


class SupplierCreate(SQLModel):
    name: str = Field(min_length=2, max_length=100)
    contact_person: str = Field(min_length=2, max_length=100)
    email: str
    phone: str = Field(min_length=10, max_length=20)
    is_active: bool = True

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

        if not re.match(pattern, v):
            raise ValueError("Invalid email format")

        return v.lower()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        cleaned = v.replace(" ", "").replace("-", "")

        if not cleaned.isdigit():
            raise ValueError("Phone number must contain only digits")

        if len(cleaned) < 10 or len(cleaned) > 15:
            raise ValueError(
                "Phone number must contain between 10 and 15 digits"
            )

        return cleaned