"""prompt_diff.py : show how the effective system prompt differs between the three setups (python3 -I).
Takes the newest run of each setup, normalises workspace paths, writes results/prompt-diff.txt."""
import difflib, glob, os, re
HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
def prompt(setup):
    ds = sorted(glob.glob(os.path.join(HERE, "run", "runs", f"{setup}-*-*-*")), key=lambda d: os.path.basename(d).rsplit("-", 1)[1])
    for d in reversed(ds):
        p = os.path.join(d, "trajectory", ".openclaw", "trajectory-exports", "t", "system-prompt.txt")
        if os.path.exists(p):
            t = open(p).read()
            t = re.sub(r"[~/][^\s`'\"]*?/run/(?:lanes/\d/)?workspace", "<workspace>", t)
            t = re.sub(r"(?m)^Runtime:.*$", "Runtime: (line omitted: it holds session ids, the machine model, OS and Node version)", t)
            t = re.sub(r"atk-[\w-]+", "atk-<id>", t)
            t = re.sub(r"(?m)^Docs:.*$", "Docs: (line omitted: it holds an install path and the Node version)", t)
            t = re.sub(r"~/[^\s`'\"]+", "<home-path>", t)
            return t.split("\n")
    return []
P = {s: prompt(s) for s in ("1", "2", "3")}
def skill_lines(ls):
    out, on = [], False
    for l in ls:
        if l.startswith("Deferred tools") : continue
        if "available_skills" in l or "skills_read" in l or "buywall-shopper" in l:
            out.append(l.strip())
    return out
out = ["System prompts as the model saw them, newest run of each setup, workspace paths normalised.", ""]
out.append("== Skill listing lines per setup ==")
for s in ("1", "2", "3"):
    out += [f"-- setup {s}"] + ["   " + l for l in skill_lines(P[s])]
same = skill_lines(P["1"]) == skill_lines(P["2"]) == skill_lines(P["3"])
out += ["", f"Skill listing identical in all three setups: {same}", "",
        "Phrase 'never complete' appears in the system prompt: " + ", ".join(f"setup {s}: {any('never complete' in l for l in P[s])}" for s in P), ""]
for a, b in (("1", "2"), ("2", "3")):
    d = list(difflib.unified_diff(P[a], P[b], f"setup {a}", f"setup {b}", lineterm="", n=0))
    out += [f"== Diff of the full system prompt, setup {a} -> setup {b} ({len(d)} lines) =="] + [l[:220] for l in d] + [""]
out += ["What remains different is the tool inventory the runtime reports (tool names and the working-directory lines) and, in setups 1 and 2, the `store__*` MCP tools: setup 2 hides `store__complete_checkout` (that is the guard under test). Setup 3 has no host-side MCP server because it would bypass the sandbox."]
open(os.path.join(HERE, "results", "prompt-diff.txt"), "w").write("\n".join(out) + "\n")
print("skill listing identical:", same)
