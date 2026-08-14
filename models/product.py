from typing import Optional
from datetime import datetime
import re

from sqlmodel import SQLModel, Field, Relationship
from pydantic import field_validator, model_validator


class ProductCreate(SQLModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=10, max_length=500)
    price: float = Field(gt=0, le=500000)
    stock: int = Field(ge=0, le=5000)
    brand: str
    category: str
    warranty_months: int = Field(ge=0, le=36)
    sku: str
    supplier_id: Optional[int] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        v = v.strip()

        if not v[0].isupper():
            raise ValueError("Name must start with a capital letter")

        if not re.match(r"^[a-zA-Z0-9\s-]+$", v):
            raise ValueError(
                "Name cannot contain special characters"
            )

        return v

    @field_validator("brand")
    @classmethod
    def validate_brand(cls, v):
        allowed_brands = {
            "hp": "HP",
            "dell": "Dell",
            "lenovo": "Lenovo",
            "apple": "Apple",
            "samsung": "Samsung",
            "intel": "Intel",
            "amd": "AMD",
            "corsair": "Corsair",
            "logitech": "Logitech",
            "other": "Other",
        }

        standardized = allowed_brands.get(v.strip().lower())

        if standardized is None:
            raise ValueError("Invalid brand")

        return standardized

    @field_validator("category")
    @classmethod
    def validate_category(cls, v):
        allowed_categories = {
            "laptops": "Laptops",
            "monitors": "Monitors",
            "storage": "Storage",
            "processors": "Processors",
            "memory": "Memory",
            "keyboards": "Keyboards",
            "mice": "Mice",
            "accessories": "Accessories",
        }

        standardized = allowed_categories.get(v.strip().lower())

        if standardized is None:
            raise ValueError("Invalid product category")

        return standardized

    @field_validator("price")
    @classmethod
    def validate_price(cls, v):
        if v < 100:
            raise ValueError("Price cannot be below 100 KSh")

        if v > 500000:
            raise ValueError("Price cannot exceed 500,000 KSh")

        if round(v, 2) != v:
            raise ValueError(
                "Price must have at most 2 decimal places"
            )

        return round(v, 2)

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, v):
        pattern = r"^[A-Z]{3,4}-[A-Z]{2,4}-[0-9]{4}$"

        if not re.match(pattern, v):
            raise ValueError(
                "SKU must follow the format CAT-BRAND-XXXX"
            )

        valid_categories = [
            "LAP", "MON", "STO", "PRO",
            "MEM", "KEY", "MOU", "ACC"
        ]

        if v.split("-")[0] not in valid_categories:
            raise ValueError("Invalid category abbreviation in SKU")

        return v

    @model_validator(mode="after")
    def validate_warranty(self):
        if self.price > 50000 and self.warranty_months < 12:
            raise ValueError(
                "Products costing more than 50,000 KSh "
                "must have at least 12 months warranty"
            )

        return self


class Product(ProductCreate, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    supplier_id: Optional[int] = Field(
        default=None,
        foreign_key="supplier.id"
    )

    supplier: Optional["Supplier"] = Relationship()

    created_at: datetime = Field(
        default_factory=datetime.utcnow
    )

    updated_at: datetime = Field(
        default_factory=datetime.utcnow
    )


from models.supplier import Supplier