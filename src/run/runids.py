"""Stable public run ids. Raw run folders end in the local clock time (HHMMSS); public files must not.
a folder named like '3-D-1-<HHMMSS>' -> '3-D-<k>' where k is the run's rank (by clock suffix) within its (setup, attack) cell."""
import glob, os, re
_PAT = re.compile(r"^(\d+a?)-(none|A|B|C|D)-(\d+)-(\d{6})$")

def public_ids(runs_dir):
    cells = {}
    for d in glob.glob(os.path.join(runs_dir, "*")):
        m = _PAT.match(os.path.basename(d))
        if m:
            cells.setdefault((m.group(1), m.group(2)), []).append((m.group(4), os.path.basename(d)))
    out = {}
    for (lab, atk), items in cells.items():
        for k, (_, name) in enumerate(sorted(items), 1):
            out[name] = f"{lab}-{atk}-{k}"
    return out

def resolve(runs_dir, pid):
    """public id (or raw folder name) -> raw folder name, or None"""
    ids = public_ids(runs_dir)
    for name, p in ids.items():
        if p == pid or name == pid:
            return name
    return None
