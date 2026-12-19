# Review rules for this team
# Read by change-review on every review. Lines are "key: value"; everything after # is ignored.
# The defaults already treat sign-in, credentials, outside-input parsers, dependency manifests,
# the build and its guards, infrastructure and migrations as high. Add your own; a "low:" line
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

# Optional: who on the team rules on product fit and design trade-offs
person:
