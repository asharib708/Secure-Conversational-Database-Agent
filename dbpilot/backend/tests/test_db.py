import pytest
from sqlalchemy import text
from app import db
from app.config import settings


def test_schema_discovery(demo_ctx):
    _, ctx = demo_ctx
    tables = {t["name"]: t for t in ctx["schema"]["tables"]}
    assert len(tables) == 8 and tables["orders"]["row_count"] == 1800
    assert any(fk["ref_table"] == "customers" for fk in tables["orders"]["foreign_keys"])
    status = next(c for c in tables["orders"]["columns"] if c["name"] == "status")
    assert "delivered" in status["values"]
    assert "FK orders(customer_id) -> customers(customer_id)" in ctx["prompt"]


def test_row_limit_and_truncation(demo_ctx):
    _, ctx = demo_ctx
    r = db.execute_readonly(ctx["engine"], "sqlite", "SELECT * FROM order_items", limit=50)
    assert r["row_count"] == 50 and r["truncated"] is True


def test_database_itself_is_read_only(demo_ctx):
    """Even if validation were bypassed, the connection refuses writes."""
    _, ctx = demo_ctx
    with pytest.raises(Exception, match="readonly|read-only|query_only"):
        db.execute_readonly(ctx["engine"], "sqlite", "DELETE FROM customers")
    assert db.execute_readonly(ctx["engine"], "sqlite", "SELECT COUNT(*) c FROM customers")["rows"][0][0] == 250


def test_timeout(demo_ctx, monkeypatch):
    _, ctx = demo_ctx
    monkeypatch.setattr(settings, "query_timeout_seconds", 1)
    heavy = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT COUNT(*) FROM r"
    with pytest.raises(TimeoutError):
        db.execute_readonly(ctx["engine"], "sqlite", heavy)


def test_sqlite_path_restriction():
    with pytest.raises(db.ConnectionConfigError):
        db.build_url("sqlite", {"database": "/etc/passwd"})
