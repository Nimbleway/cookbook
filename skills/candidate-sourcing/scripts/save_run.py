"""Save a finished Nimble Agent run's output to runs/<name>.json without retyping it.

Usage:
  python save_run.py --run-id task_run_... --name title_vp_cs --runs runs [--from-file PATH]

Where it looks for the run result (first hit wins):
  1. --from-file: a tool-result file the harness saved because the result was large
     (raw JSON, or a JSON list of {"type":"text","text": ...} blocks).
  2. Claude Code session transcripts (~/.claude/projects/**/*.jsonl, newest first): the
     result of any nimble_agents_run_status / run_result call that returned this run
     completed with its output. This covers results that came back inline.
Writes runs/<name>.json ({content, sources}) and runs/<name>_meta.json, and updates
runs/_index.json. Prints rows vs rows_returned so you can confirm nothing was lost.
If neither source has it (e.g. claude.ai without a filesystem transcript), fall back to
writing the output verbatim, as the skill describes.
"""
import argparse, glob, json, os, sys

ap = argparse.ArgumentParser()
ap.add_argument("--run-id", required=True)
ap.add_argument("--name", required=True)
ap.add_argument("--runs", default="runs")
ap.add_argument("--from-file")
ap.add_argument("--prompt", default="")
a = ap.parse_args()


def candidates_from_text(t):
    """Yield dicts parsed from a tool-result text (raw JSON or a list of text blocks)."""
    try:
        j = json.loads(t)
    except Exception:
        return
    if isinstance(j, list):
        for b in j:
            if isinstance(b, dict) and b.get("type") == "text":
                yield from candidates_from_text(b.get("text", ""))
    elif isinstance(j, dict):
        yield j


def is_done(j):
    run = j.get("run") or j
    rid = run.get("id") or j.get("id")
    out = j.get("output")
    return rid == a.run_id and isinstance(out, dict) and isinstance(out.get("content"), list)


found = None
if a.from_file:
    for j in candidates_from_text(open(a.from_file, encoding="utf-8").read()):
        if is_done(j) or (isinstance(j.get("output"), dict) and a.run_id in json.dumps(j)[:5000]):
            found = j
if not found:
    files = sorted(glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True),
                   key=os.path.getmtime, reverse=True)[:400]
    for tr in files:
        try:
            fh = open(tr, encoding="utf-8")
        except OSError:
            continue
        for line in fh:
            if a.run_id not in line or "output" not in line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            content = (d.get("message") or {}).get("content")
            for c in content if isinstance(content, list) else []:
                if not isinstance(c, dict) or c.get("type") != "tool_result":
                    continue
                parts = c.get("content")
                texts = [p.get("text", "") for p in parts if isinstance(p, dict)] if isinstance(parts, list) else [parts or ""]
                for t in texts:
                    for j in candidates_from_text(t):
                        if is_done(j):
                            found = j
        if found:
            break
if not found:
    sys.exit(f"Run {a.run_id} not found in --from-file or local transcripts. Save it verbatim by hand.")

os.makedirs(a.runs, exist_ok=True)
out = found["output"]
run = found.get("run") or {}
cov = ((run.get("outcome") or {}).get("coverage") or {})
json.dump({"content": out["content"], "sources": out.get("sources", [])},
          open(os.path.join(a.runs, f"{a.name}.json"), "w"), indent=1, ensure_ascii=False)
meta = {"name": a.name, "prompt": a.prompt or run.get("prompt", ""), "run_id": a.run_id,
        "count": len(out["content"]), "rows_returned": cov.get("rows_returned"),
        "stop_reason": (run.get("outcome") or {}).get("stop_reason"), "stats": found.get("stats"),
        "hand_copied": False}
json.dump(meta, open(os.path.join(a.runs, f"{a.name}_meta.json"), "w"), indent=1)
idx_path = os.path.join(a.runs, "_index.json")
idx = json.load(open(idx_path)) if os.path.exists(idx_path) else []
idx = [r for r in idx if r.get("name") != a.name] + [meta]
json.dump(idx, open(idx_path, "w"), indent=1)
print(f"saved {a.name}: {meta['count']} rows (run reported {meta['rows_returned']}), stop={meta['stop_reason']}, stats={meta['stats']}")
