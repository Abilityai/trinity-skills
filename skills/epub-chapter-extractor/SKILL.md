---
name: epub-chapter-extractor
description: Extract all chapters from an EPUB file into separate markdown files. Use when the user wants to split an EPUB into individual chapter files, extract EPUB chapters, or convert an ebook to separate markdown documents.
category: documents-and-data
metadata:
  version: "1.1.2"
  changelog:
    - "1.1.2: Fix — the documented command found the script by dirname of the shell's own name, which resolves to the current folder, so it failed anywhere but the skill folder (reproduced 2026-12-13). The script is now named by the skill's own folder, with no runtime variable or product path, and how to find that folder when it was not given; the example no longer cds into a fixed home path or opens a macOS-only viewer; the no-TOC error row says what the script prints. Name, arguments, files written and the script are unchanged"
    - "1.1.1: Fix — the runtime replaces every dollar-digit placeholder in a skill body with the words the skill was invoked with, so dollar-digit text here was rewritten on runs with arguments. Shell positionals are now ${0}/${1}, intended placeholders $ARGUMENTS[0], and prices are written in USD (library validator rule arg-substitution, 2026-10-10)"
    - "1.1: Spine-based extraction - a chapter is every spine file from its TOC entry up to the next one (EPUBs routinely split chapters across files), with anchor ranges when two entries share a file; TOC and manifest hrefs are percent-decoded before matching. Tested on 6 real books: the 1.0 extractor lost most of the text on 4 (e.g. 4.9K of ~100K words, one book 2 words) and doubled another; 1.1 recovers ~100K words on all 6. Folded back from a field copy (library = single source, 2026-10-01)"
    - "1.0: Promoted to trinity-skills library (2026-08-04)"
---

# EPUB Chapter Extractor

Extract each chapter from an EPUB file into its own markdown file.

## Requirements

- Python 3.8+
- `uv` package manager (recommended) OR pip

## Instructions

When the user wants to extract chapters from an EPUB, run the extraction script. It sits beside this SKILL.md, in the folder this skill was loaded from: put that folder's absolute path in place of `<skill folder>`. If you were not told that folder when the skill loaded, find it before running: the folder that holds both this SKILL.md and `extract_chapters.py` (search for `extract_chapters.py` under the folders skills are installed in). Never run the command with `<skill folder>` left in it.

**Using uv (recommended):**
```bash
uv run --with ebooklib --with beautifulsoup4 --with html2text --with lxml python "<skill folder>/extract_chapters.py" "/path/to/book.epub" [output_dir]
```

**Using pip (alternative):**
```bash
pip install ebooklib beautifulsoup4 html2text lxml
python "<skill folder>/extract_chapters.py" "/path/to/book.epub" [output_dir]
```

If `output_dir` is omitted, creates a folder named after the EPUB in the same directory.

## Example

User: "Extract chapters from /Users/me/Books/mybook.epub"

```bash
uv run --with ebooklib --with beautifulsoup4 --with html2text --with lxml python "<skill folder>/extract_chapters.py" "/Users/me/Books/mybook.epub"
```

Output files will be at `/Users/me/Books/mybook/`:
- `01_introduction.md`
- `02_chapter_one.md`
- etc.

After extraction, tell the person the output folder and the files written (the script prints both, with a count of chapters extracted).

## Output Format

Each chapter file contains:

```markdown
# Chapter Title

[Chapter content in markdown format]
```

Files are numbered for proper sorting: `01_`, `02_`, etc.

## Error Handling

| Error | Cause | Solution |
|-------|-------|----------|
| `uv not found` | uv package manager not installed | Run: `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| `EPUB has no table of contents` | EPUB lacks proper table of contents | Script requires TOC entries; manually check EPUB structure |
| `File not found` | Invalid EPUB path | Verify file exists and path is correct |
| `Permission denied` | Can't write to output directory | Check write permissions on output folder |
| `Invalid EPUB format` | Corrupted or non-standard EPUB | Try a different EPUB reader to validate the file |
| `Module not found` | Dependencies not installed | Ensure ebooklib, beautifulsoup4, html2text, lxml are installed |
