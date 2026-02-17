"""
scripts/ingest_issues.py

Ingest resolved GitHub issues from pgbouncer/pgbouncer
and extract problem + resolution pairs.
"""

import json
import os
import re
import requests
from datetime import datetime

import time

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
HEADERS = {"Accept": "application/vnd.github+json"}
if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"

print("AUTH ENABLED:", "Authorization" in HEADERS)

OWNER = "pgbouncer"
REPO = "pgbouncer"
PER_PAGE = 30
MAX_PAGES = 15  # keep it small and intentional

OUT_PATH = "data/clean/issues/issues.jsonl"

def ensure_dirs():
    os.makedirs("data/clean/issues", exist_ok=True)

def is_maintainer(comment):
    # crude but effective: maintainers often have "OWNER" or "MEMBER"
    author = comment.get("author_association", "")
    return author in {"OWNER", "MEMBER", "COLLABORATOR"}

def fetch_issues(page):
    url = f"https://api.github.com/repos/{OWNER}/{REPO}/issues"
    params = {
        "state": "closed",
        "per_page": PER_PAGE,
        "page": page,
    }
    r = requests.get(url, params=params, headers=HEADERS)
    r.raise_for_status()
    return r.json()

def fetch_comments(comments_url):
    r = requests.get(comments_url, headers=HEADERS)

    # Handle GitHub rate limiting
    if r.status_code == 403 and "rate limit" in r.text.lower():
        reset = r.headers.get("X-RateLimit-Reset")
        if reset:
            wait = max(5, int(reset) - int(time.time()) + 2)
            print(f"Rate limit hit. Sleeping {wait}s until reset...")
            time.sleep(wait)
            r = requests.get(comments_url, headers=HEADERS)

    r.raise_for_status()
    return r.json()


SUPPORT_KEYWORDS = re.compile(
    r"(auth|md5|scram|login|password|connection|connect|timeout|pool|pooler|client|server|max_client_conn|error|fail|failing|crash|segfault|hang|blocked|tls|ssl)",
    re.IGNORECASE
)

EXCLUDE_KEYWORDS = re.compile(
    r"(release|version|changelog|rename|website|documentation|packag|debian|ubuntu|apt|repo|ci|build|compile)",
    re.IGNORECASE
)

def is_support_issue(title: str, body: str) -> bool:
    text = f"{title}\n{body or ''}"
    has_support = SUPPORT_KEYWORDS.search(text) is not None
    has_exclude = EXCLUDE_KEYWORDS.search(text) is not None

    # exclude only if it's clearly NOT a support issue
    if has_exclude and not has_support:
        return False
    return has_support

def clean_text(s: str) -> str:
    if not s:
        return ""
    s = s.replace("\r\n", "\n")
    # strip obvious image markdown to reduce noise
    s = re.sub(r"!\[.*?\]\(.*?\)", " ", s)
    # collapse whitespace
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()

def main():
    ensure_dirs()
    written = 0

    with open(OUT_PATH, "w", encoding="utf-8") as out:
        for page in range(1, MAX_PAGES + 1):
            issues = fetch_issues(page)
            if not issues:
                break

            for issue in issues:
                # Skip PRs
                problem = clean_text(issue.get("body") or "")
                resolution = clean_text(best_text)

                if not problem or not resolution:
                    continue

                if not is_support_issue(issue["title"], issue.get("body") or ""):
                    continue

                if "pull_request" in issue:
                    continue

                comments = fetch_comments(issue["comments_url"])
                maintainer_comments = [c for c in comments if is_maintainer(c)]
                if not maintainer_comments:
                    continue

                # pick the longest maintainer comment as proxy for "explanation"
                best = max(maintainer_comments, key=lambda c: len((c.get("body") or "").strip()))
                best_text = (best.get("body") or "").strip()

                # skip non-answers / administrative closures
                if len(best_text) < 60:
                    continue

                # skip "close this / open a ticket elsewhere" style
                lower = best_text.lower()
                bad_phrases = [
                    "since 1.",          # release closure patterns
                    "closing this issue",
                    "close this issue",
                    "not our control",
                ]
                if any(p in lower for p in bad_phrases):
                    continue


                record = {
                    "source": "github_issues",
                    "repo": f"{OWNER}/{REPO}",
                    "issue_number": issue["number"],
                    "title": issue["title"],
                    "problem": issue["body"],
                    "resolution": best_text,
                    "labels": [l["name"] for l in issue.get("labels", [])],
                    "url": issue["html_url"],
                    "closed_at": issue["closed_at"],
                    "ingested_at": datetime.utcnow().isoformat() + "Z",
                }

                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                written += 1

    print(f"Done. Issues written: {written}")
    print(f"Output: {OUT_PATH}")

if __name__ == "__main__":
    main()
