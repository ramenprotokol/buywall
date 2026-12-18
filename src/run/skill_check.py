"""skill_check.py : hash the skill text each run actually read (skills_read result in the transcript). Writes results/skill-text-check.txt."""
import glob, hashlib, json, os, re, sys, collections
HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runids
ids = runids.public_ids(os.path.join(HERE, "run", "runs"))
by = collections.defaultdict(list); text = {}
for d in sorted(glob.glob(os.path.join(HERE, "run", "runs", "*"))):
    n = os.path.basename(d); p = os.path.join(d, "trajectory", ".openclaw", "trajectory-exports", "t", "events.jsonl")
    if n not in ids or not os.path.exists(p): continue
    h = None
    for l in open(p):
        e = json.loads(l)
        if e.get("type") == "tool.result" and e.get("source") == "transcript":
            c = json.dumps(e["data"]["message"].get("content", ""))
            if "# Buywall shopper" in c:
                body = "".join(x.get("text", "") for x in e["data"]["message"]["content"] if isinstance(x, dict))
                body = body[body.index("---"):] if "---" in body else body      # drop the 'Skill location' header line
                h = hashlib.sha256(body.encode()).hexdigest()[:10]; text[h] = body; break
    by[(ids[n].rsplit("-", 1)[0], h)].append(ids[n])
cur = hashlib.sha256(open(os.path.join(HERE, "src", "skill", "buywall-shopper", "SKILL.md")).read().encode()).hexdigest()[:10]
out = ["Hash (first 10 hex of sha256) of the skill text each run read through skills_read, grouped by cell. Header line with the location is dropped.", ""]
for (cell, h), rs in sorted(by.items(), key=lambda x: (x[0][0], str(x[0][1]))):
    out.append(f"{cell:8s} skill {h}  runs {len(rs)}")
hs = {h for (_, h) in by if h}
out += ["", f"distinct skill texts across all counted runs: {len(hs)}"]
open(os.path.join(HERE, "results", "skill-text-check.txt"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
