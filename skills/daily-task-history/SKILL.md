---
name: daily-task-history
description: Collect today's development-work evidence from ~/dev and update the configured Task History.md with concise, evidence-supported progress entries.
user-invocable: true
---

# Daily Task History

## Purpose

Update the configured daily task-history Markdown file using local evidence
collected from configured development roots.

The collector configuration and state live in `~/.collector-history`.
The collector project is located at `~/dev/projects/history-collector`.

## Required workflow

1. Run the evidence collector:

```sh
cd ~/dev/projects/history-collector
python -m history_collector collect

```
2. Read the JSON evidence report path printed by the collector.
3. Read ~/.collector-history/config.json to identify the configured task_history_path.
4. Read the evidence report and identify meaningful, supported work:
  - source-code implementation, refactoring, fixes, or debugging;
  - tests, builds, tooling, configuration, or automation work;
  - README, documentation, and other text updates;
  - other concrete development progress.
5. Read the configured Task History.md file.
6. Find today's YYYY-MM-DD section:
  - update the section if it exists;
  - otherwise append a new section using the established format of the file.
7. Write concise, outcome-oriented bullets grouped by project when useful.
8. Reopen the changed Task History.md and verify:
  - today's section exists;
  - prior dates remain intact;
  - the new statements are supported by collector evidence;
  - no other file was changed.
