from app.agent import build_agent, extract_sql, suggest_chart
from conftest import FakeLLM


def run(demo_ctx, handler, question="q", history=None):
    _, ctx = demo_ctx
    llm = FakeLLM(handler)
    agent = build_agent(llm, ctx["engine"], "sqlite", ctx["prompt"], ctx["tables"])
    return agent.invoke({"question": question, "history": history or [], "attempts": 0, "trace": []}), llm


def sql(q): return f"```sql\n{q}\n```"


def test_success_flow(demo_ctx):
    def h(system, human):
        if "data analyst" in system and "insights" in system.lower():
            return "- Delivered orders dominate."
        return sql("SELECT status, COUNT(*) AS orders FROM orders GROUP BY status ORDER BY orders DESC")
    out, _ = run(demo_ctx, h)
    assert out["status"] == "success" and out["result"]["row_count"] == 5
    assert [t["step"] for t in out["trace"]] == ["generate_sql", "validate_sql", "execute", "insights"]
    assert out["chart"]["type"] == "pie" and out["insights"].startswith("- Delivered")


def test_self_correction_then_success(demo_ctx):
    def h(system, human):
        if "fixing a failed query" in system:
            return sql("SELECT COUNT(*) AS n FROM customers")
        if "Write 2-4" in system:
            return "- 250 customers."
        return sql("SELECT COUNT(*) FROM customerz")  # unknown table -> validation failure
    out, _ = run(demo_ctx, h)
    assert out["status"] == "success" and out["attempts"] == 1 and out["result"]["rows"] == [[250]]
    assert any(t["step"] == "correct_sql #1" for t in out["trace"])


def test_execution_error_is_corrected(demo_ctx):
    def h(system, human):
        if "fixing a failed query" in system:
            return sql("SELECT COUNT(*) AS n FROM orders")
        if "Write 2-4" in system:
            return "- ok"
        return sql("SELECT COUNT(nonexistent_col) FROM orders")  # passes validation, fails in DB
    out, _ = run(demo_ctx, h)
    assert out["status"] == "success" and out["attempts"] == 1


def test_max_two_retries_then_fail(demo_ctx):
    out, llm = run(demo_ctx, lambda s, hu: sql("SELECT * FROM nope"))
    assert out["status"] == "failed" and out["attempts"] == 2
    assert len(llm.calls) == 3  # 1 generate + 2 corrections


def test_destructive_sql_from_llm_is_never_executed(demo_ctx):
    from app import db
    out, _ = run(demo_ctx, lambda s, hu: sql("DELETE FROM customers"))
    assert out["status"] == "failed" and out.get("result") is None
    _, ctx = demo_ctx
    assert db.execute_readonly(ctx["engine"], "sqlite", "SELECT COUNT(*) FROM customers")["rows"][0][0] == 250


def test_declined_question(demo_ctx):
    out, _ = run(demo_ctx, lambda s, hu: "CANNOT_ANSWER: no weather data in this schema", "what's the weather?")
    assert out["status"] == "declined" and "weather" in out["message"]


def test_followup_context_in_prompt(demo_ctx):
    hist = [{"question": "revenue by category", "sql": "SELECT 1", "summary": "5 rows"}]
    _, llm = run(demo_ctx, lambda s, hu: "CANNOT_ANSWER: x", "only for 2026", hist)
    assert "revenue by category" in llm.calls[0][1] and "only for 2026" in llm.calls[0][1]


def test_llm_failure_reported(demo_ctx):
    def boom(s, hu): raise RuntimeError("rate limited")
    out, _ = run(demo_ctx, boom)
    assert out["status"] == "error" and "rate limited" in out["message"]


def test_prompt_marks_untrusted_content(demo_ctx):
    _, llm = run(demo_ctx, lambda s, hu: "CANNOT_ANSWER: x")
    assert "untrusted" in llm.calls[0][0].lower() and "<schema>" in llm.calls[0][1]


def test_helpers():
    assert extract_sql("blah ```sql\nSELECT 1\n``` x") == "SELECT 1"
    assert extract_sql("SELECT 2") == "SELECT 2"
    res = {"columns": ["month", "revenue"], "rows": [["2026-01", 5], ["2026-02", 7]], "row_count": 2}
    assert suggest_chart(res) == {"type": "line", "x": "month", "y": ["revenue"]}
    assert suggest_chart({"columns": ["a", "b"], "rows": [[1, 2]], "row_count": 1}) is None
