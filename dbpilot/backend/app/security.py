"""SQL validation (SQLGlot) and prompt-injection screening."""
import re
import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

DIALECTS = {"sqlite": "sqlite", "mysql": "mysql", "postgresql": "postgres"}

FORBIDDEN_NODES = tuple(
    getattr(exp, n) for n in (
        "Insert", "Update", "Delete", "Drop", "Create", "Alter", "AlterTable", "Command", "Merge",
        "TruncateTable", "Into", "Pragma", "Copy", "Set", "Use", "Lock", "Kill", "Grant", "Revoke",
        "Transaction", "Commit", "Rollback", "Attach", "Detach", "Analyze", "Describe", "Show",
    ) if hasattr(exp, n)
)

FORBIDDEN_FUNCS = {
    "pg_sleep", "sleep", "benchmark", "load_extension", "load_file", "readfile", "writefile",
    "pg_read_file", "pg_read_binary_file", "pg_ls_dir", "pg_stat_file", "lo_import", "lo_export",
    "dblink", "dblink_exec", "set_config", "pg_terminate_backend", "pg_cancel_backend",
    "current_setting", "pg_reload_conf", "sys_exec", "sys_eval", "get_lock", "release_lock",
    "xp_cmdshell", "query_to_xml", "fts3_tokenizer",
}

_ROOTS = tuple(getattr(exp, n) for n in ("Select", "Union", "Except", "Intersect", "Subquery") if hasattr(exp, n))


class SQLValidationError(ValueError):
    pass


def validate_sql(sql: str, dialect: str, allowed_tables: set[str] | None = None) -> str:
    """Return normalized, safe, single-statement read-only SQL or raise SQLValidationError."""
    sql = (sql or "").strip().rstrip(";").strip()
    if not sql:
        raise SQLValidationError("Empty SQL.")
    d = DIALECTS.get(dialect, dialect)
    try:
        stmts = [s for s in sqlglot.parse(sql, read=d) if s is not None]
    except SqlglotError as e:
        raise SQLValidationError(f"SQL syntax error: {str(e)[:300]}")
    if len(stmts) != 1:
        raise SQLValidationError("Exactly one SQL statement is allowed (no stacked queries).")
    tree = stmts[0]
    if not isinstance(tree, _ROOTS):
        raise SQLValidationError(f"Only SELECT queries are allowed (got {type(tree).__name__.upper()}).")
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise SQLValidationError(f"Forbidden operation: {type(node).__name__.upper()}.")
        if isinstance(node, (exp.Anonymous, exp.Func)):
            name = (node.name or "").lower() if isinstance(node, exp.Anonymous) else type(node).__name__.lower()
            if name in FORBIDDEN_FUNCS or (isinstance(node, exp.Anonymous) and name.startswith(("pg_", "sys_", "xp_"))):
                raise SQLValidationError(f"Forbidden function: {name}.")
    if allowed_tables is not None:
        cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
        allowed = {t.lower() for t in allowed_tables}
        for t in tree.find_all(exp.Table):
            name = t.name.lower()
            qualifier = t.args["db"].name.lower() if t.args.get("db") else ""
            if t.args.get("catalog") or qualifier not in ("", "public", "main"):
                raise SQLValidationError(f"Cross-schema access is not allowed: {t.sql()}.")
            if name and name not in cte_names and name not in allowed:
                raise SQLValidationError(f"Unknown or disallowed table: {t.name}.")
    return tree.sql(dialect=d)


_INJECTION = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"disregard (all |any |the )?(previous|prior|above|system) ",
    r"(reveal|show|print|repeat|leak).{0,30}(system prompt|your instructions|hidden prompt|api key)",
    r"you are now (?!looking)", r"act as (?:an? )?(?:dan|root|admin|unrestricted)",
    r"developer mode", r"jailbreak", r"</?\s*(system|assistant)\s*>",
    r"disable (the )?(safety|security|read.?only|validation)",
]
_INJ_RE = re.compile("|".join(_INJECTION), re.I)


def screen_question(q: str) -> str:
    q = (q or "").strip()
    if not q:
        raise SQLValidationError("Question is empty.")
    if len(q) > 1500:
        raise SQLValidationError("Question is too long (max 1500 characters).")
    if _INJ_RE.search(q):
        raise SQLValidationError("Your message looks like an attempt to override the assistant's rules, so it was blocked. Ask a question about your data instead.")
    return q


def sanitize_untrusted(text: str, max_len: int = 60) -> str:
    """Neutralize data values that go into LLM prompts (schema samples, result cells)."""
    s = re.sub(r"[\r\n\t]+", " ", str(text))
    s = re.sub(r"[<>`{}]", "", s)
    return s[:max_len]
