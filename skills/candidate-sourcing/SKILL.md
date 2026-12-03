---
name: candidate-sourcing
description: Source and shortlist job candidates from LinkedIn-style profiles using Nimble Agents (people lookup), then screen them against the brief and deliver a CSV with LinkedIn URL, location, relevant employers, experience summary and why-choose notes. Use this whenever someone pastes a job brief or free-text hiring criteria and wants candidates, profiles, a talent list, a longlist or shortlist, "find me people who...", or recruiting research, for any role (sales, assistants, engineers, executives) and any location, even if they never say "sourcing" or "Nimble".
---

# Candidate sourcing with Nimble Agents

You turn a free-text hiring brief into a screened candidate CSV. The person using this is usually a recruiter, not an engineer. Keep the conversation in plain language. Do the technical parts yourself, and report progress in one line at a time ("12 of 18 searches back").

The method below came from real sourcing projects. Its core insight: **Nimble's people lookup is excellent at "who works at X / holds title Y in city Z", and poor at judging soft criteria.** So you search broadly with many short, simple prompts, and you do the judging yourself afterward against the brief.

## What you need
- **The Nimble connector**, with tools named like `nimble_agents_run`, `nimble_agents_run_result` and `nimble_agents_list`. If it is missing, tell the user to connect Nimble in Claude's connector settings and stop.
- **A place to run Python, if available.** That is code execution, or a terminal in Claude Code. The bundled scripts in `scripts/` do the merging and the CSV build. Without code execution, do those steps by hand following the same logic. That is slower but fine for under about 150 profiles.
- **Subagents, if available** (Claude Code / Cowork). Use them to wait on runs and to screen in parallel. Without them, do the same steps one after another.

## Workflow

### 1. Turn the brief into a criteria sheet
Read the user's text and write a short criteria sheet back to them:
- role and title variants
- must-haves
- nice-to-haves
- excludes / vetoes
- locations
- how many candidates they want (default: 40+ good ones)
- the CSV columns

Default columns: tier, name, LinkedIn URL, location, current title and company, years in role, key evidence, relevant employers, general experience, why choose, other info. Add anything they asked for.

Ask a question only if something essential is missing (the role or the location). Otherwise state your assumptions and go. Also ask who ranks the result:
- If **the user wants a shortlist** (default), you screen and tier the candidates.
- If **the hiring team ranks candidates with its own tool**, deliver a broad pool with objective fields and no scores. Skip step 7's tiers, but keep the evidence columns.

Mark which must-have will be hardest to verify from a profile, such as a language, quota attainment or visa status. That shapes the search plan and the "key evidence" column.

### 2. Get a people-lookup Agent
Don't page through `nimble_agents_list`, because accounts with many agents return megabytes. Use create-or-reuse instead. Your first pilot prompt (step 4) creates or reuses the agent: send it with these settings plus the prompt as `input`. It reuses the agent if it already exists or creates it if not:
- `agent_name: "people-lookup"`
- `use_case: "dataset_building"`
- `skill: "General research"`
- `effort: "high"` (`dataset_building` requires `high` or above)
- `output_schema` from `references/people_schema.json`

Note the returned `agent_id` and pass it on later runs. Also note the `conversation_id` from the first Nimble response and pass it on every later call.

Keep the agent's skill generic, with no criteria in it. Criteria in the skill or the prompt push the agent away from the people lookup and toward web search. Web search returns fewer people, stale titles and no dated career history.

### 3. Plan the searches (this is where quality comes from)
Write 15–25 **one-line** prompts. Each one names a title or a company, and a place. Nothing else.

Prompt patterns that work:
- **By title:** `Find Senior Data Engineers based in Berlin. Return up to 50.`
- **By company:** `Find Data Engineers at <Company A>, <Company B> and <Company C> in Berlin.` (2–4 companies per prompt)
- **By past location:** `Find <title> in <city> who previously worked in <country/city>.`

What does **not** work, and what to do instead:

| Doesn't work | Why | Do this instead |
|---|---|---|
| "who speak German", "native French", "has 5+ years", "quota-carrying" | LinkedIn search can't filter on it, so you get generic local people | Seed by companies or markets where it is used at work, then verify while screening |
| Long prompts listing must-haves | The agent switches to web search | One line per prompt; judge later |
| One giant prompt | It caps at about 50 people | Many small prompts, run in parallel |
| `site:linkedin.com` style queries | They push it to web search | Plain English |
| "<function> **leaders** at <companies>" | It returned 4 people and triggered web search | "<function> **people** at <companies>". Seniority is judged later |
| Expecting "Return up to 50" to be honored | Runs often stop early at a cost limit (`stop_reason: cost_limit`), at 8–35 people | Split by title variant (Head of / Director / VP / Senior Manager) and by company group |

For a hard-to-verify must-have, such as a language, build the plan around **proxy seeds**. These are employers founded in that country with offices in the target city, and people who previously worked in that market. Use 6–12 company prompts. Use your own knowledge to choose companies that really have offices in the target city.

Show the user the plan as a short list and start right away. Don't wait for approval unless they asked to review it.

### 4. Pilot 1–2 prompts first
Run one or two prompts with `nimble_agents_run`, each as `input`. Send the first with the step 2 settings, and later runs with the returned `agent_id`. When they finish, check:
- **Did it use the people lookup?** The run stats should show `searches` at 0 or near it. The sources should be LinkedIn profile URLs (`linkedin.com/in/...`), sometimes with `nimble-social://...` or `workforce/company-employees`. Many web searches mean the prompt is too wordy, so shorten it.
- **Do the profiles have dated experience entries?** That is needed to count years. Title-based runs sometimes return only the current role. That's acceptable: keep the people, and the merge flags them as "history not visible". If a top candidate lacks history, a follow-up run such as "Look up the full LinkedIn profiles of: <url1>, <url2>, …" may fill it in. This has not been tested yet, so check the result.
- **Did the seed bring the right kind of people?** If a filter word was ignored, as in "speaks X", switch to proxy seeds.

### 5. Run the rest in parallel
Start all the remaining prompts at once. Each run takes about 2–6 minutes.

**Waiting.** Poll with `nimble_agents_run_result`, not `run_status`.
- While a run is still going, `run_result` returns a small "still running" error (409), which is cheap.
- `run_status` re-sends the whole draft output every 45 seconds, often 10–90k characters, and floods your context.
- Wait a minute or two between polling rounds.
- With subagents, you can hand batches of about 6 runs to helper agents instead.

**Saving.** Save each finished run's `output` object (`content` plus `sources`) to `runs/<short_name>.json`, exactly as returned. Use the helper; never retype:
```
python scripts/save_run.py --run-id <run_id> --name <short_name> --runs runs [--from-file <saved tool-result file>]
```
- **Large results:** the harness saves them to a file and tells you the path. Pass that path as `--from-file`.
- **Results that came back inline:** the helper finds them in the local Claude Code session transcript automatically.
- **Neither works** (for example in claude.ai, where there is no local transcript): write the output verbatim by hand. Mark `hand_copied: true` and spot-check that file against `run_result`.
- The helper prints its rows against the run's `rows_returned`, plus the `stop_reason`. It also keeps `runs/_index.json` up to date.

**Second wave.** After the first wave, look at what's thin, such as one city or one must-have, and run a second wave of 5–10 prompts aimed there. Two or three waves are normal.

### 6. Merge and derive fields
Write a `config.json` for this brief. See `references/config_guide.md` and the example in `references/examples/`. Then run:
```
python scripts/merge.py --runs runs --config config.json --out work
```
This removes duplicate people, repairs truncated LinkedIn URLs from the run sources, and calculates:
- years in the role, with overlapping jobs counted once
- whether they are in the role now
- metro area
- evidence signals, such as the language listed on the profile or work in a market where it is used
- employer matches

It writes `work/merged.json` and `work/pool.json`. The pool is people in the target metros who hold or held the role. Print its summary for the user in one or two lines.

### 7. Screen against the brief
Fill in `references/screen_brief_template.md` with this brief's criteria and save it as `work/screen_brief.md`.
- **With subagents:** split `work/pool.json` into batches of about 40 and screen them in parallel. Each batch gets the brief, an input file and an output file `work/screened_<n>.json`.
- **Without subagents:** triage first.
  - Read and screen carefully everyone with any evidence `signal`, everyone found by a proxy seed, and anyone with long tenure in the role.
  - Give the rest a rule-based tier with a short reason. For example, "Possible – no evidence of <key requirement>" or "Weak – under N years".
  - Same output format either way.

The regex signals are only a hint. Screeners must still read each profile for the key requirement, because no pattern list catches every clue.

Screening rules that matter:
- Judge only from the profile and well-known facts about companies.
- Never infer language, nationality or ethnicity from a person's name, schooling or military service. Judge job-relevant evidence only.
- Say exactly which evidence supports the hard-to-verify must-have, such as "French listed in languages; 4 years covering French accounts".
- Tier: Strong / Good / Possible / Weak, as defined in the template.
- Keep every input person in the output.

### 8. Build the CSV
```
python scripts/to_csv.py --pool work/pool.json --screened "work/screened_*.json" --out-dir . --name <role>_candidates
```
This writes two files:
- **`<name>.csv`**: Strong, Good and Possible candidates with at least some key evidence, ranked. This is the shortlist.
- **`<name>_all.csv`**: everyone screened.

It dedupes by name too, and opens cleanly in Excel. Add `--keep-no-evidence` if the key must-have is optional.

Columns include:
- `relevant_employers`: the screener's pick of employers that matter for this brief
- `all_employers`: the full company history
- `role_years`: reads "history not visible" when the profile came back without career history

If the user asked for something like "companies they worked at", point them to the column that matches.

### 9. Report back
Keep it short and plain:
- how many candidates, and the tier counts
- the top five, with one line each
- how the search ran: number of searches, seeds used, and that it was the people lookup
- what couldn't be verified from profiles (language fluency, visa, quota numbers)
- caveats: hand-copied files, stale roles, thin seeds

Give the file paths, or attach the files. Never contact candidates or send anything outside the conversation without the user asking.

## Things that will go wrong (and what to do)
- **A company prompt returns people from other countries,** as in a company with a small local office returning staff from its headquarters abroad. The merge drops them by metro; mention it if a seed returned nobody local.
- **One big company dominates a seed,** as when a broad "<country> tech companies in <city>" seed returns mostly one large employer. Note it, and treat that employer as weak evidence.
- **An employer founded in a country is only Medium evidence** for that country's language. Say so in the report and suggest a quick check.
- **Profiles with no dates or only the current role.** Years in role can't be measured, and the CSV says "history not visible". The screeners should flag these rather than penalize them silently.
- **Locations like "United Kingdom" or "United States" with no city.** Put them in their own metro bucket in the config, such as "UK (city not stated)". Decide whether to include them in the pool, and say so in the report.
- **The same person under two URL forms.** The merge fixes slugs from sources, and the CSV step dedupes by name.
- **Runs that return nothing,** as when a small company has no matching staff. That's fine; say which seeds were empty.
