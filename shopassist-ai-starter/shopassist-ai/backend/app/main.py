from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.schemas import ChatRequest, ChatResponse
from app.agents.customer_agent import agent
from app.agents.context import AgentContext
from app.database.connection import Base, engine
from app.database import models  # noqa: F401 — registers ORM tables

# Create local demo tables. For real deployments use Alembic migrations.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="ShopAssist AI", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    x_demo_customer_id: str = Header(default="customer-1")
):
    # DEMO ONLY: this header is spoofable. Replace with verified authentication.
    if not x_demo_customer_id.strip():
        raise HTTPException(status_code=401, detail="Customer identity required")

    try:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": payload.message}]},
            config={"configurable": {"thread_id": f"{x_demo_customer_id}:{payload.thread_id}"}},
            context=AgentContext(customer_id=x_demo_customer_id)
        )

        # create_agent returns the conversation messages; the final message is the answer.
        final_message = result["messages"][-1]
        answer = final_message.content
        if isinstance(answer, list):
            answer = " ".join(
                item.get("text", "") if isinstance(item, dict) else str(item)
                for item in answer
            )
        return ChatResponse(answer=str(answer), thread_id=payload.thread_id)

    except Exception as exc:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(exc)}") from exc
