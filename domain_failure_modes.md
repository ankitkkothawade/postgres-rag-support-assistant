# PostgreSQL Domain Failure Modes (Day 2)

Goal: Define the 5 most common PostgreSQL problem buckets, map each to the best knowledge sources, and identify where the assistant must abstain due to missing runtime context.

## 1) Connection & Resource Exhaustion

**What users see**
- FATAL: Sorry, too many clients
- timeouts
- app can't connect

**Root causes (typical)**
- max_connections too high/low
- no pooling
- connetion leaks
- memory pressue per connection 

**Why users struggle**
- symptoms look like “DB down”
- pooling vs max_connections confusion

**Common wrong intuition**
- increase max_connections fixes it


## 2) Locking & Concurrency

**What users see**
- query hangs
- updates blocked
- deadlock errors

**Root causes (typical)**
- ong transactions
- lock contention
- DDL locks
- missing indexes causing longer lock times

**Why users struggle**
- locks invisible, 
- blocked queries look idle

**Common wrong intuition**
- “Query is slow” (it’s blocked)


## 3) Query Planning & Indexing

**What users see**
- seq scans
- slow joins
- index not used

**Root causes (typical)**
- stale stats
- wrong index
- poor selectivity
- parameter sniffing-like effects
- functions preventing index usage

**Why users struggle**
- planner is probabilistic
- EXPLAIN intimidating

**Common wrong intuition**
- “Postgres ignores my index”


## 4) Configuration & Tuning Confusion

**What users see**
- random performance issues
- high IO
- slow maintenance

**Root causes (typical)**
- wrong work_mem
- shared_buffers
- autovacuum settings
- copying “best practices” blindly

**Why users struggle**
- tuning is workload/hardware dependent
- blog advice conflicts

**Common wrong intuition**
- Just increase all memory knobs


## 5) Version-Specific / Behavioral Surprises

**What users see**
- upgrade breaks query
- changed defaults
- extension issues

**Root causes (typical)**
- parameter changes
- planner changes
- removed/deprecated features
- extension version mismatch

**Why users struggle**
- docs are versioned
- users don’t track versions

**Common wrong intuition**
- Postgres changed randomly


## Source Mapping (Docs vs Issues)

For each failure bucket, the source choice is intentional and driven by where truth actually lives.

---

### Connection & Resource Exhaustion

**Best source:** Both (Docs + Issues)

**Why docs help:**
- Define hard limits and mechanics (`max_connections`, memory per backend)
- Explain architectural facts (one process per connection, memory allocation model)
- Describe recommended patterns (use of external poolers)

**Why issues help:**
- Show real failure patterns caused by connection leaks or misconfigured poolers
- Reveal misleading symptoms (errors surfacing in app, not DB)
- Capture operational lessons not explicit in docs (e.g. impact of idle connections)

**Implication for retrieval:**  
Docs explain *what the limits are*; issues explain *how teams actually hit them*.

---

### Locking & Concurrency

**Best source:** Both (Docs + Issues)

**Why docs help:**
- Explain lock types, lock modes, and visibility (`pg_locks`)
- Define transactional behavior and blocking semantics
- Provide canonical commands to inspect lock state

**Why issues help:**
- Show concrete deadlock and blocking scenarios
- Capture subtle patterns (DDL blocking DML, long idle transactions)
- Provide narrative context that helps interpret vague symptoms like “query hangs”

**Implication for retrieval:**  
Docs provide theory; issues provide diagnosis patterns. Using only one leads to incomplete answers.

---

### Query Planning & Indexing

**Best source:** Docs (Primary), Issues (Secondary)

**Why docs help:**
- Explain planner cost model and statistics usage
- Define index types and when they are usable
- Provide authoritative explanation of `EXPLAIN` output

**Why issues help:**
- Highlight edge cases (planner misestimation, function usage blocking indexes)
- Show examples where planner behavior surprised users
- Provide real-world explanations of why “obvious” indexes weren’t used

**Implication for retrieval:**  
Docs answer *why the planner behaves this way*; issues help contextualize confusing plans.

---

### Configuration & Tuning Confusion

**Best source:** Docs (Primary)

**Why docs help:**
- Define each parameter’s purpose and scope
- Clarify version-specific defaults and constraints
- Avoid workload-agnostic tuning advice

**Why issues help:**
- Mostly low value here; many issues repeat bad or contextless advice
- Useful only to show consequences of misconfiguration, not prescriptions

**Implication for retrieval:**  
Bias retrieval heavily toward docs. Issues increase noise and false confidence.

---

### Version-Specific / Behavioral Surprises

**Best source:** Both (Docs + Issues)

**Why docs help:**
- Document breaking changes and deprecated parameters
- Provide version-specific behavior notes
- Act as the source of truth for expected behavior

**Why issues help:**
- Surface undocumented regressions or upgrade pain points
- Show how changes impacted real workloads
- Capture migration gotchas not emphasized in docs

**Implication for retrieval:**  
Docs explain what changed; issues explain how it hurt people.

---
## Questions the Assistant Must Abstain From (No Runtime Context)

The assistant must refuse or request clarification when answering would require live system state, workload characteristics, or schema-specific information. Providing confident answers in these cases would be misleading.

---

1) **Question:**  
   “Why is my PostgreSQL query slow?”

   **Why abstain:**  
   Query performance depends on execution plans, table size, indexes, data distribution, and concurrent workload. Without `EXPLAIN (ANALYZE)` output or schema details, any answer would be speculative.

---

2) **Question:**  
   “What is the best PostgreSQL configuration for my server?”

   **Why abstain:**  
   Configuration parameters such as `work_mem`, `shared_buffers`, and `max_connections` are workload- and hardware-dependent. Recommending values without context risks causing instability or degraded performance.

---

3) **Question:**  
   “How many connections should I allow in PostgreSQL?”

   **Why abstain:**  
   The optimal connection count depends on application behavior, use of connection pooling, memory constraints, and query concurrency. A fixed recommendation is unsafe without understanding these factors.

---

4) **Question:**  
   “Optimize this query for me.”

   **Why abstain:**  
   Query optimization requires access to the execution plan, indexes, table statistics, and data volume. Without this information, optimization advice would be incomplete or incorrect.

---

5) **Question:**  
   “Is autovacuum hurting my database performance?”

   **Why abstain:**  
   Determining autovacuum impact requires runtime metrics such as table bloat, vacuum frequency, IO pressure, and workload patterns. Static documentation cannot diagnose this reliably.

---

6) **Question:**  
   “How much RAM should PostgreSQL use on my machine?”

   **Why abstain:**  
   Memory usage depends on workload type (OLTP vs analytics), connection count, query patterns, and operating system behavior. Any fixed recommendation without these details would be misleading.

---

## Failure-Aware Query Interpretation (1 per Bucket)

This section documents how user questions often mask deeper problems, and where documentation can and cannot help. These distinctions directly inform retrieval behavior and abstention rules.

---

### 1) Connection & Resource Exhaustion

**User query:**  
“PostgreSQL keeps throwing ‘too many connections’ errors”

**What the user likely means:**  
The application is opening more concurrent connections than PostgreSQL can handle, often due to missing or misconfigured connection pooling.

**What docs can answer:**  
- What `max_connections` means  
- How PostgreSQL allocates memory per connection  
- Why external poolers (e.g., PgBouncer) are recommended

**What docs cannot answer:**  
- Whether the application is leaking connections  
- How many concurrent connections the workload actually needs  
- Whether connection spikes are caused by specific traffic patterns

---

### 2) Locking & Concurrency

**User query:**  
“My query hangs forever but doesn’t show as slow”

**What the user likely means:**  
The query is blocked waiting on a lock held by another transaction.

**What docs can answer:**  
- How locking works in PostgreSQL  
- What lock types exist  
- How to inspect locks using `pg_locks` and `pg_stat_activity`

**What docs cannot answer:**  
- Which specific transaction is holding the blocking lock  
- Why that transaction is long-running  
- Whether the blocking is due to application logic or operational behavior

---

### 3) Query Planning & Indexing

**User query:**  
“PostgreSQL is ignoring my index”

**What the user likely means:**  
The query planner chose a sequential scan because it estimated it to be cheaper than using the index.

**What docs can answer:**  
- How the query planner estimates costs  
- When indexes are usable or not  
- How statistics influence plan selection

**What docs cannot answer:**  
- Whether table statistics are stale  
- Whether data distribution makes the index ineffective  
- Whether query parameters or functions prevent index usage

---

### 4) Configuration & Tuning Confusion

**User query:**  
“What should my `work_mem` be set to?”

**What the user likely means:**  
The user wants to improve query performance or avoid memory pressure.

**What docs can answer:**  
- What `work_mem` controls  
- How it is applied per operation, not globally  
- The risks of setting it too high

**What docs cannot answer:**  
- How many concurrent memory-intensive queries run in this workload  
- Whether memory pressure is caused by queries, connections, or OS limits  
- The safe value for a specific production environment

---

### 5) Version-Specific / Behavioral Surprises

**User query:**  
“After upgrading PostgreSQL, this query is slower”

**What the user likely means:**  
Planner behavior, defaults, or execution strategies changed between versions.

**What docs can answer:**  
- Which planner or configuration changes occurred in the new version  
- Deprecated or modified parameters  
- Documented behavioral differences

**What docs cannot answer:**  
- Whether the performance regression is workload-specific  
- Whether it’s caused by changed statistics or query patterns  
- Whether the issue is a regression or expected behavior

---

## How This Impacts the RAG System Design

The domain analysis above directly informs system behavior and evaluation strategy.

- Retrieval must prioritize **official documentation** for:
  - configuration parameters
  - planner behavior
  - version-specific semantics

- Retrieval must include **resolved GitHub issues** for:
  - real-world failure patterns
  - operational edge cases
  - symptoms not clearly explained in documentation

- The assistant must implement **explicit abstention rules** when:
  - a question requires runtime context (EXPLAIN plans, logs, metrics)
  - the answer depends on workload- or schema-specific details
  - documentation explains mechanics but cannot diagnose causes

- Evaluation must include test cases across all five failure buckets:
  - connection/resource exhaustion
  - locking and concurrency
  - query planning and indexing
  - configuration and tuning
  - version-specific behavior

- System success is measured not only by answer accuracy, but by:
  - correct refusals
  - absence of hallucinated recommendations
  - traceability of every answer to authoritative sources
