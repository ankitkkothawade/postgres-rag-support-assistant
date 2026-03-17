#!/usr/bin/env python3
"""
scripts/retrieve.py

FAISS + SentenceTransformer retrieval with:
- query rewrite (lightweight intent shaping)
- optional source filtering (avoid PgBouncer leakage for Postgres-only queries)
- simple URL-based score boosting (rerank over a larger candidate pool)
- confidence decision (abstain/low vs proceed/high)

Run as module (recommended):
  python3 -m scripts.retrieve --q "..." --k 5

Key idea:
  Boosting only works if the boosted URL is in the candidate set.
  So we retrieve N candidates (default 50), then rerank, then take top-k.
"""

import argparse
import json
from typing import List, Dict, Any

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from scripts.confidence import decide_confidence
from scripts.query_rewrite import rewrite_query


INDEX_PATH = "artifacts/index.faiss"
META_PATH = "artifacts/metadata.jsonl"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


# Small, explicit boosts for canonical pages per intent (applied during rerank)
URL_BOOSTS = {
    "planner": {"planner-stats.html": 0.08},
    "locks": {"monitoring-locks.html": 0.06},
    "timeouts": {"runtime-config-query.html": 0.05},
}


def load_meta(path: str) -> List[Dict[str, Any]]:
    meta: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                meta.append(json.loads(line))
    return meta


def should_filter_pgbouncer(q: str) -> bool:
    """
    Product decision:
    If user asks explicitly about Postgres (and not PgBouncer),
    don't surface PgBouncer GitHub issues as evidence.
    """
    ql = q.lower()
    return ("postgres" in ql) and ("pgbouncer" not in ql)


def intent_for_query(q: str) -> str:
    ql = q.lower()
    if any(x in ql for x in ["seq scan", "sequential scan", "ignores index", "planner chooses", "selectivity"]):
        return "planner"
    if any(x in ql for x in ["idle in transaction", "blocking", "blocked", "pg_locks", "deadlock"]):
        return "locks"
    if "statement_timeout" in ql or "idle_in_transaction_session_timeout" in ql:
        return "timeouts"
    return "other"


def build_hits(scores: np.ndarray, ids: np.ndarray, meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    hits: List[Dict[str, Any]] = []
    for rank, (i, s) in enumerate(zip(ids[0], scores[0]), start=1):
        m = meta[int(i)]

        preview = (m.get("preview") or "").strip()
        if not preview:
            # fallback to text if preview isn't stored
            txt = (m.get("text") or "").strip()
            preview = txt[:220].replace("\n", " ") if txt else "(no preview stored)"

        hits.append({
            "rank": rank,
            "score": float(s),
            "source": m.get("source"),
            "chunk_id": m.get("chunk_id"),
            "url": m.get("url"),
            "preview": preview,
        })
    return hits


def apply_url_boosts(hits: List[Dict[str, Any]], intent: str) -> int:
    boosts = URL_BOOSTS.get(intent, {})
    if not boosts:
        return 0

    boosted = 0
    for h in hits:
        u = h.get("url") or ""
        for needle, b in boosts.items():
            if needle in u:
                h["score"] = float(h["score"]) + float(b)
                boosted += 1
    return boosted


def rerank_and_slice(hits: List[Dict[str, Any]], k: int) -> List[Dict[str, Any]]:
    hits.sort(key=lambda x: x["score"], reverse=True)
    hits = hits[:k]
    for i, h in enumerate(hits, start=1):
        h["rank"] = i
    return hits


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--q", required=True, help="Query text")
    parser.add_argument("--k", type=int, default=5, help="Top-K results to display")
    parser.add_argument("--candidates", type=int, default=50, help="FAISS candidates before rerank")

    # kept for CLI compatibility; actual thresholds live in confidence.py
    parser.add_argument("--min_top1", type=float, default=0.45, help="(unused) kept for compatibility")
    parser.add_argument("--min_gap", type=float, default=0.03, help="(unused) kept for compatibility")

    args = parser.parse_args()

    model = SentenceTransformer(MODEL_NAME)
    index = faiss.read_index(INDEX_PATH)
    meta = load_meta(META_PATH)

    q_text = rewrite_query(args.q)
    intent = intent_for_query(args.q)

    print("REWRITE:", q_text)
    print("INTENT:", intent)

    q_emb = model.encode([q_text], normalize_embeddings=True)
    q_emb = np.asarray(q_emb, dtype="float32")

    # IMPORTANT: retrieve a larger pool, then rerank (boosting can't help if not retrieved)
    scores, ids = index.search(q_emb, args.candidates)

    hits = build_hits(scores, ids, meta)

    # quick audit: did we even retrieve the page we want to boost?
    if intent == "planner":
        present = any("planner-stats.html" in (h.get("url") or "") for h in hits)
        print("CANDIDATE_HAS_PLANNER_STATS:", present)

    # apply boosts on candidate pool
    boosted = apply_url_boosts(hits, intent)
    if boosted:
        print(f"BOOST: boosted_hits={boosted}")

    # filter PgBouncer evidence if this is a Postgres-only query
    if should_filter_pgbouncer(args.q):
        before = len(hits)
        hits = [h for h in hits if "github.com/pgbouncer/pgbouncer/issues" not in (h.get("url") or "")]
        after = len(hits)
        if after != before:
            print(f"FILTER: removed_pgbouncer_hits={before-after}")

    # final rerank + take top-k
    hits = rerank_and_slice(hits, args.k)

    print("\nQUERY:", args.q)
    print("TOP-K:", args.k)

    for h in hits:
        print("\n---")
        print(f"#{h['rank']} score={h['score']:.4f} source={h.get('source')} chunk_id={h.get('chunk_id')}")
        print("url:", h.get("url"))
        print("preview:", h.get("preview"))

    # confidence decision on final top-k
    decision = decide_confidence(hits, query=args.q)

    print("\nDECISION")
    print("--------")
    print("confidence:", decision["confidence"])
    if decision.get("reason"):
        print("reason:", decision["reason"])
    print("top1_score:", decision.get("top1_score"))
    print("top2_score:", decision.get("top2_score"))
    print("gap:", decision.get("gap"))
    print("sources:", decision.get("sources"))


if __name__ == "__main__":
    main()