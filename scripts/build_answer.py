import argparse
import json
from scripts.assemble_context import retrieve_hits, assemble_context
from scripts.confidence import decide_confidence
from scripts.answer_schema import make_abstain_response, make_supported_response

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", required=True)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    hits = retrieve_hits(args.q, args.k)
    decision = decide_confidence(hits, query=args.q)
    ql = args.q.lower()
    if decision["confidence"] == "low" and any(x in ql for x in ["work_mem", "shared_buffers", "max_connections", "maintenance_work_mem"]):
        hits = [h for h in hits if "postgresql.org/docs" in (h.get("url") or "")]
    

    # tighten context if low confidence (reuse your Day 7 logic)
    max_chars = 1200 if decision["confidence"] == "low" else 2500
    max_per_url = 1 if decision["confidence"] == "low" else 2

    evidence, context = assemble_context(hits, max_chars=max_chars, max_per_url=max_per_url)

    if decision["confidence"] == "low":
        resp = make_abstain_response(args.q, decision)
    else:
        # placeholder summary; LLM comes later
        summary = (
            "Draft (no LLM yet): Retrieved relevant documentation/issue context. "
            "Next step is generating a grounded answer constrained to the citations."
        )
        resp = make_supported_response(args.q, evidence, summary)

    resp["decision"] = decision
    resp["context_preview"] = context[:800]

    print(json.dumps(resp, ensure_ascii=False, indent=2))

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(resp, f, ensure_ascii=False, indent=2)
        print("\nWrote:", args.out)

if __name__ == "__main__":
    main()
