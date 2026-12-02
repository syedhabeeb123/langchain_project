from langchain.tools import tool
from app.database.connection import SessionLocal
from app.database.models import Product

@tool
def search_products(search_term: str) -> str:
    """Search the product catalogue by product name, category or description.

    Use when a customer wants to find products or asks for recommendations.
    Do not claim a product is available unless the database result shows stock.
    """
    db = SessionLocal()
    try:
        pattern = f"%{search_term}%"
        products = db.query(Product).filter(
            (Product.name.ilike(pattern)) |
            (Product.category.ilike(pattern)) |
            (Product.description.ilike(pattern))
        ).limit(5).all()
        if not products:
            return "No matching products were found."
        return "\n".join(
            f"{p.name} | INR {p.price:.2f} | stock: {p.stock} | {p.description}"
            for p in products
        )
    finally:
        db.close()
