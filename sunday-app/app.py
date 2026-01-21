"""
Sunday App - Groceries tracker API with persistent storage.
Best practices: input validation, proper error handling, logging.
"""
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import re

from database import (
    init_db, check_db_connection, get_product, save_product,
    delete_product as db_delete_product
)
from models import WriteRequest, ProductResponse, MessageResponse, HealthResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('sunday-app')


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - initialize DB on startup."""
    init_db()
    yield


app = FastAPI(
    title="Sunday Groceries Tracker",
    version="2.0.0",
    description="A secure, persistent groceries tracking API",
    lifespan=lifespan
)

# CORS middleware for security
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately in production
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unexpected errors."""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred. Please try again later."}
    )


def validate_product_name_param(product_name: str) -> str:
    """Validate product_name query parameter."""
    product_name = product_name.strip()
    if not product_name:
        raise HTTPException(status_code=400, detail="Product name cannot be empty")
    if len(product_name) > 100:
        raise HTTPException(
            status_code=400, detail="Product name too long (max 100 characters)"
        )
    if not re.match(r'^[a-zA-Z0-9\s\-_]+$', product_name):
        raise HTTPException(
            status_code=400,
            detail="Product name can only contain letters, numbers, spaces, "
                   "hyphens, and underscores"
        )
    return product_name


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health():
    """
    Health check endpoint.
    Returns the status of the application and database connection.
    """
    db_connected = check_db_connection()
    db_status = "connected" if db_connected else "error"

    return HealthResponse(
        status="healthy" if db_connected else "degraded",
        database=db_status,
        version="2.0.0"
    )


@app.get("/get_product_amount", response_model=ProductResponse, tags=["Products"])
def get_product_amount(
    product_name: str = Query(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the product to retrieve"
    )
):
    """
    Get the amount of a specific product.

    - **product_name**: Name of the product (required)

    Returns 404 if product is not found.
    """
    product_name = validate_product_name_param(product_name)

    try:
        product = get_product(product_name)

        if product is None:
            logger.info(f"Product not found: {product_name}")
            raise HTTPException(
                status_code=404,
                detail=f"Product '{product_name}' not found"
            )

        logger.info(f"Retrieved product: {product_name} = {product['amount']}")
        return ProductResponse(
            product_name=product['product_name'], amount=product['amount']
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting product {product_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve product")


@app.post("/write", response_model=MessageResponse, tags=["Products"])
def write_product(request: WriteRequest):
    """
    Add or update a product in the inventory.

    - **product_name**: Name of the product (1-100 characters)
    - **amount**: Amount to set (0-1,000,000)

    Creates the product if it doesn't exist, updates if it does.
    """
    try:
        result = save_product(request.product_name, request.amount)

        return MessageResponse(
            message="Product saved",
            product_name=result['product_name'],
            amount=result['amount']
        )

    except Exception as e:
        logger.error(f"Error saving product {request.product_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to save product")


@app.delete("/delete_product", response_model=MessageResponse, tags=["Products"])
def delete_product_endpoint(
    product_name: str = Query(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the product to delete"
    )
):
    """
    Delete a product from the inventory.

    - **product_name**: Name of the product to delete (required)

    Returns 404 if product is not found.
    """
    product_name = validate_product_name_param(product_name)

    try:
        deleted = db_delete_product(product_name)

        if not deleted:
            logger.info(f"Product not found for deletion: {product_name}")
            raise HTTPException(
                status_code=404,
                detail=f"Product '{product_name}' not found"
            )

        return MessageResponse(
            message="Product deleted",
            product_name=product_name
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting product {product_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete product")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
