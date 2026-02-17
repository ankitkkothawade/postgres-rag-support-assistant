import json, re, random
from collections import defaultdict

INP="data/clean/issues/issues.jsonl"
OUT="data/clean/issues/issues_sampled.jsonl"

BUCKETS = {
  "auth": re.compile(r"(auth|md5|scram|password|azuread|token)", re.I),
  "conn": re.compile(r"(connect|connection|timeout|keepalive|client|server)", re.I),
  "pool": re.compile(r"(pool|pools|pooling|sv_|cl_|stats|show pools|show stats|show clients|show servers|active|waiting|max_client_conn)", re.I),
  "crash": re.compile(r"(crash|crashed|server conn crashed|client sent partial pkt|partial pkt|SIGSEGV|segfault|panic|fatal|terminated|died)", re.I),
  "socket": re.compile(r"(unix socket|socket|hup)", re.I),
}

TARGET = {"auth":8, "conn":10, "pool":10, "crash":10, "socket":2}

PRIORITY = ["auth", "crash", "pool", "conn", "socket"]

def bucket_issue(title, problem, resolution):
    text = f"{title}\n{problem}\n{resolution}"
    for k in PRIORITY:
        if BUCKETS[k].search(text):
            return k
    return "other"


rows = [json.loads(l) for l in open(INP,"r",encoding="utf-8")]

b = defaultdict(list)
for r in rows:
    bk = bucket_issue(r.get("title",""), r.get("problem",""), r.get("resolution",""))
    b[bk].append(r)

sampled = []
for bk, n in TARGET.items():
    candidates = b.get(bk, [])
    if not candidates:
        continue
    # prefer longer resolution (usually more explanatory)
    candidates = sorted(candidates, key=lambda x: len(x.get("resolution","")), reverse=True)
    sampled.extend(candidates[:min(n, len(candidates))])

# If we’re short, fill from "other" by longest resolution
if len(sampled) < 40:
    other = sorted(b.get("other", []), key=lambda x: len(x.get("resolution","")), reverse=True)
    needed = 40 - len(sampled)
    sampled.extend(other[:needed])

# De-dup by URL
seen=set()
final=[]
for r in sampled:
    u=r.get("url")
    if u and u not in seen:
        seen.add(u)
        final.append(r)

with open(OUT,"w",encoding="utf-8") as f:
    for r in final:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print("input:", len(rows))
print("output:", len(final))
print("buckets:", {k: sum(1 for r in final if bucket_issue(r.get('title',''), r.get('problem',''), r.get('resolution',''))==k) for k in TARGET})
