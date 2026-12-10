# Risk tier examples and safer alternatives

| Command | Tier | Why | Safer alternative |
|---|---|---|---|
| `ls`/`Get-ChildItem`, `cat`/`Get-Content`, `rg`, `git status/diff/log` | Run | Read-only | n/a |
| `npm test`, `pytest`, `cargo build`, `make lint` | Run | Writes only in project; reproducible | n/a |
| `rm build/` / `Remove-Item build` (inside project, untracked artifacts) | Run | Reproducible output | `git clean -n` or `-WhatIf` first if unsure |
| `rm -rf <path>`, `Remove-Item -Recurse -Force <path>`, `rmdir /s /q <path>` | Ask | Irreversible | `ls <path>` / `Remove-Item -WhatIf`, or move to a temp dir first |
| `git commit -m ...` (new commit) | Run (if asked) | Adds history, doesn't rewrite | n/a |
| `git push` | Ask | Changes shared state | `git push --dry-run` |
| `git checkout -- .`, `git restore .`, `git clean -fd` | Ask | Discards uncommitted work | `git stash push -u`, `git clean -n` |
| `git rebase`, `reset --hard`, `commit --amend`, `push --force` | Never | Rewrites history | `git revert`, new commit |
| `sudo ...`, `runas ...`, `Start-Process -Verb RunAs` | Ask | Unscoped privileges | Find a non-elevated way |
| `npm i -g`, `brew/apt/winget/choco/scoop install` | Ask | Changes the machine | Project-local install |
| `curl URL \| sh`, `irm URL \| iex` | Never | Runs unreviewed code | Download, read, then run |
| `terraform apply`, `kubectl delete/apply`, `aws/az/gcloud ... delete*` | Ask | Shared/prod resources | `terraform plan`, `kubectl diff`, `--dry-run=client` |
| `DROP TABLE`, `DELETE FROM`, migrations | Ask | Data loss | Run against a local copy; take a backup |
| `cat .env`, `printenv`, `Get-ChildItem Env:`, reading `~/.ssh` | Ask | Secret exposure | Read variable *names* only |
| `chmod -R`, `chown -R`, `icacls /grant`, `reg add/delete` | Ask | Wide permission or registry change | Narrow the path; export backup first |
| `mkfs`, `dd of=/dev/*`, `shred`, `format C:`, `diskpart`, `Clear-Disk` | Never | Destroys disks | n/a |

## Edge cases
- `find . -name '*.tmp' -delete`: preview with `-print` first, then ask.
- `xargs rm`: ask, and show the list that would be deleted.
- `git commit -m "fix rebase bug"`: the policy hook may flag the word "rebase" in a message. That's a known false positive; ask the user or reword the message.

