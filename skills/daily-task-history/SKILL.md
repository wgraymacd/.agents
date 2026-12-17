---
name: daily-task-history
description: Collect evidence of development work under ~/dev and draft or update the configured daily Task History.md entry. Use when the user asks to record, summarize, close out, or update their task history.
user-invocable: true
---

# Daily Task History

## Purpose

Use the local History Collector as the source of evidence for a concise daily
Task History entry.

The collector project is expected at:

```text
~/dev/projects/history-collector
```

The collector configuration is expected at:

```text
~/.collector-history/config.json
```

The configuration contains the authoritative `task_history_path`.

## Permission Mode

Choose the mode from the user's request.

- **Draft mode:** Use when the user asks to review, summarize, propose, or draft
  an entry, or when write permission is unclear. Do not edit Task History.md.
- **Update mode:** Use only when the user explicitly asks to update, write, or
  add the entry to Task History.md.

Do not infer update permission from a request to merely collect or summarize
work.

## Procedure

1. Read `~/.collector-history/config.json`.
   - Get `task_history_path`.
   - Confirm the file exists and is a Markdown file.
   - If the configuration or task-history file is unavailable, stop and report
     the exact missing path. Do not create a replacement file.

2. Run the collector.
   - Preferred command, when installed:

     ```sh
     history-collector collect
     ```

   - Fallback command:

     ```sh
     cd ~/dev/projects/history-collector
     python -m history_collector collect
     ```

   - If the user supplied a collection window, pass it through exactly. Example:

     ```sh
     history-collector collect --since "2026-12-15T08:00:00-05:00"
     ```

3. Read the JSON evidence report whose path the collector prints.

4. Read Task History.md. Preserve its existing date-heading style, organization,
   wording style, and all prior entries.

5. Determine the intended date entry.
   - For a normal collection, use the local date in `collected_at` from the
     evidence report.
   - If the user explicitly supplied a target date, use that date.
   - If a `--since` window crosses local calendar days and the target date is not
     clear, remain in draft mode and ask the user which date entry to update.

6. Convert evidence into a small number of meaningful, outcome-oriented bullets.
   - Write for a reader who does not know the internal structure of your
     repositories, filenames, or helper configs. Explain *what* changed and
     *why* in plain language rather than writing opaque file-level bullets like
     `updated AGENTS.md`.
   - Group by project only when it improves clarity.
   - State completed work only when the evidence supports completion.
   - Use conservative language for partial work: `continued`, `updated`,
     `investigated`, `started`, or `worked on`.
   - Do not list every changed file unless that detail is needed to explain a
     meaningful task.
   - When the JSON report only shows a modified filename and line count (for
     example, an uncommitted edit or non-Git file change) and cannot explain
     what changed on its own, inspect the specific small diff or changed section
     read-only—never reading secret/credential files—to describe the intent in
     plain language. If the purpose is still unclear, ask the user.

7. In draft mode, show the proposed dated entry and stop.

8. In update mode, edit only the intended date section in Task History.md.
   - Update the section if it already exists.
   - Otherwise append a new date section using the existing file's format.
   - Do not alter any other date section.

9. Reopen Task History.md after writing and verify:
   - the intended date entry exists;
   - the new text is supported by the evidence report;
   - prior entries are unchanged;
   - no source code, project documentation, Git data, or configuration was
     edited by this skill.

## Evidence Rules

Use these fields as evidence:

- `git_repositories[].status`: current modified, staged, deleted, renamed,
  added, and untracked files;
- `git_repositories[].unstaged_diff` and `staged_diff`: size/scope indicators;
- `git_repositories[].commits`: commit subjects and dates in the collection
  window;
- `non_git_changes`: created, modified, and deleted relevant files outside Git
  repositories;
- `warnings` and `limitations`: collection gaps or reasons to be conservative.

The report is evidence of activity, not proof of every claimed outcome.

Do not claim that:

- a test passed because a test file changed;
- a build succeeded because build files changed;
- a bug was fixed because source files changed;
- a task was completed because there is a commit or a modified file.

Do not use unrelated chat discussion or assumptions as task-history evidence,
and do not copy raw source excerpts or full diffs into `Task History.md`.
Targeted read-only inspection of a small diff or changed section is allowed
solely to understand *what* an uncommitted or non-Git file change does so the
bullet is meaningful to an outside reader (never inspect `.env`, keys, or
other secret/credential files). User-provided notes may add context, but do not
record them as completed work unless the report supports them or the user
clearly identifies them as a factual work record.

## Write Boundaries

The collector is expected to create its own evidence report and update its own
state file. Apart from those expected collector outputs, this skill may edit only
the configured Task History.md file in update mode.

Never modify:

- source code, tests, READMEs, or other project documentation;
- Git state, branches, commits, staging, remotes, or ignore rules;
- collector code, collector configuration, or collector state;
- files outside the configured Task History.md.

Never run destructive Git commands.

Never include secrets, credentials, access tokens, source-code excerpts, complete
file paths, or unrelated personal information in Task History.md.

## Output Style

Use short, factual bullets written for a reader who does not know the ins and
outs of the projects or filenames. Prefer clear outcomes, intent, and scope
over file inventories or opaque file updates.

Good:

```md
#### 2026/12/12

- history collector: added Git and non-Git evidence collection for daily development activity
- history collector: established local snapshot tracking for relevant files outside repositories
- agents: added a code commenting rule to global agent instructions so AI agents retain useful comments
```

## No-Evidence Result

If the report contains no meaningful supported progress, do not create filler.
State that no task-history update was made and briefly identify any collector
warnings that may have limited the result.
