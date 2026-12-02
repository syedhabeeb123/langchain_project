from langchain.tools import tool
from app.rag.retriever import search_policy

@tool
def search_policy_documents(question: str) -> str:
    """Search official store policy documents for shipping, returns, refunds and warranty.

    Use when a customer asks what the store policy says. Base the answer on retrieved
    passages and say when the documents do not contain the answer.
    """
    return search_policy(question)
