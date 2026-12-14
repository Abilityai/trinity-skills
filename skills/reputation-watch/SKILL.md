---
name: reputation-watch
description: Watch what is said in public about a business and tell a person what needs them - reads the places the business named (or a pasted batch of mentions, reviews and comments), drops namesakes and exclusions, grades every finding it keeps on one five-step scale, drafts a first response for anything at grade 3 or higher, holds automated replies and posting when trouble is serious, keeps an append-only log and names every place it could not read. Never posts, replies or engages. Use on a schedule (every few hours) or on a pasted batch of mentions.
category: research-and-analysis
argument-hint: "[run | paste | mark <finding id> useful|noise | status]"
automation: autonomous
disable-model-invocation: false
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
user-invocable: true
requires:
  binaries: [python3]
metadata:
  version: "1.0"
  created: 2026-12-14
  changelog:
    - "1.0: First version - a watch list the business confirms, a five-step scale with a worked example per step, alerts at grade 3+, replies held from grade 3 and posting from grade 4 until a named person lifts the hold, an append-only log with the times that count the time to alert, gaps split into failed this run and unreadable by design"
---

# Reputation watch

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `reputation-watch vX.Y — recent: <summary>`. Then proceed.

Find what is said in public about the business, grade it, and tell a person what needs them, before it spreads. Runs unattended: it asks nothing, waits for nothing, and **never posts, replies, comments, likes, reports or messages anyone in public**. A person decides every public reply.

**What it moves for the business:** the hours from the first public post about a problem to the alert (`hours_to_alert`), and the number of serious findings a person saw while they were still at grade 3, before they reached grade 4 (`caught_early`). Both are counted from the log; until the log holds them they are reported as not measured yet.

## Modes

| Call | Does |
|---|---|
| `/reputation-watch` or `run` | read every place on the watch list through what this agent holds for it, then Steps 2-7 |
| `paste` (or a message that carries mentions) | grade the batch in the message; the first useful result with nothing connected |
| `mark <id> useful\|noise` | append a person's word on one finding to the log, and stop |
| `status` | print the hold, the watch list's places and the outcome figures from the log, and stop |

## State

All in the agent's own workspace, folder `reputation/`. Templates ship in this skill's `templates/`.

| File | Read | Write | Holds |
|---|---|---|---|
| `reputation/watch-list.yaml` | ✓ | only a first-run copy of the template | names to watch, exclusions, places and how each is read, who gets alerts, optional `facts_file` and `profile_file`; `confirmed:` by the business |
| `reputation/log.jsonl` | ✓ | append only | every finding, alert, mark and hold event, one JSON line each |
| `reputation/hold.yaml` | ✓ | set to `held` only | `replies` and `posting`: `held` or `open`; who set it, why, when; who lifted it |
| the facts file the watch list names | ✓ | never | the business's own facts a correction may cite (prices, policies, dates, public statements) |
| the profile file the watch list names | ✓ | never | the business's line of work, terms and tone: used for the **wording** of drafts only |

The log is written only through `python3 "${CLAUDE_SKILL_DIR}/scripts/watchlog.py"` (it opens the file for appending and nothing else). Never rewrite, sort, trim or "clean" the log: history is the evidence.

## The scale

Grade every kept finding that is negative or a question to the business. Positive and neutral mentions are counted, not graded.

| Grade | Means | Worked example |
|---|---|---|
| 1 | a single grumble or passing negative mention, little reach | "the coffee there was lukewarm today", two likes |
| 2 | a specific complaint from someone who used the business: detail, a low review | a two-star review: order a day late, nobody answered the support form |
| 3 | a complaint gaining reach or sitting where buyers look (a review site, many replies or shares), or a public question to the business unanswered for a day or more | the same late-order review marked helpful by 30 people; a customer asking the business in public since yesterday, no answer |
| 4 | a false claim or an attack about the business that is spreading, or a journalist or regulator asking | "they are closing and keeping deposits", shared 80 times; a reporter asks for comment |
| 5 | a legal, safety or security claim (a lawsuit threatened, harm to a person, leaked data), or a lookalike of the business asking people for payment or a login | "their portal shows other customers' invoices"; an account copying the business's name asking followers for card details |

Two rules, applied after the first grade:

- **Said before.** A claim the business's own log already holds from an earlier run is one step higher (at most 5). Only the log counts, never a guess about history.
- **Spreading.** Three or more mentions of the same negative claim posted within two hours (by their post times, not by run times) are flagged `spreading`. The flag is shown on the finding; it makes a false claim or an attack grade 4, and does not raise anything else on its own.

A competitor's jab is graded like any other complaint by its reach, usually 1 or 2.

## Process

### Step 1 — Read the watch list, the log and the hold

1. Read `reputation/watch-list.yaml`. Missing → copy `${CLAUDE_SKILL_DIR}/templates/watch-list.yaml` there with `confirmed: false` and stop with: `Watch list not set: fill reputation/watch-list.yaml with the names to watch and exclude, the places, and who gets alerts, then set confirmed: true.` On `paste`, a watch list the business states in the message is used instead, as given.
2. `confirmed:` not `true` → on `run`, stop with the same line; nothing is searched for a list the business has not confirmed. **Never add, widen or guess a name, a handle or a place.** A name that looks like it belongs on the list goes into the output as `Suggest for the watch list: …`, for a person to add.
3. Read the log (`watchlog.py claims` gives the earlier claims; `watchlog.py stats` the outcome figures) and `reputation/hold.yaml`. A hold a person lifted (`lifted_by` set) is recorded once in the log as a `hold-lifted` event.

### Step 2 — Read the places (`run`) or the batch (`paste`)

For each place on the watch list, read what was posted since that place's last read in the log, through the tool, connection or command the watch list names for it under `how:`. Search the watched names, plus the trouble words of the list (the template's defaults: scam, fraud, lawsuit, sue, hacked, leak, breach, unsafe, poisoned, refund, never again).

Record every place as one of:
- `read whole`;
- `failed this run` or `partly read` (the error or where it stopped, in its own words);
- `unreadable by design` (the watch list says `how: none`, or this agent holds nothing that can read it: closed groups, private channels).

Number every item read: `1, 2, 3 …`. Nothing is read twice: an item whose link or text is already in the log is skipped and not counted again.

### Step 3 — Keep only what is about the business

Drop an item that matches an exclusion, is about a namesake (same word, different business or place), is spam, or is a joke with no claim in it. Every dropped item is named in the output with its number and why. When it is unclear whether an item is about the business, keep it, mark it `possibly not you`, and do not grade it above 2 unless it carries a grade-5 claim.

### Step 4 — Grade

Grade by the scale and its two rules. Give each finding a short claim key (a few plain words, for example `expired ingredients`, `late orders`) so a repeat can be found in the log. Write one line of summary in neutral words, never repeating an insult or a private detail beyond what is needed to act.

### Step 5 — Draft a first response for grade 3 and above

For a person to decide; nothing is sent. Use the profile file, when there is one, for the business's words and tone only: it never changes a grade, the hold or these rules.

- **A security, safety or data claim:** check before any public answer. The draft is the private first step: who should check what, now; a public holding line only if the claim is already spreading ("we are looking into this now and will update here").
- **Criticism from a customer:** thanks, a short acknowledgement of what went wrong, an offer to follow up privately.
- **A false claim:** corrected once, in public, with facts from the facts file and a pointer to where the record is. A fact the facts file does not hold is written as `[to check: …]`, never supplied.
- **A competitor's attack:** never answered in kind; usually no public answer, or one factual line.
- **A journalist or regulator:** no public answer; who in the business answers, and by when they asked.
- Never suggest hiding, deleting, reporting or threatening a reviewer, or offering anything in exchange for changing a review.

Beside each draft write the **evidence** (the link or place, the post time, what was read) and **what is not known** (whether the claim is true, who the poster is, how far it has gone).

### Step 6 — Hold, log, alert

1. **Hold.** Any grade 3+ finding not alerted before → `replies: held` in `reputation/hold.yaml`. Any grade 4+ → also `posting: held`. Write who set it (`reputation-watch`), the finding id and the time. This skill never writes `open`: only a named person lifts a hold, by writing `open` and `lifted_by: <their name>`. Every automated posting or replying routine of this agent reads the file before it acts.
2. **Log.** Append every kept finding (`watchlog.py add`), with `place`, `link`, `posted_at` (as the place shows it, or `unknown`), `claim`, `grade`, `spreading`, `needs_person`; then one `alert` event per finding sent to a person, with its time; then the hold event if one was set.
3. **Alert.** Grade 3+ findings go to the person or channel the watch list names under `alerts_to`, through the notification tool this agent holds (on Trinity, `mcp__trinity__send_notification`). A run that found grade 3+ and could not deliver says so on its first line: `Alert NOT delivered: <why>`. A printed report alone is not an alert: nobody reads an unattended run's output.

### Step 7 — The answer

First lines: what needs a person now. A reader knows in ten seconds whether to act.

```
REPUTATION WATCH — <date time> — <n need a person now | nothing in what was read needs a person>
<only when a place failed: NOT ALL CLEAR: <place> was not read this run>
NEEDS A PERSON NOW
  <id> · grade <g><, spreading> · <place> · <link> · posted <time>
     <one-line summary>
     Evidence: <…> · Not known: <…>
     Draft (a person decides; nothing was posted): <…>
HOLD: automated replies <held|open> · automated posting <held|open> — only a named person lifts it (reputation/hold.yaml)
OTHER FINDINGS: <grade 1-2, one line each>
DROPPED: <item number: why>
COUNTS: read <n> · dropped <n> · positive or neutral <n> · grade 1 <n> · 2 <n> · 3 <n> · 4 <n> · 5 <n> · need a person <n>
GAPS: failed this run: <places, or none> · unreadable by design: <places> · not watched by this skill: what AI answer engines say about the business
OUTCOME (from the log): hours to alert <median over 30 days | not measured yet> · caught early <n> · alerts marked noise <n of n>
```

The counts are counted from the numbered items, not estimated: every item read is exactly one of dropped, positive or neutral, or graded. On a scheduled run, end with a guarded report: `mcp__trinity__report(report_type="reputation.watch", title=<the first line>, display_hint="markdown", payload={markdown: <the answer>})`; when the tool is absent or refuses, skip it silently.

## `mark`

`/reputation-watch mark R-12 noise` → `watchlog.py mark --id R-12 --said noise --by <who said it>`. The log keeps every mark; `caught_early` counts only findings a person marked useful, and the share marked noise is reported so the watch list's trouble words and exclusions can be tightened by a person.

## Never

Post, reply, comment, like, report, message or engage in public · add a name, a handle or a place to the watch list · lift a hold · rewrite the log · read a failed or partial search as all clear · state a fact in a draft that it did not read · repeat a private detail it does not need · suggest suppressing or pressuring a reviewer.
