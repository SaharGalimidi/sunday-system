"""
Pydantic models for request/response validation and serialization.
"""
from pydantic import BaseModel, Field, field_validator
import re


# Request Models
class WriteRequest(BaseModel):
    """Request model for writing a product."""
    product_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the product (1-100 characters, alphanumeric and spaces)"
    )
    amount: int = Field(
        ...,
        ge=0,
        le=1000000,
        description="Amount of the product (0-1,000,000)"
    )

    @field_validator('product_name')
    @classmethod
    def validate_product_name(cls, v: str) -> str:
        """Validate product name - only alphanumeric and spaces allowed."""
        v = v.strip()
        if not v:
            raise ValueError('Product name cannot be empty')
        if not re.match(r'^[a-zA-Z0-9\s\-_]+$', v):
            raise ValueError(
                'Product name can only contain letters, numbers, spaces, '
                'hyphens, and underscores'
            )
        return v


# Response Models
class ProductResponse(BaseModel):
    """Response model for product data."""
    product_name: str
    amount: int


class MessageResponse(BaseModel):
    """Response model for operation messages."""
    message: str
    product_name: str
    amount: int | None = None


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    database: str
    version: str
