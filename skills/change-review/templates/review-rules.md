# Review rules for this team
# Read by change-review on every review. Lines are "key: value"; everything after # is ignored.
# The defaults treat sign-in, credentials, access rules, outside-input parsers, dependency manifests
# and lock files, root and tooling files, the build and its guards, infrastructure and migrations as
# high, by generic words and file shapes. They name no tool: add the paths your own tools use
# (your pipeline folder, your infrastructure files, a money or permission module). A "low:" line
# never lowers a file the defaults call high.

# Paths that are risky in this codebase (globs):
# high: src/billing/*
# high: */permissions.py

# Paths that are plain prose here:
# low: handbook/*

# Changed lines above which a change is asked to be split (a starting number, not a measured line):
split_over: 400

# The standing guards: the commands that must run on every change before it merges
# guard: <command>

# What must move together (one rule per line, in your own words):
# together: a change to the public API moves the API docs in the same change

# How a change is marked as needing a fix where the merge step can see it
# (a label, a status, a field in the tracker); left empty, the mark is the first line of the review:
needs_fix_mark:

# May format and lint fixes be applied to a change, as one separate commit? (yes / no)
# With yes, a change this agent fixed is approved by a person, never by this agent.
apply_fixes: no

# Optional: who on the team rules on product fit and design trade-offs
person:

# Optional: the business's profile file (its terms, how its people like to be spoken to).
# Used for wording only; it never changes a level, a finding or a verdict.
profile:
