# Global agent rules (everything under ~/dev)

Project-level AGENTS.md / CLAUDE.md files override these where they conflict.
Source of truth: ~/dev/.agents (git repo). Don't edit copies elsewhere.

## Terminal command safety (always applies when you can run commands)

Before running any shell command, put it in one of three tiers:

**NEVER run** (unless the user explicitly asks for that exact command in this conversation):
- Anything that rewrites git history: `rebase`, `reset --hard`, `commit --amend`,
  `push --force`/`-f`, `filter-branch`, `reflog expire`, `gc --prune`
- Recursive/forced deletes of `/`, `~`, `$HOME`, `.`, `..`, or a bare `*`
- Disk/device writes: `mkfs`, `dd of=/dev/...`, `shred`, `wipefs`
- Piping remote scripts into a shell: `curl ... | sh`

**ASK FIRST** (state the command, what it does, and why, then wait):
- `git push`, `merge`, `pull`, `cherry-pick`, `revert`, or anything that discards uncommitted work
- `sudo`; deleting outside the project directory; any `rm -rf`
- Installing/removing global or system packages; publishing packages
- Infra, cloud, cluster, or database mutations (`terraform apply`, `kubectl delete`, `DROP TABLE`, ...)
- Reading or printing secrets (`.env`, `~/.ssh`, credentials files)

**RUN FREELY**: read-only inspection (`ls`, `cat`, `grep`, `git status/diff/log`), and
build/test/lint/format commands that only write inside the current project.

**Anything not listed**: run the `command-risk-review` skill (or the checklist in
`~/dev/.agents/rules/terminal-safety.md`) and decide yourself. If you are unsure, ask.

If a command is blocked or denied by a hook or policy, do NOT retry with a reworded,
split-up, wrapped (`bash -c`, scripts, `xargs`), or aliased version. Explain what you
wanted to do and ask the user.

## More detail (read when relevant)
- Terminal rules and the risk checklist: ~/dev/.agents/rules/terminal-safety.md
- Git workflow: ~/dev/.agents/rules/git-safety.md
- General working style: ~/dev/.agents/rules/general.md
- Languages: ~/dev/.agents/rules/lang/*.md (only read the one for the language you are touching)
- Skills live in ~/dev/.agents/skills/<name>/SKILL.md
