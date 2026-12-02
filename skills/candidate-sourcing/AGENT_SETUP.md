# Candidate Sourcing: Agent Setup

This file is for the AI agent setting up and running the skill for a user. Read it fully before starting.

## 1. Check the Nimble connector

The skill needs Nimble tools named like `nimble_agents_run`, `nimble_agents_run_result` and `nimble_agents_list`.

- **If you have them**, continue.
- **If you don't**, ask the user to connect Nimble: in Claude, open **Settings → Connectors**, find **Nimble**, click **Connect** and authorize. In Claude Code, add the Nimble MCP server with a `NIMBLE_API_KEY`. No Nimble account yet: https://online.nimbleway.com/signup

Do not test the connector with a dummy search. Step 4 of the workflow (the pilot run) verifies it.

## 2. Check code execution

The bundled scripts in `scripts/` merge runs and build the CSV. Check that you can run Python.

- **Claude app:** code execution and file creation must be on under **Settings → Capabilities**.
- **Claude Code:** Python 3 must be available in the terminal.
- **No code execution:** you can still run the skill, following the scripts' logic by hand. Tell the user this is slower and works best for up to about 150 profiles.

## 3. Install the skill

- **Claude app:** have the user download `candidate-sourcing.skill`, open **Settings → Capabilities → Skills**, click **Upload skill** and select the file.
- **Claude Code:** copy this folder to `~/.claude/skills/candidate-sourcing/` (or the project's `.claude/skills/`).

## 4. First run

Ask the user for a brief. It needs at least the role and the location. A good first brief names must-haves, vetoes and the CSV columns they want:

```
Need a Senior Data Engineer in Berlin, 6+ years, Spark/Databricks, fluent German,
startup background. No consultants. CSV with LinkedIn, location, companies,
summary, why pick them.
```

Then follow `SKILL.md` from step 1. Set expectations before searching:

- 15 to 25 searches, each taking 2 to 6 minutes, run in parallel
- 15 to 30 minutes end to end, with one-line progress updates
- Two CSVs at the end: a shortlist and everyone screened

## 5. Rules that matter

- **One line per prompt.** Each search names a title, a company group or a place, and nothing else. Long prompts push the agent into web search.
- **Keep criteria out of the agent's skill.** Create the `people-lookup` agent with the generic settings in `SKILL.md` step 2, and judge criteria during screening.
- **Poll with `nimble_agents_run_result`**, not `run_status`. Status responses resend the full draft output and flood your context.
- **Never infer language, nationality or ethnicity from a name, schooling or military service.** Name the exact evidence for every hard-to-verify requirement.
- **Never contact candidates** or send anything outside the conversation unless the user asks.

## Troubleshooting

**Runs return few people and lots of web searches**
The prompt is too wordy, or the agent's skill carries criteria. Shorten to one line and keep the agent generic.

**A run stops at 8 to 35 people**
It hit its cost limit. Split the prompt by title variant or into smaller company groups.

**Profiles come back with no career history**
Keep them; the CSV marks them "history not visible". For a top candidate, try a follow-up run that looks up their full profile by URL.

**A company prompt returns people from other countries**
The merge step drops them by metro. Mention it in the report if a seed returned nobody local.

**Large run results don't fit in the conversation**
Save them with `scripts/save_run.py --from-file <saved tool-result path>`. In claude.ai, copy the output verbatim and mark the file `hand_copied: true`.
