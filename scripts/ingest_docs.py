"""
scripts/ingest_docs.py

Minimal, runnable ingestion for PostgreSQL documentation pages.

Outputs:
- data/raw/docs/*.html
- data/clean/docs/docs_chunks.jsonl

How to run:
python scripts/ingest_docs.py --urls_file scripts/docs_urls.txt
"""

import argparse
import hashlib
import json
import os
import re
import time
from datetime import datetime
from typing import List, Dict, Tuple

import requests
from bs4 import BeautifulSoup


DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PostgresSupportCopilot/1.0; +https://github.com/yourname/yourrepo)"
}


def stable_id(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def ensure_dirs() -> None:
    os.makedirs("data/raw/docs", exist_ok=True)
    os.makedirs("data/clean/docs", exist_ok=True)
    os.makedirs("scripts", exist_ok=True)


def fetch_doc(url: str, timeout: int = 30) -> str:
    r = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.text


def clean_html(html: str) -> Tuple[str, str]:
    """
    Returns:
      - title (best-effort)
      - cleaned_text (plain text, readable)
    """
    soup = BeautifulSoup(html, "html.parser")

    # Remove common noisy elements
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # PostgreSQL docs are usually in <body>; strip nav-like elements if present
    for selector in ["nav", "header", "footer"]:
        for t in soup.select(selector):
            t.decompose()

    title = ""
    if soup.title and soup.title.get_text(strip=True):
        title = soup.title.get_text(strip=True)

    # Get text
    text = soup.get_text("\n")
        # Remove common PostgreSQL docs boilerplate/navigation phrases
    boilerplate_patterns = [
        r"Submit correction",
        r"If you see anything in the documentation.*?report a documentation issue\.",
        r"\bPrev\b|\bNext\b|\bHome\b|\bUp\b",
        r"this form\s+to report a documentation issue\.",
    ]

    for pat in boilerplate_patterns:
        text = re.sub(pat, " ", text, flags=re.IGNORECASE | re.DOTALL)

    # Remove leftover multiple spaces/newlines after boilerplate removal
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)  # collapse excessive newlines
    text = re.sub(r"[ \t]{2,}", " ", text)  # collapse whitespace
    text = text.strip()

    return title, text


def split_by_heading(text: str, min_chars: int = 400) -> List[Dict]:
    """
    Very lightweight "heading" split using heuristics.
    PostgreSQL docs often have short heading lines. We'll split on lines that look like headings:
    - short line
    - not ending with punctuation
    - surrounded by blank lines
    This is imperfect but good enough for v1.
    """
    lines = text.splitlines()
    sections = []
    current_title = "untitled"
    current_buf = []

    def flush():
        nonlocal current_buf, current_title
        body = "\n".join(current_buf).strip()
        if body:
            sections.append({"heading": current_title, "text": body})
        current_buf = []

    heading_re = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 \-:/()]{0,80}$")

    for i, line in enumerate(lines):
        l = line.strip()

        # Heuristic heading detector
        is_heading = (
            len(l) >= 3
            and len(l) <= 80
            and heading_re.match(l) is not None
            and not l.endswith((".", ":", ";", ","))
        )

        if is_heading:
            # flush previous section if it has enough content
            body = "\n".join(current_buf).strip()
            if len(body) >= min_chars:
                flush()
                current_title = l
                continue

        current_buf.append(line)

    flush()
    return sections

def save_raw_and_clean(url: str, raw_html: str, title: str, sections: List[Dict], out_jsonl: str) -> int:
    """
    Saves raw HTML and appends cleaned sections to JSONL.
    Returns number of chunks written.

    Notes:
    - Writes raw HTML to data/raw/docs/<url_id>.html
    - Appends cleaned chunks to JSONL with metadata
    - Drops obvious navigation/boilerplate fragments that pollute retrieval
    """
    url_id = stable_id(url)
    raw_path = f"data/raw/docs/{url_id}.html"
    with open(raw_path, "w", encoding="utf-8") as f:
        f.write(raw_html)

    now = datetime.utcnow().isoformat() + "Z"
    written = 0

    # Boilerplate fragments that frequently leak from docs extraction
    bad_phrases = [
        "submit correction",
        "report a documentation issue",
        "this form to report a documentation issue",
        "prev",
        "next",
        "home",
        "up",
    ]

    with open(out_jsonl, "a", encoding="utf-8") as f:
        for idx, sec in enumerate(sections):
            chunk_text = (sec.get("text") or "").strip()
            if not chunk_text:
                continue

            lowered = chunk_text.lower()

            # Drop small chunks that look like navigation/boilerplate
            if len(chunk_text) < 500 and any(p in lowered for p in bad_phrases):
                continue

            # Optional: drop chunks that are basically "empty" after cleaning
            # e.g. only a few words or mostly punctuation
            if len(re.sub(r"\W+", "", chunk_text)) < 120:  # ~120 alnum chars
                continue

            record = {
                "doc_id": url_id,
                "chunk_id": stable_id(f"{url_id}-{idx}-{sec.get('heading','')}"),
                "source": "postgresql_docs",
                "url": url,
                "page_title": title,
                "section_heading": sec.get("heading", "untitled"),
                "text": chunk_text,
                "ingested_at": now,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            written += 1

    return written


def read_urls(path: str) -> List[str]:
    with open(path, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f.readlines()]
    return [u for u in urls if u and not u.startswith("#")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--urls_file", required=True, help="Path to a newline-separated list of doc URLs.")
    parser.add_argument("--sleep", type=float, default=0.5, help="Sleep between requests to be polite.")
    parser.add_argument("--out", default="data/clean/docs/docs_chunks.jsonl", help="Output JSONL file.")
    args = parser.parse_args()

    ensure_dirs()

    urls = read_urls(args.urls_file)
    if not urls:
        raise SystemExit("No URLs found. Add doc links to scripts/docs_urls.txt")

    # Reset output file for a clean run (intentional)
    if os.path.exists(args.out):
        os.remove(args.out)

    total_chunks = 0
    for i, url in enumerate(urls, start=1):
        try:
            html = fetch_doc(url)
            title, cleaned = clean_html(html)
            sections = split_by_heading(cleaned)
            written = save_raw_and_clean(url, html, title, sections, args.out)
            total_chunks += written
            print(f"[{i}/{len(urls)}] {url} -> {written} chunks")
        except Exception as e:
            print(f"[{i}/{len(urls)}] FAILED {url}: {e}")
        time.sleep(args.sleep)

    print(f"Done. Total chunks written: {total_chunks}")
    print(f"Output: {args.out}")


if __name__ == "__main__":
    main()
