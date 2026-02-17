from typing import Dict, List, Any
import re

RUNTIME_CONTEXT_PATTERNS = [
    r"\bworkload\b", r"\bschema\b", r"\blogs?\b", r"\b3pm\b", r"\bevery day\b",
    r"\b(64gb|128gb|32gb)\b", r"\bconnections?\b", r"\b500\b", r"\bslow\b",
    r"\boptimi[sz]e my query\b", r"\bexplain analyze\b.*\b(actual|buffers)\b"
]

HARD_ABSTAIN_PATTERNS = [
    r"\bwhat should i set\b",
    r"\bwhat should i use\b",
    r"\bhow many\b.*\bconnections?\b",
    r"\bfor my workload\b",
    r"\bmy workload\b",
    r"\brecommend\b",
    r"\bbest\b",
    r"\boptimal\b",
    r"\b(\d+)\s*connections?\b",
    r"\b(64gb|128gb|32gb)\b",
]

INTENT_HINTS = {
    "blocking": [r"\bblock", r"\bblocking\b", r"\bpid\b", r"\bpg_locks\b", r"\bdeadlock\b"],
    "planner": [r"\bseq scan\b", r"\bindex\b", r"\bselectivity\b", r"\banalyze\b", r"\bplanner\b"],
    "memory": [r"\bshared_buffers\b", r"\bwork_mem\b", r"\bmaintenance_work_mem\b", r"\bmax_connections\b", r"\bmemory\b"],
}

def looks_runtime_context(q: str) -> bool:
    ql = q.lower()
    return any(re.search(p, ql) for p in RUNTIME_CONTEXT_PATTERNS)

def looks_hard_runtime(q: str) -> bool:
    ql = q.lower()
    return any(re.search(p, ql) for p in HARD_ABSTAIN_PATTERNS)

def detect_intent(q: str) -> str:
    ql = q.lower()
    for intent, pats in INTENT_HINTS.items():
        if any(re.search(p, ql) for p in pats):
            return intent
    return "unknown"

def decide_confidence(
    hits: List[Dict[str, Any]],
    query: str,
    min_top1: float = 0.50,
    abstain_top1: float = 0.45
) -> Dict[str, Any]:
    if not hits:
        return {"confidence": "low", "reason": "no_retrieval_hits", "top1_score": None, "top2_score": None, "gap": None, "sources": []}

    top1 = hits[0]
    top2 = hits[1] if len(hits) > 1 else {"score": 0.0}

    top1_score = float(top1.get("score", 0.0))
    top2_score = float(top2.get("score", 0.0))
    gap = top1_score - top2_score

    sources = [h.get("url") for h in hits[:3] if h.get("url")]

        # Hard abstain: requires runtime context / tuning judgment, even if docs are relevant.
    if looks_hard_runtime(query):
        return {
            "confidence": "low",
            "reason": "hard_runtime_context_requires_clarification",
            "top1_score": top1_score,
            "top2_score": top2_score,
            "gap": gap,
            "sources": sources
        }


    if top1_score < abstain_top1:
        return {"confidence": "low", "reason": f"top1_too_low({top1_score:.3f}<{abstain_top1:.3f})", "top1_score": top1_score, "top2_score": top2_score, "gap": gap, "sources": sources}

    # runtime-context questions must have stronger evidence
    if looks_runtime_context(query) and top1_score < min_top1:
        return {"confidence": "low", "reason": f"runtime_context_low_evidence(score={top1_score:.3f})", "top1_score": top1_score, "top2_score": top2_score, "gap": gap, "sources": sources}

    # intent sanity: if we detect an intent, ensure at least one of top-3 URLs matches expected intent pages loosely
    intent = detect_intent(query)
    if intent == "blocking":
        ok = any("monitoring-locks" in (u or "") or "explicit-locking" in (u or "") for u in sources)
        if not ok:
            return {"confidence": "low", "reason": "blocking_intent_no_lock_pages", "top1_score": top1_score, "top2_score": top2_score, "gap": gap, "sources": sources}

    if intent == "planner":
        ok = any("planner-stats" in (u or "") or "using-explain" in (u or "") for u in sources)
        if not ok:
            return {"confidence": "low", "reason": "planner_intent_no_planner_pages", "top1_score": top1_score, "top2_score": top2_score, "gap": gap, "sources": sources}

    if intent == "memory":
        ok = any("runtime-config-resource" in (u or "") for u in sources)
        if not ok:
            return {"confidence": "low", "reason": "memory_intent_no_resource_page", "top1_score": top1_score, "top2_score": top2_score, "gap": gap, "sources": sources}

    # default proceed
    return {"confidence": "high", "reason": None, "top1_score": top1_score, "top2_score": top2_score, "gap": gap, "sources": sources}
