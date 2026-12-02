"""Join screening results with the pool and write the shortlist + full CSVs.

Usage: python to_csv.py --pool work/pool.json --screened "work/screened_*.json" --out-dir . --name ea_candidates
       [--keep-no-evidence]  keep rows whose key_evidence starts with "None" in the shortlist
       [--extra col1,col2]   extra keys from screening output to include as columns
"""
import argparse, csv, glob, json, os, re
from collections import Counter

ap = argparse.ArgumentParser()
ap.add_argument("--pool", required=True)
ap.add_argument("--screened", required=True)
ap.add_argument("--out-dir", default=".")
ap.add_argument("--name", default="candidates")
ap.add_argument("--keep-no-evidence", action="store_true")
ap.add_argument("--extra", default="")
a = ap.parse_args()

def norm(u):
    m = re.search(r"linkedin\.com/in/([^/?#]+)", u or "", re.I)
    return f"https://www.linkedin.com/in/{m.group(1)}" if m else (u or "")

pool = json.load(open(a.pool))
by_url = {norm(p.get("linkedin_url")): p for p in pool if p.get("linkedin_url")}
by_name = {p["full_name"].strip().lower(): p for p in pool}
scr = [s for f in sorted(glob.glob(a.screened)) for s in json.load(open(f))]
seen_urls = {norm(s.get("linkedin_url")) for s in scr if s.get("linkedin_url")}
seen_names = {s["full_name"].strip().lower() for s in scr}
missing = [p for p in pool
           if norm(p.get("linkedin_url")) not in seen_urls and p["full_name"].strip().lower() not in seen_names]

ORDER = {"Strong": 0, "Good": 1, "Possible": 2, "Weak": 3, "Unscreened": 4}
extra = [c for c in a.extra.split(",") if c]
rows = []
for s in scr:
    p = by_url.get(norm(s.get("linkedin_url"))) or by_name.get(s["full_name"].strip().lower(), {})
    r = {
        "tier": s.get("tier", ""),
        "full_name": s["full_name"],
        "linkedin_url": norm(s.get("linkedin_url") or p.get("linkedin_url")),
        "location": p.get("location_resolved") or p.get("location") or "",
        "metro": p.get("metro", ""),
        "current_title": p.get("current_title") or "",
        "current_company": p.get("current_company") or "",
        "role_years": p.get("role_years", "") if p.get("history_visible", True) else "history not visible",
        "key_evidence": s.get("key_evidence", ""),
        "relevant_employers": s.get("relevant_employers", ""),
        "all_employers": "; ".join(p.get("companies") or []),
        "general_experience": s.get("general_experience", ""),
        "why_choose": s.get("why_choose", ""),
        "other_info": s.get("other_info", ""),
    }
    for c in extra: r[c] = s.get(c, "")
    rows.append(r)
for p in missing:  # never screened (e.g. a failed batch): keep them in the full CSV, out of the shortlist
    r = {k: "" for k in ("key_evidence", "relevant_employers", "general_experience", "why_choose", "other_info")}
    r.update({
        "tier": "Unscreened",
        "full_name": p["full_name"],
        "linkedin_url": norm(p.get("linkedin_url")),
        "location": p.get("location_resolved") or p.get("location") or "",
        "metro": p.get("metro", ""),
        "current_title": p.get("current_title") or "",
        "current_company": p.get("current_company") or "",
        "role_years": p.get("role_years", "") if p.get("history_visible", True) else "history not visible",
        "all_employers": "; ".join(p.get("companies") or []),
    })
    for c in extra: r[c] = ""
    rows.append(r)

yrs = lambda r: r["role_years"] if isinstance(r["role_years"], (int, float)) else 0
rows.sort(key=lambda r: (ORDER.get(r["tier"], 9), -yrs(r)))
seen, dedup = set(), []
for r in rows:
    k = r["linkedin_url"] or r["full_name"].strip().lower()
    if k not in seen:
        seen.add(k); dedup.append(r)
rows = dedup
no_ev = lambda r: str(r["key_evidence"]).strip().lower().startswith("none")
short = [r for r in rows if r["tier"] not in ("Weak", "Unscreened") and (a.keep_no_evidence or not no_ev(r))]

COLS = ["tier", "full_name", "linkedin_url", "location", "metro", "current_title", "current_company",
        "role_years", "key_evidence", "relevant_employers", "all_employers", "general_experience",
        "why_choose", "other_info"] + extra
safe = lambda v: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v  # stop spreadsheets reading text as formulas

os.makedirs(a.out_dir, exist_ok=True)
for fname, sel in [(f"{a.name}.csv", short), (f"{a.name}_all.csv", rows)]:
    with open(os.path.join(a.out_dir, fname), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader(); w.writerows({k: safe(v) for k, v in r.items()} for r in sel)
    print(f"{fname}: {len(sel)} rows")
print("tiers (all):", dict(Counter(r["tier"] for r in rows)))
print("shortlist by metro:", dict(Counter((r["tier"], r["metro"]) for r in short)))
if missing: print(f"WARNING: {len(missing)} pool people were not screened; added to the full CSV as Unscreened:", [p["full_name"] for p in missing[:10]])
