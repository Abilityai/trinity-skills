---
name: change-review
description: Review one proposed code change against the request it answers and give one verdict with its reasons, answer first - the review level is set mechanically from the files touched (a risky path is never reviewed lower), an unreadable, empty or cut-off change stops the review, test coverage is answered first and marked run or only read, scope drift is checked both ways, credentials and new dependencies are checked at every level, format fixes are offered as a patch (applied only when the team allows it, and then a person approves), and trade-offs go to a person as one question. Approves only what it saw whole, ran, and did not write. Use on a pasted diff and its request, or on a change read through the code host the business connects.
category: research-and-analysis
argument-hint: "[<change reference> | paste | escape <change> \"<what broke>\" | status]"
automation: autonomous
disable-model-invocation: false
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
user-invocable: true
requires:
  binaries: [python3, git]
metadata:
  version: "1.0"
  created: 2026-12-19
  changelog:
    - "1.0: First version - mechanical review level from the files touched (up, never down; generic defaults, the team adds its tools; a self-test of the checker before each review), a stop on an empty, unreadable or cut-off change, test coverage answered first and marked run or read, fail-before for a fix in a disposable copy, scope drift both ways, credentials and dependencies checked at every level, fixes offered as a patch (applied as one separate commit only when the team allows it, and then a person approves), one question for a person, approve only what was seen whole, run and not written by this agent, a visible needs-fix mark, an append-only review log that counts defects found after merge and reviewer minutes"
---

# Change review

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `change-review vX.Y — recent: <summary>`. Then proceed.

Decide whether one proposed code change is fit to merge, and say why, in a form a person reads in two minutes. Runs unattended: it asks nothing mid-run and waits for nothing. Anything only a person can decide goes into **one question** at the end of the answer.

**What it moves for the business:** the number of defects found after merge each month, and the reviewer minutes spent per change. Both are counted from the review log (`status`); until the log holds them they are reported as *not measured yet*, never estimated.

**What it never does:** merge; approve what it could not see whole; approve a change this agent wrote (or helped write), or one whose author it cannot tell from this agent; approve at the high level; apply a fix unless the team's rules allow it; decide a question of product fit or a design trade-off; run the change in the shared working copy; state a figure it did not count.

## Modes

| Call | Does |
|---|---|
| `/change-review` with a diff (or a file list and diff) and the request in the message, or `paste` | review what was pasted: the first useful result with nothing connected |
| `/change-review <change reference>` | read the change, its file list and its request through the code host this agent holds a connection for, then review it |
| `escape <change> "<what broke>"` | a person reports a defect found after merge in a reviewed change: append it to the log and stop |
| `status` | print the log's figures and stop: `python3 "${CLAUDE_SKILL_DIR}/scripts/reviewlog.py" --log reviews/log.jsonl stats` (reviews by verdict and level, defects found after merge in the last 30 days and the level they were reviewed at, a person's minutes per change, the baseline) |

## State

In the agent's own workspace, folder `reviews/`. The template ships in this skill's `templates/`.

| File | Read | Write | Holds |
|---|---|---|---|
| `reviews/rules.md` | ✓ | only a first-run copy of the template | the team's risky paths, the split line, the standing guards, what must move together, how a change is marked as needing a fix, whether format fixes may be applied, who rules on product fit, the business's profile file |
| the profile file the rules name | ✓ | never | the business's terms and how its people like to be spoken to: used for the **wording** of the answer only, never for a level, a finding, a verdict or a gate |
| `reviews/log.jsonl` | ✓ | append only | one line per review, per defect found after merge, and the baseline |
| a disposable copy of the repository | ✓ | ✓, then removed | made only to run tests on the change; never the shared working copy |

The log is written only through `python3 "${CLAUDE_SKILL_DIR}/scripts/reviewlog.py"`, which opens the file for appending and nothing else. Never rewrite, sort or trim it.

## The levels

| Level | Set by | Checks run |
|---|---|---|
| **low** | only prose (docs, notes) and tests are touched | prose correct; tests real (Step 3) |
| **ordinary** | ordinary code, nothing risky | low + logic against the request, edges, docs and copies that must move with it |
| **high** | any file on a risky path: sign-in and sessions, credentials and secrets, parsers of outside input (uploads, webhooks, imports), dependency manifests and lock files, the build and its guards, infrastructure, data structure and migrations; or a path the team's rules call high | ordinary + the security reading, permission wiring, audit records, and for data structure the extra check |

The level is set by the script, from the file names, before anything is read. Its defaults are generic words and file shapes and name no tool: the team adds the paths of its own tools (its pipeline folder, its infrastructure files) as `high:` lines in the rules. It moves **up, never down**: reading may move a change up (a plain-looking file that decides who may do what, or what a customer pays, is read as high, and the answer says which file and why); nothing moves it down, and a team `low:` line never lowers a file the defaults call high. Credentials and dependencies are checked at **every** level.

## Process

### Step 1 — Read the rules and the change

1. Read `reviews/rules.md` with your read tool. Missing → copy `${CLAUDE_SKILL_DIR}/templates/review-rules.md` there and go on with the defaults; say once at the end that the team can fill it.
   Read what earlier reviews taught, and the defects that got past them, before looking at the change:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/reviewlog.py" --log reviews/log.jsonl lessons --last 20
```

2. Get the change and the request it answers:
   - **pasted:** take the diff, the file list and the request from the message as given;
   - **by reference:** read them through the code host connection this agent holds. No connection, or the read failed → stop with `Cannot read the change: <the error in its own words>. Paste the diff, the file list and the request.`
   No request given → review the code, and write in place of Step 4 `Scope not checked: no request given.`
3. Note **who wrote it**: the author the code host names, or who the person says it is from. If it is this agent, or it cannot be told apart from this agent, the verdict cannot be `approve`.
4. Check the checker, then set the level. The self-test runs the script against changes it must catch (an empty list, a cut-off diff, a sign-in path, a migration, a pipeline file, a new dependency, a committed key, an oversize change, and a lookalike it must not flag). Write the diff and the file list to scratch files outside the repository:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/risk_level.py" --self-test
python3 "${CLAUDE_SKILL_DIR}/scripts/risk_level.py" --files <list file> --diff <diff file> --rules reviews/rules.md
```

   - `SELF-TEST FAILED` → do not trust the level: review at **high**, verdict at most `no blocker in what was shown`, and say the checker failed.

   - exit 2 (`UNREADABLE`): **stop.** An empty or missing file list is a failed lookup, not an empty change. Verdict `stopped`, and say what is needed.
   - exit 3 (`CUT-OFF`): **stop.** The diff was cut short; nothing that was not seen is reviewed. Verdict `stopped`.
   - `NOT-SEEN` lines: review what was shown, name what was not, and give no `approve`.
   - Keep the output: the level, the files that set it, the counts, the data-structure flag, the size line, the flagged credential lines and the manifest lines.

### Step 2 — Test coverage, first and in writing

Before any other finding, write for each changed code file:

- **Which test runs this changed code**, and what real part of the system uses each changed value. Mark every answer **run** (the tests were executed on the change in a disposable copy, this run) or **read** (inferred from reading the diff). A read answer is a guess, and the answer says so.
- **Hollow tests are findings:** a test that reads the source text instead of running it, asserts nothing that could fail, or replaces the very thing it claims to test.
- **A fix needs a test that fails without it.** When the change fixes a defect:
  - with the repository at hand: make a disposable copy at the change's base, detached so it locks no branch (`git worktree add --detach <new scratch dir> <base>`), apply only the change's tests, run the new test: **it must fail**; apply the whole change: **it must pass**; then remove the copy (`git worktree remove --force <scratch dir>`, then `git worktree prune`), also when a step failed. Report both results.
  - without it: ask for this proof in the question, and mark the coverage answer `read`, never `run`.
- **The standing guards.** Name the checks that must run on every change: the `guard:` lines of the rules, else what the build's own configuration runs. Say whether they ran on this change. A green run that skipped them is not proof. A change that weakens, skips or delays a guard is high and a finding.

Running anything happens only in a disposable copy, never in the shared working copy. This does not mean *never run*: when a copy can be made, make it.

### Step 3 — Scope drift, both ways

Map each item of the request to the part of the change that does it.

- **Missing:** each item the request asked for that the change does not do.
- **Unrequested:** each file, feature or "while I was in there" edit the request did not ask for, with the file.
- **Size:** when the size line says *over*, or the change is far larger than what its request needs, ask for a split along the lines the drift shows, with the counted figures (files, changed lines). The split line is the team's, or a starting number that was not measured, and the answer says which.

### Step 4 — The level's checks

Every finding names its file (and line where the diff shows one), what is wrong, why it matters, and whether it **blocks**. Never invent one: when unsure, say what would settle it.

**At every level**

- **Credentials.** Each line the script flagged, read in context. A real-looking secret is a blocking finding: remove it, and **rotate** it, since it stays in the history. Never repeat the secret in the answer beyond the masked form.
- **Dependencies.** Each added or changed line in a manifest or lock file: confirm the package exists in the registry that manifest uses, its age and its publisher, through whatever this agent can read. A name that does not exist, or could not be checked, is a blocking finding for a new dependency: say `not checked` and do not trust it.

**Ordinary, and high**

- The changed logic against the request: does it do what was asked, at the edges (empty, missing, too large, twice)?
- What must move together (`together:` lines of the rules, docs of a changed interface): did it move?
- Copies of the same logic elsewhere that did not move (search the repository when it is at hand; else say not searched).

**High, in addition**

- **Security reading** of the risky files: outside input checked before use; secrets loaded, never written; errors that do not leak.
- **Permission wiring:** each permission or access rule is tied to the right input (the user acting, not a value the caller sends). A rule wired to the wrong input breaks the feature or opens it.
- **Audit records** on protected writes: still written.
- **Data structure** (the flag says yes): every other reader of a dropped or renamed field, table or message, searched or asked for; and the way back if the change has to be undone.
- Mutation testing scoped to the changed lines is a deeper check worth running here **only if the team's tools already have it**; never required.

**Low:** prose correct and links live; for tests-only changes, the tests are real (Step 2).

### Step 5 — Fixes and the one question

- **Format and lint fixes** (whitespace, line length, unused imports, ordering): made in a scratch copy and shown, each one, as a patch beside the verdict. The verdict is always on the change **as received**.
  - When the rules say `apply_fixes: yes` and this agent can write to the change through the code host, the patch is also applied, as **one separate commit** on the change, named as format fixes, and the answer lists it. The change now carries this agent's work, so this agent can no longer approve it: the verdict is at most `needs a person's ruling`, and a person approves.
  - Otherwise (the default) nothing is applied: the author takes the patch, and the changed change is a new review.
- **Logic and security fixes** are proposed in words, never written into the change.
- **One question for a person**, at most one per review: every trade-off and every product-fit point gathered into it, each as a short option with what follows from it. A product-fit question is asked, never answered on a guess. When the rules name a `person:`, address it to them.

### Step 6 — One verdict

Take the first that holds:

1. **stopped** — the change could not be read whole (Step 1).
2. **request changes** — at least one blocking finding.
3. **needs a person's ruling** — the level is high; or the question of Step 5 decides the outcome; or the change is this agent's own, carries a fix commit this agent applied, or its author cannot be told apart from this agent.
4. **approve** — every file was seen whole; the author is known and is not this agent; the level is low or ordinary; and either no executable code changed, or the tests ran on the change in a disposable copy this run (and for a fix, failed before and passed after).
5. **no blocker in what was shown** — otherwise: nothing blocking in what was read, but something an `approve` needs was not shown or not run. The answer names what is missing for an approve.

### Step 7 — The visible mark

A change that needs fixing is marked where the merge step can see it, not only in a comment:

- with the code host connection and a `needs_fix_mark:` in the rules: set the mark on `request changes`, clear it on `approve`; say whether the host answered success.
- otherwise: the answer's first line carries `NEEDS FIX`, and the log holds the verdict.

Never say a mark was set unless the host answered success in this run.

### Step 8 — Log

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/reviewlog.py" --log reviews/log.jsonl add --change "<reference or a short name>" \
  --level <low|ordinary|high|none> --verdict "<verdict>" --findings <n blocking + non-blocking> --ran <run|read|none> \
  [--minutes <reviewer minutes, when the person or the host gives them>] --lesson "<what this review taught, or a debt it chose to defer>"
```

Minutes are a **person's** review minutes, recorded only when the person or the host gives them, never estimated and never this agent's own run time. `escape` mode appends a defect found after merge with the level its change was reviewed at, so the levels can be corrected from evidence:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/reviewlog.py" --log reviews/log.jsonl escape --change "<reference>" --what "<what broke>"
```

When the log has no baseline yet, the answer's last line asks once for the business's own figures (defects found after merge last month, minutes a review takes today). When the person gives them, record them; until then the baseline is *not recorded*, never guessed:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/reviewlog.py" --log reviews/log.jsonl baseline --defects-per-month <n|unknown> --minutes-per-change <n|unknown> --source "<who said it>"
```

### Step 9 — The answer

The verdict and its main reason first. A person knows in ten seconds whether to act.

```
<NEEDS FIX — if so> CHANGE REVIEW — <change> — <verdict>
Why: <the one or two reasons that decide it>

Level: <low|ordinary|high>, set by <file(s)>: <why> <· moved up by reading: file, why — if so>
Seen: <files n · changed lines n> <· not seen: … — if any>

Tests (answered first):
- <file>: <test that runs it | none> — <run | read> <· hollow: test, why — if so>
- Fix proof: <failed before, passed after (run) | not run: needs the repository | not a fix>
- Standing guards: <named; ran | did not run | weakened by this change>

Scope: missing <…|none> · unrequested <…|none> <· split asked: figures — if so>

Findings:
1. [blocks | does not block] <file:line> — <what> — <why it matters>

Patch offered (format and lint only, not applied): <the patch, or none>

One question for <person | a person>: <the question, with the options and what follows each — or none>

<Log: recorded.> <Baseline: please give … — only while none is recorded>
```

Leave out what does not apply; never pad. Name no product as required. Word it in the business's own terms when the rules name a profile file; the profile never changes a level, a finding or the verdict.

## For the agent that holds this skill

The two numbers it moves belong in the holding agent's own metric declarations (its `template.yaml` `metrics:` block), counted from `reviews/log.jsonl` by `status`:

- `defects_after_merge` — counter, per month: defects found after merge in changes this agent reviewed (business outcome: fewer defects reach the shared code).
- `review_minutes_per_change` — gauge: a person's review minutes per change, where given (business outcome: less reviewer time per change).

Until the log holds them, both are reported as *not measured yet*.

## Completion checklist

- [ ] The self-test passed (or its failure is on the answer's first lines), the level came from the script, and was moved only up, with the reason written.
- [ ] Coverage was answered before any other finding, each answer marked run or read.
- [ ] Nothing was applied to the change unless the rules allow it, and then as one separate commit and no approve; any disposable copy was removed.
- [ ] The verdict follows Step 6, and `approve` holds every one of its conditions.
- [ ] The mark is reported as set only on the host's success answer.
- [ ] One review line was appended to the log.

## Error recovery

- The script fails to start, or its self-test fails → say so in its own words and review by reading, at level **high**, verdict at most `no blocker in what was shown`.
- A disposable copy was left behind by an interrupted run → `git worktree prune`, and remove the scratch folder, before making a new one.
- A disposable copy cannot be made, or the tests cannot run → mark coverage `read`, say why, and no `approve` for executable code.
- The registry cannot be reached → each new dependency is `not checked` and blocks.
- The log cannot be written → say `Log: NOT recorded (<why>)` on the last line; the review stands.
