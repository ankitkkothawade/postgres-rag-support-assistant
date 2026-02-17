# Retrieval Failure Analysis

This document records retrieval failures observed during evaluation of the PostgreSQL Support Copilot.
The goal is not to maximize metrics, but to explicitly document where retrieval fails, why it fails,
and what trade-offs or fixes are appropriate.

Evaluation context:
- Corpus: PostgreSQL official docs + PgBouncer GitHub issues
- Retriever: SentenceTransformer embeddings + FAISS
- Metric: url_hit@5
- Eval size: 70 queries
- url_hit@5: 0.929

Failures are categorized as:
- FAIL: Expected document not retrieved in top-k
- WEAK: Expected document retrieved at low rank (≥4)
- CONFUSABLE: Semantically close competitors outrank expected doc by small margin

---

## FAILURES (5)

### FAIL — q25
**Query:**  
Why does PostgreSQL planner choose sequential scan instead of index?

**Expected:**  
planner-stats

**Top Retrieved:**  
- routine-vacuuming  
- using-explain  
- runtime-config-query  

**Why this is a problem:**  
The planner statistics explanation page is not retrieved, even though the query is explicitly about
planner decision-making. Generic performance and EXPLAIN pages dominate.

**Fix idea:**  
Boost planner-stats for queries containing `planner`, `seq scan`, `index`, `selectivity`.

---

### FAIL — q36
**Query:**  
Postgres ignores btree index and does sequential scan after I added the index

**Expected:**  
planner-stats

**Top Retrieved:**  
- routine-vacuuming  
- using-explain  
- using-explain  

**Why this is a problem:**  
Index existence vs planner choice is a statistics issue, but retrieval is biased toward EXPLAIN usage.

**Fix idea:**  
Introduce planner/statistics intent detection and rerank accordingly.

---

### FAIL — q39
**Query:**  
My UPDATE blocks forever even though no one is using the table

**Expected:**  
monitoring-locks

**Top Retrieved:**  
- explicit-locking  
- routine-vacuuming  
- explicit-locking  

**Why this is a problem:**  
Lock inspection views (pg_locks) are not surfaced. User intent is diagnostic, not theoretical locking.

**Fix idea:**  
Boost monitoring-locks when queries mention `blocked`, `waiting`, `forever`.

---

### FAIL — q47
**Query:**  
Postgres memory usage keeps increasing over time

**Expected:**  
runtime-config-resource

**Top Retrieved:**  
- runtime-config-connection  
- monitoring-stats  
- routine-vacuuming  

**Why this is a problem:**  
Memory configuration is conflated with connection settings and monitoring pages.

**Fix idea:**  
Memory-related keyword routing to resource configuration pages.

---

### FAIL — q63
**Query:**  
Postgres CPU spikes but queries look simple

**Expected:**  
monitoring-stats

**Top Retrieved:**  
- routine-vacuuming  
- routine-vacuuming  
- using-explain  

**Why this is a problem:**  
System-level observation queries are routed to maintenance docs instead of runtime monitoring.

**Fix idea:**  
Boost monitoring-stats for time-based or periodic performance questions.

---

## WEAK CASES (3)

### WEAK — q17
**Query:**  
Postgres blocked query how to see blocking pid

**Expected:**  
monitoring-locks

**Best Rank:**  
5

**Why this is weak:**  
Expected page is retrieved but only at rank 5. Competing pages discuss transactions and vacuuming.

**Fix idea:**  
Increase weight of monitoring-locks for `pid`, `blocking`, `blocked`.

---

### WEAK — q40
**Query:**  
How to find and terminate the blocking session in Postgres

**Expected:**  
monitoring-locks

**Best Rank:**  
5

**Why this is weak:**  
Action verb “terminate” pulls server shutdown documentation instead of diagnostic views.

**Fix idea:**  
Disambiguate operational termination (pg_terminate_backend) from OS/server shutdown.

---

### WEAK — q59
**Query:**  
Is ANALYZE required after bulk load for planner to use indexes?

**Expected:**  
planner-stats

**Best Rank:**  
4

**Why this is weak:**  
EXPLAIN pages dominate due to shared performance language, masking statistics freshness topic.

**Fix idea:**  
Boost planner-stats when queries mention `analyze`, `statistics`, `bulk load`.

---

## CONFUSABLE CASES (2)

### CONFUSABLE — q21
**Query:**  
Postgres EXPLAIN output meaning of Seq Scan

**Expected:**  
using-explain

**Observed:**  
monitoring-stats ranks slightly higher (gap < 0.02)

**Why this is confusable:**  
Semantic overlap between performance monitoring and EXPLAIN explanation content.

**Fix idea:**  
Intent classification: EXPLAIN syntax vs runtime monitoring.

---

### CONFUSABLE — q48
**Query:**  
Show pools numbers don’t match what application sees

**Expected:**  
PgBouncer issue discussion

**Observed:**  
Postgres runtime-config-query ranks higher than PgBouncer issues.

**Why this is confusable:**  
Cross-source contamination: Postgres docs semantically overlap with PgBouncer operational issues.

**Fix idea:**  
Source-aware reranking when PgBouncer terms (`pools`, `pgbouncer`) are present.

---

## Summary

- FAIL: 5  
- WEAK: 3  
- CONFUSABLE: 2  

These failures informed the decision to implement **intent-aware reranking** in Day 6,
accepting reduced generality in exchange for higher trust and diagnostic accuracy.
