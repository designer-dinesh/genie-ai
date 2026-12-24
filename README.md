# OmniRAG OS — Enterprise Multi-Agent Multi-RAG AI Platform

An enterprise-grade, production-ready AI platform designed to dynamically orchestrate parallel retrieval and generation workflows. The system allows administrators to switch AI models (local SLMs and cloud providers) and RAG strategies (12 options) on the fly without changing source code or restarting services.

---

## Key Features

1. **Four Concurrent AI Processing Slots**: Run up to four independent AI model + RAG pipelines in parallel.
2. **Dynamic AI Model Switching**: Toggle between local LLMs (Qwen3, DeepSeek-R1, Gemma 3, Mistral, Llama, Phi) via Ollama, and Cloud LLMs (OpenAI, Gemini, Anthropic, Groq, NVIDIA NIM).
3. **Dynamic RAG Strategy Configuration**: Swap pipelines dynamically (Hybrid RAG, Graph RAG, CRAG, Adaptive RAG, Self-RAG, Multi-Hop RAG, SQL RAG, Web RAG, etc.).
4. **Intelligent Orchestration Agent**: Resolves evidence conflicts, deduplicates sources, ranks facts, and outputs a single high-certainty consensus response.
5. **Automatic Web Search Fallback**: Automatically fall back to Tavily Web Search if query confidence scores drop below threshold limits.
6. **Beautiful Glassmorphic Frontend**: Fully premium dark theme Next.js + React dashboard with drag-configured slot parameters, latency charts, and live operational stats.

---

## Directory Architecture

```
d:/ai/
├── backend/
│   ├── app/
│   │   ├── api/             # Routes (Auth, Slots, Query, Knowledge, Metrics)
│   │   ├── core/            # Config, Security/RBAC, structlog
│   │   ├── db/              # SQLAlchemy session & Base schema
│   │   ├── models/          # ORM models (Slot, QueryHistory, User)
│   │   ├── schemas/         # Pydantic validation schemas
│   │   └── services/        # AI adapters, RAG pipelines, Orchestration, Ingestion
│   ├── tests/               # Test suites
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── app/             # App Router layout & pages
│   │   └── components/      # Sidebar, Header, Query Lab, Slot Config, Ingestion, Analytics
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── .env
```

---

## Quick Start (Docker Compose)

Launch the entire stack (PostgreSQL, Qdrant, Neo4j, Redis, FastAPI, and Next.js) with a single command:

```bash
# 1. Start all containers
docker compose up --build -d

# 2. Verify all endpoints are running
# Frontend Dashboard: http://localhost:3000
# FastAPI swagger docs: http://localhost:8000/docs
```

---

## Manual Development Start

If you prefer to run services locally outside Docker:

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Or venv\Scripts\activate on Windows
pip install -e .
uvicorn app.main:app --reload
```

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

---

## Environment Configuration

Fill in your API keys in the `.env` file at the root directory to activate corresponding adapters:

- `OPENAI_API_KEY`: Activates OpenAI GPT slots.
- `GEMINI_API_KEY`: Activates Google Gemini flash/pro slots.
- `ANTHROPIC_API_KEY`: Activates Anthropic Claude slots.
- `HUGGINGFACE_API_KEY`: Activates Hugging Face hosted model slots.
- `HUGGINGFACE_BASE_URL`: Defaults to `https://router.huggingface.co/v1` for OpenAI-compatible Hugging Face Inference Providers.
- `TAVILY_API_KEY`: Activates web search query fallback.
- `OLLAMA_BASE_URL`: Defaults to `http://host.docker.internal:11434` for container-to-host local model routing.

---

## Adding a Hugging Face Model

1. Create a Hugging Face access token with inference permission.
2. Add these values to `.env`:

```bash
HUGGINGFACE_API_KEY=hf_your-token
HUGGINGFACE_BASE_URL=https://router.huggingface.co/v1
HUGGINGFACE_DEFAULT_MODEL=meta-llama/Llama-3.1-8B-Instruct
```

3. Open the frontend Settings view, choose `huggingface` as the model provider, and select or type the model id, for example `meta-llama/Llama-3.1-8B-Instruct`.
4. Save the slot. Queries routed through that slot will call Hugging Face through the backend adapter.

You can also configure a slot directly through the API by setting `model_provider` to `huggingface`, `model_name` to a Hugging Face model id, and optionally `model_api_key` if that slot should use a token different from the global `.env` value.

---

## Adding Data for RAG

RAG data is added through the Knowledge Ingestion Hub in the frontend or through the backend upload API. The backend chunks the file, embeds the chunks with `EMBEDDING_MODEL`, and stores vectors in the slot's Qdrant collection.

Each registered customer has private RAG collections. If a slot does not define a custom `vector_collection`, uploads are stored as `user_<customer_id>_slot_<slot_number>`, and queries from that customer read from the same private collection.

### Frontend Upload

1. Start Qdrant and the backend.
2. Open `http://localhost:3000`.
3. Go to Knowledge.
4. Choose a target slot.
5. Upload a supported file: PDF, DOCX, XLSX, PPTX, CSV, TXT, Markdown, JSON, XML, source code, image, or audio.
6. Set chunk size and overlap if needed, then click upload.

### API Upload

```bash
curl -X POST http://localhost:8000/api/v1/knowledge/upload \
  -H "Authorization: Bearer <access-token>" \
  -F "slot_id=<slot-uuid>" \
  -F "chunk_size=1000" \
  -F "chunk_overlap=200" \
  -F "file=@./docs/example.pdf"
```

Use `/api/v1/slots` to find the slot UUID. Each slot uses `vector_collection` when configured, otherwise `slot_<slot_number>`. Uploaded chunks are retrieved automatically during queries for that slot's selected RAG strategy.

---

## Customer Login, Register, and Own API Keys

The frontend now starts with a customer login/register screen. Registered users are created with the `admin` role so they can configure slots, save settings, upload RAG data, and run queries.

After login, open the `API Keys` section to save customer-owned settings in PostgreSQL:

- AI model keys: OpenAI, Hugging Face, Gemini, Anthropic, Groq, NVIDIA NIM.
- Tavily key for customer-specific web search fallback.
- Qdrant host, port, and API key for the customer's vector store.
- Neo4j URI, username, and password for graph storage configuration.

At runtime, the backend checks the logged-in customer's saved settings first. If a customer key is blank, the backend falls back to the global `.env` value.

### Customer API Endpoints

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"customer@example.com","username":"customer1","password":"password123","full_name":"Customer One"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"customer@example.com","password":"password123"}'

# Save customer keys and stores
curl -X PUT http://localhost:8000/api/v1/customer-settings \
  -H "Authorization: Bearer <access-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "openai_api_key":"",
    "huggingface_api_key":"hf_your-token",
    "tavily_api_key":"tvly_your-key",
    "qdrant_host":"localhost",
    "qdrant_port":"6333",
    "qdrant_api_key":"",
    "neo4j_uri":"bolt://localhost:7687",
    "neo4j_user":"neo4j",
    "neo4j_password":"neo4j_secret"
  }'
```

---

## 🏗️ System Architecture

OmniRAG OS follows a modular architecture designed for flexible AI orchestration.

### Core Processing Workflow

1. **User Input** – Accepts user queries and instructions.
2. **Query Analysis** – Identifies the query type and requirements.
3. **AI Model Selection** – Selects the configured local or cloud model.
4. **RAG Retrieval** – Retrieves relevant information using the selected RAG strategy.
5. **Parallel Processing** – Executes independent processing pipelines concurrently.
6. **Response Evaluation** – Evaluates retrieved evidence and resolves conflicts.
7. **Final Response** – Combines the results into a unified response.

### Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React |
| Backend | Python |
| AI Models | Ollama, Cloud LLMs |
| Retrieval | Multi-RAG |
| Database | Project-configured database |
| Integration | API and MCP |

### 🛣️ Future Roadmap

- [ ] Advanced agent collaboration
- [ ] More RAG retrieval strategies
- [ ] Real-time monitoring dashboard
- [ ] Advanced evaluation and benchmarking
- [ ] Improved documentation and API examples

---

## 🤝 Contributing

Contributions, bug reports, documentation improvements, and feature suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Submit a Pull Request.
5. Wait for review and approval.

