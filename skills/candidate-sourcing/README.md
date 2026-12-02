# Candidate Sourcing

**Turn a plain-language hiring brief into a screened, ranked candidate list.**

A Claude skill that sources candidates with Nimble Web Search Agents (people lookup), screens every profile against your brief, and delivers a ranked CSV with the evidence behind each candidate. Nimble's HR team uses it to source for its own open roles.

Powered by Nimble + Claude.

---

## What it does

You paste a brief, for example:

```
Need a Senior Data Engineer in Berlin, 6+ years, Spark/Databricks, fluent German,
startup background. No consultants. CSV with LinkedIn, location, companies,
summary, why pick them.
```

Claude then:

1. **Writes a criteria sheet** with must-haves, nice-to-haves, vetoes, locations and CSV columns, and flags the requirement that will be hardest to verify from a profile (for example, a language).
2. **Plans 15 to 25 short searches**, each naming one title, company group or place.
3. **Runs them in parallel** on one reusable Nimble Web Search Agent that returns structured profiles: name, LinkedIn URL, location, current role, dated experience, education, languages and skills.
4. **Merges and deduplicates** the results and calculates years in role, metro area and evidence signals.
5. **Screens every profile** against the brief and assigns a tier: Strong, Good, Possible or Weak.
6. **Delivers two CSVs**: a ranked shortlist and everyone screened.

Keep chatting to refine: "add 20 more from SF", "drop current managers", "shorten the why-pick column".

---

## Why many short searches

Nimble's people lookup is strong at "who holds title X in city Y" and "who works at company Z". Soft criteria, like a language or startup experience, are judged afterward from each profile. So the skill:

- Keeps every prompt to one line. Prompts packed with criteria push the agent toward general web search, which returns fewer people and outdated titles.
- Splits large searches. A single run often stops at its cost limit after 8 to 35 people even when asked for 50.
- Searches by signals for requirements no filter captures reliably: for a language, the companies and markets where it is used at work.

---

## Output columns

| Column | What it holds |
|---|---|
| `tier` | Strong, Good, Possible or Weak |
| `full_name` | Candidate name |
| `linkedin_url` | Profile link |
| `location`, `metro` | Location as stated, and the target metro it falls in |
| `current_title`, `current_company` | Current role |
| `role_years` | Years in the role, overlaps counted once. Reads "history not visible" when the profile has no dated history |
| `key_evidence` | Strong, Medium or None, plus the evidence for the hardest requirement |
| `relevant_employers` | Employers that matter for this brief |
| `all_employers` | Full company history |
| `general_experience` | One or two sentences on experience |
| `why_choose` | A concrete reason tied to the criteria |
| `other_info` | Caveats: undated roles, thin profile, unverified requirement |

---

## Requirements

- **Claude** (claude.ai, the Claude desktop app, or Claude Code)
- **Nimble connector**, required. In Claude, open **Settings → Connectors** and connect Nimble.
- **Code execution and file creation**, turned on under **Settings → Capabilities**. The bundled scripts merge results and build the CSV. Without code execution, Claude follows the same logic by hand, which works for up to about 150 profiles.

---

## Installation

1. Download `candidate-sourcing.skill`
2. In Claude, open **Settings → Capabilities → Skills**
3. Click **Upload skill** and select the file
4. Start a new chat and paste your brief

---

## How to use

**Start with a brief:**

```
Find me a Head of Customer Success in London, 5+ years in CS including
2+ leading a team, B2B SaaS, fluent French.
```

**Other ways to start:**

- "Build a longlist of senior account executives in Tel Aviv"
- "Find executive assistants in New York with startup experience"
- Paste a full job description and ask for candidates

Claude writes back the criteria and its search plan, then starts. Expect 15 to 30 minutes with progress updates.

---

## Limits

- Language fluency, visa status and quota attainment can't be confirmed from a profile. Claude weighs the language listed and work history and marks them "unverified".
- Some profiles return without career history. The CSV marks those instead of penalizing them.
- Nothing is sent to candidates. The skill only builds the list.

---

## File structure

```
candidate-sourcing/
├── SKILL.md
├── README.md
├── AGENT_SETUP.md
├── candidate-sourcing.skill
├── references/
│   ├── people_schema.json
│   ├── screen_brief_template.md
│   ├── config_guide.md
│   └── examples/
│       ├── enterprise_ae_israel.json
│       └── head_cs_london_french.json
└── scripts/
    ├── save_run.py
    ├── merge.py
    └── to_csv.py
```

Built with [Nimble](https://nimbleway.com) + [Claude](https://claude.ai)
