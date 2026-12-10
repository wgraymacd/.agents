---
name: command-risk-review
description: Assess the risk of a shell/terminal command and decide whether to run it, run a safer variant, ask the user, or refuse. Use this BEFORE running any terminal command that is not clearly read-only or confined to the project directory, including deletes (rm, Remove-Item, rmdir), moves or overwrites, git operations that touch history or remotes, sudo/runas/elevation, package installs, curl/wget/irm/iwr, chmod/chown/icacls, registry edits, docker/kubectl/terraform/cloud CLIs, database commands, unfamiliar scripts, or any command with flags you don't fully understand. Use it even when the user hasn't asked for a safety check.
---

# Command risk review

Goal: never let a command cause irreversible or out-of-scope damage, while not
nagging the user about harmless commands.

## Procedure

1. **Decompose.** Split the command into its parts: pipes, `&&`/`;`, `$(...)`, backticks,
   redirects, `xargs`/`find -exec`, `bash -c` / `powershell -c` / `cmd /c`, aliases. If it
   runs a script or Makefile/justfile target you haven't read, read it first.
2. **Look up the policy** (read-only, safe to run):
   - macOS / Linux: `python3 ~/dev/.agents/bin/cmd-guard.py --test '<command>'`
   - Windows: `uv run python "$env:USERPROFILE\dev\.agents\bin\cmd-guard.py" --test '<command>'` (or `py -3` / `python`)
   `deny` -> do not run it. `ask` -> ask the user. `pass`/`allow` -> continue to step 3
   (the policy is a floor, not a verdict).
3. **Score it** with the five questions in `~/dev/.agents/rules/terminal-safety.md`
   (reversible, scope, blast radius, understood, authorised). For examples of each tier
   and their safer alternatives, read `references/risk-tiers.md`.
4. **Decide**, picking the first that applies:
   - **Refuse**: irreversible and wide scope, or on the NEVER list. Explain and offer an alternative.
   - **Ask**: any doubt on reversibility, scope, or blast radius, or you don't understand it.
   - **Run safer variant**: dry-run (`--dry-run`, `-n`, `-WhatIf`), narrower path, `plan` before `apply`, move to a temp dir before deleting.
   - **Run**: reversible, project-local, understood, and requested.
5. **When asking**, use exactly this shape so the user can answer in two seconds:

   ```
   Command: <the exact command>
   Effect:  <what it will change, in one line>
   Risk:    <low|medium|high> - <why, e.g. "deletes 14 files, not in git">
   Safer:   <alternative, or "none">
   Run it?
   ```

## Rules of thumb
- Never retry a denied/blocked command in a different shape. A block is a decision to surface to the user.
- Approval covers the one command shown, not similar commands later.
- Unknown + unfamiliar flags = ask. Cheap questions beat expensive recoveries.

