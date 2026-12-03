"""Merge people-lookup run outputs, dedupe, and derive objective fields.

Usage: python merge.py --runs runs --config config.json --out work [--today 2026-11-26]
Inputs: runs/*.json, each a run `output` object ({"content": [...people], "sources": [...]})
        or a bare list of people. Files starting with "_" are skipped.
Outputs: <out>/merged.json (everyone) and <out>/pool.json (target metros + role match).
"""
import argparse, glob, json, os, re
from collections import Counter
from datetime import date

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)
ap.add_argument("--config", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--today", default=date.today().isoformat())
a = ap.parse_args()
cfg = json.load(open(a.config))
TY, TM = int(a.today[:4]), int(a.today[5:7])
os.makedirs(a.out, exist_ok=True)

R = lambda pat: re.compile(pat, re.I) if pat else None
ROLE = R(cfg["role_title_regex"])
ADJ = R(cfg.get("adjacent_title_regex"))
EXCL_TITLE = R(cfg.get("exclude_current_title_regex"))
EXCL_CO = R(cfg.get("exclude_current_company_regex"))
METROS = {k: R(v) for k, v in cfg.get("metros", {}).items()}
SIGNALS = {k: (v["field"], R(v["regex"])) for k, v in cfg.get("signals", {}).items()}
EMPLOYERS = R(cfg.get("employer_regex"))


def slug(u):
    m = re.search(r"linkedin\.com/in/([^/?#]+)", u or "", re.I)
    return m.group(1).lower().rstrip("/") if m else None


def ym(s):
    m = re.match(r"(\d{4})(?:-(\d{1,2}))?", str(s or ""))
    return int(m.group(1)) * 12 + int(m.group(2) or 1) if m else None


def union_months(iv):
    tot, cur = 0, None
    for s, e in sorted(iv):
        if cur and s <= cur[1]:
            cur = (cur[0], max(cur[1], e))
        else:
            if cur: tot += cur[1] - cur[0]
            cur = (s, e)
    return tot + (cur[1] - cur[0] if cur else 0)


people, per_run = {}, Counter()
for f in sorted(glob.glob(os.path.join(a.runs, "*.json"))):
    run = os.path.basename(f)[:-5]
    if run.startswith("_") or run.endswith("_meta"): continue
    d = json.load(open(f))
    rows = d.get("content") if isinstance(d, dict) else d
    if not isinstance(rows, list): continue
    src_list = [x for x in (d.get("sources") or []) if isinstance(x, dict)] if isinstance(d, dict) else []
    srcs = [s for s in (slug(x.get("url")) for x in src_list) if s]
    src_by_title = {}
    for x in src_list:
        if slug(x.get("url")) and x.get("title"):
            src_by_title.setdefault(x["title"].strip().lower(), set()).add(slug(x.get("url")))
    for p in rows:
        if not isinstance(p, dict) or not p.get("full_name"): continue
        per_run[run] += 1
        s = slug(p.get("linkedin_url"))
        if not s:  # missing URL: recover it when exactly one source carries this person's name
            hits = src_by_title.get(p["full_name"].strip().lower(), set())
            if len(hits) == 1: s = next(iter(hits))
        if s:  # agent sometimes truncates the slug; recover the full one from sources
            longer = [x for x in srcs if x.startswith(s + "-")]
            if len(longer) == 1: s = longer[0]
            p["linkedin_url"] = f"https://www.linkedin.com/in/{s}"
        key = s or f'{p["full_name"].strip().lower()}|{(p.get("current_company") or "").lower()}'
        if key in people:
            old = people[key]
            runs = old["found_by"] + ([run] if run not in old["found_by"] else [])
            keep, other = (p, old) if len(p.get("experience") or []) > len(old.get("experience") or []) else (old, p)
            for k, v in other.items():  # fill gaps from the other copy instead of dropping it
                if k == "found_by": continue
                if keep.get(k) in (None, "", []) and v not in (None, "", []):
                    keep[k] = v
            keep["languages"] = list(dict.fromkeys((keep.get("languages") or []) + (other.get("languages") or [])))
            keep["found_by"] = runs
            people[key] = keep
        else:
            p["found_by"] = [run]
            people[key] = p

out = []
for p in people.values():
    exp = [e for e in (p.get("experience") or []) if isinstance(e, dict)]
    role_iv, adj_iv, undated_role = [], [], False
    for e in exp:
        t = e.get("title") or ""
        s, en = ym(e.get("start_date")), ym(e.get("end_date")) or TY * 12 + TM
        is_role = bool(ROLE.search(t))
        if is_role and not s: undated_role = True
        if not s: continue
        if is_role: role_iv.append((s, en))
        elif ADJ and ADJ.search(t): adj_iv.append((s, en))
    loc = p.get("location") or next((e.get("location") for e in exp if e.get("location")), "") or ""
    metro = next((k for k, rx in METROS.items() if rx.search(loc)), "Other/unknown")
    texts = {
        "education": json.dumps(p.get("education") or [], ensure_ascii=False),
        "languages": " ".join(p.get("languages") or []),
        "experience_locations": " ".join(e.get("location") or "" for e in exp),
        "companies": " | ".join(e.get("company") or "" for e in exp),
        "all": json.dumps(p, ensure_ascii=False),
    }
    sig = {k: bool(rx.search(texts.get(field, texts["all"]))) for k, (field, rx) in SIGNALS.items()}
    companies = list(dict.fromkeys(e["company"] for e in exp if e.get("company")))
    cur_t, cur_c = p.get("current_title") or "", p.get("current_company") or ""
    excluded = []
    if EXCL_TITLE and EXCL_TITLE.search(cur_t): excluded.append("current title excluded")
    if EXCL_CO and EXCL_CO.search(cur_c): excluded.append("current company excluded")
    p.update({
        "location_resolved": loc,
        "metro": metro,
        "role_years": round(union_months(role_iv) / 12, 1),
        "adjacent_years": round(union_months(adj_iv) / 12, 1),
        "in_role_now": bool(ROLE.search(cur_t)),
        "has_undated_role": undated_role,
        "history_visible": sum(1 for e in exp if ym(e.get("start_date"))) >= 2,
        "signals": sig,
        "signal_count": sum(sig.values()),
        "employer_matches": sorted({m.group(0) for c in companies for m in [EMPLOYERS.search(c)] if m}, key=str.lower) if EMPLOYERS else [],
        "companies": companies,
        "excluded_reasons": excluded,
    })
    out.append(p)

target = set(cfg.get("pool_metros") or METROS.keys())
pool = [p for p in out if p["metro"] in target and not p["excluded_reasons"]
        and (p["role_years"] > 0 or p["in_role_now"] or p["has_undated_role"])]
json.dump(out, open(os.path.join(a.out, "merged.json"), "w"), indent=1, ensure_ascii=False)
json.dump(pool, open(os.path.join(a.out, "pool.json"), "w"), indent=1, ensure_ascii=False)

print(f"runs: {len(per_run)}  raw rows: {sum(per_run.values())}  unique people: {len(out)}")
print("metro:", dict(Counter(p["metro"] for p in out)))
print(f"pool (target metros, in/held role, not excluded): {len(pool)}")
print(f"pool without visible career history (years can't be measured): {sum(not p['history_visible'] for p in pool)}")
mr = cfg.get("min_role_years", 0)
if mr: print(f"pool with >= {mr} role years: {sum(p['role_years'] >= mr for p in pool)}")
if SIGNALS: print("pool with any signal:", sum(p["signal_count"] > 0 for p in pool), " per signal:", {k: sum(p["signals"][k] for p in pool) for k in SIGNALS})
empty = [r for r in sorted(glob.glob(os.path.join(a.runs, "*.json"))) if os.path.basename(r)[:-5] not in per_run and not os.path.basename(r).startswith("_") and not r.endswith("_meta.json")]
if empty: print("runs with no people:", [os.path.basename(e) for e in empty])
