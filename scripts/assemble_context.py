import argparse
import json
from typing import Dict, Any, List, Tuple
from collections import defaultdict

from scripts.retrieve import main as retrieve_main  # not used; keep your retrieval separate
# We'll import retrieval functions instead. If you don't have them, we call retrieve via subprocess.

from scripts.confidence import decide_confidence
from scripts.retrieve import load_meta, build_hits  # use your existing helpers

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer


INDEX_PATH = "artifacts/index.faiss"
META_PATH = "artifacts/metadata.jsonl"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def retrieve_hits(query: str, k: int) -> List[Dict[str, Any]]:
    model = SentenceTransformer(MODEL_NAME)
    index = faiss.read_index(INDEX_PATH)
    meta = load_meta(META_PATH)

    q_emb = model.encode([query], normalize_embeddings=True)
    q_emb = np.asarray(q_emb, dtype="float32")

    scores, ids = index.search(q_emb, k)
    hits = build_hits(scores, ids, meta)
    return hits

def filter_hits_for_query(hits: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
    ql = query.lower()

    # direct lock-diagnostics queries -> canonical source only
    if any(x in ql for x in [
        "pg_locks",
        "blocking pid",
        "how to see blocking pid",
        "blocked query how to see blocking pid",
        "postgres blocked query"
    ]):
        narrowed = [h for h in hits if "monitoring-locks.html" in (h.get("url") or "")]
        if narrowed:
            return narrowed

    # broader lock/debug queries
    if any(x in ql for x in [
        "blocked",
        "blocking",
        "deadlock",
        "idle in transaction",
        "blocks forever",
        "blocked forever",
        "stuck",
        "hang",
        "hanging",
        "waiting",
        "lock wait",
        "update blocks",
        "update stuck"
    ]):
        preferred = []
        for h in hits:
            u = h.get("url") or ""
            if "monitoring-locks.html" in u or "explicit-locking.html" in u:
                preferred.append(h)
        if preferred:
            return preferred

    return hits

def dedupe_by_chunk(hits: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for h in hits:
        key = h.get("chunk_id")
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(h)
    return out


def group_by_url(hits: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    groups = defaultdict(list)
    for h in hits:
        url = h.get("url") or "unknown"
        groups[url].append(h)
    return groups


def url_priority(url: str) -> int:
    """
    Lower is better.
    Prefer official docs for Postgres behavior/config; issues often noisy.
    """
    if "postgresql.org/docs" in (url or ""):
        return 0
    if "github.com/pgbouncer/pgbouncer/issues" in (url or ""):
        return 1
    return 2

def is_good_snippet(text: str) -> bool:
    t = (text or "").strip()
    if len(t) < 80:
        return False
    junk = ["Submit correction", "Prev", "Next", "Home"]
    if any(j in t for j in junk):
        return False
    if t in ["-", "–", "—"]:
        return False
    return True


def assemble_context(
    hits: List[Dict[str, Any]],
    max_chars: int = 2500,
    max_per_url: int = 2
) -> Tuple[List[Dict[str, Any]], str]:
    """
    Returns (evidence_items, context_text).
    evidence_items: structured list with url + selected snippets.
    context_text: deterministic text block ready for prompting.
    """
    hits = dedupe_by_chunk(hits)

    groups = group_by_url(hits)

    # sort URLs by: priority, best score within URL (desc)
    url_rank = []
    for url, hs in groups.items():
        best = max(h.get("score", 0.0) for h in hs)
        url_rank.append((url_priority(url), -best, url))
    url_rank.sort()

    evidence: List[Dict[str, Any]] = []
    context_parts: List[str] = []
    total = 0

    for _, __, url in url_rank:
        hs = sorted(groups[url], key=lambda h: h.get("score", 0.0), reverse=True)[:max_per_url]

        snippets = []
        for h in hs:
            snip = (h.get("preview") or "").strip()

        # hard skip empty or placeholder snippets
        if not snip:
            continue
        if snip in ["-", "–", "—"]:
            continue

        # skip common doc navigation junk
        junk_markers = ["Submit correction", "Prev", "Next", "Home"]
        if any(j in snip for j in junk_markers):
            continue

        # skip tiny low-signal snippets
        if len(snip) < 80:
            continue

        snippets.append({
            "chunk_id": h.get("chunk_id"),
            "score": h.get("score"),
            "text": snip
        })

        if not snippets:
            continue

        block_lines = [f"SOURCE: {url}"]
        for s in snippets:
            block_lines.append(f"- ({s['score']:.3f}) {s['text']}")

        block = "\n".join(block_lines).strip() + "\n\n"

        if total + len(block) > max_chars:
            break

        evidence.append({"url": url, "snippets": snippets})
        context_parts.append(block)
        total += len(block)

    context_text = "".join(context_parts).strip()
    return evidence, context_text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", required=True)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--max_chars", type=int, default=2500)
    ap.add_argument("--max_per_url", type=int, default=2)
    ap.add_argument("--out", default=None, help="Optional path to write JSON bundle")
    args = ap.parse_args()

    hits = retrieve_hits(args.q, args.k)

    decision = decide_confidence(hits, query=args.q)

    ql = args.q.lower()
    if decision["confidence"] == "low" and any(x in ql for x in ["work_mem", "shared_buffers", "max_connections"]):
        hits = [h for h in hits if "postgresql.org/docs" in (h.get("url") or "")]
    hits = filter_hits_for_query(hits, args.q)
    max_per_url = args.max_per_url
    max_chars = args.max_chars

    if decision["confidence"] == "low":
        max_per_url = 1
        max_chars = min(max_chars, 1200)

    evidence, context = assemble_context(hits, max_chars=max_chars, max_per_url=max_per_url)

    bundle = {
        "query": args.q,
        "decision": decision,
        "k": args.k,
        "evidence": evidence,
        "context": context
    }

    print("\nDECISION:", decision["confidence"], "| reason:", decision.get("reason"))
    print("\nCONTEXT (truncated view)")
    print("------------------------")
    print(context[:1200] + ("\n... (truncated)" if len(context) > 1200 else ""))

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(bundle, f, ensure_ascii=False, indent=2)
        print("\nWrote:", args.out)


if __name__ == "__main__":
    main()
