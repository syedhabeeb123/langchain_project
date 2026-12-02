from langchain.tools import tool, ToolRuntime
from app.agents.context import AgentContext
from app.database.connection import SessionLocal
from app.database.models import ReturnRequest
from app.tools.order_tools import find_customer_orders, format_order_line


@tool
def create_return_request(
    product_or_order: str,
    reason: str,
    runtime: ToolRuntime[AgentContext],
) -> str:
    """Create a pending return request for the current customer's delivered order.

    Accepts a product name (e.g. 'Nike running shoes', 'polo t-shirt') or order number.
    Use only when the customer clearly asks to start a return and provides a reason.
    This creates a PENDING_REVIEW request; it does not approve a return or issue a refund.
    Do not use for refund-status questions.
    """
    db = SessionLocal()
    try:
        matches = find_customer_orders(db, runtime.context.customer_id, product_or_order)
        if not matches:
            return "I could not find a matching order for your account."
        if len(matches) > 1:
            lines = "\n".join(f"- {format_order_line(o)}" for o in matches)
            return (
                "Multiple orders matched that name. Please ask the customer which item "
                f"they want to return:\n{lines}"
            )

        order = matches[0]
        if order.status.lower() != "delivered":
            return (
                f"A return request cannot be created for {order.product_name} "
                f"because its status is {order.status}, not Delivered."
            )

        existing = (
            db.query(ReturnRequest)
            .filter(
                ReturnRequest.order_number == order.order_number,
                ReturnRequest.customer_id == runtime.context.customer_id,
                ReturnRequest.status != "REJECTED",
            )
            .first()
        )
        if existing:
            return (
                f"A return request already exists for {order.product_name} "
                f"with status {existing.status}."
            )

        request = ReturnRequest(
            order_number=order.order_number,
            customer_id=runtime.context.customer_id,
            reason=reason,
            status="PENDING_REVIEW",
        )
        db.add(request)
        db.commit()
        return (
            f"Return request {request.id} for {order.product_name} was created with "
            "status PENDING_REVIEW. No refund has been issued."
        )
    finally:
        db.close()
