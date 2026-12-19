# DBPilot AI

Chat with your relational database. Ask in plain English → get schema-aware, validated, **read-only** SQL, results, charts and AI insights.

**Stack:** React + TypeScript + Tailwind · FastAPI · LangGraph + Groq · SQLAlchemy (SQLite / MySQL / PostgreSQL) · SQLGlot · Plotly

## Features
Schema discovery (tables, columns, PK/FK, row counts, categorical values) · NL→SQL · SQLGlot validation · self-correction (max 2 retries) · SQL viewer + execution trace · results table · interactive Plotly charts · conversational follow-ups · insights grounded in returned rows · CSV export · query history · multi-database management · dark/light theme · bundled 8-table e-commerce demo DB.

## Quick start
Requires Python 3.10+ and Node 18+.

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # then set GROQ_API_KEY
uvicorn app.main:app --port 8000

# 2. Frontend (second terminal)
cd frontend
npm install
npm run dev                                             # http://localhost:5173
```

Single-process mode: `cd frontend && npm run build`, then open http://localhost:8000 (FastAPI serves `frontend/dist`).

On first start the demo database (`backend/data/demo_ecommerce.db`) is generated and registered automatically. Without `GROQ_API_KEY` the UI works but questions return a clear configuration error.

## Tests
```bash
cd backend && pytest          # 52 tests: SQL validation, DB hardening, agent flow, API
cd frontend && npm run build  # type-check + production build
```
The tests drive the agent with a scripted LLM stand-in; the application itself always calls the real Groq API.

## Architecture
`question → input_guard → generate_sql → validate_sql → execute → insights → chart`, with `validate_sql`/`execute` failures routed to `correct_sql` (≤ 2 retries). Every step is recorded in the trace shown in the UI.

```
backend/app/  config · security (SQLGlot + injection screen) · db (introspection, read-only exec)
              agent (LangGraph) · store (connections/history) · demo (seed data) · main (API)
frontend/src/ App.tsx · components/ (Chat result card, Schema explorer, SQL viewer, Trace, Plotly chart …)
```

## Security model (defense in depth)
1. **Input guard** – length limit and prompt-injection patterns rejected before reaching the LLM.
2. **Prompt hardening** – schema, history and result data are delimited and declared untrusted; DB values are sanitized before entering prompts.
3. **SQLGlot validation** – exactly one statement; root must be SELECT/CTE/UNION; blocks DML/DDL, `SELECT INTO`, `PRAGMA`, `ATTACH`, locking clauses, dangerous functions (`pg_sleep`, `load_extension`, `pg_read_file`…), cross-schema access, and any table not in the discovered schema (so `sqlite_master`/`information_schema` are unreachable).
4. **Read-only sessions** – SQLite `query_only`, PostgreSQL `default_transaction_read_only` + `SET TRANSACTION READ ONLY`, MySQL `SESSION TRANSACTION READ ONLY`. Tested: a raw `DELETE` is rejected by the database itself.
5. **Timeouts & limits** – 15 s (SQLite progress handler / PG `statement_timeout` / MySQL `MAX_EXECUTION_TIME`), 500 UI rows, 10 000 CSV rows.
6. **Credentials** – encrypted at rest (Fernet), never returned by the API, masked in error messages. CSV export neutralizes formula injection.

**Still recommended in production:** connect with a database user that only has `SELECT` grants, and add authentication/rate-limiting in front of the API (this app has no user accounts). SQLite files must live in `backend/data/` unless `ALLOW_LOCAL_SQLITE_PATHS=true`. Views are not exposed (tables only).

## Configuration
See `backend/.env.example` (model, limits, timeouts, retries, CORS, encryption key).
