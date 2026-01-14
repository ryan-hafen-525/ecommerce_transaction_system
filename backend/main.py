"""FastAPI backend for the e-commerce recommendation system."""

import json
import logging
import subprocess
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .database import query_all, query_one, execute, get_connection
from .models import (
    Product,
    ProductDetail,
    LoginRequest,
    LoginResponse,
    CheckoutRequest,
    CheckoutResponse,
    RecommendationsResponse,
    RetrainResponse,
    SchedulerStatusResponse,
)
from .scheduler import get_scheduler_status, start_scheduler, stop_scheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application lifecycle - startup and shutdown."""
    # Startup
    logger.info("Starting application...")
    start_scheduler()
    yield
    # Shutdown
    logger.info("Shutting down application...")
    stop_scheduler()


app = FastAPI(
    title="E-Commerce Recommendation API",
    description="API for product browsing, checkout, and ML-powered recommendations",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Storefront Endpoints ---


@app.get("/products", response_model=list[Product])
def get_products() -> list[Product]:
    """Return list of all active products."""
    rows = query_all(
        """
        SELECT product_id, sku, product_name, category, price
        FROM products
        WHERE is_active = 1
        ORDER BY product_name
        """
    )
    return [
        Product(
            product_id=row["product_id"],
            sku=row["sku"],
            product_name=row["product_name"],
            category=row["category"],
            price=row["price"],
        )
        for row in rows
    ]


@app.get("/products/{product_id}", response_model=ProductDetail)
def get_product(product_id: int) -> ProductDetail:
    """Return details for a specific product."""
    row = query_one(
        """
        SELECT product_id, sku, product_name, category, price, cost, is_active
        FROM products
        WHERE product_id = ?
        """,
        (product_id,),
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return ProductDetail(
        product_id=row["product_id"],
        sku=row["sku"],
        product_name=row["product_name"],
        category=row["category"],
        price=row["price"],
        cost=row["cost"],
        is_active=bool(row["is_active"]),
    )


# --- User & Cart Endpoints ---


@app.post("/login", response_model=LoginResponse)
def login(request: LoginRequest) -> LoginResponse:
    """Mock authentication - look up customer by email."""
    row = query_one(
        """
        SELECT customer_id, full_name, email
        FROM customers
        WHERE email = ? AND is_active = 1
        """,
        (request.email,),
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    return LoginResponse(
        customer_id=row["customer_id"],
        full_name=row["full_name"],
        email=row["email"],
    )


@app.post("/checkout", response_model=CheckoutResponse)
def checkout(request: CheckoutRequest) -> CheckoutResponse:
    """Create an order from cart items."""
    if not request.items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    # Verify customer exists
    customer = query_one(
        "SELECT customer_id FROM customers WHERE customer_id = ?",
        (request.customer_id,),
    )
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    # Get product prices and calculate totals
    product_ids = [item.product_id for item in request.items]
    placeholders = ",".join("?" * len(product_ids))
    products = query_all(
        f"SELECT product_id, price FROM products WHERE product_id IN ({placeholders})",
        tuple(product_ids),
    )
    price_map = {row["product_id"]: row["price"] for row in products}

    # Verify all products exist
    for item in request.items:
        if item.product_id not in price_map:
            raise HTTPException(
                status_code=404, detail=f"Product {item.product_id} not found"
            )

    # Calculate totals
    subtotal = sum(price_map[item.product_id] * item.qty for item in request.items)
    shipping_fee = 5.99 if subtotal < 50 else 0.0
    tax_amount = round(subtotal * 0.08, 2)
    order_total = round(subtotal + shipping_fee + tax_amount, 2)

    conn = get_connection()
    try:
        cursor = conn.cursor()

        # Create order
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute(
            """
            INSERT INTO orders (
                customer_id, order_datetime, payment_method, device_type,
                ip_country, order_subtotal, shipping_fee, tax_amount,
                order_total, risk_score, is_fraud
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.customer_id,
                now,
                "card",
                "desktop",
                "US",
                subtotal,
                shipping_fee,
                tax_amount,
                order_total,
                0.0,
                0,
            ),
        )
        order_id = cursor.lastrowid

        # Create order items
        for item in request.items:
            unit_price = price_map[item.product_id]
            line_total = unit_price * item.qty
            cursor.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price, line_total)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, item.product_id, item.qty, unit_price, line_total),
            )

        conn.commit()

        return CheckoutResponse(
            order_id=order_id or 0,
            order_total=order_total,
            message="Order placed! Recommendations will update tonight.",
        )
    finally:
        conn.close()


# --- Recommendations Endpoint ---


@app.get("/recommendations/{customer_id}", response_model=RecommendationsResponse)
def get_recommendations(customer_id: int) -> RecommendationsResponse:
    """Get personalized recommendations or bestsellers as fallback."""
    # Verify customer exists
    customer = query_one(
        "SELECT customer_id FROM customers WHERE customer_id = ?",
        (customer_id,),
    )
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    # Try to get personalized recommendations
    rec_row = query_one(
        "SELECT product_ids FROM recommendations WHERE customer_id = ?",
        (customer_id,),
    )

    if rec_row is not None:
        product_ids = json.loads(rec_row["product_ids"])
        source = "personalized"
    else:
        # Fallback: top 5 bestsellers
        bestsellers = query_all(
            """
            SELECT product_id, SUM(quantity) as total_qty
            FROM order_items
            GROUP BY product_id
            ORDER BY total_qty DESC
            LIMIT 5
            """
        )
        product_ids = [row["product_id"] for row in bestsellers]
        source = "bestsellers"

    # Fetch product details
    if not product_ids:
        return RecommendationsResponse(
            customer_id=customer_id, products=[], source=source
        )

    placeholders = ",".join("?" * len(product_ids))
    products = query_all(
        f"""
        SELECT product_id, sku, product_name, category, price
        FROM products
        WHERE product_id IN ({placeholders})
        """,
        tuple(product_ids),
    )

    # Maintain order from product_ids
    product_map = {row["product_id"]: row for row in products}
    ordered_products = [
        Product(
            product_id=product_map[pid]["product_id"],
            sku=product_map[pid]["sku"],
            product_name=product_map[pid]["product_name"],
            category=product_map[pid]["category"],
            price=product_map[pid]["price"],
        )
        for pid in product_ids
        if pid in product_map
    ]

    return RecommendationsResponse(
        customer_id=customer_id, products=ordered_products, source=source
    )


# --- Admin / MLOps Endpoint ---


@app.post("/admin/retrain", response_model=RetrainResponse)
def retrain_model() -> RetrainResponse:
    """Trigger the ML training script to update recommendations."""
    script_path = Path(__file__).parent / "train_model.py"

    if not script_path.exists():
        raise HTTPException(status_code=500, detail="Training script not found")

    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            timeout=300,
        )

        if result.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=f"Training failed: {result.stderr}",
            )

        # Parse output for customer count
        output = result.stdout
        customers_updated = 0
        for line in output.split("\n"):
            if "Updated recommendations for" in line:
                try:
                    customers_updated = int(line.split()[-2])
                except (ValueError, IndexError):
                    pass

        return RetrainResponse(
            success=True,
            message="Model retrained successfully",
            customers_updated=customers_updated,
        )

    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="Training timed out")


@app.get("/admin/scheduler", response_model=SchedulerStatusResponse)
def get_scheduler_status_endpoint() -> SchedulerStatusResponse:
    """Get the current status of the scheduled retraining job."""
    status = get_scheduler_status()
    return SchedulerStatusResponse(**status)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
