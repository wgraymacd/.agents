#!/usr/bin/env bash
# Thin wrapper around bin/link.py (cross-platform, idempotent).
# Usage: ~/dev/.agents/bin/link.sh [--dry-run] [--harness NAME[,NAME...]] [--all] [--list]
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if command -v python3 >/dev/null 2>&1 && python3 --version >/dev/null 2>&1; then
  exec python3 "$DIR/link.py" "$@"
elif command -v python >/dev/null 2>&1 && python --version >/dev/null 2>&1; then
  exec python "$DIR/link.py" "$@"
elif command -v uv >/dev/null 2>&1; then
  exec uv run python "$DIR/link.py" "$@"
else
  echo "Error: Python 3 (or uv) is required to run $DIR/link.py" >&2
  exit 1
fi
