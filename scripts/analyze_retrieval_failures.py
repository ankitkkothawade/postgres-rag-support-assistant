import json
import re
from collections import Counter, defaultdict
from pathlib import Path

IN_PATH = "eval/results.jsonl"
OUT_MD = "artifacts/retrieval_debug/retrieval_debug.md"
OUT_JSON = "artifacts/retrieval_debug/failures.json"

BUCKETS = {
    "locks": [r"\block", r"\bblocking\b", r"\bdeadlock\b", r"\bpg_locks\b", r"\bpid\b"],
    "planner": [r"\bseq scan\b", r"\bplanner\b", r"\bselectivity\b", r"\banalyze\b", r"\bindex\b"],
    "tuning": [r"\bwork_mem\b", r"\bshared_buffers\b", r"\bmax_connections\b", r"\bvacc?uum\b", r"\bautovacuum\b"],
    "monitoring": [r"\bmonitor\b", r"\bpg_stat\b", r"\bactivity\b", r"\bwait\b", r"\b3pm\b", r"\bslow\b"],
    "pgbouncer": [r"\bpgbouncer\b", r"\bpool\b", r"\bserver conn crashed\b", r"\bsbuf\b", r"\bsockets?\b"],
}

def bucket_for_query(q: str) -> str:
    ql = q.lower()
    for b, pats in BUCKETS.items():
        if any(re.search(p, ql) for p in pats):
            return b
    return "other"

def fmt_hit(h):
    return f"- #{h['rank']} ({h['score']:.3f}) {h['source']} {h['url']}"

def main():
    rows = [json.loads(l) for l in open(IN_PATH, "r", encoding="utf-8")]

    failures = [r for r in rows if not r.get("url_hit@5")]
    weak = []
    confusable = []

    # weak: expected appears only at rank >=4
    for r in rows:
        exp = r.get("expected_url_contains", "")
        if not exp:
            continue
        ranks = [h["rank"] for h in r["hits"] if exp in (h.get("url") or "")]
        if ranks and min(ranks) >= 4:
            weak.append(r)

    # confusable: expected not rank1 and top1-score gap small
    for r in rows:
        exp = r.get("expected_url_contains", "")
        if not exp:
            continue
        hits = r["hits"]
        ranks = [(h["rank"], h["score"]) for h in hits if exp in (h.get("url") or "")]
        if not ranks:
            continue
        best_rank, best_score = min(ranks, key=lambda x: x[0])
        if best_rank > 1:
            top1 = hits[0]["score"]
            gap = top1 - best_score
            if gap < 0.08:
                r2 = dict(r)
                r2["confusable_gap"] = gap
                r2["expected_best_rank"] = best_rank
                confusable.append(r2)

    counts = Counter()
    by_bucket = defaultdict(list)

    for r in failures:
        b = bucket_for_query(r["query"])
        counts[b] += 1
        by_bucket[b].append(r)

    payload = {
        "total": len(rows),
        "failures": len(failures),
        "weak": len(weak),
        "confusable": len(confusable),
        "failures_by_bucket": dict(counts),
        "failures_rows": failures,
        "weak_rows": weak,
        "confusable_rows": confusable,
    }

    Path(OUT_JSON).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # write markdown
    lines = []
    lines.append("# Retrieval Debug Report\n")
    lines.append(f"- Total eval queries: **{len(rows)}**\n")
    lines.append(f"- Failures (url_hit@5=0): **{len(failures)}**\n")
    lines.append(f"- Weak (expected rank >=4): **{len(weak)}**\n")
    lines.append(f"- Confusable (small gap): **{len(confusable)}**\n\n")

    lines.append("## Failures by bucket\n")
    for b, n in counts.most_common():
        lines.append(f"- **{b}**: {n}\n")
    lines.append("\n")

    def section(title, items, limit=5):
        lines.append(f"## {title}\n")
        for r in items[:limit]:
            b = bucket_for_query(r["query"])
            lines.append(f"### {r.get('id','?')} — {b}\n")
            lines.append(f"**Query:** {r['query']}\n\n")
            lines.append(f"**Expected contains:** `{r.get('expected_url_contains','')}`\n\n")
            lines.append("**Top hits:**\n")
            for h in r["hits"][:5]:
                lines.append(fmt_hit(h) + "\n")
            lines.append("\n")
        lines.append("\n")

    # sort most painful first (failures first; then worst weak ranks; then confusable worst rank)
    section("FAILURES (sample)", failures, limit=8)

    weak_sorted = sorted(weak, key=lambda r: min([h["rank"] for h in r["hits"] if r.get("expected_url_contains","") in (h.get("url") or "")] or [999]), reverse=True)
    section("WEAK (sample)", weak_sorted, limit=8)

    conf_sorted = sorted(confusable, key=lambda r: (r.get("expected_best_rank", 999), r.get("confusable_gap", 999)), reverse=True)
    section("CONFUSABLE (sample)", conf_sorted, limit=8)

    Path(OUT_MD).write_text("".join(lines), encoding="utf-8")

    print("Wrote:", OUT_JSON)
    print("Wrote:", OUT_MD)

if __name__ == "__main__":
    main()