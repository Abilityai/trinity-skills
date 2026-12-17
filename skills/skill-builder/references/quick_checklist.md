# Skill Creation Quick Checklist

## Before You Start
- [ ] Identified 2-3 concrete use cases
- [ ] Tools identified (built-in or MCP)
- [ ] Reviewed example skills
- [ ] Planned folder structure

## During Development

### Structure
- [ ] Folder named in `kebab-case` (no spaces, underscores, or capitals)
- [ ] `SKILL.md` file exists (exact spelling, case-sensitive)
- [ ] NO `README.md` inside skill folder

### Frontmatter
- [ ] YAML has `---` delimiters at start and end
- [ ] `name` field: kebab-case, matches folder name
- [ ] `description` includes:
  - [ ] WHAT it does
  - [ ] WHEN to use it (trigger phrases)
  - [ ] Key capabilities
- [ ] No XML tags (`<` `>`) anywhere
- [ ] Key use case in the first sentence (the runtime shortens long listings)
- [ ] No bare dollar-digit in the body

### Instructions
- [ ] Clear, actionable steps
- [ ] Examples provided
- [ ] Error handling included
- [ ] References linked (not inline)

## Before Upload/Deployment
- [ ] Tested triggering on obvious tasks
- [ ] Tested triggering on paraphrased requests
- [ ] Verified doesn't trigger on unrelated topics
- [ ] Functional tests pass
- [ ] Compared with no skill in fresh sessions, note written (see SKILL.md), or "not run" said
- [ ] Tool integration works (if applicable)

## After Deployment
- [ ] Test in real conversations
- [ ] Monitor for under/over-triggering
- [ ] Collect user feedback
- [ ] Iterate on description and instructions

---

## Frontmatter Fields and Substitutions

Not copied here: they change between releases. See "YAML Frontmatter" and "Arguments and Substitutions" in [SKILL.md](../SKILL.md), and the runtime's own skills page, which wins.

## Quick Reference: Dynamic Context

As read on the runtime's skills page on 2026-12-12; the page wins.

```markdown
Current branch: ! `git branch --show-current`
Recent commits: ! `git log --oneline -5`
```

An exclamation mark written directly against a backticked command runs that command before the skill loads. The space after the exclamation mark above is deliberate, so that this file runs nothing when it is read; in your skill, leave it out.
