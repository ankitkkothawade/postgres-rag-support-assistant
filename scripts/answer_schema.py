from typing import List, Dict, Any, Optional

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

def make_abstain_response(query: str, decision: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "query": query,
        "status": "abstain",
        "reason": decision.get("reason") or "low_confidence",
        "answer": None,
        "citations": dedupe_keep_order(decision.get("sources", [])),
        "notes": "I’m not confident enough to answer without more runtime context (workload, schema, logs, or metrics).",
    }

def make_supported_response(query: str, evidence: List[Dict[str, Any]], summary: str) -> Dict[str, Any]:
    """
    `summary` is a placeholder today. Later the generator must fill it.
    But structure + citations are enforced now.
    """
    citations = dedupe_keep_order([e.get("url") for e in evidence])

    return {
        "query": query,
        "status": "ok",
        "answer": summary,
        "citations": citations[:5],
        "evidence_count": sum(len(e.get("snippets", [])) for e in evidence),
        "notes": "Answer must be grounded in citations above. If citations don’t support the claims, abstain.",
    }
