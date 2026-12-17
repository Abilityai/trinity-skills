---
name: skill-builder
description: Expert guide for creating Claude Code skills. Use when user wants to create a new skill, build a skill, design a slash command, or needs help with SKILL.md files, frontmatter, or skill structure. Also use when reviewing or improving existing skills.
category: workspace
metadata:
  version: "1.1.1"
  changelog:
    - "1.1.1: Dynamic-context examples are written with a space after the exclamation mark (! `cmd`), and the guide says why. OpenCode ran them (gh pr diff, gh pr diff --name-only) as shell commands every time this guide loaded, because it runs the syntax anywhere in a skill's text (library validator rule shell-line)"
    - "1.1: Brought to the runtime's skills page as read 2026-12-12: the copied field and substitution tables give way to a dated pointer, the two fields every skill needs and a hazard list (a bare dollar-digit rewrites shell positionals; teach the indexed or named argument form); a new step compares the skill with no skill in fresh sessions and records what it did and did not show; real requests first, a headless default that says it derived its use cases; trigger phrases in the person's own words; a note for skills bound for a shared library; product names in the examples made generic; the remaining field sections dated, the page wins"
    - "1.0: Promoted to trinity-skills library (2026-08-04)"
---

# Skill Builder - Expert Guide

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `skill-builder vX.Y — recent: <summary>`. Then proceed.

You are an expert at creating Claude Code skills. Follow this guide precisely when helping users create, review, or improve skills.

## What is a Skill?

A skill is a folder containing instructions that teach Claude how to handle specific tasks or workflows. Skills enable:
- Repeatable workflows with consistent methodology
- Domain expertise embedded in every interaction
- Automated multi-step processes
- Integration with MCP servers

## Skill Structure

```
skill-name/
├── SKILL.md           # Required - main instructions with YAML frontmatter
├── scripts/           # Optional - executable code (Python, Bash, etc.)
├── references/        # Optional - detailed documentation loaded on demand
└── assets/            # Optional - templates, fonts, icons for output
```

**CRITICAL RULES:**
- `SKILL.md` must be exactly this spelling (case-sensitive)
- Folder name must be `kebab-case` (lowercase with hyphens)
- NO `README.md` inside the skill folder
- NO spaces, underscores, or capitals in folder names

## YAML Frontmatter

**The runtime's own skills page wins.** Fields and substitutions change between releases; this skill does not copy their tables. Before you use any field beyond the two below, read the page of the runtime the skill will run on (for Claude Code: its "Skills" page). Last read for this skill: 2026-12-12.

### The two fields every skill needs

```yaml
---
name: skill-name
description: What it does. Use when [specific trigger phrases].
---
```

- `name`: kebab-case, at most 64 characters, the same as the folder name. The runtime falls back to the folder name when it is absent; write it anyway, so the skill reads the same everywhere.
- `description`: what it does and when to use it, key use case first. The runtime shortens long listing text (as read 2026-12-12: description plus `when_to_use` cut at 1,536 characters), so the first sentence must carry the decision.

Every other field (invocation control, tool lists, forks, model and effort, path activation, hooks and more) is optional. The sections and examples below show some of them as read on 2026-12-12; check each against the runtime's page before you use it, never from memory. Never invent a field.

### Security Restrictions

**FORBIDDEN in frontmatter:**
- XML angle brackets (`<` or `>`)
- Names containing "claude" or "anthropic" (reserved)

## Writing the Description Field

The description is the MOST IMPORTANT part - it determines when Claude loads the skill.

**Structure:** `[What it does] + [When to use it] + [Key capabilities]`

**Trigger phrases in the person's own words.** Use the words the person actually says for this work. When the runtime keeps a profile of the person or their business, read it for their terms. It changes the words only, never what the skill does or refuses.

### Good Descriptions

```yaml
# Specific and actionable
description: Turns exported design files into developer handoff documentation. Use when user uploads design exports, asks for "design specs", "component documentation", or "design-to-code handoff".

# Includes trigger phrases
description: Manages the team's issue-tracker workflow including sprint planning, task creation, and status tracking. Use when user mentions "sprint", "our tasks", "project planning", or asks to "create tickets".

# Clear value proposition
description: End-to-end customer onboarding workflow for a subscription business. Handles account creation, payment setup, and subscription management. Use when user says "onboard new customer", "set up subscription", or "create customer account".
```

### Bad Descriptions

```yaml
# Too vague
description: Helps with projects.

# Missing triggers
description: Creates sophisticated multi-page documentation systems.

# Too technical, no user triggers
description: Implements the Project entity model with hierarchical relationships.
```

## Arguments and Substitutions

Take the list of substitutions from the runtime's page. Three hazards hold whatever the release:

- **A bare dollar-digit is rewritten everywhere in the body**, code blocks included. Shell positionals and awk fields written that way are silently replaced by the words the skill was called with. Write shell positionals as `${1}`, awk fields as `$(2)`.
- **Teach the indexed or the named form for arguments.** As the page names them (read 2026-12-12): `$ARGUMENTS` for all arguments, `$ARGUMENTS[0]` for the first, or a name declared in the `arguments:` frontmatter list and written `$issue`. The bare-digit shorthand exists, but it is the hazard above.
- **Reference bundled files through the skill's directory variable** (named on the runtime's page), never by an absolute path from your own machine.

## Dynamic Context Injection

As read on the runtime's skills page on 2026-12-12; the page wins.

An exclamation mark written directly against a backticked command (shown below as ! `command`) runs that shell command before the skill is sent to Claude, and the command's output takes its place.

**The space after the exclamation mark in these examples is deliberate.** This guide is itself a skill, and some runtimes (OpenCode among them) run the syntax wherever it appears in a skill's text, examples and code blocks included, before the model reads it. With the space, loading this guide runs nothing. In a skill you write for Claude Code, leave the space out: the exclamation mark goes straight against the opening backtick. Leave the syntax out of a skill that must also run on OpenCode under Trinity, which refuses an OpenCode turn whose skill carries it.

```yaml
---
name: pr-summary
description: Summarize changes in a pull request
context: fork
agent: Explore
---

## Pull request context
- Diff: ! `git diff main...HEAD`
- Changed files: ! `git diff --name-only main...HEAD`

## Your task
Summarize this pull request...
```

## Invocation Control

As read on the runtime's skills page on 2026-12-12; check it before you rely on this table, the page wins.

| Frontmatter | User can invoke | Claude can invoke | When loaded |
|-------------|-----------------|-------------------|-------------|
| (default) | Yes | Yes | Description always, full skill when invoked |
| `disable-model-invocation: true` | Yes | No | Only when user invokes |
| `user-invocable: false` | No | Yes | Description always, full skill when invoked |

## Skill Categories

### Category 1: Document & Asset Creation
For consistent, high-quality output (documents, presentations, code, designs).

**Key techniques:**
- Embedded style guides and brand standards
- Template structures for consistent output
- Quality checklists before finalizing

### Category 2: Workflow Automation
For multi-step processes with consistent methodology.

**Key techniques:**
- Step-by-step workflow with validation gates
- Templates for common structures
- Iterative refinement loops

### Category 3: MCP Enhancement
For workflow guidance enhancing MCP server tool access.

**Key techniques:**
- Coordinates multiple MCP calls in sequence
- Embeds domain expertise
- Error handling for common MCP issues

## SKILL.md Content Structure

```markdown
---
name: your-skill
description: [What + When + Capabilities]
---

# Your Skill Name

## Instructions

### Step 1: [First Major Step]
Clear explanation of what happens.

Example:
\`\`\`bash
python scripts/fetch_data.py --project-id PROJECT_ID
\`\`\`
Expected output: [describe what success looks like]

### Step 2: [Next Step]
...

## Examples

### Example 1: [Common scenario]
User says: "Set up a new marketing campaign"
Actions:
1. Fetch existing campaigns via MCP
2. Create new campaign with provided parameters
Result: Campaign created with confirmation link

## Troubleshooting

### Error: [Common error message]
**Cause:** [Why it happens]
**Solution:** [How to fix]
```

## Best Practices for Instructions

### Be Specific and Actionable

**Good:**
```markdown
Run `python scripts/validate.py --input {filename}` to check data format.
If validation fails, common issues include:
- Missing required fields (add them to the CSV)
- Invalid date formats (use YYYY-MM-DD)
```

**Bad:**
```markdown
Validate the data before proceeding.
```

### Include Error Handling

```markdown
## Common Issues

### MCP Connection Failed
If you see "Connection refused":
1. Verify MCP server is running
2. Confirm API key is valid
3. Try reconnecting
```

### Use Progressive Disclosure

- Keep SKILL.md focused (under 500 lines / 5,000 words)
- Move detailed reference to `references/` folder
- Link to references: "For API details, see [reference.md](references/api-guide.md)"

## Running Skills in Subagents

As read on the runtime's skills page on 2026-12-12 (the page wins; a fork may also need a field that says whether to wait for its result).

Add `context: fork` for isolated execution:

```yaml
---
name: deep-research
description: Research a topic thoroughly
context: fork
agent: Explore
---

Research $ARGUMENTS thoroughly:
1. Find relevant files using Glob and Grep
2. Read and analyze the code
3. Summarize findings with specific file references
```

## Pre-Creation Checklist

Before creating a skill, gather:
- [ ] 2-3 concrete use cases: the person's real requests, word for word, where they exist. With nobody to ask (a scheduled or headless run), derive them from the request you were given and say in your reply that you derived them
- [ ] Tools needed (built-in or MCP)
- [ ] Trigger phrases users would say
- [ ] Step-by-step workflow
- [ ] Error scenarios and handling

## Compare With No Skill

A checklist shows the form is right. It does not show the skill helps, and a skill can make an agent do worse than no skill. Before you call a skill done:

1. Take 3 to 5 of the use cases above, the person's real requests first.
2. Run each in a **fresh session** with the skill available, and again with it turned off. Fresh matters: what you wrote while building it hides the gaps in it.
3. For each request write one line: did the skill load, and was the answer better, the same or worse than without it.
4. Write a short comparison note: the requests, runs per side, the model and runtime, `loaded n of n`, `better n of n`, and what this did **not** show (other models, other people, real data, anything you could not run).

This is evidence, not proof. Say it that way: no "proven", no promise that the skill helps, no figures from a published benchmark. If you cannot start fresh sessions where you are, say the comparison was not run, and leave it for whoever can.

If it loaded on the wrong requests or did worse, fix the description or the instructions first. Smaller and more focused usually beats longer.

## Validation Checklist

Before finalizing:
- [ ] Folder named in kebab-case
- [ ] SKILL.md exists (exact spelling)
- [ ] YAML frontmatter has `---` delimiters
- [ ] `name` field: kebab-case, no spaces/capitals
- [ ] `description` includes WHAT and WHEN
- [ ] No XML tags (`<` `>`) anywhere
- [ ] Instructions are clear and actionable
- [ ] Error handling included
- [ ] Examples provided
- [ ] No bare dollar-digit in the body
- [ ] Every field used is on the runtime's skills page
- [ ] Comparison note written, or "comparison not run" said with why

## For a Shared Library

A skill bound for a library that many agents share follows that library's own contract (its contributing guide) and must pass its validator before it is proposed. Read both first. A library usually asks for more than this file does: a category, a version and changelog, a declaration of every credential the skill reads, and a way to run from one line with nobody to answer a question.

## Troubleshooting Guide

### Skill doesn't trigger
- Description too vague - add specific trigger phrases
- Missing keywords - include terms users would say
- Test: Ask Claude "When would you use the [skill] skill?"

### Skill triggers too often
- Add negative triggers: "Do NOT use for..."
- Be more specific about scope
- Clarify with service/context names

### Instructions not followed
- Instructions too verbose - use bullet points
- Critical instructions buried - put at top with `## Important`
- Ambiguous language - be explicit with validation criteria

### Large context issues
- SKILL.md too large - move docs to `references/`
- Too many skills enabled - consider skill "packs"

## Creating the Skill

When user wants to create a skill:

1. **Gather requirements** - Use cases (real requests first), triggers in the person's words, tools needed. Ask when a person can answer; headless, derive them and say so
2. **Design the structure** - Determine if subagent, MCP, or standalone
3. **Write frontmatter** - Focus on excellent description
4. **Write instructions** - Clear, actionable, with examples
5. **Add error handling** - Common issues and solutions
6. **Create files** - Use proper directory structure
7. **Validate** - Run through the checklist, and a library's validator when it has one
8. **Compare with no skill** - Write the comparison note, or say it was not run

For detailed patterns and examples, see [references/patterns.md](references/patterns.md).
