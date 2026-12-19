"""Connections, schema discovery and read-only query execution."""
import time
from pathlib import Path
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import URL, Engine
from .config import settings
from .security import sanitize_untrusted

DRIVERS = {"sqlite": "sqlite", "mysql": "mysql+pymysql", "postgresql": "postgresql+psycopg2"}


class ConnectionConfigError(ValueError):
    pass


def build_url(dialect: str, p: dict) -> URL:
    if dialect not in DRIVERS:
        raise ConnectionConfigError(f"Unsupported dialect: {dialect}")
    if dialect == "sqlite":
        path = Path(p.get("database", "")).expanduser()
        if not path.is_absolute():
            path = settings.data_dir / path
        path = path.resolve()
        if not settings.allow_local_sqlite_paths and settings.data_dir.resolve() not in path.parents:
            raise ConnectionConfigError(f"SQLite files must be inside {settings.data_dir} (set ALLOW_LOCAL_SQLITE_PATHS=true to relax).")
        if not path.exists():
            raise ConnectionConfigError(f"SQLite file not found: {path}")
        return URL.create("sqlite", database=str(path))
    if not p.get("host") or not p.get("database"):
        raise ConnectionConfigError("Host and database are required.")
    default_port = 3306 if dialect == "mysql" else 5432
    return URL.create(DRIVERS[dialect], username=p.get("username") or None, password=p.get("password") or None,
                      host=p["host"], port=int(p.get("port") or default_port), database=p["database"])


def make_engine(dialect: str, url: URL) -> Engine:
    """Engine hardened for read-only use with a server-side timeout where supported."""
    ms = settings.query_timeout_seconds * 1000
    if dialect == "sqlite":
        eng = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(eng, "connect")
        def _sqlite(conn, _):
            conn.execute("PRAGMA query_only = ON")
            conn.execute("PRAGMA trusted_schema = OFF")
        return eng
    eng = create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2, connect_args=(
        {"connect_timeout": 10, "options": f"-c statement_timeout={ms} -c default_transaction_read_only=on"} if dialect == "postgresql"
        else {"connect_timeout": 10, "read_timeout": settings.query_timeout_seconds, "init_command": f"SET SESSION TRANSACTION READ ONLY, SESSION MAX_EXECUTION_TIME={ms}"}))
    return eng


def test_connection(eng: Engine) -> None:
    with eng.connect() as c:
        c.execute(text("SELECT 1"))


def discover_schema(eng: Engine) -> dict:
    insp = inspect(eng)
    tables = []
    for name in sorted(insp.get_table_names()):
        pks = set(insp.get_pk_constraint(name).get("constrained_columns") or [])
        cols = [{"name": c["name"], "type": str(c["type"]), "nullable": bool(c.get("nullable", True)), "primary_key": c["name"] in pks}
                for c in insp.get_columns(name)]
        fks = [{"columns": fk["constrained_columns"], "ref_table": fk["referred_table"], "ref_columns": fk["referred_columns"]}
               for fk in insp.get_foreign_keys(name)]
        tables.append({"name": name, "columns": cols, "foreign_keys": fks, "row_count": None})
    _enrich(eng, tables)
    return {"tables": tables}


def _q(eng: Engine, s: str) -> str:
    return eng.dialect.identifier_preparer.quote(s)


def _enrich(eng: Engine, tables: list[dict]) -> None:
    """Row counts + low-cardinality categorical values (helps the LLM pick correct literals)."""
    budget = 80
    with eng.connect() as c:
        for t in tables:
            try:
                t["row_count"] = c.execute(text(f"SELECT COUNT(*) FROM {_q(eng, t['name'])}")).scalar()
            except Exception:
                c.rollback()
            for col in t["columns"]:
                if budget <= 0 or not any(k in col["type"].upper() for k in ("CHAR", "TEXT", "VARCHAR", "ENUM")):
                    continue
                if col["primary_key"] or any(col["name"] in fk["columns"] for fk in t["foreign_keys"]):
                    continue
                budget -= 1
                try:
                    vals = [r[0] for r in c.execute(text(f"SELECT DISTINCT {_q(eng, col['name'])} FROM {_q(eng, t['name'])} LIMIT 9"))]
                    if 0 < len(vals) <= 8 and all(v is None or len(str(v)) <= 30 for v in vals):
                        col["values"] = [sanitize_untrusted(v, 30) for v in vals if v is not None]
                except Exception:
                    c.rollback()


def schema_to_prompt(schema: dict) -> str:
    lines = []
    for t in schema["tables"]:
        cols = []
        for c in t["columns"]:
            s = f"{c['name']} {c['type']}" + (" PK" if c["primary_key"] else "")
            if c.get("values"):
                s += " values=" + "|".join(c["values"])
            cols.append(s)
        lines.append(f"TABLE {t['name']} (~{t['row_count']} rows): " + ", ".join(cols))
        for fk in t["foreign_keys"]:
            lines.append(f"  FK {t['name']}({', '.join(fk['columns'])}) -> {fk['ref_table']}({', '.join(fk['ref_columns'])})")
    return "\n".join(lines)


def execute_readonly(eng: Engine, dialect: str, sql: str, limit: int | None = None) -> dict:
    """Run validated SQL. Enforces timeout, read-only session and row cap."""
    limit = limit or settings.row_limit
    deadline = time.monotonic() + settings.query_timeout_seconds
    start = time.perf_counter()
    with eng.connect() as conn:
        raw = conn.connection.dbapi_connection
        if dialect == "sqlite":
            raw.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10000)
        elif dialect == "postgresql":
            conn.execute(text("SET TRANSACTION READ ONLY"))
        try:
            res = conn.execute(text(sql))
            cols = list(res.keys())
            rows = res.fetchmany(limit + 1)
        except Exception as e:
            if dialect == "sqlite" and "interrupted" in str(e).lower():
                raise TimeoutError(f"Query exceeded {settings.query_timeout_seconds}s timeout.") from e
            raise
        finally:
            if dialect == "sqlite":
                raw.set_progress_handler(None, 0)
            conn.rollback()
    truncated = len(rows) > limit
    rows = rows[:limit]
    return {"columns": cols, "rows": [[_json(v) for v in r] for r in rows], "row_count": len(rows),
            "truncated": truncated, "elapsed_ms": round((time.perf_counter() - start) * 1000, 1)}


def _json(v):
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    if isinstance(v, (bytes, bytearray)):
        return f"<{len(v)} bytes>"
    return str(v)
