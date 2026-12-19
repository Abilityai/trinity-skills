---
name: lead-hygiene
description: Check a business's list of leads and hand a person short dated lists to act on - duplicates found two ways (the same address; the same company and person under another address), what only looks like a duplicate set aside with its reason (one person per event, a shared mailbox), stale leads by tier and age with the top-tier list first, and once a quarter how full each field is against the last quarter (dead fields, broken intakes). Read-only - it merges, assigns, changes and deletes nothing. Counts with a bundled script, keeps an append-only log, and opens every report with the two numbers it moves and their change since the last run. Use weekly on an export of the lead list (pasted, or read through the CRM connection the business binds), or quarterly for the field audit.
category: documents-and-data
argument-hint: "[weekly | fields | mark <ids> confirmed|namesake|not-duplicate|merged | status] (an export pasted in the message, or read through the bound CRM)"
automation: autonomous
disable-model-invocation: false
allowed-tools: Read, Write, Bash, Glob, Grep
user-invocable: true
requires:
  binaries: [python3]
metadata:
  version: "1.0"
  created: 2026-12-19
  changelog:
    - "1.0: First version - weekly duplicates two ways with set-asides first (one person per event, a shared mailbox), stale leads by tier and age (defaults 14/30/60 days, the business's own replace them), a quarterly field-fill audit (placeholders count empty, dead under 5%, a drop of 20 points on an important field is a broken intake), a watched test duplicate, lists capped with the rest counted, fill of new records against older ones where the export has a created date, an append-only log that opens every report with top-tier leads waiting and duplicate groups open and their change, flag precision over reviewed groups only, metric declarations for the holding agent, the answer in the person's words with the figures unchanged; changes nothing"
---

# Lead hygiene

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `lead-hygiene vX.Y — recent: <summary>`. Then proceed.

Keep a list of leads clean enough to sell from. Each run reads the list, counts with the bundled script, and writes short dated lists a person acts on. Runs unattended: it asks nothing mid-run and waits for nothing.

**What it moves for the business:** the number of **top-tier leads waiting past their threshold** (toward zero) and the number of **duplicate groups open** at the end of each week. Every report opens with both and their change since the last run; the first run is the baseline and says so. Two counter-numbers keep them honest: **flag precision** (groups a person confirmed, over groups a person reviewed — never over groups listed; the unreviewed count stands beside it) and, of the leads that left the stale lists, **how many by a reply or meeting against a logged touch only** (reported not measurable when the export has no activity type).

**What it never does:** merge, assign, change, suppress or delete any record (a person does, in the business's own system); quote a figure it did not count (no decay rates, no cost of bad data); estimate how many duplicates it missed; call a run clean when the test duplicate is missing.

## Modes

| Call | Does |
|---|---|
| `/lead-hygiene` or `weekly`, with an export pasted or a bound CRM | duplicates, set-asides, stale leads, test duplicate: the weekly lists |
| `fields` | the quarterly field-fill audit, from the same export (or a pasted fill table) against last quarter |
| `mark <id,id> confirmed\|namesake\|not-duplicate\|merged` | a person's verdict on one listed group, appended to the log; nothing else |
| `status` | the log's figures (runs, the two numbers, precision, last two quarters) and stop |

The first useful result needs nothing connected: a pasted export gives the weekly lists and this quarter's fill rates in one reading (on the first run, Step 2 runs `fields` on the same export too).

## State

In the agent's own workspace, folder `lead-hygiene/`:

| File | Read | Write |
|---|---|---|
| `lead-hygiene/settings.json` (from `${CLAUDE_SKILL_DIR}/templates/settings.example.json`) | yes | only when the business states a threshold, its top tier, its important fields, its test duplicate or a column name: write exactly what it said |
| `lead-hygiene/log.jsonl` | yes | append only, through the script (one line per run and per mark) |
| `lead-hygiene/<date>-weekly.md`, `lead-hygiene/<date>-fields.md` | — | the dated lists |
| `lead-hygiene/export-<date>.csv` | — | the export as read, so the run can be counted again |

The log is the only memory between runs: without it, a change since the last run, last quarter's fill rates and the precision are reported **not available**, never guessed.

## Process

### Step 1 — Read the settings and the list

1. Read `lead-hygiene/settings.json` if it exists. If the request states a threshold, a top tier, important fields, a test duplicate or a column name, write it into the settings first (the business's word replaces the default; say so in the report). Missing settings keep the defaults: top tier `A`; stale after **14** days new for top tier, **30** days new for any lead, **60** days without activity for a contacted lead. These are the method's defaults, not a finding about this business, and the report says which were used.
2. Get the list: an export pasted in the message, a file the person named, or, when the agent holds a CRM connection, the same columns read through it (id, name, company, email, event, tier, status, created, last activity, activity type, source). Save it as `lead-hygiene/export-<date>.csv`. Column names that differ are mapped in `columns` of the settings; common variants are found by the script.
3. A column the rules need and the list lacks is **named in the report, and the rules that need it are reported not run** — never an empty list that looks like a clean one.

### Step 2 — Count (the script, never by eye)

```bash
H="${CLAUDE_SKILL_DIR}/scripts/hygiene.py"
python3 "$H" selftest
python3 "$H" weekly --export lead-hygiene/export-<date>.csv --settings lead-hygiene/settings.json \
  --log lead-hygiene/log.jsonl --today <date> --md > lead-hygiene/<date>-weekly.md
```

`selftest` must print `SELFTEST-OK` before any list is trusted; if it does not, report the check broken and stop. The script applies, in this order:

1. **Set aside first, each with its reason and a count:** the same address under different people's names (a shared or role mailbox such as `info@`); one person registered for several different events (one lead per event, by design). The rules never match on a domain or a phone number, so a shared or free-mail domain and a switchboard number cannot make a group.
2. **Duplicates, two ways:** (a) the same address once spaces and case are set aside, within the same event; (b) the same company and the same person's name (spaces and case set aside) under another address, listed as *check: same person or namesake?* (the rules cannot tell a namesake at the same company; the person's mark is kept). A person with the same name at another company is not a duplicate. Overlapping groups are one group.
3. **Stale, strictly older than the threshold:** top-tier leads still new (listed first: a person decides who calls each); then any other lead still new (a person assigns or re-verifies); then contacted leads with no activity (stop sending or re-verify, never delete).
4. **The test duplicate:** a known duplicate the business keeps on purpose (settings `test_duplicate`) must be found every run. Missing, with no merge of it in the log → the report opens with **the check is broken** and the duplicate list is not to be trusted. Found → it proves the rules ran, not that nothing was missed.

Quarterly, and on the first run (the log holds no `fields` line yet) on the same export right after `weekly`, its result appended to the same answer:

```bash
python3 "$H" fields --export lead-hygiene/export-<date>.csv --settings lead-hygiene/settings.json \
  --log lead-hygiene/log.jsonl --today <date> --md > lead-hygiene/<date>-fields.md
```

Fill rate per field, a placeholder (`n/a`, `-`, `test`, `unknown`, …) counted empty. Under **5%** filled is a dead field. A drop of **20 points** or more against last quarter on a field the business calls important is a **broken intake** (the business's own threshold replaces the 20). Last quarter comes from the log, or from `--last-export <older csv>`, or from a pasted table with `--fill-table <csv>` (columns: field, this quarter, last quarter). With none of them, this audit is the baseline. Where the export has a created date, the fill rate of records created in the last 91 days is set beside the older ones: an important field that arrives 20 points emptier in new records is reported as a likely broken intake now, even with no last quarter to compare. A drop on a field nobody named important is shown, never called broken. A person decides whether a field goes.

### Step 3 — Write the answer

The dated markdown the script printed is the record and is kept as written. The answer to the person is built from it: the first lines say what to act on (a broken check, the top-tier list, or a broken intake), then the two numbers and their change, then the lists. If the agent holds a profile of the person or the business (their terms, their language, how they like to be spoken to), the answer uses their words: "prospects" for leads, their name for a tier, their language. The words change, never the figures, the row ids, the thresholds used, what is not checked, or the line that a person makes every change. Each list is capped (25 rows by default), top tier and oldest first (a duplicate group holding a top-tier lead comes first, then the group with the oldest record); the rest is a count and next week's batch. Every duplicate group carries the note that a merge may not be undoable, so take a snapshot first.

If the request asks to merge, assign, delete or clean the list, answer with the lists and one plain line: *a person does that, in the business's own system; this check changes nothing.* Record a person's verdict on a group only through `mark`.

Thresholds for deliverability (bounce or spam rates) are not part of this check. If the business pastes bounce figures and asks, quote the mailbox provider's own published limit with its source, or say it is not known.

### Step 4 — Report

If `mcp__trinity__report` is available, publish the weekly or quarterly markdown: `report_type: "lead_hygiene.weekly"` or `"lead_hygiene.fields"`, `display_hint: "markdown"`, `payload: {markdown: <the file>}`, title the first line after the heading. Skip silently when the tool is absent or refuses; never retry.

**Metrics for the agent that holds this skill.** A skill has no `template.yaml`; the agent that holds it declares the two outcome numbers in its own `metrics:` and records them after each weekly run from the script's JSON (`outcome`): `top_tier_waiting` (gauge, lower is better: top-tier leads still new past their threshold), `duplicates_open` (gauge, lower is better: duplicate groups open at the end of the week), and the counter-number `flag_precision_pct` (percentage: groups a person confirmed over groups a person reviewed). Recorded only when the platform offers `mcp__trinity__record_metrics` and the metrics are declared; otherwise the log holds them.

**Scheduling note for the agent that holds this skill:** weekly and quarterly runs start off the hour and away from other start-of-month jobs (a long run at a busy time can be refused).

## Completion checklist

- `SELFTEST-OK` printed this run.
- Every figure in the answer came from the script's output this run; nothing estimated.
- A missing column is named, with the rules it stopped.
- The test duplicate is reported found, missing (check broken) or none named.
- The two numbers lead, with their change or the word baseline.
- Nothing in the business's list was changed.

## Error recovery

| Problem | What the run does |
|---|---|
| No export and no connection | Says what to paste (the columns above) and stops |
| A date it cannot read | That row is left out of the stale lists and counted in the report |
| A log line it cannot read | Skipped and counted in the report; the comparisons use the lines it could read |
| The CRM read fails | Reports the failure in its own words and asks for an export; never answers from an old export as if it were today's |
