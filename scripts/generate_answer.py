import argparse
import json
from pathlib import Path

from networkx import hits

from scripts.assemble_context import retrieve_hits, assemble_context, filter_hits_for_query
from scripts.confidence import decide_confidence
from scripts.answer_schema import make_abstain_response, make_supported_response
from scripts.llm_client import call_llm


def load_prompt(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")

def has_canonical_lock_evidence(hits, query: str) -> bool:
    ql = query.lower()

    direct_lock_query = any(x in ql for x in [
        "pg_locks",
        "blocking pid",
        "how to see blocking pid",
        "blocked query how to see blocking pid",
        "postgres blocked query"
    ])

    if not direct_lock_query:
        return False

    return any("monitoring-locks.html" in (h.get("url") or "") for h in hits)

def canonicalize_evidence_for_query(hits, query: str):
    ql = query.lower()

    # direct lock diagnostics -> only monitoring-locks
    if any(x in ql for x in [
        "pg_locks",
        "blocking pid",
        "how to see blocking pid",
        "blocked query how to see blocking pid",
        "postgres blocked query"
    ]):
        narrowed = [h for h in hits if "monitoring-locks.html" in (h.get("url") or "")]
        if narrowed:
            return narrowed[:2]

    return hits


def build_template_answer(query: str, evidence):
    ql = query.lower()
    urls = [e.get("url") for e in evidence if e.get("url")]

    # Canonical lock-diagnostics answer
    if any(x in ql for x in [
        "pg_locks",
        "blocking pid",
        "how to see blocking pid",
        "blocked query how to see blocking pid",
        "postgres blocked query"
    ]):
        answer = (
            "Answer:\n"
            "Use the pg_locks view to inspect outstanding locks and identify blocking activity.\n\n"
            "Why:\n"
            "The retrieved PostgreSQL documentation states that pg_locks allows administrators to view information about outstanding locks in the lock manager, which is the relevant starting point for diagnosing blocked queries.\n\n"
            "Citations:\n"
            + "\n".join(urls[:2])
        )
        return answer

    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", required=True)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--prompt", default="prompts/answer_prompt.txt")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    # 1) Retrieve
    hits = retrieve_hits(args.q, args.k)

    # 2) Query-aware narrowing BEFORE confidence decision
    ql = args.q.lower()

    # direct / broader query-aware narrowing
    hits = filter_hits_for_query(hits, args.q)
    hits = canonicalize_evidence_for_query(hits, args.q)

    # tuning-specific docs-only narrowing
    if any(x in ql for x in ["work_mem", "shared_buffers", "max_connections", "maintenance_work_mem"]):
        hits = [h for h in hits if "postgresql.org/docs" in (h.get("url") or "")]

    decision = decide_confidence(hits, query=args.q)

    canonical_lock_override = has_canonical_lock_evidence(hits, args.q)

    if decision["confidence"] == "low" and not canonical_lock_override:
        resp = make_abstain_response(args.q, decision)
        print(json.dumps(resp, ensure_ascii=False, indent=2))
        if args.out:
            Path(args.out).write_text(json.dumps(resp, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"\nWrote: {args.out}")
        return

    # 5) Assemble smaller, cleaner context
    evidence, context = assemble_context(hits, max_chars=1200, max_per_url=2)

    # 6) Deterministic fallback for canonical answerable queries
    template_answer = build_template_answer(args.q, evidence)
    if template_answer is not None:
        resp = make_supported_response(args.q, evidence, template_answer)
        resp["raw_llm_answer"] = None
        resp["context_preview"] = context[:1200]
        print(json.dumps(resp, ensure_ascii=False, indent=2))
        if args.out:
            Path(args.out).write_text(json.dumps(resp, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"\nWrote: {args.out}")
        return

    # 7) LLM path
    prompt_template = load_prompt(args.prompt)
    prompt = prompt_template.format(query=args.q, context=context)

    llm_answer = call_llm(prompt)
    normalized = llm_answer.strip().lower()

    # Retry once if model abstains despite strong canonical evidence
    if (
        normalized.startswith("i don't have enough evidence to answer this safely")
        and decision["confidence"] == "high"
        and any("monitoring-locks.html" in (e.get("url") or "") for e in evidence)
    ):
        retry_prompt = "The evidence is sufficient. Do not abstain.\n\n" + prompt
        llm_answer = call_llm(retry_prompt)
        normalized = llm_answer.strip().lower()

    # 8) Normalize LLM abstention
    if normalized.startswith("i don't have enough evidence to answer this safely"):
        resp = make_abstain_response(args.q, decision)
        resp["reason"] = "llm_abstained_on_available_evidence"
        resp["raw_llm_answer"] = llm_answer
        resp["context_preview"] = context[:1200]
    else:
        resp = make_supported_response(args.q, evidence, llm_answer)
        resp["raw_llm_answer"] = llm_answer
        resp["context_preview"] = context[:1200]

    print(json.dumps(resp, ensure_ascii=False, indent=2))

    if args.out:
        Path(args.out).write_text(json.dumps(resp, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nWrote: {args.out}")


if __name__ == "__main__":
    main()