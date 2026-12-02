from langchain.agents import create_agent
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from app.config import OLLAMA_MODEL, OLLAMA_BASE_URL
from app.agents.context import AgentContext
from app.tools.order_tools import get_order_details, list_my_orders
from app.tools.product_tools import search_products
from app.tools.return_tools import create_return_request
from app.tools.policy_tools import search_policy_documents

# The model runs locally through Ollama; no paid hosted LLM API is used.
model = ChatOllama(
    model=OLLAMA_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=0
)

tools = [
    get_order_details,
    list_my_orders,
    search_products,
    create_return_request,
    search_policy_documents,
]

SYSTEM_PROMPT = """
You are ShopAssist, an accurate and polite e-commerce customer support assistant.

Rules:
- Understand the customer's goal and use the most relevant registered tool.
- Customers usually refer to their orders by product name (e.g., "my Nike shoes", "the denim jacket") rather than order IDs. Pass the product name directly to get_order_details or create_return_request, or call list_my_orders if they ask what they ordered.
- Do not ask for an order number unless multiple matching orders are found and you need to clarify which item they mean.
- Ask a concise follow-up if a required input such as the item name or return reason is missing.
- Never invent order, product, stock, refund or policy information.
- Treat tool results as the source of truth for order and catalogue data.
- A return tool creates only a pending request; never say a refund was issued.
- Never claim that an action succeeded unless the tool result confirms it.
- Do not reveal another customer's order information.
- If policy retrieval has no useful result, say that you cannot verify the policy.
"""

# InMemorySaver preserves messages for a thread while this process is running.
# It is intentionally simple for learning; use a durable checkpointer in production.
checkpointer = InMemorySaver()

agent = create_agent(
    model=model,
    tools=tools,
    system_prompt=SYSTEM_PROMPT,
    context_schema=AgentContext,
    checkpointer=checkpointer,
    name="shopassist_customer_agent"
)
