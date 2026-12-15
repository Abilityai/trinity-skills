#!/usr/bin/env python3
"""
File System Indexer
Generates a directory tree with file sizes and modification dates, and says
what it did not index: folders it could not read, folders past the depth
limit, and the hidden files its sizes count but its tree does not list.
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Names skipped wherever they appear
SKIP_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build', '.DS_Store'}

# Hidden folders to include
INCLUDE_HIDDEN = {'.claude'}

MAX_DEPTH = 10

# One walk per folder: path -> (bytes, files counted but not listed, their bytes)
_SIZE_CACHE = {}

# Folders the tree does not show the inside of: (path, why)
NOT_INDEXED = []


def format_size(size_bytes):
    """Format size in human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes:4d}"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f}K"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f}M"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f}G"


def _dir_stats(path):
    """Size of a folder (same figure as 1.0), and the files it counts but the tree never lists."""
    key = os.fspath(path)
    if key in _SIZE_CACHE:
        return _SIZE_CACHE[key]
    total = unlisted = unlisted_bytes = 0
    try:
        for entry in os.scandir(path):
            if entry.is_file(follow_symlinks=False):
                size = entry.stat().st_size
                total += size
                if not should_include(entry.name):
                    unlisted += 1
                    unlisted_bytes += size
            elif entry.is_dir(follow_symlinks=False):
                if should_include(entry.name, is_dir=True):
                    sub = _dir_stats(entry.path)
                    total += sub[0]
                    unlisted += sub[1]
                    unlisted_bytes += sub[2]
    except (PermissionError, OSError):
        pass
    _SIZE_CACHE[key] = (total, unlisted, unlisted_bytes)
    return _SIZE_CACHE[key]


def get_dir_size(path):
    """Calculate total size of a directory."""
    return _dir_stats(path)[0]


def should_include(name, is_dir=False):
    """Check if file/directory should be included."""
    if name in SKIP_DIRS:
        return False
    if name.startswith('.'):
        return name in INCLUDE_HIDDEN
    return True


def build_tree(path, prefix="", is_last=True, max_depth=MAX_DEPTH, current_depth=0):
    """Build tree structure recursively."""
    lines = []
    path = Path(path)

    if current_depth > max_depth:
        try:
            if any(should_include(e.name, e.is_dir()) for e in os.scandir(path)):
                NOT_INDEXED.append((str(path), f"past depth {max_depth}: its contents are not listed"))
        except (PermissionError, OSError) as e:
            NOT_INDEXED.append((str(path), f"past depth {max_depth}, and could not be read: {e.strerror or e}"))
        return lines

    try:
        entries = sorted(os.scandir(path), key=lambda e: (not e.is_dir(), e.name.lower()))
        entries = [e for e in entries if should_include(e.name, e.is_dir())]
    except (PermissionError, OSError) as e:
        if current_depth > 0 or path.is_dir():
            NOT_INDEXED.append((str(path), f"could not be read: {e.strerror or e}"))
        return lines

    for i, entry in enumerate(entries):
        is_last_entry = (i == len(entries) - 1)
        connector = "└── " if is_last_entry else "├── "

        try:
            stat = entry.stat(follow_symlinks=False)
            mtime = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")

            if entry.is_dir(follow_symlinks=False):
                size = get_dir_size(entry.path)
                size_str = format_size(size)
                lines.append(f"{prefix}{connector}[{size_str:>4} {mtime}]  {entry.name}/")

                # Recurse into directory
                extension = "    " if is_last_entry else "│   "
                lines.extend(build_tree(
                    entry.path,
                    prefix + extension,
                    is_last_entry,
                    max_depth,
                    current_depth + 1
                ))
            else:
                size_str = format_size(stat.st_size)
                lines.append(f"{prefix}{connector}[{size_str:>4} {mtime}]  {entry.name}")

        except (PermissionError, OSError) as e:
            lines.append(f"{prefix}{connector}[ERROR]  {entry.name} - {e}")

    return lines


def generate_index(target_dir, output_file=None):
    """Generate the file index."""
    target_path = Path(target_dir).resolve()

    if not target_path.exists():
        print(f"Error: Directory does not exist: {target_path}")
        sys.exit(1)

    # Default output to memory/file_index.md in current working directory
    if output_file is None:
        output_file = Path.cwd() / "memory" / "file_index.md"
    else:
        output_file = Path(output_file)

    # Ensure output directory exists
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Generate timestamp (UTC, zone named)
    timestamp = datetime.now(timezone.utc).strftime("%a %b %d %H:%M:%S %Z %Y")

    # Build tree
    print(f"Indexing: {target_path}")

    # Get root directory size
    root_size, unlisted, unlisted_bytes = _dir_stats(target_path)
    root_mtime = datetime.fromtimestamp(target_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")

    tree_lines = build_tree(target_path)

    summary = (
        f"**Summary:** {len(tree_lines)} entries · {format_size(root_size).strip()} in total · "
        f"{len(NOT_INDEXED)} folder(s) not indexed · sizes also count {unlisted} hidden or skipped "
        f"file(s) the tree does not list ({format_size(unlisted_bytes).strip()})"
    )
    def rel(p):
        try:
            return "./" + str(Path(p).relative_to(target_path))
        except ValueError:
            return p

    if NOT_INDEXED:
        not_indexed = "\n".join(f"- `{rel(p)}`: {why}" for p, why in NOT_INDEXED)
    else:
        not_indexed = "none: every folder within the depth limit was read"

    # Generate markdown content
    content = f"""# File System Index

**Generated:** {timestamp}
**Directory:** {target_path}
{summary}

---

```
[{format_size(root_size):>4} {root_mtime}]  ./
{chr(10).join(tree_lines)}
```

---

## Not indexed

{not_indexed}

Skipped by name everywhere: {", ".join(sorted(SKIP_DIRS))}; every other name starting with "." except {", ".join(sorted(INCLUDE_HIDDEN))}. Folder sizes count the files of skipped names too, except inside skipped folders. Symlinks are listed as entries, never followed.

*Index contains {len(tree_lines)} entries*
"""

    # Write output
    output_file.write_text(content)
    print(f"Index saved to: {output_file}")
    print(f"Total entries: {len(tree_lines)}")
    print(f"Not indexed: {len(NOT_INDEXED)} folder(s)")

    return str(output_file)


if __name__ == "__main__":
    # Parse arguments
    if len(sys.argv) >= 2:
        target = sys.argv[1]
    else:
        # Default to current working directory
        target = Path.cwd()

    output = sys.argv[2] if len(sys.argv) >= 3 else None

    generate_index(target, output)
