import os, json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

CORPUS = "data/clean/corpus/corpus.jsonl"
OUT_DIR = "artifacts"
INDEX_PATH = os.path.join(OUT_DIR, "index.faiss")
META_PATH = os.path.join(OUT_DIR, "metadata.jsonl")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 64

def ensure_dirs():
    os.makedirs(OUT_DIR, exist_ok=True)

def load_corpus(path):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

def main():
    ensure_dirs()

    model = SentenceTransformer(MODEL_NAME)

    texts = []
    meta = []

    for r in load_corpus(CORPUS):
        texts.append(r["text"])
        meta.append({
            "chunk_id": r["chunk_id"],
            "source": r["source"],
            "url": r.get("url"),
            "meta": r.get("meta", {}),
            "preview": r["text"][:240].replace("\n", " "),
        })

    # Embed
    emb = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        normalize_embeddings=True,  # IMPORTANT for cosine similarity
    )

    emb = np.asarray(emb, dtype="float32")
    dim = emb.shape[1]

    # FAISS index for cosine similarity: inner product on normalized vectors
    index = faiss.IndexFlatIP(dim)
    index.add(emb)

    faiss.write_index(index, INDEX_PATH)

    with open(META_PATH, "w", encoding="utf-8") as f:
        for m in meta:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")

    print("Index built.")
    print("Vectors:", index.ntotal)
    print("Index:", INDEX_PATH)
    print("Metadata:", META_PATH)

if __name__ == "__main__":
    main()
