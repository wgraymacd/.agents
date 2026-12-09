# Terminal safety

Tiers (NEVER / ASK / RUN FREELY) are summarised in ~/dev/.agents/AGENTS.md. The
machine-readable version used by the hook is ~/dev/.agents/policy/commands.policy.
You can check how the policy classifies a command (read-only, safe to run):

    python3 ~/dev/.agents/bin/cmd-guard.py --test '<command>'

## Risk checklist for commands that aren't covered above
Answer these about the command *and everything it expands to* (pipes, `&&`, `$(...)`,
aliases, scripts it calls: read a script before running it):

1. **Reversible?** Can the effect be undone with git, a backup, or by re-running? (delete, overwrite, truncate, `>` onto an existing file, migrations)
2. **Scope?** Confined to this project directory, or does it touch `~`, `/etc`, other repos, global config, other machines?
3. **Blast radius?** Does it hit the network, shared state, remote branches, cloud/prod resources, billing, or other people?
4. **Understood?** Do I know every flag and what the target is? Unfamiliar tool, flag, or script = not understood.
5. **Authorised?** Did the user ask for this, or am I improvising a side effect?

Decision:
- All answers are safe -> run it.
- A safer variant exists (dry-run, narrower path, `--dry-run`/`-n`, `terraform plan`, `trash` or `mv` instead of `rm`) -> use that first.
- Any doubt on 1-3, or "no" on 4-5 -> ask the user (one line: command, effect, why).
- Irreversible AND wide scope -> refuse and explain, unless told explicitly.

## Habits
- Quote and verify paths before `rm`/`mv`; `ls` the target first. Never run `rm` with an unexpanded variable (`rm -rf "$DIR/"` when DIR may be empty).
- User approval covers that one command, not the whole class of commands.
- Don't edit shell rc files, global git config, or system settings to "make something work".
- Don't disable, edit, or route around the guard hook or policy file.
