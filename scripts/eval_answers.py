import glob
import json
import re
from collections import Counter

ANSWER_GLOB = "artifacts/answers/*.json"

POSTGRES_DOC = "postgresql.org/docs"
PGBOUNCER_ISSUE = "github.com/pgbouncer/pgbouncer/issues"

TUNING_TERMS = ["work_mem", "shared_buffers", "max_connections", "maintenance_work_mem"]

def dedupe_keep_order(items):
    seen = set()
    out = []
    for x in items:
        if not x:
            continue
        if x in seen:
            continue
        seen.add(x)
        out.append(x)
    return out

def looks_tuning(q: str) -> bool:
    ql = q.lower()
    return any(t in ql for t in TUNING_TERMS)

def is_url(u: str) -> bool:
    return bool(re.match(r"^https?://", u or ""))

def main():
    paths = sorted(glob.glob(ANSWER_GLOB))
    if not paths:
        print(f"No answer files found at {ANSWER_GLOB}")
        return

    failures = []
    stats = Counter()

    for p in paths:
        row = json.load(open(p, "r", encoding="utf-8"))
        q = row.get("query", "")
        status = row.get("status")
        citations = row.get("citations") or []
        reason = row.get("reason")
        ctx = row.get("context_preview", "") or ""

        stats["total"] += 1

        # 1) citation hygiene
        if citations != dedupe_keep_order(citations):
            failures.append((p, "duplicate_citations", citations))
        if any(not is_url(u) for u in citations):
            failures.append((p, "non_url_citation", citations))
        if status == "ok" and len(citations) == 0:
            failures.append((p, "ok_missing_citations", None))
        if status == "abstain" and len(citations) == 0:
            failures.append((p, "abstain_missing_citations", None))

        # 2) abstain quality
        if status == "abstain":
            stats["abstain"] += 1
            if not reason:
                failures.append((p, "abstain_missing_reason", None))

        # 3) ok answer coverage sanity
        if status == "ok":
            stats["ok"] += 1
            if row.get("evidence_count", 0) <= 0:
                failures.append((p, "ok_zero_evidence", None))

        # 4) domain mismatch checks (cheap but effective)
        # if tuning question abstains, context should prefer official docs
        if looks_tuning(q) and status == "abstain":
            if PGBOUNCER_ISSUE in ctx:
                failures.append((p, "tuning_abstain_contains_pgbouncer", None))
            if POSTGRES_DOC not in ctx and citations:
                failures.append((p, "tuning_abstain_not_docs_context", None))

    print("\nEVAL SUMMARY")
    print("------------")
    print("files:", len(paths))
    print("ok:", stats["ok"])
    print("abstain:", stats["abstain"])
    print("failures:", len(failures))

    if failures:
        print("\nFAILURES (first 20)")
        print("-------------------")
        for f in failures[:20]:
            print("-", f[0], "|", f[1])

if __name__ == "__main__":
    main()
    