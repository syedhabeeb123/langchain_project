# Implementation Plan Notes: ShopAssist AI

This document contains actionable step-by-step notes for building, testing, and verifying the **ShopAssist AI** local e-commerce support agent.

---

## Architecture Flow

```
[React/Vite Frontend :5173]
       │
       │ HTTP POST /api/chat {message, thread_id}
       │ Header: X-Demo-Customer-ID: customer-1
       ▼
[FastAPI Backend :8002]
       │
       │ Inject customer identity into AgentContext
       ▼
[LangChain Agent (LangGraph Runtime)]
       │
       ├── Prompt + History ──► [Ollama LLM :11434 (qwen3:4b)]
       │                              │
       │                              ▼
       │◄───── Requests Tool Call ────┘
       │
       ├──► get_order_details / create_return_request ──► [SQLite: shopassist.db]
       ├──► search_products                           ──► [SQLite: catalog]
       └──► search_policy_documents                   ──► [ChromaDB: vector store]
       │
       │ Tool Result returned to LLM
       ▼
[Ollama synthesizes natural language response]
       │
       ▼
[FastAPI returns JSON answer to Frontend]
```

---

## Deep Dive Study Notes: How the Entire Project Works (In & Out)

### 1. End-to-End Lifecycle of a Single Chat Message
1. **Browser (`frontend/src/App.jsx`):**
   - Sends `POST http://127.0.0.1:8002/api/chat` with header `X-Demo-Customer-ID: customer-1` and body `{ "message": "...", "thread_id": "<uuid>" }`.
   - Polls `GET /health` every 10 seconds to update the online/offline indicator.
   - Switching the identity dropdown changes `customerId` and generates a fresh `threadId` so conversations never bleed across users.
2. **FastAPI (`backend/app/main.py` & `schemas.py`):**
   - On startup, `Base.metadata.create_all(bind=engine)` creates SQLite tables if missing.
   - `ChatRequest` validates `message` (1–4000 chars) and `thread_id` (1–100 chars).
   - Builds a customer-scoped thread key `f"{x_demo_customer_id}:{payload.thread_id}"` and injects `AgentContext(customer_id=x_demo_customer_id)` out-of-band from the LLM.
3. **LangChain / LangGraph Agent (`backend/app/agents/customer_agent.py` & `context.py`):**
   - Uses `ChatOllama(model="qwen3:4b", base_url="http://localhost:11434", temperature=0)` — `temperature=0` keeps tool selection deterministic.
   - `InMemorySaver` loads prior messages for `"<customer_id>:<thread_id>"` from RAM (restarting `uvicorn` clears chat history).
   - Sends `SYSTEM_PROMPT` + history + user message + tool schemas to Ollama.
4. **Tool-Calling Loop (0 or more steps):**
   - If Ollama requests a tool call, LangChain validates the arguments, injects `ToolRuntime[AgentContext]` (for customer-scoped tools), and runs the Python function.
   - The tool's string output is returned to Ollama so it can synthesize the final customer-facing answer.

### 2. Layer-by-Layer Reference
- **Config (`backend/app/config.py`):** Loads `.env` with defaults: `OLLAMA_MODEL="qwen3:4b"`, `OLLAMA_BASE_URL="http://localhost:11434"`, `DATABASE_URL="sqlite:///./shopassist.db"`, `CHROMA_DIR="./chroma_db"`, `POLICY_DIR=PROJECT_DIR / "data" / "policies"`.
- **Database (`backend/app/database/connection.py` & `models.py`):**
  - `Order` (`orders`): `id`, `order_number` (unique), `customer_id`, `product_name`, `status` (`Delivered` / `Shipped`), `total`, `delivery_date`.
  - `Product` (`products`): `id`, `name`, `category`, `description`, `price`, `stock`.
  - `ReturnRequest` (`return_requests`): `id`, `order_number` (FK -> `orders.order_number`), `customer_id`, `reason`, `status` (default `PENDING_REVIEW`), `created_at`.
- **All 4 Registered Tools (`backend/app/tools/`):**
  1. `get_order_details` (`order_tools.py`): Opens `SessionLocal()`, queries `Order` filtered by `order_number` **and** `runtime.context.customer_id`.
  2. `create_return_request` (`return_tools.py`): Verifies ownership via `runtime.context.customer_id`, checks `order.status.lower() == "delivered"`, checks for existing non-`REJECTED` return requests, and inserts a `PENDING_REVIEW` `ReturnRequest` (never issues a refund).
  3. `search_products` (`product_tools.py`): Queries `Product` with case-insensitive `ILIKE %search_term%` across `name`, `category`, and `description` (limit 5).
  4. `search_policy_documents` (`policy_tools.py` -> `rag/retriever.py`): Connects to ChromaDB collection `"shopassist_policies"` with local `HuggingFaceEmbeddings` (`sentence-transformers/all-MiniLM-L6-v2`) and runs `similarity_search(query, k=3)`.
- **RAG Ingestion (`backend/app/rag/ingest.py`):**
  - Reads `*.txt` from `data/policies/` (`returns.txt`, `shipping.txt`, `warranty.txt`), splits with `RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)`, tags `{"source": filename}`, and stores embeddings in `backend/chroma_db/`.

### 3. Key Security & Architecture Takeaways
- **Out-of-Band Identity (`AgentContext`):** `customer_id` is **never** a tool argument the LLM can fill in; it comes from FastAPI via `ToolRuntime[AgentContext]`. Even if a user asks for `customer-2`'s orders while acting as `customer-1`, the SQL `WHERE` clause blocks it.
- **Deterministic Tools vs. RAG:** Transactional data (orders, stock, returns) lives in **SQLite** with strict SQL filters; unstructured store rules (shipping, warranty, return policy) live in **ChromaDB** for semantic search.
- **Demo Limitation:** `X-Demo-Customer-ID` is spoofable and only for local learning; production requires real JWT/session auth and a durable checkpointer (e.g., Postgres) instead of `InMemorySaver`.

---

## Phase 1: Local LLM Engine & Development Environment

### Objectives
- Set up local, zero-cost LLM inference without cloud dependencies.
- Prepare Python backend and Node.js frontend environments.

### Implementation Checklist
- [x] **1.1 Install & Verify Ollama**
  - Binary location: `ollama_dist/bin/ollama` or system `ollama`.
  - Service command: `ollama serve`.
  - Verify endpoint: `curl http://localhost:11434/api/tags`.
- [x] **1.2 Pull Tool-Calling Capable Model**
  - Run: `ollama pull qwen3:4b` (requires ~2.5 GB disk space).
  - Test tool calling capability: Supports tool definition schemas and function calling.
- [x] **1.3 Backend Environment**
  - Create Python 3.11+ virtual environment: `python3 -m venv backend/.venv`.
  - Install dependencies: `pip install -r backend/requirements.txt`.
    - Key packages: `fastapi`, `uvicorn`, `langchain`, `langchain-ollama`, `langgraph`, `sqlalchemy`, `chromadb`, `sentence-transformers`.
- [x] **1.4 Frontend Environment**
  - Install Node dependencies: `cd frontend && npm install`.
  - Ensure `vite.config.js` exists with `@vitejs/plugin-react`.

---

## Phase 2: Relational Database & Seed Data

### Objectives
- Store customer orders, product catalogs, and return request audit logs.

### Key Files
- `backend/app/database/models.py`
- `backend/app/database/connection.py`
- `backend/app/database/seed.py`

### Implementation Checklist
- [x] **2.1 SQLAlchemy Models Setup**
  - `Order`: `id`, `order_number` (e.g. `ORD1001`), `customer_id` (e.g. `customer-1`), `product_name`, `status` (`Delivered`, `Shipped`), `total`, `delivery_date`.
  - `Product`: `id`, `name`, `category`, `description`, `price`, `stock`.
  - `ReturnRequest`: `id`, `order_number`, `customer_id`, `reason`, `status` (`PENDING_REVIEW`).
- [x] **2.2 Database Initialization & Seeding**
  - Command: `python -m app.database.seed`.
  - Pre-populates:
    - `customer-1`: Orders `ORD1001` (Delivered) and `ORD1002` (Shipped).
    - `customer-2`: Order `ORD2001` (Delivered).
    - Products: Wireless Headphones, Laptop Stand, USB-C Hub.

---

## Phase 3: Policy Documents & Semantic Vector Store (RAG)

### Objectives
- Enable the agent to answer return, shipping, and warranty questions strictly from official store documentation.

### Key Files
- `data/policies/*.txt` (`returns.txt`, `shipping.txt`, `warranty.txt`)
- `backend/app/rag/ingest.py`
- `backend/app/rag/retriever.py`

### Implementation Checklist
- [x] **3.1 Document Chunking**
  - Chunk size: `700` characters, overlap: `100` characters using `RecursiveCharacterTextSplitter`.
  - Metadata tagged: `{"source": filename}`.
- [x] **3.2 Embeddings & ChromaDB Storage**
  - Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (runs locally via HuggingFace).
  - Storage path: `backend/chroma_db/`.
  - Command: `python -m app.rag.ingest`.
- [x] **3.3 Retriever Query Function**
  - `search_policy(query: str, k=3)` performs cosine similarity search.
  - Returns formatted excerpts with source filenames.

---

## Phase 4: Deterministic Tools with Identity Scoping

### Objectives
- Provide accurate access to operational data while enforcing customer isolation.

### Key Files
- `backend/app/agents/context.py`
- `backend/app/tools/order_tools.py`
- `backend/app/tools/product_tools.py`
- `backend/app/tools/return_tools.py`
- `backend/app/tools/policy_tools.py`

### Tool Specifications
1. **`get_order_details(order_number: str, runtime: ToolRuntime[AgentContext])`**
   - **Boundary**: Filters query by `Order.customer_id == runtime.context.customer_id`.
   - Prevents `customer-1` from viewing orders belonging to `customer-2`.
2. **`search_products(query: str)`**
   - Searches products by keyword or category.
3. **`create_return_request(order_number: str, reason: str, runtime: ToolRuntime[AgentContext])`**
   - **Safety Rules**:
     - Order must belong to `runtime.context.customer_id`.
     - Order status must be strictly `Delivered`.
     - Checks if a return request already exists.
     - Creates status as `PENDING_REVIEW`. Never triggers an immediate payout.
4. **`search_policy_documents(question: str)`**
   - Retrieves policy passages from ChromaDB.

---

## Phase 5: Agent Assembly & Guardrails

### Objectives
- Bind the LLM, tools, system instructions, and state checkpointer.

### Key File
- `backend/app/agents/customer_agent.py`

### Implementation Checklist
- [x] **5.1 LLM Configuration**
  - `ChatOllama(model="qwen3:4b", base_url="http://localhost:11434", temperature=0)`.
- [x] **5.2 System Prompt Guardrails**
  - Treat tool results as absolute truth.
  - Never hallucinate order numbers, prices, or policies.
  - Return requests are pending review only; never state a refund has been issued.
  - Never reveal another customer's data.
- [x] **5.3 Conversation Checkpointer**
  - Use `InMemorySaver` with thread IDs formatted as `f"{customer_id}:{thread_id}"`.

---

## Phase 6: FastAPI Web Service

### Objectives
- Expose the agent via high-performance REST APIs.

### Key File
- `backend/app/main.py`

### Endpoints
- **`GET /health`**: Returns `{"status": "ok"}` for frontend uptime monitoring.
- **`POST /api/chat`**:
  - Headers: `X-Demo-Customer-ID` (default: `customer-1`).
  - Payload: `{ "message": str, "thread_id": str }`.
  - Dispatches `agent.invoke()`.
  - Response: `{ "answer": str, "thread_id": str }`.

---

## Phase 7: React / Vite Frontend

### Objectives
- Deliver a modern, interactive, and responsive chat interface.

### Key Files
- `frontend/src/App.jsx`
- `frontend/src/style.css`
- `frontend/vite.config.js`

### Implementation Checklist
- [x] **7.1 Vite Configuration**: Setup `@vitejs/plugin-react` for JSX transformations.
- [x] **7.2 Connection Health Badge**: Live green/red indicator connected to `/health`.
- [x] **7.3 Identity Switcher**: Dropdown to switch between `customer-1` and `customer-2` to test authorization boundaries.
- [x] **7.4 Quick Prompt Chips**: Instant buttons for common queries (order status, returns, policies, product catalog).
- [x] **7.5 Auto-Scroll & Typing State**: Dynamic loading animation while LLM executes tools.

---

## Phase 8: Verification & Test Scenarios

Execute these tests to verify system accuracy:

| Scenario | Input Query | Expected Result |
| :--- | :--- | :--- |
| **Order Status** | *"What is the status of ORD1001?"* | Agent calls `get_order_details` and returns Wireless Headphones (Delivered, INR 2499.00). |
| **Authorization Check** | As `customer-1`: *"Check order ORD2001"* | Agent returns: *"I could not find that order for your account."* (ORD2001 belongs to customer-2). |
| **Undelivered Return** | *"I want to return ORD1002"* | Agent checks order status (`Shipped`) and refuses: returns only allowed for delivered orders. |
| **Delivered Return** | *"I want to return ORD1001 because it is defective"* | Agent calls `create_return_request`, creates `PENDING_REVIEW`, and explicitly notes no refund has been issued yet. |
| **Store Policy** | *"What is the warranty period on electronics?"* | Agent queries ChromaDB and cites policy document details. |

---

## Phase 9: Flipkart-Style Product-Name-First Upgrade (Implemented)

### Objectives
- Expand the store catalog with **Shoes**, **Clothing**, and **Accessories** (Flipkart-style).
- Let customers look up orders and request returns by **product name** (e.g., *"Where are my Nike shoes?"*, *"Return my denim jacket"*) without needing to know order IDs (`ORD1001`).

### Implementation Checklist
- [x] **9.1 Expand Seed Catalog & Orders (`backend/app/database/seed.py`)**
  - Add Footwear (`Nike Air Zoom Running Shoes`, `Puma Smash Casual Sneakers`, `Adidas Ultrabounce Sports Shoes`, `Woodland Leather Trekking Boots`, `Bata Formal Oxford Shoes` with `stock=0` for out-of-stock testing).
  - Add Clothing (`Levi's Slim Fit Denim Jacket`, `Roadster Cotton Polo T-Shirt`, `Allen Solly Formal Cotton Shirt`, `HRX Quick-Dry Track Pants`, `Puma Fleece Hooded Sweatshirt`, `Fabindia Cotton Kurta`).
  - Add Accessories (`Wildcraft Laptop Backpack 28L`, `Fastrack Analog Watch`).
  - Seed sample orders for `customer-1` (e.g., Nike shoes `Delivered`, Levi's denim jacket `Shipped`, Roadster polo `Delivered`) and `customer-2` (e.g., Puma sneakers `Delivered`).
- [x] **9.2 Product-Name-First Order Tools (`backend/app/tools/order_tools.py`)**
  - Update `get_order_details(product_or_order: str, runtime: ToolRuntime[AgentContext])`:
    - Filter by `Order.customer_id == runtime.context.customer_id` and match `Order.product_name.ilike(f"%{query}%")` or `Order.order_number.ilike(query)`.
    - Return details if 1 match; list matching orders to disambiguate if multiple match.
  - Add `list_my_orders(runtime: ToolRuntime[AgentContext])` so users can ask *"Show all my orders"*.
- [x] **9.3 Product-Name-First Return Tool (`backend/app/tools/return_tools.py`)**
  - Update `create_return_request(product_or_order: str, reason: str, runtime: ToolRuntime[AgentContext])`:
    - Resolve the customer's order by product name (or order number) scoped to `customer_id`.
    - Ask for clarification if multiple orders match.
    - Keep all safety checks: `status == "Delivered"`, no duplicate non-`REJECTED` return, and `PENDING_REVIEW` only.
- [x] **9.4 Update Agent Prompt & Tools (`backend/app/agents/customer_agent.py`)**
  - Register `list_my_orders` in `tools`.
  - Update `SYSTEM_PROMPT` so the agent expects product-name references and does not ask for an order ID unless disambiguating multiple matches.
- [x] **9.5 Update Frontend Quick Prompts (`frontend/src/App.jsx`)**
  - Replace `ORD1001`/`ORD1002` `SAMPLE_PROMPTS` with natural product-name queries (e.g., *"Where are my Nike running shoes?"*, *"Return my Roadster polo t-shirt — size is too small"*, *"Show me casual sneakers"*).
  - Update identity selector labels in the header.
- [x] **9.6 Re-seed & Verify**
  - Reset `shopassist.db` and run `python -m app.database.seed`.
  - Test product-name order lookup, delivered return, undelivered return rejection, and `customer-1` vs `customer-2` isolation.

---

## Quick Operational Commands

```bash
# 1. Start Ollama
ollama serve

# 2. Start Backend API (:8002)
cd backend && .venv/bin/uvicorn app.main:app --port 8002 --reload

# 3. Start Frontend UI (:5173)
cd frontend && npm run dev
```
