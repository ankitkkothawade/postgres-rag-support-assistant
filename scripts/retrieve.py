import argparse
import json
from typing import List, Dict, Any

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from scripts.confidence import decide_confidence

INDEX_PATH = "artifacts/index.faiss"
META_PATH = "artifacts/metadata.jsonl"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def load_meta(path: str) -> List[Dict[str, Any]]:
    meta: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                meta.append(json.loads(line))
    return meta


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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--q", required=True, help="Query text")
    parser.add_argument("--k", type=int, default=5, help="Top-K results")

    # Day 6: confidence thresholds
    parser.add_argument("--min_top1", type=float, default=0.45, help="Min top1 score to proceed")
    parser.add_argument("--min_gap", type=float, default=0.03, help="Min (top1-top2) score gap to proceed")

    args = parser.parse_args()

    model = SentenceTransformer(MODEL_NAME)
    index = faiss.read_index(INDEX_PATH)
    meta = load_meta(META_PATH)

    q_emb = model.encode([args.q], normalize_embeddings=True)
    q_emb = np.asarray(q_emb, dtype="float32")

    scores, ids = index.search(q_emb, args.k)
    hits = build_hits(scores, ids, meta)

    print("\nQUERY:", args.q)
    print("TOP-K:", args.k)

    for h in hits:
        print("\n---")
        print(f"#{h['rank']} score={h['score']:.4f} source={h.get('source')} chunk_id={h.get('chunk_id')}")
        print("url:", h.get("url"))
        print("preview:", h.get("preview"))

    # Confidence decision (inside main, after hits exists)
    decision = decide_confidence(hits, query=args.q)

    print("\nDECISION")
    print("--------")
    print("confidence:", decision["confidence"])
    if decision["reason"]:
        print("reason:", decision["reason"])
    print("top1_score:", decision["top1_score"])
    print("top2_score:", decision["top2_score"])
    print("gap:", decision["gap"])
    print("sources:", decision["sources"])


if __name__ == "__main__":
    main()
