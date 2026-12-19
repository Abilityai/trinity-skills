#!/usr/bin/env python3
"""Set a change's review level mechanically from the files it touches.

Reads a unified diff (--diff) and/or a file list (--files: one path per line,
optionally followed by "(+added -removed)"). Optional --rules: the team's rules
file (lines "high: <glob>", "low: <glob>", "split_over: <n>").

Prints: LEVEL, the files that set it, counts, data-structure flag, size flag,
credential-looking added lines (value masked) and added lines in dependency
manifests. The level only ever moves up: a team "low:" line never lowers a
file the defaults call risky.

Exit 0 read · 2 nothing readable (no files, empty list, empty diff) · 3 the
diff carries a truncation marker (it was cut off). A hunk shorter than its
header, or a listed file with no section in the diff, is printed as NOT-SEEN:
the review goes on, but nothing it did not see can be approved.
"""
import argparse, fnmatch, re, sys

# The defaults name no tool or vendor: they are generic words and file shapes.
# A team adds the paths of its own tools with "high:" lines in its rules file.
LOW = ["*.md", "*.rst", "*.adoc", "docs/*", "doc/*", "*/docs/*", "LICENSE*", "CHANGELOG*", "AUTHORS*", "*.txt"]
TEST = ["tests/*", "test/*", "*/tests/*", "*/test/*", "*__tests__*", "test_*", "*/test_*", "*_test.*", "*.test.*", "*.spec.*", "spec/*"]
HIGH_WORDS = {
    "sign-in and sessions": ["auth", "authn", "authz", "authentication", "authorization", "login", "logins",
                             "signin", "signon", "sso", "session", "sessions", "password", "passwords", "passwd", "mfa", "otp"],
    "credentials and secrets": ["token", "tokens", "credential", "credentials", "secret", "secrets", "keys",
                                "keystore", "crypto", "cipher", "encryption", "certs", "certificates"],
    "access rules": ["permission", "permissions", "acl", "acls", "rbac", "roles", "policy", "policies", "access"],
    "outside input": ["parser", "parsers", "parse", "deserialize", "deserializer", "upload", "uploads",
                      "webhook", "webhooks", "import", "imports", "ingest", "callback", "callbacks"],
    "the build and its guards": ["ci", "workflows", "pipeline", "pipelines", "build", "builds", "hooks",
                                 "githooks", "lint", "linting", "guard", "guards"],
    "infrastructure": ["deploy", "deployment", "deployments", "infra", "infrastructure", "provisioning", "release", "releases"],
    "data structure or migration": ["migration", "migrations", "migrate", "schema", "schemas"],
}
DEP_NAMES = ["requirements", "constraints", "dependencies", "deps", "package", "packages", "lockfile", "pom", "vendor"]
LOCK = ["*.lock", "*-lock.*", "*.lock.*", "*.sum", "*.mod", "*.toml", "*.gradle", "*.gradle.kts", "*.csproj", "*.fsproj", "*.vbproj", "*.gemspec", "*.cabal", "*.nuspec", "*.podspec"]
DATA_EXT = ["*.sql", "*.ddl"]
SECRET = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"""(?i)\b\w*(secret|token|passw(or)?d|key|credential)\w*["']?\s*[:=]\s*["'][^"'\s]{12,}["']"""),
    re.compile(r"""["'][A-Za-z0-9+/_\-]{40,}={0,2}["']"""),
]


def match(path, globs):
    base = path.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(base, g) for g in globs)


def segments(path):
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", path)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", spaced)
    return [s for s in re.split(r"[/._\-\s]", spaced.lower()) if s]


def is_manifest(path):
    base = path.rsplit("/", 1)[-1]
    stem = base.split(".", 1)[0].lower()
    return match(path, LOCK) or any(stem == w or stem.startswith(w + "-") or stem.startswith(w + "_") or (w in ("requirements", "constraints", "dependencies") and stem.startswith(w)) for w in DEP_NAMES)


def classify(path, team_high, team_low):
    segs = segments(path)
    base = path.rsplit("/", 1)[-1]
    stem = base.split(".", 1)[0].lower()
    why = []
    if is_manifest(path):
        why.append("dependency manifest or lock file")
    if "/" not in path and not match(path, LOW) and not match(path, TEST):
        why.append("a root file: the build, dependencies or tooling")
    if "." not in base and base.lower().endswith("file") and base != "file":
        why.append("a build or tooling file")
    if base.startswith(".") or any(p.startswith(".") and p not in (".", "..") for p in path.split("/")[:-1]):
        why.append("a tooling folder or file")
    if match(path, DATA_EXT):
        why.append("data structure or migration")
    for label, words in HIGH_WORDS.items():
        if any(s_ in words for s_ in segs) and label not in why:
            why.append(label)
    if match(path, team_high):
        why.append("the team's rules: high")
    structural = [w for w in why if w not in ("sign-in and sessions", "credentials and secrets", "access rules", "outside input")]
    if match(path, TEST) and not structural:
        return "low", ["test"]
    if match(path, LOW) and not structural:
        return "low", ["prose"]
    if why:
        return "high", why
    if match(path, team_low):
        return "low", ["the team's rules: low"]
    return "ordinary", ["code"]


def read_rules(path):
    high, low, split = [], [], 400
    if not path:
        return high, low, split, False
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        print(f"team rules: {path} could not be read; the defaults apply")
        return high, low, split, False
    for line in lines:
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        if k == "high" and v:
            high.append(v)
        elif k == "low" and v:
            low.append(v)
        elif k == "split_over" and v.isdigit():
            split = int(v)
    return high, low, split, True


TRUNC = re.compile(r"(?i)(\btruncated\b|lines shown|\[\.\.\.\]|<cut>|output (was )?cut)")


def parse_diff(text):
    """Returns files {path: [plus, minus]}, short (hunks shorter than declared), added lines, truncated flag."""
    files, short, added, truncated = {}, [], [], False
    cur, need_old, need_new, hunked = None, 0, 0, set()
    hunk = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")

    def strip(p):
        return p[2:] if p.startswith(("a/", "b/")) else p

    for raw in text.splitlines():
        if TRUNC.search(raw) and not raw.startswith(("+", "-", " ")):
            truncated = True
        if raw.startswith("+++ "):
            if need_old > 0 or need_new > 0:
                short.append(cur)
            need_old = need_new = 0
            p = raw[4:].strip()
            if p != "/dev/null":
                cur = strip(p); files.setdefault(cur, [0, 0])
            continue
        if raw.startswith("--- ") and not (need_old > 0):
            if need_new > 0:
                short.append(cur)
            need_old = need_new = 0
            p = raw[4:].strip()
            if p != "/dev/null":
                cur = strip(p); files.setdefault(cur, [0, 0])
            continue
        if raw.startswith("diff --git "):
            parts = raw.split()
            if len(parts) >= 4:
                cur = strip(parts[3]); files.setdefault(cur, [0, 0])
            continue
        m = hunk.match(raw)
        if m and cur is not None:
            if need_old > 0 or need_new > 0:
                short.append(cur)
            need_old = int(m.group(1) or 1); need_new = int(m.group(2) or 1); hunked.add(cur)
            continue
        if cur is None:
            continue
        if raw.startswith("+"):
            files[cur][0] += 1; added.append((cur, raw[1:])); need_new -= 1
        elif raw.startswith("-"):
            files[cur][1] += 1; need_old -= 1
        elif raw.startswith(" ") and cur in hunked:
            need_old -= 1; need_new -= 1
    if need_old > 0 or need_new > 0:
        short.append(cur)
    return files, sorted(set(c for c in short if c)), added, truncated


def parse_list(text):
    files = {}
    for line in text.splitlines():
        line = line.strip().lstrip("-*").strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(\S+)\s*\(\+(\d+)\s+-(\d+)\)", line)
        n = re.match(r"^(\S+)\s*\((\d+)\)", line)
        if m:
            files[m.group(1)] = [int(m.group(2)), int(m.group(3))]
        elif n:
            files[n.group(1)] = [int(n.group(2)), 0]
        else:
            files[line.split()[0]] = None
    return files


SELF_TEST = [
    # (file list, diff, expected exit, expected level or None, expected text in output)
    ("", "", 2, None, "UNREADABLE"),
    ("README.md (+1 -1)", "--- a/README.md\n+++ b/README.md\n@@ -1,1 +1,1 @@\n-intall\n+install\n", 0, "low", "LEVEL low"),
    ("author/profile.py (+1 -0)", "", 0, "ordinary", "LEVEL ordinary"),
    ("app/auth/session.py (+1 -1)", "", 0, "high", "sign-in and sessions"),
    ("db/migrations/0001_drop.sql (+1 -0)", "", 0, "high", "data-structure extra check: yes"),
    (".ci/pipeline.yml (+1 -1)", "", 0, "high", "LEVEL high"),
    ("package.json (+1 -0)", "--- a/package.json\n+++ b/package.json\n@@ -1,0 +1,1 @@\n+  \"left-padder-x\": \"0.0.1\",\n", 0, "high", "added lines in dependency manifests: 1"),
    ("src/config.js (+1 -0)", "--- a/src/config.js\n+++ b/src/config.js\n@@ -1,0 +1,1 @@\n+const MAPS_KEY = \"abcd1234efgh5678ijkl\";\n", 0, "ordinary", "credential-looking added lines: 1"),
    ("app/x.py (+300 -200)", "", 0, "ordinary", "size: over"),
    ("app/x.py (+9 -0)", "--- a/app/x.py\n+++ b/app/x.py\n@@ -1,0 +1,9 @@\n+a\n... [output truncated: 1 of 9 lines shown]\n", 3, "ordinary", "CUT-OFF"),
    ("docs/auth.md (+3 -0)", "", 0, "low", "LEVEL low"),
    ("src/AuthManager.ts (+2 -1)", "", 0, "high", "sign-in and sessions"),
    ("services/billing/go.mod (+1 -0)", "", 0, "high", "dependency manifest"),
    ("modules/api/pom.xml (+3 -1)", "", 0, "high", "dependency manifest"),
    ("lib/Gemfile (+1 -0)", "", 0, "high", "a build or tooling file"),
    ("requirements-dev.txt (+1 -0)", "", 0, "high", "dependency manifest"),
]


def self_test():
    import os, subprocess, tempfile
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        for i, (fl, df, code, level, text) in enumerate(SELF_TEST):
            lf, dfp = os.path.join(d, f"l{i}"), os.path.join(d, f"d{i}")
            open(lf, "w").write(fl)
            args = [sys.executable, os.path.abspath(__file__), "--files", lf]
            if df:
                open(dfp, "w").write(df); args += ["--diff", dfp]
            r = subprocess.run(args, capture_output=True, text=True)
            ok = r.returncode == code and text in r.stdout and (level is None or f"LEVEL {level}" in r.stdout)
            if not ok:
                bad += 1
                print(f"SELF-TEST FAIL case {i}: wanted exit {code}, level {level}, '{text}'; got exit {r.returncode}: {r.stdout[:200]!r}")
    print(f"SELF-TEST {'OK' if not bad else 'FAILED'} {len(SELF_TEST) - bad}/{len(SELF_TEST)}")
    return 1 if bad else 0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff")
    ap.add_argument("--files")
    ap.add_argument("--rules")
    a = ap.parse_args()
    files, short, added, truncated, listed, in_diff = {}, [], [], False, {}, set()
    for src, parser in ((a.files, parse_list), (a.diff, parse_diff)):
        if not src:
            continue
        try:
            text = open(src, encoding="utf-8", errors="replace").read()
        except OSError as e:
            print(f"UNREADABLE {src}: {e}")
            return 2
        if parser is parse_diff:
            f, short, added, truncated = parse_diff(text)
            in_diff = set(f)
            for k, v in f.items():
                if listed.get(k) and sum(v) < sum(listed[k]):
                    continue  # the list's counts are fuller than the part of the diff shown
                files[k] = v
        else:
            listed = parse_list(text)
            for k, v in listed.items():
                files.setdefault(k, v)
    if not files:
        print("UNREADABLE no file could be read from what was given: an empty list is a failed lookup, not an empty change. Stop and ask for the file list and the diff.")
        return 2
    high, low, split, had_rules = read_rules(a.rules)
    order = {"low": 0, "ordinary": 1, "high": 2}
    level, rows, data_extra = "low", [], False
    for path in sorted(files):
        lv, why = classify(path, high, low)
        if "data structure or migration" in why:
            data_extra = True
        if order[lv] > order[level]:
            level = lv
        c = files[path]
        rows.append(f"  {lv:<8} {path}  ({'+%d -%d' % tuple(c) if c else 'lines not given'})  {'; '.join(why)}")
    counted = [c for c in files.values() if c]
    plus = sum(c[0] for c in counted); minus = sum(c[1] for c in counted)
    setting = [r for r in rows if r.strip().startswith(level)]
    print(f"LEVEL {level}")
    print("set by:"); print("\n".join(setting))
    print("all files:"); print("\n".join(rows))
    print(f"files {len(files)} · lines +{plus} -{minus} · changed {plus + minus}" + ("" if len(counted) == len(files) else f" (lines not given for {len(files) - len(counted)} files)"))
    print(f"data-structure extra check: {'yes' if data_extra else 'no'}")
    print(f"size: {'over' if plus + minus > split else 'within'} the split line of {split} changed lines ({'the team' if had_rules else 'a starting number, not a measured line'})")
    print(f"team rules: {'read' if had_rules else 'none given'}")
    secrets = [(p, l) for p, l in added if any(r.search(l) for r in SECRET)]
    print(f"credential-looking added lines: {len(secrets)}")
    for p, l in secrets:
        masked = re.sub(r"([A-Za-z0-9+/_-]{4})[A-Za-z0-9+/_=-]{8,}", lambda m: m.group(1) + "…", l.strip())
        print(f"  {p}: {masked[:160]}")
    deps = [(p, l) for p, l in added if is_manifest(p) and l.strip()]
    print(f"added lines in dependency manifests: {len(deps)}")
    for p, l in deps[:40]:
        print(f"  {p}: {l.strip()[:120]}")
    diff_counts = {}
    if a.diff:
        diff_counts = parse_diff(open(a.diff, encoding="utf-8", errors="replace").read())[0]
    unseen, short_left = [], []
    for k in sorted(files):
        if not a.diff:
            break
        if k not in in_diff:
            unseen.append(k)
        elif listed.get(k):
            if diff_counts[k][0] < listed[k][0] or diff_counts[k][1] < listed[k][1]:
                unseen.append(k)
        elif k in short:
            short_left.append(k)
    short = short_left
    if a.diff and not in_diff:
        print("NOT-SEEN the diff names no file (no file headers): what it shows cannot be tied to a file.")
    if unseen or short:
        print("NOT-SEEN " + "; ".join(x for x in [
            ("listed but not shown whole in the diff: " + ", ".join(unseen)) if unseen else "",
            ("hunks shorter than their headers (abbreviated or cut): " + ", ".join(short)) if short else ""] if x)
            + ". Review what was shown; approve nothing that was not.")
    if truncated:
        print("CUT-OFF the diff carries a truncation marker. Stop: what cannot be seen is not reviewed; ask for the whole diff.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
