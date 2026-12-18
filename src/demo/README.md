# Demo screen

A static page that replays the recorded runs. No build step and no server code: it only fetches `data/*.json`, `demo.css` and `fonts/*` by relative path, so it works from any sub-path (for example GitHub Pages at `/buywall/src/demo/`).

Run it locally from the repo root:

    python3 -I src/demo/export.py          # rebuild data/*.json from run/ and results/ (optional)
    python3 -m http.server 8793            # then open http://127.0.0.1:8793/src/demo/?screen=split&play=1

URL parameters

| Param | Meaning |
|---|---|
| `screen=split\|results\|policy\|handoff\|reel` | which screen (`reel` plays all four in order) |
| `t=12.5` | render the exact frame at that second (no `t`: the final frame) |
| `play=1` | play in real time from `t` (default 0); `loop=1` restarts at the end |
| `clean=1` | hide PLACEHOLDER tags | 
| `noclock=1` | hide the clock |

Every frame depends only on `screen` and `t`, so stills and frame-by-frame capture are repeatable. `cover.html` renders the 1000x420 cover from the same data.
