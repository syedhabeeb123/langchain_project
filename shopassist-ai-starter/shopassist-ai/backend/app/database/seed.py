from datetime import datetime
from app.database.connection import Base, engine, SessionLocal
from app.database.models import Order, Product


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.query(Order).first():
            db.add_all([
                Order(
                    order_number="ORD1001",
                    customer_id="customer-1",
                    product_name="Nike Air Zoom Running Shoes",
                    status="Delivered",
                    total=4999.0,
                    delivery_date=datetime.utcnow(),
                ),
                Order(
                    order_number="ORD1002",
                    customer_id="customer-1",
                    product_name="Levi's Slim Fit Denim Jacket",
                    status="Shipped",
                    total=3299.0,
                    delivery_date=None,
                ),
                Order(
                    order_number="ORD1003",
                    customer_id="customer-1",
                    product_name="Roadster Cotton Polo T-Shirt",
                    status="Delivered",
                    total=799.0,
                    delivery_date=datetime.utcnow(),
                ),
                Order(
                    order_number="ORD2001",
                    customer_id="customer-2",
                    product_name="Puma Smash Casual Sneakers",
                    status="Delivered",
                    total=2799.0,
                    delivery_date=datetime.utcnow(),
                ),
            ])
        if not db.query(Product).first():
            db.add_all([
                Product(
                    name="Nike Air Zoom Running Shoes",
                    category="Shoes",
                    description="Lightweight breathable mesh running shoes for men with cushioned sole, black and white",
                    price=4999.0,
                    stock=15,
                ),
                Product(
                    name="Puma Smash Casual Sneakers",
                    category="Shoes",
                    description="Classic low-top everyday white sneakers with soft suede upper",
                    price=2799.0,
                    stock=20,
                ),
                Product(
                    name="Adidas Ultrabounce Sports Shoes",
                    category="Shoes",
                    description="Flexible gym and training shoes with high-grip rubber outsole, navy blue",
                    price=3999.0,
                    stock=10,
                ),
                Product(
                    name="Woodland Leather Trekking Boots",
                    category="Shoes",
                    description="Rugged water-resistant brown leather outdoor and hiking boots",
                    price=3499.0,
                    stock=8,
                ),
                Product(
                    name="Bata Formal Oxford Shoes",
                    category="Shoes",
                    description="Classic black formal dress shoes for office and events",
                    price=1899.0,
                    stock=0,
                ),
                Product(
                    name="Levi's Slim Fit Denim Jacket",
                    category="Clothing",
                    description="Classic indigo blue cotton denim jacket with button closure",
                    price=3299.0,
                    stock=14,
                ),
                Product(
                    name="Roadster Cotton Polo T-Shirt",
                    category="Clothing",
                    description="Breathable 100% cotton regular-fit olive green polo t-shirt",
                    price=799.0,
                    stock=35,
                ),
                Product(
                    name="Allen Solly Formal Cotton Shirt",
                    category="Clothing",
                    description="Wrinkle-resistant slim-fit white formal office shirt",
                    price=1499.0,
                    stock=22,
                ),
                Product(
                    name="HRX Quick-Dry Track Pants",
                    category="Clothing",
                    description="Stretchable charcoal grey gym and running joggers with zip pockets",
                    price=1199.0,
                    stock=18,
                ),
                Product(
                    name="Puma Fleece Hooded Sweatshirt",
                    category="Clothing",
                    description="Warm winter pullover hoodie in black with kangaroo pocket",
                    price=2199.0,
                    stock=12,
                ),
                Product(
                    name="Fabindia Cotton Kurta",
                    category="Clothing",
                    description="Traditional straight-fit breathable cotton kurta in sky blue",
                    price=1599.0,
                    stock=16,
                ),
                Product(
                    name="Wildcraft Laptop Backpack 28L",
                    category="Accessories",
                    description="Water-resistant black travel and college backpack with padded laptop sleeve",
                    price=1699.0,
                    stock=25,
                ),
                Product(
                    name="Fastrack Analog Watch",
                    category="Accessories",
                    description="Stainless steel strap casual wristwatch with water resistance",
                    price=2499.0,
                    stock=10,
                ),
            ])
        db.commit()
        print("Database seeded. Demo customer: customer-1")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
