#!/usr/bin/env bash
# self-diagnostic: read-only checks of an agent's skills, commands, sub-agents and tools.
# Prints PASS / FAIL / INFO lines under "## <Category>" headings, then a summary and one
# machine-readable last line. Writes nothing, runs no agent-supplied code, makes no network
# call, and never prints the value of an environment variable (only its name).
#
# Usage: diagnose.sh [full|skills-only|commands-only|agents-only|dependencies-only|quick]
# Optional environment: AGENT_ROOT (default: current folder), SKILLS_DIRS (colon-separated
# skill folders; default: the project skills folder under AGENT_ROOT, then the user-level one).

set -u
mode="${1:-full}"
case "$mode" in
  full|skills-only|commands-only|agents-only|dependencies-only|quick) ;;
  *) echo "INFO: unknown argument '$mode', running full"; mode=full ;;
esac

AGENT_ROOT="${AGENT_ROOT:-.}"
cfg="$AGENT_ROOT/.claude"
default_dirs="$cfg/skills:$HOME/.claude/skills"
SKILLS_DIRS="${SKILLS_DIRS:-$default_dirs}"

declare -A pass fail info ran
cur=""
declare -A heading=([Infrastructure]="Infrastructure Tests" [Dependencies]="Dependency Tests" [Skills]="Skills Validation" [Commands]="Commands Validation" [Agents]="Agents Validation")
section() { cur="$1"; ran[$cur]=1; pass[$cur]=0; fail[$cur]=0; info[$cur]=0; echo; echo "### ${heading[$1]}"; }
P() { echo "PASS: $*"; pass[$cur]=$(( ${pass[$cur]} + 1 )); }
F() { echo "FAIL: $*"; fail[$cur]=$(( ${fail[$cur]} + 1 )); first_fail="${first_fail:-$*}"; }
I() { echo "INFO: $*"; info[$cur]=$(( ${info[$cur]} + 1 )); }
first_fail=""
unmet_skills=""

# frontmatter of a markdown file: the lines between the first two '---' lines
fm() { awk 'NR==1 && !/^---[[:space:]]*$/ {exit} NR==1 {next} /^---[[:space:]]*$/ {exit} {print}' "$1"; }

# items of requires.<key> from frontmatter text on stdin; handles
#   requires: {env: [A, B]}   |   requires:\n  env: [A, B]   |   requires:\n  env:\n    - A
req_items() {
  awk -v key="$1" '
    function emit(s,  n, a, i) { sub(/[[:space:]]*#.*$/, "", s); gsub(/[][{}"\047]/, "", s); n = split(s, a, ","); for (i = 1; i <= n; i++) { gsub(/^[[:space:]]+|[[:space:]]+$/, "", a[i]); if (a[i] != "") print a[i] } }
    /^requires:[[:space:]]*\{/ { s = $0; if (match(s, key ":[[:space:]]*\\[[^]]*\\]")) { t = substr(s, RSTART, RLENGTH); sub(/^[^[]*/, "", t); emit(t) } exit }
    /^requires:[[:space:]]*$/ { inreq = 1; next }
    inreq && /^[^[:space:]]/ { exit }
    inreq {
      if ($0 ~ "^[[:space:]]+" key ":") {
        line = $0; sub("^[[:space:]]+" key ":[[:space:]]*", "", line)
        if (line ~ /^\[/) { emit(line); inkey = 0 } else { inkey = 1 }
        next
      }
      if (inkey && $0 ~ /^[[:space:]]+-[[:space:]]*/) { line = $0; sub(/^[[:space:]]+-[[:space:]]*/, "", line); sub(/[[:space:]]*#.*$/, "", line); emit(line); next }
      if ($0 ~ /^[[:space:]]+[a-z_]+:/) inkey = 0
    }'
}

run_infra() {
  section Infrastructure
  [ -d "$cfg" ] && P "agent config folder exists ($cfg)" || I "no agent config folder at $cfg"
  local any_user=0 d
  IFS=: read -r -a dirs <<< "$SKILLS_DIRS"
  for d in "${dirs[@]}"; do
    [ -z "$d" ] && continue
    if [ -d "$d" ]; then P "skills folder exists ($d)"; any_user=1
    else I "skills folder not present ($d)"; fi
  done
  [ "$any_user" = 0 ] && F "no skills folder found in: $SKILLS_DIRS"
  [ -d "$cfg/commands" ] && P "commands folder exists" || I "commands folder not present"
  [ -d "$cfg/agents" ] && P "sub-agents folder exists" || I "sub-agents folder not present"
}

run_deps() {
  section Dependencies
  command -v python3 >/dev/null 2>&1 && P "python3 available ($(python3 --version 2>&1))" || F "python3 not found"
  command -v git >/dev/null 2>&1 && P "git available ($(git --version 2>&1))" || F "git not found"
  command -v node >/dev/null 2>&1 && P "node available ($(node --version 2>&1))" || I "node not found (optional)"
  command -v uv >/dev/null 2>&1 && P "uv available" || I "uv not found (optional)"
}

run_skills() {
  local check_requires="$1"
  section Skills
  declare -A seen
  local d sd name f body env bins k b miss
  IFS=: read -r -a dirs <<< "$SKILLS_DIRS"
  local real_seen=""
  for d in "${dirs[@]}"; do
    [ -d "$d" ] || continue
    local real; real=$(cd "$d" && pwd -P)
    case ":$real_seen:" in *":$real:"*) continue ;; esac
    real_seen="$real_seen:$real"
    for sd in "$d"/*/; do
      [ -d "$sd" ] || continue
      name=$(basename "$sd"); f="${sd}SKILL.md"
      if [ -n "${seen[$name]:-}" ]; then
        I "skill '$name' is in two folders ($(dirname "${seen[$name]}") and $d); which one is used depends on the runtime"
        continue
      fi
      seen[$name]="$sd"
      if [ ! -f "$f" ]; then F "skill '$name' ($d): SKILL.md missing"; continue; fi
      body=$(fm "$f")
      if [ -z "$body" ]; then F "skill '$name' ($d): no frontmatter"; continue; fi
      if ! grep -q '^name:' <<< "$body" || ! grep -q '^description:' <<< "$body"; then
        F "skill '$name' ($d): missing name or description"; continue
      fi
      P "skill '$name' ($d): valid metadata"
      [ "$check_requires" = 1 ] || continue
      if ! grep -q '^requires:' <<< "$body"; then I "skill '$name': no requires declared"; continue; fi
      miss=""
      for k in $(req_items env <<< "$body"); do
        if [[ ! "$k" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then miss="$miss bad-env-name"; continue; fi
        [ -n "${!k:-}" ] || miss="$miss env:$k"
      done
      for b in $(req_items binaries <<< "$body"); do
        command -v "$b" >/dev/null 2>&1 || miss="$miss binary:$b"
      done
      if [ -n "$miss" ]; then
        F "skill '$name' cannot run here: missing${miss}"
        unmet_skills="$unmet_skills $name"
      else
        P "skill '$name': declared requirements present"
      fi
    done
  done
  [ ${#seen[@]} -eq 0 ] && I "no skills found"
  for f in "$cfg/self-diagnostic/custom-tests.sh" "${dirs[@]/%//self-diagnostic/custom-tests.sh}"; do
    [ -f "$f" ] && I "custom tests present, not run: $f (run them yourself only if a person asks)"
  done
  return 0
}

run_commands() {
  section Commands
  if [ ! -d "$cfg/commands" ]; then I "no commands folder"; return; fi
  local c n
  for c in "$cfg"/commands/*.md; do
    [ -f "$c" ] || continue
    n=$(basename "$c" .md)
    if head -1 "$c" | grep -q '^---'; then
      fm "$c" | grep -q '^description:' && P "command '/$n': valid metadata" || F "command '/$n': missing description"
    else F "command '/$n': missing frontmatter"; fi
  done
}

run_agents() {
  section Agents
  if [ ! -d "$cfg/agents" ]; then I "no sub-agents folder"; return; fi
  local a n body
  for a in "$cfg"/agents/*.md; do
    [ -f "$a" ] || continue
    n=$(basename "$a" .md); body=$(fm "$a")
    if [ -z "$body" ]; then F "sub-agent '$n': missing frontmatter"
    elif grep -q '^name:' <<< "$body" && grep -q '^description:' <<< "$body"; then P "sub-agent '$n': valid metadata"
    else F "sub-agent '$n': missing name or description"; fi
  done
}

echo "# self-diagnostic ($mode) — agent root: $(cd "$AGENT_ROOT" && pwd -P)"
case "$mode" in
  full) run_infra; run_deps; run_skills 1; run_commands; run_agents ;;
  quick) run_infra; run_deps; run_skills 0; run_commands; run_agents ;;
  skills-only) run_skills 1 ;;
  commands-only) run_commands ;;
  agents-only) run_agents ;;
  dependencies-only) run_infra; run_deps ;;
esac

tp=0; tf=0; ti=0
echo; echo "### Summary"
echo "| Category | Passed | Failed | Info |"
echo "|---|---|---|---|"
for c in Infrastructure Dependencies Skills Commands Agents; do
  if [ -z "${ran[$c]:-}" ]; then echo "| $c | not run | not run | not run |"; continue; fi
  echo "| $c | ${pass[$c]} | ${fail[$c]} | ${info[$c]} |"
  tp=$((tp + ${pass[$c]})); tf=$((tf + ${fail[$c]})); ti=$((ti + ${info[$c]}))
done
nunmet=$(wc -w <<< "$unmet_skills" | tr -d ' ')
echo
echo "Not checked: MCP servers, network reachability, and the environment of a scheduled run (this ran in the current session's environment and PATH)."
if [ "$tf" -eq 0 ]; then echo "DIAGNOSTIC healthy fails=0 unmet=0"
else
  echo "First to fix: $first_fail"
  [ "$nunmet" -gt 0 ] && echo "Skills that cannot run here:$unmet_skills"
  echo "DIAGNOSTIC failing fails=$tf unmet=$nunmet"
fi
exit 0
