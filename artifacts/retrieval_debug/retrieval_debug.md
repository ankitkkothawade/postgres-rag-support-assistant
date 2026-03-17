# Retrieval Debug Report
- Total eval queries: **70**
- Failures (url_hit@5=0): **2**
- Weak (expected rank >=4): **1**
- Confusable (small gap): **9**

## Failures by bucket
- **other**: 2

## FAILURES (sample)
### q39 — other
**Query:** my update blocks forever even though no one is using the table

**Expected contains:** `monitoring-locks`

**Top hits:**
- #1 (0.448) docs https://www.postgresql.org/docs/current/explicit-locking.html
- #2 (0.416) docs https://www.postgresql.org/docs/current/routine-vacuuming.html
- #3 (0.400) docs https://www.postgresql.org/docs/current/explicit-locking.html
- #4 (0.372) docs https://www.postgresql.org/docs/current/routine-vacuuming.html
- #5 (0.372) docs https://www.postgresql.org/docs/current/explicit-locking.html

### q63 — other
**Query:** postgres statement_timeout vs idle_in_transaction_session_timeout differences

**Expected contains:** `runtime-config-query`

**Top hits:**
- #1 (0.649) docs https://www.postgresql.org/docs/current/monitoring-stats.html
- #2 (0.495) docs https://www.postgresql.org/docs/current/runtime-config-connection.html
- #3 (0.495) docs https://www.postgresql.org/docs/current/runtime-config-connection.html
- #4 (0.493) docs https://www.postgresql.org/docs/current/monitoring-stats.html
- #5 (0.490) docs https://www.postgresql.org/docs/current/runtime-config-resource.html


## WEAK (sample)
### q59 — planner
**Query:** postgres ANALYZE required after bulk load for planner to use indexes

**Expected contains:** `planner-stats`

**Top hits:**
- #1 (0.581) docs https://www.postgresql.org/docs/current/using-explain.html
- #2 (0.568) docs https://www.postgresql.org/docs/current/using-explain.html
- #3 (0.538) docs https://www.postgresql.org/docs/current/using-explain.html
- #4 (0.523) docs https://www.postgresql.org/docs/current/planner-stats.html
- #5 (0.522) docs https://www.postgresql.org/docs/current/runtime-config-query.html


## CONFUSABLE (sample)
### q59 — planner
**Query:** postgres ANALYZE required after bulk load for planner to use indexes

**Expected contains:** `planner-stats`

**Top hits:**
- #1 (0.581) docs https://www.postgresql.org/docs/current/using-explain.html
- #2 (0.568) docs https://www.postgresql.org/docs/current/using-explain.html
- #3 (0.538) docs https://www.postgresql.org/docs/current/using-explain.html
- #4 (0.523) docs https://www.postgresql.org/docs/current/planner-stats.html
- #5 (0.522) docs https://www.postgresql.org/docs/current/runtime-config-query.html

### q54 — monitoring
**Query:** why is my database slow at 3pm every day

**Expected contains:** `monitoring-stats`

**Top hits:**
- #1 (0.457) docs https://www.postgresql.org/docs/current/routine-vacuuming.html
- #2 (0.429) docs https://www.postgresql.org/docs/current/routine-vacuuming.html
- #3 (0.398) docs https://www.postgresql.org/docs/current/monitoring-stats.html
- #4 (0.376) docs https://www.postgresql.org/docs/current/monitoring-stats.html
- #5 (0.373) docs https://www.postgresql.org/docs/current/routine-vacuuming.html

### q40 — locks
**Query:** how to find and terminate the blocking session in postgres

**Expected contains:** `monitoring-locks`

**Top hits:**
- #1 (0.543) docs https://www.postgresql.org/docs/current/server-shutdown.html
- #2 (0.522) docs https://www.postgresql.org/docs/current/server-shutdown.html
- #3 (0.514) docs https://www.postgresql.org/docs/current/monitoring-locks.html
- #4 (0.508) docs https://www.postgresql.org/docs/current/monitoring-locks.html
- #5 (0.508) docs https://www.postgresql.org/docs/current/server-shutdown.html

### q21 — planner
**Query:** postgres EXPLAIN output meaning of Seq Scan

**Expected contains:** `using-explain`

**Top hits:**
- #1 (0.676) docs https://www.postgresql.org/docs/current/planner-stats.html
- #2 (0.664) docs https://www.postgresql.org/docs/current/runtime-config-query.html
- #3 (0.662) docs https://www.postgresql.org/docs/current/using-explain.html
- #4 (0.658) docs https://www.postgresql.org/docs/current/using-explain.html
- #5 (0.643) docs https://www.postgresql.org/docs/current/planner-stats.html

### q42 — tuning
**Query:** does shared_buffers include OS cache or just postgres memory

**Expected contains:** `runtime-config-resource`

**Top hits:**
- #1 (0.750) docs https://www.postgresql.org/docs/current/runtime-config-query.html
- #2 (0.678) docs https://www.postgresql.org/docs/current/runtime-config-resource.html
- #3 (0.653) docs https://www.postgresql.org/docs/current/runtime-config-resource.html
- #4 (0.624) docs https://www.postgresql.org/docs/current/runtime-config-resource.html
- #5 (0.571) docs https://www.postgresql.org/docs/current/monitoring-stats.html

### q48 — other
**Query:** show pools numbers don't match what application sees

**Expected contains:** `pgbouncer`

**Top hits:**
- #1 (0.415) docs https://www.postgresql.org/docs/current/runtime-config-query.html
- #2 (0.382) issues https://github.com/pgbouncer/pgbouncer/issues/992
- #3 (0.339) issues https://github.com/pgbouncer/pgbouncer/issues/911
- #4 (0.333) docs https://www.postgresql.org/docs/current/using-explain.html
- #5 (0.331) docs https://www.postgresql.org/docs/current/runtime-config-query.html

### q43 — tuning
**Query:** autovacuum not running often enough, what triggers it

**Expected contains:** `runtime-config-vacuum`

**Top hits:**
- #1 (0.653) docs https://www.postgresql.org/docs/current/routine-vacuuming.html
- #2 (0.624) docs https://www.postgresql.org/docs/current/runtime-config-vacuum.html
- #3 (0.618) docs https://www.postgresql.org/docs/current/routine-vacuuming.html
- #4 (0.614) docs https://www.postgresql.org/docs/current/routine-vacuuming.html
- #5 (0.613) docs https://www.postgresql.org/docs/current/routine-vacuuming.html

### q36 — planner
**Query:** postgres ignores btree index and does seq scan after I added the index

**Expected contains:** `planner-stats`

**Top hits:**
- #1 (0.568) docs https://www.postgresql.org/docs/current/runtime-config-query.html
- #2 (0.560) docs https://www.postgresql.org/docs/current/planner-stats.html
- #3 (0.547) docs https://www.postgresql.org/docs/current/using-explain.html
- #4 (0.545) docs https://www.postgresql.org/docs/current/using-explain.html
- #5 (0.545) docs https://www.postgresql.org/docs/current/runtime-config-query.html


