import json, os
from typing import Dict, Any, Iterable, List

from scripts.retriever import retrieve  # single source of truth

QUESTIONS = "eval/questions.jsonl"
OUT = "eval/results.jsonl"

TOPK = 5
CANDIDATES = 50


def load_jsonl(path: str) -> Iterable[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def main():
    os.makedirs("eval", exist_ok=True)

    results: List[Dict[str, Any]] = []

    for q in load_jsonl(QUESTIONS):
        q_text, intent, hits = retrieve(
            q["query"],
            k=TOPK,
            candidates=CANDIDATES,
        )

        exp_source = q.get("expected_source")
        exp_url_sub = (q.get("expected_url_contains") or "")

        source_hit = any(h.get("source") == exp_source for h in hits) if exp_source else None
        url_hit = any(exp_url_sub in (h.get("url") or "") for h in hits) if exp_url_sub else None

        rec = {
            "id": q["id"],
            "bucket": q["bucket"],
            "query": q["query"],
            "rewritten_query": q_text,
            "intent": intent,
            "expected_source": exp_source,
            "expected_url_contains": exp_url_sub,
            "source_hit@5": bool(source_hit),
            "url_hit@5": bool(url_hit),
            "hits": hits,
        }
        results.append(rec)

    with open(OUT, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    total = len(results)
    src_acc = sum(1 for r in results if r["source_hit@5"]) / total
    url_acc = sum(1 for r in results if r["url_hit@5"]) / total

    print(f"Total queries: {total}")
    print(f"source_hit@5: {src_acc:.3f}")
    print(f"url_hit@5:    {url_acc:.3f}")
    print(f"Wrote: {OUT}")


if __name__ == "__main__":
    main()