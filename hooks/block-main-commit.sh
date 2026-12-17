#!/usr/bin/env bash
#
# PreToolUse hook (Bash): never commit or push on main/master.
# Exit 2 blocks the call and sends stderr to Claude.

set -uo pipefail

input=$(cat)
cmd=$(printf '%s' "$input" | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("tool_input",{}).get("command",""))
except Exception: pass' 2>/dev/null)

printf '%s' "$cmd" | grep -Eq '(^|[;&|[:space:]])git[[:space:]]+(commit|push)([[:space:]]|$)' || exit 0

# A push that names main explicitly is blocked from any branch
if printf '%s' "$cmd" | grep -Eq 'git[[:space:]]+push.*[[:space:]](origin[[:space:]]+)?(HEAD:)?(main|master)([[:space:]]|$)'; then
  echo "Blocked: never push to main. Open a pull request (repo-standards:create-pull-request)." >&2
  exit 2
fi

branch=$(git -C "${CLAUDE_PROJECT_DIR:-.}" branch --show-current 2>/dev/null)
if [ "$branch" = "main" ] || [ "$branch" = "master" ]; then
  echo "Blocked: never commit or push on $branch. Create a branch first (git switch -c <type>/<kebab-desc>) or use repo-standards:create-pull-request." >&2
  exit 2
fi
exit 0
