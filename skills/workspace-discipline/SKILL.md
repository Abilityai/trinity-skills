---
name: workspace-discipline
description: Enforce workspace organization rules when creating files, writing documents, or generating assets. Use when about to create any file, write output, save reports, or generate artifacts. Ensures files are placed in proper locations - never in root directory.
allowed-tools:
  - Write
  - Bash
  - Edit
category: workspace
metadata:
  version: "1.1"
  updated: 2026-12-12
  changelog:
    - "1.1: Works headless and in any runtime: the desktop-only 'open the folder' step is gone (a path is not delivery: use the runtime's share or delivery step when it has one, else tell the path); asks when a person can answer, else a stated default; never overwrites when nobody can be asked; the runtime's own folder rules win; the date keeps its hyphens as a stated exception to snake_case"
    - "1.0: Promoted to trinity-skills library (2026-08-04)"
---

# Workspace Organization Discipline

**NEVER create files in the agent's root directory.** Before creating ANY file or asset, determine the proper location.

## Your Runtime's Folders Win

If the runtime you run in gives its own instructions about folders (a folder it owns, a folder for files a person downloads, a scratch folder), follow those over this skill. Never write into a folder the runtime says it owns unless its instructions tell you to. This skill decides only what the runtime leaves open.

## Location Decision Tree

Before using Write or Bash to create files, follow this decision tree:

### 1. Is this persistent project work?
**YES** -> `docs/` or project-specific folder (git-tracked)
- Documentation
- Strategies and plans
- Process documentation
- Project deliverables

### 2. Is this a generated asset?
**YES** -> Within relevant subfolder structure
- Diagrams -> `assets/visuals/`
- Analysis -> `assets/analysis/`
- Reports -> `assets/reports/`

### 3. Is this session-specific temporary work?
**YES** -> `session-files/YYYY-MM-DD_activity/`
- Drafts before sending
- One-off artifacts
- Temporary outputs
- Meeting prep materials

### 4. Is this a script or utility?
**YES** -> `scripts/[functional_area]/`
- Code files
- Automation scripts
- Integration utilities

### 5. Is this a multi-session project initiative?
**YES** -> `projects/[project_name]/`
- Ongoing initiatives
- Multi-session work
- Project-specific materials

## File Naming Convention

**Always use snake_case**: `lowercase_with_underscores.ext`

This rule is for the names you choose. Two things keep their hyphens: the folder names this skill gives (`session-files/` and the others, exactly as written), and a date (`YYYY-MM-DD`), so dated folders sort in order.

Examples:
- `meeting_notes_2025_01_25.md`
- `sales_analysis_q4.json`
- `contact_enrichment_report.txt`

## Session Files Structure

```
session-files/
  YYYY-MM-DD_activity_name/
    drafts/
    outputs/
    notes.md
```

Create dated activity folders: `2025-01-25_client_outreach`

## Before Write/Bash Operations - CHECKLIST

1. **Identify context**: Project-related, session-specific, or script/utility?
2. **Check existing structure**: Does appropriate subfolder exist?
3. **Place in proper location**: Never root directory
4. **When in doubt**: ask, if a person can answer in this conversation. If nobody can (a scheduled or headless run), use the default `session-files/YYYY-MM-DD_activity_name/` and say in your reply where the file went

## What Goes Where - Quick Reference

| File Type | Location |
|-----------|----------|
| Email drafts | `session-files/YYYY-MM-DD_activity/drafts/` |
| Reports | `session-files/YYYY-MM-DD_activity/outputs/` or `assets/reports/` |
| Scripts | `scripts/[functional_area]/` |
| Documentation | `docs/[area]/` |
| Project materials | `projects/[project_name]/` |
| Meeting prep | `session-files/YYYY-MM-DD_meeting_prep/` |

## Delivering Generated Files

A path is not delivery: a person may not be able to reach the agent's folders. When creating files by user request, after saving:
1. If the runtime has a step for sharing a file with a person (a download link, an attachment), put the file where that step reads from and use it; give the person what it returns
2. Otherwise, give the full path to the file and its folder
3. Never run a desktop command to open a folder or a file browser: there may be no desktop

## Root Directory - NEVER Place Here

These should NEVER be in root:
- Generated reports
- Draft documents
- Analysis outputs
- Temporary files
- Session artifacts

**Root directory discipline is non-negotiable.**

## Error Handling

| Situation | Response |
|-----------|----------|
| User requests file in root | Explain policy, suggest appropriate location, ask for confirmation |
| Unsure about file category | Ask the user if one can answer in this conversation; if nobody can, use `session-files/YYYY-MM-DD_activity_name/` and say so |
| Required folder doesn't exist | Create the folder structure first, then write file |
| File already exists at location | Ask the user: overwrite, rename, or choose new location. If nobody can answer, never overwrite: add `_2`, `_3` to the new file's name and say so |
| Path contains invalid characters | Sanitize filename using snake_case convention |

## Customization

Edit this skill to match your workspace structure. Replace folder names with your preferred organization:

```
your-agent/
  docs/           # Persistent documentation
  scripts/        # Utility scripts
  assets/         # Generated assets (reports, visuals)
  projects/       # Multi-session project work
  session-files/  # Temporary session outputs
```
