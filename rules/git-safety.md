# Git safety

## Fine without asking
`status`, `diff`, `log`, `show`, `blame`, `fetch`, `add <specific paths>`, `switch -c`,
`branch <new>`, `stash push`, and `commit` (new commits only, when the user asked for a commit).

## Ask first
`push`, `pull`, `merge`, `cherry-pick`, `revert`, `checkout -- <path>`, `restore`,
`clean -f`, `stash drop/clear`, `branch -D`, `tag -d`, `remote add/set-url`.

## Never (without explicit, exact instruction)
`rebase`, `reset --hard`, `commit --amend`, `push --force` / `-f` / `+ref`,
`filter-branch`, `filter-repo`, `reflog expire`, `gc --prune`, `update-ref -d`.

## Habits
- Prefer `git revert` over history rewriting; prefer a new commit over `--amend`.
- Run `git status` and `git diff --stat` before committing. Stage specific paths, not `git add -A`.
- Never use `--no-verify`. If hooks fail, fix the cause.
- Dry-run first where possible: `git clean -n`, `git push --dry-run`.
- Don't commit directly to `main`/`master`/`release/*` unless the project says so.
