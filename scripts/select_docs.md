# PostgreSQL Documentation Selection

## Included Sections

- Configuration parameters  
  (e.g. memory, connections, autovacuum, planner-related settings)

- Performance and tuning (mechanics-focused)  
  (how PostgreSQL behaves under load, not workload-specific tuning advice)

- Concurrency and locking  
  (transaction behavior, lock types, blocking semantics)

- Monitoring and statistics  
  (system views such as `pg_stat_activity`, `pg_locks`, `pg_stat_statements`)

- Error codes and messages  
  (official explanations of error conditions and warnings)

## Excluded Sections

- SQL language reference  
  (query syntax is not a support diagnosis problem)

- Client library APIs  
  (outside the database server’s responsibility)

- Replication and high-availability setup tutorials  
  (operationally complex, environment-specific)

- Extension-specific guides (initial version)  
  (introduces versioning and dependency noise)

## Rationale

The assistant is designed as a **PostgreSQL support copilot**, not a SQL tutor or automation tool.

Including only documentation that explains **system behavior and failure mechanics** reduces hallucination risk and prevents the model from providing confident but context-free recommendations.

Sections that require workload-, schema-, or infrastructure-specific context are intentionally excluded to preserve reliability.
