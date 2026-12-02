# ShopAssist AI — local-first e-commerce support agent

A learning/portfolio starter using Python, LangChain `create_agent`, Ollama, FastAPI,
SQLAlchemy + SQLite, ChromaDB and a small React/Vite chat UI.

## 1. Requirements
- Python 3.11+
- Node.js 20+
- Ollama installed and running
- A model with tool-calling support. Start with `qwen3:4b` if your machine can run it.

## 2. Run the backend (Windows PowerShell)
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
ollama pull qwen3:4b
python -m app.database.seed
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

The first time you ingest policies, the local embedding model downloads:
```powershell
python -m app.rag.ingest
```

## 3. Run the frontend
Open another terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open the Vite URL printed in the terminal.

## 4. Demo identity and safety warning
This starter uses an `X-Demo-Customer-ID` header so you can learn the flow without
building login first. It is NOT authentication. Anyone can spoof that header.
Before public deployment, replace it with verified JWT/session authentication and
derive customer identity from the verified server-side principal.

The return tool only creates a *pending return request*. It does not issue refunds.
It checks that the order belongs to the current demo customer and is delivered.
Production return eligibility must also enforce delivery date, policy, inventory,
fraud controls and a human/explicit confirmation workflow. Never rely on an LLM
docstring as an authorization or confirmation control.

## 5. Understand the request flow
React -> POST /api/chat -> FastAPI -> LangChain agent -> Ollama model.
The model can request a tool call. LangChain validates arguments and dispatches
the registered Python function. The function reads/writes SQLite or searches Chroma.
The tool result returns to the model; the model writes the customer-facing answer.

## 6. Sample demo data
- Customer: `customer-1`
- Order: `ORD1001` (delivered)
- Order: `ORD1002` (shipped)
- Products: wireless headphones, laptop stand, USB-C hub

Use `customer-1` in the demo UI.

## 7. Important project limitations
- SQLite is for local learning; PostgreSQL is a later deployment upgrade.
- LangGraph `InMemorySaver` conversation checkpoints disappear when the process stops.
- This is a learning starter, not a production-ready commerce system.
- Check model and dependency licenses before commercial deployment.
