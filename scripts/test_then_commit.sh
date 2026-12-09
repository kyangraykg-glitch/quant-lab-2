#!/usr/bin/env bash
# Run the full test suite; commit and push only if every test passes (pipefail: a failure anywhere stops it).
#   scripts/test_then_commit.sh "commit message"
set -euo pipefail
msg="$1"
log="$(mktemp)"
if ! python -m pytest -q >"$log" 2>&1; then
  tail -30 "$log"
  echo "Tests failed: nothing committed." >&2
  exit 1
fi
tail -1 "$log"
branch="$(git rev-parse --abbrev-ref HEAD)"
git add -A
git commit -q -F - <<MSG
$msg

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RiXNTDhqMzQKsRQcyZ4wtU
MSG
git push -q origin "$branch"
if [ "$branch" = "lab5" ]; then git push -q origin lab5:claude/new-session-r8ckin; fi
git log --oneline -1
