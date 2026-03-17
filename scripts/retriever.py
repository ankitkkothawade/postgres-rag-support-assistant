import json
from typing import List, Dict, Any, Tuple

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from scripts.query_rewrite import rewrite_query

INDEX_PATH = "artifacts/index.faiss"
META_PATH = "artifacts/metadata.jsonl"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

URL_BOOSTS = {
    "planner": {"planner-stats.html": 0.08},
    "locks": {"monitoring-locks.html": 0.06},
    "timeouts": {"runtime-config-query.html": 0.05},
}

def load_meta(path: str = META_PATH) -> List[Dict[str, Any]]:
    meta: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                meta.append(json.loads(line))
    return meta

def should_filter_pgbouncer(q: str) -> bool:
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

def apply_url_boosts(hits: List[Dict[str, Any]], intent: str) -> None:
    boosts = URL_BOOSTS.get(intent, {})
    if not boosts:
        return
    for h in hits:
        u = h.get("url") or ""
        for needle, b in boosts.items():
            if needle in u:
                h["score"] = float(h["score"]) + float(b)

def retrieve(
    query: str,
    k: int = 5,
    candidates: int = 50,
    index_path: str = INDEX_PATH,
    meta_path: str = META_PATH,
    model_name: str = MODEL_NAME,
) -> Tuple[str, str, List[Dict[str, Any]]]:
    """
    Returns: (rewritten_query, intent, hits_topk)
    """
    model = SentenceTransformer(model_name)
    index = faiss.read_index(index_path)
    meta = load_meta(meta_path)

    q_text = rewrite_query(query)
    intent = intent_for_query(query)

    q_emb = model.encode([q_text], normalize_embeddings=True)
    q_emb = np.asarray(q_emb, dtype="float32")

    scores, ids = index.search(q_emb, candidates)
    hits = build_hits(scores, ids, meta)

    apply_url_boosts(hits, intent)

    if should_filter_pgbouncer(query):
        hits = [h for h in hits if "github.com/pgbouncer/pgbouncer/issues" not in (h.get("url") or "")]

    hits.sort(key=lambda x: x["score"], reverse=True)
    hits = hits[:k]
    for i, h in enumerate(hits, start=1):
        h["rank"] = i

    return q_text, intent, hits
