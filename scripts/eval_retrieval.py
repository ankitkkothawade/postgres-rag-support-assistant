import json, os
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

INDEX_PATH = "artifacts/index.faiss"
META_PATH = "artifacts/metadata.jsonl"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

QUESTIONS = "eval/questions.jsonl"
OUT = "eval/results.jsonl"

TOPK = 5

def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

def load_meta(path):
    meta = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            meta.append(json.loads(line))
    return meta

def main():
    os.makedirs("eval", exist_ok=True)

    model = SentenceTransformer(MODEL_NAME)
    index = faiss.read_index(INDEX_PATH)
    meta = load_meta(META_PATH)

    results = []
    for q in load_jsonl(QUESTIONS):
        q_emb = model.encode([q["query"]], normalize_embeddings=True)
        q_emb = np.asarray(q_emb, dtype="float32")

        scores, ids = index.search(q_emb, TOPK)

        hits = []
        for rank, (idx, score) in enumerate(zip(ids[0], scores[0]), start=1):
            m = meta[int(idx)]
            hits.append({
                "rank": rank,
                "score": float(score),
                "source": m.get("source"),
                "chunk_id": m.get("chunk_id"),
                "url": m.get("url"),
                "preview": m.get("preview", ""),
            })

        exp_source = q.get("expected_source")
        exp_url_sub = (q.get("expected_url_contains") or "")

        source_hit = any(h["source"] == exp_source for h in hits) if exp_source else None
        url_hit = any((h.get("url") or "").find(exp_url_sub) >= 0 for h in hits) if exp_url_sub else None

        rec = {
            "id": q["id"],
            "bucket": q["bucket"],
            "query": q["query"],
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

    # quick metrics
    total = len(results)
    src_acc = sum(1 for r in results if r["source_hit@5"]) / total
    url_acc = sum(1 for r in results if r["url_hit@5"]) / total
    print(f"Total queries: {total}")
    print(f"source_hit@5: {src_acc:.3f}")
    print(f"url_hit@5:    {url_acc:.3f}")
    print(f"Wrote: {OUT}")

if __name__ == "__main__":
    main()
