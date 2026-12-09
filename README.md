# ~/dev/.agents

One source of truth for rules and skills shared by all coding agents on this machine.

```
AGENTS.md                 global rules (symlinked to ~/dev/AGENTS.md)
rules/                    longer rule files, referenced from AGENTS.md
skills/<name>/SKILL.md    on-demand skills (symlinked into each tool's skills dir)
commands/                 slash-command prompts
policy/commands.policy    machine-readable allow/ask/deny list for terminal commands
bin/cmd-guard.py          enforces the policy as a Claude Code PreToolUse hook; also a CLI tester
bin/link.sh               creates the symlinks (idempotent, backs up existing files)
integrations/             per-tool config snippets (Claude hook, Codex rules)
```

## How command safety works (two layers)

| Layer | Where | Strength |
|---|---|---|
| Advisory | `AGENTS.md`, `rules/terminal-safety.md`, `command-risk-review` skill | Works in any agent that reads AGENTS.md, but the model can ignore it |
| Enforced | `cmd-guard.py` hook (Claude Code), `codex.rules` (Codex) | Blocks or prompts before the command runs |

Markdown rules are only instructions. For a hard guarantee, use the enforced layer
in each tool that supports it. Tools with neither get the advisory layer only.

## Setup

```bash
mv dev-agents-template/.agents ~/dev/.agents
cd ~/dev/.agents && git init && git add -A && git commit -m "init agent config"
./bin/link.sh --dry-run     # preview
./bin/link.sh               # apply
# then merge integrations/claude-settings.snippet.json into ~/.claude/settings.json
# (for Claude Code command guard)
```

### Cline

Cline discovers rules and skills automatically from these locations, all of which
`bin/link.sh` populates:

| Cline reads from | Linked from |
|------------------|-------------|
| `~/.agents/AGENTS.md` | `AGENTS.md` |
| `~/.agents/skills/<name>/` | `skills/<name>/SKILL.md` |
| `~/.cline/rules/*.md` | `rules/*.md` |
| `~/.cline/rules/lang/*.md` | `rules/lang/*.md` |

No additional Cline settings change is required. If you want to customize Cline
behavior, review `integrations/cline-settings.snippet.json` and apply the
relevant fields to your Cline settings (e.g. `autoApproveShellCommands`). You can
also review and toggle individual rules in Cline's Rules panel.

## Try the guard

```bash
./bin/cmd-guard.py --test 'git push --force origin main'   # deny
./bin/cmd-guard.py --test 'git push origin feature'        # ask
./bin/cmd-guard.py --test 'rm -rf node_modules'            # ask
./bin/cmd-guard.py --test 'rm -rf /'                       # deny
./bin/cmd-guard.py --test 'npm test'                       # pass (no opinion)
tail ~/.cache/agent-guard.log                              # audit trail
```

## Tuning
- Edit `policy/commands.policy`; the strictest match wins (deny > ask > pass).
- Commands the policy doesn't match fall through to the agent's normal permissions plus the
  self-assessment rules, which is the "analyze the risk and decide" path.
- `AGENT_GUARD_AUTO_ALLOW=1` lets the hook auto-approve read-only commands (off by default).
- The matcher is regex on text, so it can produce false positives (e.g. a commit message
  containing "git rebase") and can be bypassed deliberately. It's a seatbelt, not a sandbox.
  For real isolation, run agents in a container/VM or a sandboxed mode.

## Adding a skill
Create `skills/<name>/SKILL.md` with `name` + `description` frontmatter (say *when* to use it),
then re-run `bin/link.sh`.
