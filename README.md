
# Roles Interview Bot (Python + LangChain)

A **ready-to-use, role-based interview & coding test bot** built with **FastAPI** and **LangChain**.

Features:
- 🎯 Role-based interviewing (Python Backend, Data Engineer, DevOps, Frontend, QA, ML)
- 💬 Conversational Q&A (theory + scenario) from a question bank or LLM-generated
- 🧪 Coding tasks with automatic test execution & scoring
- ✅ Rubric-driven evaluation & final report
- 🧩 Simple REST API + optional Streamlit UI

---

## Quickstart

```bash
# 1) Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scriptsctivate

# 2) Install dependencies
pip install -r requirements.txt

# 3) (Optional) Set LLM keys
cp .env.example .env
# Edit .env and set OPENAI_API_KEY or Azure OpenAI vars

# 4) Run API
uvicorn app.main:app --reload --port 8000

# 5) Try endpoints
curl http://localhost:8000/health

# Start a session
curl -X POST http://localhost:8000/start_session   -H "Content-Type: application/json"   -d '{"role":"python_backend","level":"mid","mode":"mixed"}'
```

### Streamlit UI (optional)
```bash
streamlit run clients/streamlit_app.py
```

---

## Environment

The app can work **question-bank only** (no LLM required). To enable LLM-generated questions/scoring nuances, set either **OpenAI** or **Azure OpenAI** keys:

- OpenAI:
  - `OPENAI_API_KEY`
  - `OPENAI_MODEL` (default: `gpt-4o-mini`)
- Azure OpenAI:
  - `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, `OPENAI_API_VERSION`

Toggle question bank preference via `config.py` → `use_question_bank`.

---

## Endpoints

- `POST /start_session` → `{session_id}`
- `POST /next_question` → next question (bank → LLM fallback)
- `POST /submit_answer` → rubric-based evaluation
- `POST /start_coding_task` → pick a coding problem
- `POST /submit_code` → run tests & score
- `GET  /report/{session_id}` → final report
- `GET  /roles` → available roles from bank
- `GET  /health` → up status

---

## Docker

```bash
docker build -t roles-interview-bot .
docker run -p 8000:8000 --env-file .env roles-interview-bot
```

---

## Notes
- Sandbox is minimal (subprocess + timeout). For production use Docker/jail with resource limits.
- Extend `data/questions.yaml` to add more roles & questions.
- For Teams or portals, hook these endpoints to your bot/client.
