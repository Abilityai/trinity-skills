---
name: file-indexer
description: Generate a comprehensive file system index with directory tree, file sizes, and modification dates. Use when re-indexing files, updating file index, exploring directory structure, or when user says "re-index files".
argument-hint: "[directory] [output-file]"
allowed-tools: Read, Bash, Write
category: documents-and-data
metadata:
  version: "1.1"
  changelog:
    - "1.1: The index says what it left out: a Summary line after the Directory line (entries, total size, folders not indexed, hidden or skipped files counted in sizes but not listed) and a closing Not indexed list (folders unreadable or past depth 10, with why), where 1.0 dropped them without a word; folder sizes computed once per folder (same figures); Generated time in UTC with its zone; the script called through the skill's own folder; every exclusion listed. Tree lines, arguments and default output unchanged"
    - "1.0: Promoted to trinity-skills library (2026-08-04)"
---

# File System Indexer

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `file-indexer vX.Y — recent: <summary>`. Then proceed.

Generate directory tree views with file sizes and modification dates, and say what the tree does not show.

## Quick Commands

### Index Current Workspace
```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/index-files.py
```

### Index Specific Directory
```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/index-files.py /path/to/directory
```

### Index with Custom Output
```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/index-files.py /path/to/directory /path/to/output.md
```

## Output Format

The generated index includes, in this order:
- **Header**: generation time (UTC, zone named) and source directory
- **Summary** (the line after the Directory line): entries listed, total size, how many folders were not indexed, and how many hidden or skipped files the sizes count but the tree does not list (with their size)
- **Tree View**: hierarchical directory structure with:
  - File/folder sizes in human-readable format
  - Modification dates (YYYY-MM-DD HH:MM:SS, the machine's local time)
  - Proper tree characters for visual hierarchy
- **Not indexed**: each folder whose contents are not in the tree, with why (could not be read; past depth 10), or `none`; then the names skipped everywhere
- **Footer**: the entry count

When answering from the index, read the Summary and Not indexed first: a folder named there may hold what is asked for.

## Default Paths

| Resource | Path |
|----------|------|
| Default Output | `memory/file_index.md` in workspace |
| Default Directory | Current working directory |

## Exclusions

The indexer skips, wherever they appear:
- `.git`, `node_modules`, `__pycache__`, `.venv`, `venv`, `dist`, `build`, `.DS_Store`
- Every other hidden file or folder (name starting with `.`) except `.claude`
- Everything more than 10 folder levels below the indexed folder: the folder at the cut is listed, its contents are not, and it is named under Not indexed

Folder sizes count hidden and skipped-name files the tree does not list (the Summary gives their count and size), but not the contents of skipped folders. Symlinks are listed as entries, never followed (the output file says so too).

## Usage Examples

- "Re-index the files" - Run indexer on workspace
- "Update file index" - Regenerate memory/file_index.md
- "Index this directory" - Run on current or specified path
- "Show directory structure" - Generate and display tree view

## Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| A folder under Not indexed, "could not be read" | No permission to read it | Check folder permissions, or treat its contents as unknown |
| A folder under Not indexed, "past depth 10" | Nested deeper than the limit | Index that folder on its own |
| `[ERROR]` on a tree line | One entry could not be read | Shown in place; the rest of the tree is complete |
| `Script not found` | Wrong path to index-files.py | Verify the script exists in this skill's `scripts/` folder |
| `Output file not writable` | Can't write to memory/ | Check output path permissions, create directory if missing |
| `Python not found` | Python3 not installed | Install Python 3.8+ |
| Indexing takes too long | Very large directory | Index subdirectories separately |
| Missing files in index | Excluded name, hidden, or under a folder in Not indexed | Check Exclusions and the Not indexed list |
