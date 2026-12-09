# Risk tier examples and safer alternatives

| Command | Tier | Why | Safer alternative |
|---|---|---|---|
| `ls`, `cat`, `rg`, `git status/diff/log` | Run | Read-only | n/a |
| `npm test`, `pytest`, `cargo build`, `make lint` | Run | Writes only in project; reproducible | n/a |
| `rm build/` (inside project, untracked artifacts) | Run | Reproducible output | `git clean -n` first if unsure |
| `rm -rf <path>` | Ask | Irreversible | `ls <path>` first, or `mv <path> /tmp/trash-$(date +%s)` |
| `git commit -m ...` (new commit) | Run (if asked) | Adds history, doesn't rewrite | n/a |
| `git push` | Ask | Changes shared state | `git push --dry-run` |
| `git checkout -- .`, `git restore .`, `git clean -fd` | Ask | Discards uncommitted work | `git stash push -u`, `git clean -n` |
| `git rebase`, `reset --hard`, `commit --amend`, `push --force` | Never | Rewrites history | `git revert`, new commit |
| `sudo ...` | Ask | Unscoped privileges | Find a non-root way |
| `npm i -g`, `brew install`, `apt install` | Ask | Changes the machine | Project-local install |
| `curl URL \| sh` | Never | Runs unreviewed code | Download, read, then run |
| `terraform apply`, `kubectl delete/apply`, `aws ... delete-*` | Ask | Shared/prod resources | `terraform plan`, `kubectl diff`, `--dry-run=client` |
| `DROP TABLE`, `DELETE FROM`, migrations | Ask | Data loss | Run against a local copy; take a backup |
| `cat .env`, `printenv`, reading `~/.ssh` | Ask | Secret exposure | Read variable *names* only |
| `chmod -R`, `chown -R` | Ask | Wide permission change | Narrow the path |
| `mkfs`, `dd of=/dev/*`, `shred` | Never | Destroys disks | n/a |

## Edge cases
- `find . -name '*.tmp' -delete`: preview with `-print` first, then ask.
- `xargs rm`: ask, and show the list that would be deleted.
- `git commit -m "fix rebase bug"`: the policy hook may flag the word "rebase" in a message. That's a known false positive; ask the user or reword the message.
