from langchain.tools import tool, ToolRuntime
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from app.agents.context import AgentContext
from app.database.connection import SessionLocal
from app.database.models import Order


def find_customer_orders(db: Session, customer_id: str, product_or_order: str) -> list[Order]:
    """Find orders for a customer matching a product name (all words) or order number."""
    query = product_or_order.strip()
    if not query:
        return []
    tokens = [t for t in query.split() if t]
    name_match = and_(*[Order.product_name.ilike(f"%{t}%") for t in tokens])
    return (
        db.query(Order)
        .filter(
            Order.customer_id == customer_id,
            or_(Order.order_number.ilike(query), name_match),
        )
        .all()
    )


def format_order_line(order: Order) -> str:
    """Format a single Order record into a concise customer-facing summary."""
    return (
        f"{order.product_name} (Order {order.order_number}) — "
        f"status: {order.status}; total: INR {order.total:.2f}."
    )


@tool
def get_order_details(product_or_order: str, runtime: ToolRuntime[AgentContext]) -> str:
    """Look up the current customer's order status by product name or order number.

    Use when a customer asks where an item or order is, whether it shipped, or when it
    may arrive (e.g. 'Nike running shoes', 'denim jacket', or 'ORD1001').
    Do not use this tool to cancel or return an order.
    """
    db = SessionLocal()
    try:
        matches = find_customer_orders(db, runtime.context.customer_id, product_or_order)
        if not matches:
            return "I could not find a matching order for your account."
        if len(matches) == 1:
            return format_order_line(matches[0])
        lines = "\n".join(f"- {format_order_line(o)}" for o in matches)
        return f"Multiple matching orders found:\n{lines}"
    finally:
        db.close()


@tool
def list_my_orders(runtime: ToolRuntime[AgentContext]) -> str:
    """List all orders belonging to the current customer.

    Use when a customer asks to see all their orders or what they recently bought.
    """
    db = SessionLocal()
    try:
        orders = (
            db.query(Order)
            .filter(Order.customer_id == runtime.context.customer_id)
            .all()
        )
        if not orders:
            return "You do not have any orders on your account."
        return "\n".join(f"- {format_order_line(o)}" for o in orders)
    finally:
        db.close()
