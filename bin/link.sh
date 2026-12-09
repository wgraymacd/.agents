#!/usr/bin/env bash
# Idempotent: symlinks the shared agent config into each tool's expected location.
# Real files/dirs already at a target are moved to <name>.bak.<timestamp>, never deleted.
# Usage: ~/dev/.agents/bin/link.sh [--dry-run]
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # ~/dev/.agents
DEV="$(dirname "$SRC")"                                  # ~/dev
DRY=0; [[ "${1:-}" == "--dry-run" ]] && DRY=1
TS="$(date +%Y%m%d%H%M%S)"

run() { if (( DRY )); then echo "  [dry-run] $*"; else "$@"; fi; }

link() {  # link <target-in-repo> <link-path>
  local target="$1" dest="$2"
  if [[ -L "$dest" && "$(readlink "$dest")" == "$target" ]]; then
    echo "ok       $dest"; return
  fi
  run mkdir -p "$(dirname "$dest")"
  if [[ -e "$dest" || -L "$dest" ]]; then
    echo "backup   $dest -> $dest.bak.$TS"
    run mv "$dest" "$dest.bak.$TS"
  fi
  echo "link     $dest -> $target"
  run ln -s "$target" "$dest"
}

# 1. Global rules for every project under ~/dev (agents walk up the tree to find these)
link "$SRC/AGENTS.md" "$DEV/AGENTS.md"
if [[ ! -e "$DEV/CLAUDE.md" ]]; then
  echo "create   $DEV/CLAUDE.md (imports AGENTS.md)"
  (( DRY )) || printf '@AGENTS.md\n' > "$DEV/CLAUDE.md"
fi

# 2. Per-tool locations. Skills/commands are linked one by one so any skills you
#    already have in those folders are left alone.
CLAUDE_HOME="${CLAUDE_HOME:-$HOME/.claude}"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
CLINE_HOME="${CLINE_HOME:-$HOME/.cline}"
AGENTS_HOME="${AGENTS_HOME:-$HOME/.agents}"

for skill in "$SRC"/skills/*/; do
  name="$(basename "$skill")"
  link "${skill%/}" "$CLAUDE_HOME/skills/$name"
  link "${skill%/}" "$CODEX_HOME/skills/$name"
  link "${skill%/}" "$AGENTS_HOME/skills/$name"
done
for cmd in "$SRC"/commands/*.md; do
  link "$cmd" "$CLAUDE_HOME/commands/$(basename "$cmd")"
done

# Codex command rules (verify the path/syntax against current Codex docs)
link "$SRC/integrations/codex.rules" "$CODEX_HOME/rules/shared.rules"

# 3. Cline integration
#    Cline reads global skills from ~/.agents/skills/ (linked above),
#    global rules from ~/.cline/rules/, and global AGENTS.md from ~/.agents/AGENTS.md.
for rule in "$SRC"/rules/*.md; do
  link "$rule" "$CLINE_HOME/rules/$(basename "$rule")"
done
for lang_rule in "$SRC"/rules/lang/*.md; do
  name="$(basename "$lang_rule")"
  link "$lang_rule" "$CLINE_HOME/rules/lang/$name"
done

# Cline also reads ~/.agents/AGENTS.md for cross-tool global instructions.
link "$SRC/AGENTS.md" "$AGENTS_HOME/AGENTS.md"

cat <<MSG

Manual step (not automated on purpose, so your existing settings aren't rewritten):
  merge $SRC/integrations/claude-settings.snippet.json into $CLAUDE_HOME/settings.json
  to enable the hard command guard for Claude Code.

Cline note: Cline automatically discovers skills in ~/.agents/skills/ and rules in
~/.cline/rules/ (both linked above), plus ~/.agents/AGENTS.md (linked above). No
additional Cline settings change is required, but you can review toggled rules in
Cline's Rules panel.
MSG

