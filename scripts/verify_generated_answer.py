import argparse
import json
import re
from pathlib import Path

URL_RE = re.compile(r"https?://\S+")

def extract_urls(text: str):
    return URL_RE.findall(text or "")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", required=True)
    args = ap.parse_args()

    row = json.loads(Path(args.inp).read_text(encoding="utf-8"))

    failures = []
    status = row.get("status")
    citations = row.get("citations") or []
    raw = row.get("raw_llm_answer") or ""
    answer = row.get("answer") or ""

    if status == "abstain":
        if not row.get("reason"):
            failures.append("abstain_missing_reason")
        if len(citations) == 0:
            failures.append("abstain_missing_citations")

    elif status == "ok":
        if len(citations) == 0:
            failures.append("ok_missing_citations")
        if row.get("evidence_count", 0) <= 0:
            failures.append("ok_zero_evidence")

        cited_in_text = extract_urls(raw) + extract_urls(answer)
        unknown = [u for u in cited_in_text if u not in citations]
        if unknown:
            failures.append("unknown_citations_in_answer")

    print(json.dumps({
        "input": args.inp,
        "status": status,
        "passed": len(failures) == 0,
        "failures": failures
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()