import json
import os
import subprocess
from pathlib import Path

INP = "eval/answer_queries.jsonl"
OUT_DIR = "artifacts/generated_answers_eval"


def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def run_json(cmd):
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    text = result.stdout.strip()

    # Try to find the first JSON object in stdout
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise RuntimeError(f"No JSON found in output:\n{text}")
    return json.loads(text[start:end+1])


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    rows = list(load_jsonl(INP))
    results = []

    for r in rows:
        out = f"{OUT_DIR}/{r['id']}.json"

        subprocess.run(
            ["python3", "-m", "scripts.generate_answer", "--q", r["query"], "--out", out],
            check=True
        )

        gen = json.loads(Path(out).read_text(encoding="utf-8"))

        verify = run_json(
            ["python3", "-m", "scripts.verify_generated_answer", "--inp", out]
        )

        got = gen.get("status")
        expected = r["expected"]

        results.append({
            "id": r["id"],
            "query": r["query"],
            "expected": expected,
            "got": got,
            "status_correct": got == expected,
            "verify_passed": bool(verify.get("passed")),
            "reason": gen.get("reason"),
        })

    total = len(results)
    status_correct = sum(1 for r in results if r["status_correct"])
    verify_passed = sum(1 for r in results if r["verify_passed"])
    actual_ok = sum(1 for r in results if r["got"] == "ok")
    actual_abstain = sum(1 for r in results if r["got"] == "abstain")
    expected_ok = sum(1 for r in results if r["expected"] == "ok")
    expected_abstain = sum(1 for r in results if r["expected"] == "abstain")

    summary = {
        "total": total,
        "expected_ok": expected_ok,
        "expected_abstain": expected_abstain,
        "actual_ok": actual_ok,
        "actual_abstain": actual_abstain,
        "correct_status_rate": round(status_correct / total, 3),
        "verified_pass_rate": round(verify_passed / total, 3),
        "results": results,
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))

    out_path = Path(OUT_DIR) / "summary.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nWrote: {out_path}")


if __name__ == "__main__":
    main()