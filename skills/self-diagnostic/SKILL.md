---
name: self-diagnostic
description: Run self-diagnostics on the agent to verify skills, commands, agents, and dependencies are working. Use when troubleshooting, after configuration changes, or for regular health checks.
allowed-tools: Read, Bash, Grep, Glob, Task
category: workspace
metadata:
  version: "1.1"
  changelog:
    - "1.1: Every PASS/FAIL/INFO line now comes from the bundled scripts/diagnose.sh, not from the model; skills are read from the project and the user-level skills folder, and each skill's declared requires (env names set and non-empty, binaries on PATH) is checked without printing a value; sub-agents need name and description; quick keeps the 1.0 categories without the new requirements check; custom-tests.sh is listed, never run; the report opens with the answer and names what it did not check; the remote-installer hint is gone"
    - "1.0: Promoted to trinity-skills library (2026-08-04)"
---

# Agent Self-Diagnostic

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `self-diagnostic vX.Y — recent: <summary>`. Then proceed.

Tell the agent, read-only, whether the skills, commands, sub-agents and tools it holds can run — the answer first, and what was not checked said plainly.

## Quick Start

Run full diagnostics:
```
/self-diagnostic
```

Run specific test category:
```
/self-diagnostic skills-only
/self-diagnostic commands-only
/self-diagnostic agents-only
/self-diagnostic dependencies-only
/self-diagnostic quick
```

## Arguments

$ARGUMENTS

## Safety Principles

**CRITICAL: These diagnostics are READ-ONLY and NEVER modify data.**

- Every check is a read: list, read, `test`, `command -v`
- NO file creation, NO install, NO network or paid-service call
- NO code supplied by the agent is run (custom test files are listed, not run)
- An environment variable is checked by **name** only; its value is never printed

## How to Run

The checks are done by one bundled script, so every line is the result of a check that ran. Run it from the agent's root folder with the argument this skill was called with (`full` when there is none):

```bash
bash "<this skill's folder>/scripts/diagnose.sh" <the argument, or full>
```

`<this skill's folder>` is the folder that holds this SKILL.md. Two optional environment variables change where it looks:

- `AGENT_ROOT` — the agent's root folder (default: the current folder)
- `SKILLS_DIRS` — colon-separated skill folders to read (default: the project skills folder under the agent root, then the user-level skills folder in the home folder)

**Relay what the script prints. Never write a PASS, FAIL or INFO line yourself**, and never turn an INFO into a PASS. If the script cannot be found or does not run, say so and stop: a check that did not run is reported as not run.

---

## Diagnostic Categories

### 1. Infrastructure

- The agent's config folder, each skills folder, the commands folder and the sub-agents folder.
- A missing project skills folder is INFO when another skills folder exists; FAIL only when no skills folder exists at all.

### 2. Dependencies

- `python3` and `git`: FAIL when missing.
- `node` and `uv`: INFO when missing (optional).

### 3. Skills

For every skill in every skills folder:

- `SKILL.md` present, frontmatter present, `name` and `description` both set — else FAIL.
- A skill name found in two folders is INFO, naming both places (which copy is used depends on the runtime).
- **Declared requirements** (not run by `quick`): every name under `requires.env` must be set and non-empty, every `requires.binaries` must be on PATH; a miss is FAIL `skill '<name>' cannot run here: missing env:<NAME> binary:<bin>`. A skill with no `requires:` is INFO, not PASS.
- A `custom-tests.sh` (in `.claude/self-diagnostic/` under the agent root, or the older place inside this skill's folder) is INFO `present, not run`. Run it yourself only when a person asks, as its own step.

### 4. Commands

Every `.claude/commands/*.md` has frontmatter with a `description` — else FAIL.

### 5. Agents

Every sub-agent file has frontmatter with both `name` and `description` — else FAIL.

---

## Output Format

Present results as:

```markdown
# Agent Self-Diagnostic Report
**Answer:** HEALTHY — or — N failures. First to fix: [the script's "First to fix" line]. Skills that cannot run here: [names, or none]
**Run Date:** [current date/time]
**Agent Root:** [path]
**Not checked:** MCP servers, network reachability, and the environment of a scheduled run (this ran in this session's environment and PATH)

## Summary
| Category | Passed | Failed | Info |
|----------|--------|--------|------|
| Infrastructure | X | X | X |
| Dependencies | X | X | X |
| Skills | X | X | X |
| Commands | X | X | X |
| Agents | X | X | X |

## Detailed Results

### Infrastructure Tests
[Results...]

### Dependency Tests
[Results...]

### Skills Validation
[Results...]

### Commands Validation
[Results...]

### Agents Validation
[Results...]

## Recommendations
[Each FAIL with the fix it needs: which key or binary to provide, which frontmatter line to add. Never a command that installs or downloads.]

DIAGNOSTIC <healthy|failing> fails=<n> unmet=<n>
```

The table always holds all five categories; one the argument did not select reads `not run` in each column. The script's headings are the ones above. The last line is the script's own last line, copied as printed, so another step can read it.

---

## Argument Handling

Based on $ARGUMENTS:

- **No arguments or "full"**: Run all tests
- **"skills-only"**: Only skills validation, with declared requirements
- **"commands-only"**: Only commands validation
- **"agents-only"**: Only agents validation
- **"dependencies-only"**: Only infrastructure + dependencies
- **"quick"**: Every category as in version 1.0, without the declared-requirements check of skills

An unknown argument runs `full` and says so.

---

## Extending This Diagnostic

Checks of your own belong in the agent's own repository, not in this skill's folder (the library replaces this folder when it updates):

1. Create `.claude/self-diagnostic/custom-tests.sh` under the agent root
2. This diagnostic lists it as `INFO: custom tests present, not run`; it never runs it, so its read-only promise holds
3. Run it as a separate step when a person asks, using the same PASS/FAIL/INFO line format
