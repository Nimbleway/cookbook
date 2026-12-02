# config.json for scripts/merge.py

One small JSON file per brief. All patterns are case-insensitive Python regular expressions. Keep them broad: the merge aims for recall, and screening handles precision.

| Key | Required | What it does |
|---|---|---|
| `role_title_regex` | yes | Titles that count as "in the role". Years in role are counted from dated roles matching this. |
| `adjacent_title_regex` | no | Related titles counted separately as `adjacent_years`, such as Office Manager or Chief of Staff for an EA. |
| `exclude_current_title_regex` | no | Current titles that remove someone from the pool, such as SDR, Customer Success or Sales Engineer. |
| `exclude_current_company_regex` | no | Current employers to exclude, such as the hiring company itself. |
| `metros` | yes | Map of metro name to location regex. The first match wins. People in no metro are marked "Other/unknown". |
| `pool_metros` | no | Which metros go into `pool.json`. Defaults to all of them. |
| `min_role_years` | no | Only used in the printed summary. |
| `signals` | no | Named evidence checks: `{"name": {"field": ..., "regex": ...}}`. The field is one of `education`, `languages`, `experience_locations`, `companies` or `all`. |
| `employer_regex` | no | Employers worth calling out, such as target companies or a country's tech companies. Matches go to `employer_matches`. |

Tips:
- Role titles: cover every variant and common typos, because years in role depend on it. For Customer Success, that means `customer success|\bsuccess (manager|director|lead)|client success|customer experience|sucess`. Compare against a few profiles from the first runs and widen the pattern if real roles are missed.
- Metros: list each target city's suburbs. Put locations that name only the country ("United Kingdom", "United States") in a separate bucket, so they aren't silently lumped into the target city.
- For a language requirement, add signals for:
  - the language listed (`languages`)
  - profile text stating fluency or covering that market, such as "fluent French" or "French accounts" (`all`)
  - work in that country or in regions that speak the language: for French, that includes Quebec, Belgium, Switzerland and Luxembourg (`experience_locations`)
- Watch for short company names that cause false positives, like "Island" or "Via". Use `\b` word boundaries and accept that screening will catch the rest.
- See `examples/` for two real configs (Enterprise AE in Israel with target employers, Head of CS with French in London).
