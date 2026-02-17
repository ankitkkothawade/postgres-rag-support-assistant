import os, json, re

DOCS_IN = "data/clean/docs/docs_chunks.jsonl"
ISSUES_IN = "data/clean/issues/issues_sampled.jsonl"
OUT_DIR = "data/clean/corpus"
OUT_PATH = os.path.join(OUT_DIR, "corpus.jsonl")

def ensure_dirs():
    os.makedirs(OUT_DIR, exist_ok=True)

def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

def strip_images(s: str) -> str:
    if not s:
        return ""
    return re.sub(r"!\[.*?\]\(.*?\)", " ", s)

def main():
    ensure_dirs()
    n = 0

    with open(OUT_PATH, "w", encoding="utf-8") as out:
        # Docs
        for r in load_jsonl(DOCS_IN):
            text = (r.get("text") or "").strip()
            # Drop obvious docs navigation / release announcement noise
            noise_markers = [
                "Released!",
                "Supported Versions:",
                "Documentation →",
                "Submit correction",
            ]
            if any(m in text for m in noise_markers) and len(text) < 2000:
                continue

            if not text:
                continue
            
            if (r.get("section_heading") or "").strip().lower() in {"untitled", "home", "prev", "next", "up"}:
                continue

            meta = {
                "page_title": r.get("page_title"),
                "section_heading": r.get("section_heading"),
            }

            rec = {
                "chunk_id": r.get("chunk_id"),
                "source": "docs",
                "text": text,
                "url": r.get("url"),
                "meta": meta,
            }
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1

        # Issues
        for r in load_jsonl(ISSUES_IN):
            title = (r.get("title") or "").strip()
            problem = strip_images((r.get("problem") or "").strip())
            resolution = strip_images((r.get("resolution") or "").strip())


            # build “support ticket style” text
            text = f"Title: {title}\n\nProblem:\n{problem}\n\nResolution:\n{resolution}".strip()
            if len(text) < 200:
                continue

            meta = {
                "issue_number": r.get("issue_number"),
                "labels": r.get("labels", []),
                "title": title,
            }

            rec = {
                "chunk_id": f"issue-{r.get('issue_number')}",
                "source": "issues",
                "text": text,
                "url": r.get("url"),
                "meta": meta,
            }
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1

    print(f"Wrote corpus records: {n}")
    print(f"Output: {OUT_PATH}")

if __name__ == "__main__":
    main()
