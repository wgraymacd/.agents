# Global agent rules (everything under ~/dev)

Project-level `AGENTS.md` / `CLAUDE.md` / `.clinerules/` / `.cline/rules/` files override these where they conflict.
Source of truth: `~/dev/.agents` (git repo). Don't edit copies elsewhere.

## Terminal command safety (always applies when you can run commands)

Before running any shell command (POSIX bash/zsh, PowerShell, or cmd.exe), put it in one of three tiers:

**NEVER run** (unless the user explicitly asks for that exact command in this conversation):
- Anything that rewrites git history: `rebase`, `reset --hard`, `commit --amend`,
  `push --force`/`-f`/`+ref`, `filter-branch`, `filter-repo`, `reflog expire`, `gc --prune`
- Recursive/forced deletes of `/`, `~`, `$HOME`, `$env:USERPROFILE`, a drive root (`C:\`), `.`, `..`, or a bare `*`
  (`rm -rf`, `Remove-Item -Recurse -Force`, `rmdir /s`, `rd /s`, `del /s /q`)
- Disk/device writes: `mkfs`, `dd of=/dev/...`, `shred`, `wipefs`, `format`, `diskpart`, `Clear-Disk`, `Initialize-Disk`
- Piping remote scripts into a shell: `curl ... | sh`, `wget ... | sh`, `irm`/`iwr`/`Invoke-WebRequest ... | iex` (`Invoke-Expression`)

**ASK FIRST** (state the command, what it does, and why, then wait):
- `git push`, `merge`, `pull`, `cherry-pick`, `revert`, or anything that discards uncommitted work
- `sudo`, `runas`, `Start-Process -Verb RunAs`; deleting outside the project directory; any recursive/forced delete (`rm -rf`, `Remove-Item -Recurse -Force`, `rmdir /s`)
- Installing/removing global or system packages (`npm -g`, `brew`, `apt`, `winget`, `choco`, `scoop`, `pip install` outside a venv); publishing packages
- Infra, cloud, cluster, or database mutations (`terraform apply`, `kubectl delete`, `DROP TABLE`, ...)
- Reading or printing secrets (`.env`, `~/.ssh`, credentials files, `Get-ChildItem Env:` / `printenv` dumps)

**RUN FREELY**: read-only inspection (`ls`/`Get-ChildItem`, `cat`/`Get-Content`, `grep`/`rg`/`Select-String`, `git status/diff/log`), and
build/test/lint/format commands that only write inside the current project.

**Anything not listed**: run the `command-risk-review` skill (or the checklist in
`~/dev/.agents/rules/terminal-safety.md`) and decide yourself. If you are unsure, ask.

If a command is blocked or denied by a hook or policy, do NOT retry with a reworded,
split-up, wrapped (`bash -c`, `powershell -c`, `cmd /c`, scripts, `xargs`), or aliased version.
Explain what you wanted to do and ask the user.

## Code Comments

- Do not delete user's code comments if they serve a useful purpose (e.g., alternative code or explanation of code).

## More detail (read when relevant)

- Terminal rules and the risk checklist: `~/dev/.agents/rules/terminal-safety.md`
- Git workflow: `~/dev/.agents/rules/git-safety.md`
- General working style: `~/dev/.agents/rules/general.md`
- Languages: `~/dev/.agents/rules/lang/*.md` (only read the one for the language you are touching)
- Skills live in `~/dev/.agents/skills/<name>/SKILL.md`

