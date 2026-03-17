import re

def rewrite_query(q: str) -> str:
    ql = q.lower()

    # planner intent: make sure we pull planner/stats content
    if any(x in ql for x in ["seq scan", "sequential scan", "planner chooses", "ignores index", "btree index"]):
        q += " planner statistics analyze selectivity cost estimate planner-stats"
        return q

    # lock/idle-in-tx intent: push toward pg_locks + pg_stat_activity
    if any(x in ql for x in ["idle in transaction", "blocking others", "blocked", "blocking pid", "deadlock"]):
        q += " pg_locks pg_stat_activity lock wait blocked_pid monitoring-locks"
        return q

    # timeout intent: bias toward runtime-config-query
    if "statement_timeout" in ql or "idle_in_transaction_session_timeout" in ql:
        q += " runtime configuration statement_timeout idle_in_transaction_session_timeout runtime-config-query"
        return q

    return q
