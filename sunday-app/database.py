"""
Database module for Sunday App - Handles SQLite persistence.
Separates database concerns from API logic.
"""
import sqlite3
import logging
import os
from contextlib import contextmanager
from typing import Optional

logger = logging.getLogger('sunday-app.database')

# Database path - use persistent volume if available
DB_PATH = os.environ.get('DB_PATH', '/data/groceries.db')


def get_db_path() -> str:
    """Get the database file path."""
    return DB_PATH


@contextmanager
def get_db_connection():
    """
    Context manager for database connections.
    Ensures proper connection handling and cleanup.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA journal_mode=WAL')  # Better concurrency
        yield conn
    finally:
        if conn:
            conn.close()


def init_db():
    """Initialize database schema. Creates tables if they don't exist."""
    # Ensure directory exists
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS products (
                product_name TEXT PRIMARY KEY,
                amount INTEGER NOT NULL CHECK(amount >= 0),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
    
    logger.info(f"Database initialized at {DB_PATH}")


def check_db_connection() -> bool:
    """Check if database connection is healthy."""
    try:
        with get_db_connection() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False


def get_product(product_name: str) -> Optional[dict]:
    """
    Get a product by name.
    
    Args:
        product_name: Name of the product to retrieve
        
    Returns:
        Dict with product_name and amount, or None if not found
    """
    with get_db_connection() as conn:
        cursor = conn.execute(
            "SELECT product_name, amount FROM products WHERE product_name = ?",
            (product_name,)
        )
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return {"product_name": row['product_name'], "amount": row['amount']}


def save_product(product_name: str, amount: int) -> dict:
    """
    Save or update a product.
    
    Args:
        product_name: Name of the product
        amount: Amount of the product
        
    Returns:
        Dict with saved product data
    """
    with get_db_connection() as conn:
        conn.execute('''
            INSERT INTO products (product_name, amount, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(product_name) DO UPDATE SET
                amount = excluded.amount,
                updated_at = CURRENT_TIMESTAMP
        ''', (product_name, amount))
        conn.commit()
    
    logger.info(f"Saved product: {product_name} = {amount}")
    return {"product_name": product_name, "amount": amount}


def delete_product(product_name: str) -> bool:
    """
    Delete a product by name.
    
    Args:
        product_name: Name of the product to delete
        
    Returns:
        True if product was deleted, False if not found
    """
    with get_db_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM products WHERE product_name = ?",
            (product_name,)
        )
        rows_deleted = cursor.rowcount
        conn.commit()
    
    if rows_deleted > 0:
        logger.info(f"Deleted product: {product_name}")
        return True
    
    return False


def list_products(limit: int = 100, offset: int = 0) -> list[dict]:
    """
    List all products with pagination.
    
    Args:
        limit: Maximum number of products to return
        offset: Number of products to skip
        
    Returns:
        List of product dicts
    """
    with get_db_connection() as conn:
        cursor = conn.execute(
            "SELECT product_name, amount FROM products ORDER BY product_name LIMIT ? OFFSET ?",
            (limit, offset)
        )
        rows = cursor.fetchall()
    
    return [{"product_name": row['product_name'], "amount": row['amount']} for row in rows]


def count_products() -> int:
    """Get total count of products."""
    with get_db_connection() as conn:
        cursor = conn.execute("SELECT COUNT(*) as count FROM products")
        row = cursor.fetchone()
    
    return row['count'] if row else 0
