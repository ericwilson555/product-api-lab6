from typing import List

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlmodel import Session, select
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field

from database import create_db_and_tables, get_session
from models.product import Product, ProductCreate
from models.supplier import Supplier, SupplierCreate


app = FastAPI(title="TechVault Inventory API")


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


@app.get("/")
def root():
    return {
        "message": "Welcome to TechVault Inventory API"
    }


# ============================================================
# PRODUCT ENDPOINTS
# ============================================================

@app.post("/products", response_model=Product)
def create_product(
    product_data: ProductCreate,
    session: Session = Depends(get_session)
):
    try:
        if product_data.supplier_id is not None:
            supplier = session.get(
                Supplier,
                product_data.supplier_id
            )

            if not supplier:
                raise HTTPException(
                    status_code=404,
                    detail="Supplier not found"
                )

        product = Product.model_validate(product_data)

        session.add(product)
        session.commit()
        session.refresh(product)

        return product

    except IntegrityError:
        session.rollback()
        raise


@app.get("/products", response_model=List[Product])
def get_products(
    session: Session = Depends(get_session)
):
    return session.exec(select(Product)).all()


@app.get("/products/{product_id}", response_model=Product)
def get_product(
    product_id: int,
    session: Session = Depends(get_session)
):
    product = session.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


# ============================================================
# SUPPLIER ENDPOINTS
# ============================================================

@app.post("/suppliers", response_model=Supplier)
def create_supplier(
    supplier_data: SupplierCreate,
    session: Session = Depends(get_session)
):
    try:
        supplier = Supplier.model_validate(supplier_data)

        session.add(supplier)
        session.commit()
        session.refresh(supplier)

        return supplier

    except IntegrityError:
        session.rollback()
        raise


@app.get("/suppliers", response_model=List[Supplier])
def get_suppliers(
    session: Session = Depends(get_session)
):
    return session.exec(select(Supplier)).all()


# ============================================================
# BULK PRICE UPDATE
# ============================================================

class BulkPriceUpdate(BaseModel):
    product_ids: List[int] = Field(min_length=1)
    percentage_change: float = Field(ge=-50, le=50)


@app.patch("/products/bulk-price-update")
def bulk_price_update(
    data: BulkPriceUpdate,
    session: Session = Depends(get_session)
):
    products = []

    for product_id in data.product_ids:
        product = session.get(Product, product_id)

        if not product:
            raise HTTPException(
                status_code=404,
                detail=f"Product {product_id} not found"
            )

        products.append(product)

    multiplier = 1 + (data.percentage_change / 100)

    for product in products:
        new_price = product.price * multiplier

        if new_price < 100:
            raise HTTPException(
                status_code=400,
                detail=f"Updated price for product {product.id} "
                       f"cannot be below 100 KSh"
            )

        if new_price > 500000:
            raise HTTPException(
                status_code=400,
                detail=f"Updated price for product {product.id} "
                       f"cannot exceed 500,000 KSh"
            )

        product.price = round(new_price, 2)

    session.commit()

    return {
        "success": True,
        "message": "Prices updated successfully",
        "percentage_change": data.percentage_change,
        "updated_products": len(products),
        "products": products
    }


# ============================================================
# STOCK ADJUSTMENT
# ============================================================

class StockAdjustment(BaseModel):
    adjustment: int = Field(ge=-5000, le=5000)


@app.patch("/products/{product_id}/stock")
def adjust_stock(
    product_id: int,
    data: StockAdjustment,
    session: Session = Depends(get_session)
):
    product = session.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    new_stock = product.stock + data.adjustment

    if new_stock < 0:
        raise HTTPException(
            status_code=400,
            detail="Stock cannot be negative"
        )

    if new_stock > 5000:
        raise HTTPException(
            status_code=400,
            detail="Stock cannot exceed 5,000 units"
        )

    product.stock = new_stock

    session.add(product)
    session.commit()
    session.refresh(product)

    return {
        "success": True,
        "message": "Stock adjusted successfully",
        "product": product
    }


# ============================================================
# GLOBAL EXCEPTION HANDLERS
# ============================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request,
    exc: HTTPException
):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "status_code": exc.status_code,
            "message": str(exc.detail),
            "path": request.url.path
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    errors = []

    for error in exc.errors():
        errors.append({
            "field": ".".join(
                str(location) for location in error["loc"]
            ),
            "message": error["msg"],
            "type": error["type"]
        })

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "status_code": 422,
            "message": "Validation error",
            "errors": errors,
            "path": request.url.path
        }
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(
    request: Request,
    exc: IntegrityError
):
    return JSONResponse(
        status_code=409,
        content={
            "success": False,
            "status_code": 409,
            "message": "Duplicate entry or constraint violation",
            "path": request.url.path
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(
    request: Request,
    exc: Exception
):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "status_code": 500,
            "message": "An internal error occurred",
            "path": request.url.path
        }
    )