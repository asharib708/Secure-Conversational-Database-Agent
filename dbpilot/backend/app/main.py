import csv
import io
import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from . import store
from .agent import build_agent
from .config import settings
from .db import ConnectionConfigError, build_url, discover_schema, execute_readonly, make_engine, schema_to_prompt, test_connection
from .demo import build_demo_db
from .security import SQLValidationError, screen_question, validate_sql

DEMO_FILE = settings.data_dir / "demo_ecommerce.db"
_ctx: dict[int, dict] = {}  # connection_id -> {engine, dialect, schema, prompt, tables}


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not DEMO_FILE.exists():
        build_demo_db(DEMO_FILE)
    if not store.list_connections():
        store.add_connection("Demo E-commerce", "sqlite", {"database": str(DEMO_FILE)})
    yield


app = FastAPI(title="DBPilot AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")], allow_methods=["*"], allow_headers=["*"])


def get_llm():
    if not settings.groq_api_key:
        raise HTTPException(503, "GROQ_API_KEY is not configured. Add it to backend/.env and restart the server.")
    from langchain_groq import ChatGroq
    return ChatGroq(model=settings.groq_model, api_key=settings.groq_api_key, temperature=0, timeout=40, max_retries=1)


def _safe_err(e: Exception, params: dict | None = None) -> str:
    msg = str(getattr(e, "orig", e))
    pw = (params or {}).get("password")
    return (msg.replace(pw, "***") if pw else msg)[:400]


def get_ctx(cid: int, refresh: bool = False) -> dict:
    if cid in _ctx and not refresh:
        return _ctx[cid]
    c = store.get_connection(cid)
    if not c:
        raise HTTPException(404, "Connection not found.")
    params = store.conn_params(c)
    try:
        eng = _ctx[cid]["engine"] if cid in _ctx else make_engine(c.dialect, build_url(c.dialect, params))
        schema = discover_schema(eng)
    except ConnectionConfigError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Could not connect: {_safe_err(e, params)}")
    _ctx[cid] = {"engine": eng, "dialect": c.dialect, "schema": schema, "prompt": schema_to_prompt(schema), "tables": {t["name"] for t in schema["tables"]}}
    return _ctx[cid]


# ---------- connections ----------
class ConnIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    dialect: str
    params: dict


def _conn_out(c: store.Connection) -> dict:
    p = store.conn_params(c)
    return {"id": c.id, "name": c.name, "dialect": c.dialect, "host": p.get("host"), "port": p.get("port"),
            "database": Path(p["database"]).name if c.dialect == "sqlite" else p.get("database"), "created_at": c.created_at}


@app.get("/api/health")
def health():
    return {"status": "ok", "llm_configured": bool(settings.groq_api_key), "model": settings.groq_model}


@app.get("/api/connections")
def list_connections():
    return [_conn_out(c) for c in store.list_connections()]


@app.post("/api/connections/test")
def test_conn(body: ConnIn):
    try:
        eng = make_engine(body.dialect, build_url(body.dialect, body.params))
        test_connection(eng); eng.dispose()
    except ConnectionConfigError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Could not connect: {_safe_err(e, body.params)}")
    return {"ok": True}


@app.post("/api/connections", status_code=201)
def create_conn(body: ConnIn):
    test_conn(body)
    c = store.add_connection(body.name.strip(), body.dialect, body.params)
    get_ctx(c.id)
    return _conn_out(c)


@app.delete("/api/connections/{cid}")
def delete_conn(cid: int):
    if not store.delete_connection(cid):
        raise HTTPException(404, "Connection not found.")
    ctx = _ctx.pop(cid, None)
    if ctx:
        ctx["engine"].dispose()
    return {"ok": True}


@app.get("/api/connections/{cid}/schema")
def schema(cid: int, refresh: bool = False):
    return get_ctx(cid, refresh)["schema"]


# ---------- chat ----------
class ChatIn(BaseModel):
    connection_id: int
    question: str
    conversation_id: str | None = None


def _memory(conversation_id: str) -> list[dict]:
    items = []
    for h in reversed(store.list_history(conversation_id=conversation_id, limit=5)):
        if h.ok and h.sql:
            r = json.loads(h.payload).get("result") or {}
            items.append({"question": h.question, "sql": h.sql, "summary": f"{h.row_count} rows; columns: {', '.join(r.get('columns', []))}; first rows: {r.get('rows', [])[:3]}"})
    return items


@app.post("/api/chat")
def chat(body: ChatIn, llm=Depends(get_llm)):
    ctx = get_ctx(body.connection_id)
    conv = body.conversation_id or uuid.uuid4().hex[:16]
    try:
        q = screen_question(body.question)
    except SQLValidationError as e:
        return {"id": None, "conversation_id": conv, "question": body.question, "status": "blocked", "message": str(e), "sql": None, "result": None,
                "insights": "", "chart": None, "trace": [{"step": "input_guard", "status": "failed", "detail": str(e), "ms": 0}]}
    agent = build_agent(llm, ctx["engine"], ctx["dialect"], ctx["prompt"], ctx["tables"])
    out = agent.invoke({"question": q, "history": _memory(conv), "attempts": 0, "trace": [{"step": "input_guard", "status": "ok", "detail": "No prompt-injection patterns detected", "ms": 0}]})
    resp = {"conversation_id": conv, "question": q, "status": out.get("status", "failed"), "message": out.get("message", ""), "sql": out.get("sql"),
            "result": out.get("result"), "insights": out.get("insights", ""), "chart": out.get("chart"), "trace": out.get("trace", []), "attempts": out.get("attempts", 0)}
    h = store.add_history(body.connection_id, conv, q, resp["sql"], resp["status"] == "success", (resp["result"] or {}).get("row_count", 0), resp)
    resp["id"] = h.id
    return resp


# ---------- history / export ----------
@app.get("/api/history")
def history(connection_id: int | None = None, conversation_id: str | None = None, limit: int = 100):
    return [{"id": h.id, "connection_id": h.connection_id, "conversation_id": h.conversation_id, "question": h.question, "sql": h.sql,
             "ok": h.ok, "row_count": h.row_count, "created_at": h.created_at} for h in store.list_history(connection_id, conversation_id, min(limit, 500))]


@app.get("/api/conversations/{conversation_id}")
def conversation(conversation_id: str):
    return [{**json.loads(h.payload), "id": h.id} for h in store.list_history(conversation_id=conversation_id, limit=200, ascending=True)]


@app.delete("/api/history/{hid}")
def del_history(hid: int):
    if not store.delete_history(hid):
        raise HTTPException(404, "Not found.")
    return {"ok": True}


@app.delete("/api/connections/{cid}/history")
def clear_history(cid: int):
    store.clear_history(cid)
    return {"ok": True}


def _csv_safe(v):
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v  # CSV/formula injection guard


@app.get("/api/history/{hid}/export.csv")
def export_csv(hid: int):
    h = store.get_history(hid)
    if not h or not h.ok or not h.sql:
        raise HTTPException(404, "No exportable query for this id.")
    ctx = get_ctx(h.connection_id)
    try:
        sql = validate_sql(h.sql, ctx["dialect"], ctx["tables"])
        res = execute_readonly(ctx["engine"], ctx["dialect"], sql, limit=settings.export_row_limit)
    except (SQLValidationError, SQLAlchemyError, TimeoutError) as e:
        raise HTTPException(400, _safe_err(e))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(res["columns"])
    w.writerows([[_csv_safe(v) for v in r] for r in res["rows"]])
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="query_{hid}.csv"'})


_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="web")
