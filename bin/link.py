#!/usr/bin/env python3
"""Cross-platform installer for ~/dev/.agents.

Idempotent: links the shared agent config into each tool's expected location on
macOS, Linux, and Windows.

Linking strategy:
  - POSIX (macOS / Linux): symbolic links for both files and directories.
  - Windows:
      * Directories: tries symlink first, falls back to NTFS directory junction
        (no Administrator or Developer Mode required).
      * Files: tries symlink first, falls back to NTFS hardlink (same volume,
        no admin required, stays live-synced with the source file), and finally
        falls back to copying with a warning if across volumes.
  - Real files/dirs already at a target are moved to <name>.bak.<timestamp>,
    never deleted.

Usage:
  python3 ~/dev/.agents/bin/link.py [--dry-run]
  uv run python ~/dev/.agents/bin/link.py [--dry-run]
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import time
from pathlib import Path

IS_WINDOWS = os.name == "nt"


def is_reparse_point(path: Path) -> bool:
    """True if path is a symlink or Windows junction (without following it)."""
    if path.is_symlink():
        return True
    if IS_WINDOWS:
        try:
            st = os.lstat(path)
            attrs = getattr(st, "st_file_attributes", 0)
            return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
        except OSError:
            return False
    return False


def same_target(dest: Path, target: Path) -> bool:
    """Return True if dest already points to (or is hardlinked to) target."""
    try:
        if not dest.exists() and not is_reparse_point(dest):
            return False
        if dest.is_symlink() or is_reparse_point(dest):
            return dest.resolve() == target.resolve()
        if dest.is_file() and target.is_file():
            return os.path.samefile(dest, target)
    except OSError:
        return False
    return False


def backup_existing(dest: Path, ts: str, dry_run: bool) -> None:
    """Move an existing non-matching file/dir/link out of the way safely."""
    bak = dest.with_name(f"{dest.name}.bak.{ts}")
    print(f"backup   {dest} -> {bak}")
    if dry_run:
        return
    if IS_WINDOWS and is_reparse_point(dest) and dest.is_dir():
        try:
            dest.rename(bak)
            return
        except OSError:
            os.rmdir(dest)
            return
    shutil.move(str(dest), str(bak))


def link_path(target: Path, dest: Path, ts: str, dry_run: bool) -> str:
    """Link target -> dest. Returns the link method used (for summary)."""
    target = target.resolve()
    if same_target(dest, target):
        print(f"ok       {dest}")
        return "ok"

    if dest.exists() or is_reparse_point(dest):
        backup_existing(dest, ts, dry_run)

    if not dry_run:
        dest.parent.mkdir(parents=True, exist_ok=True)

    is_dir = target.is_dir()

    if not IS_WINDOWS:
        print(f"link     {dest} -> {target}")
        if not dry_run:
            os.symlink(target, dest, target_is_directory=is_dir)
        return "symlink"

    if dry_run:
        kind = "symlink/junction" if is_dir else "symlink/hardlink"
        print(f"{kind:<16} {dest} -> {target}")
        return kind

    try:
        os.symlink(target, dest, target_is_directory=is_dir)
        print(f"symlink  {dest} -> {target}")
        return "symlink"
    except OSError:
        pass

    if is_dir:
        res = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dest), str(target)],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            print(f"junction {dest} -> {target}")
            return "junction"
        shutil.copytree(target, dest)
        print(f"copy!    {dest} <- {target} (re-run link.py after edits)")
        return "copy"

    try:
        os.link(target, dest)
        print(f"hardlink {dest} -> {target}")
        return "hardlink"
    except OSError:
        shutil.copy2(target, dest)
        print(f"copy!    {dest} <- {target} (cross-drive; re-run link.py after edits)")
        return "copy"



def ensure_claude_import(dev_dir: Path, dry_run: bool) -> None:
    claude_md = dev_dir / "CLAUDE.md"
    if claude_md.exists() or is_reparse_point(claude_md):
        print(f"ok       {claude_md}")
        return
    print(f"create   {claude_md} (imports AGENTS.md)")
    if not dry_run:
        claude_md.write_text("@AGENTS.md\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Link shared ~/dev/.agents config into Claude Code, Codex, and Cline."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without touching the filesystem.",
    )
    args = parser.parse_args()

    src = Path(__file__).resolve().parent.parent  # ~/dev/.agents
    dev = src.parent                              # ~/dev
    home = Path.home()
    ts = time.strftime("%Y%m%d%H%M%S")

    claude_home = Path(os.environ.get("CLAUDE_HOME", home / ".claude"))
    codex_home = Path(os.environ.get("CODEX_HOME", home / ".codex"))
    cline_home = Path(os.environ.get("CLINE_HOME", home / ".cline"))
    agents_home = Path(os.environ.get("AGENTS_HOME", home / ".agents"))

    methods: set[str] = set()

    # 1. Global rules for every project under ~/dev (agents walk up the tree)
    methods.add(link_path(src / "AGENTS.md", dev / "AGENTS.md", ts, args.dry_run))
    ensure_claude_import(dev, args.dry_run)

    # 2. Skills (linked individually so existing skills in tool folders stay intact)
    skills_dir = src / "skills"
    if skills_dir.is_dir():
        for skill in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            name = skill.name
            methods.add(link_path(skill, claude_home / "skills" / name, ts, args.dry_run))
            methods.add(link_path(skill, codex_home / "skills" / name, ts, args.dry_run))
            methods.add(link_path(skill, agents_home / "skills" / name, ts, args.dry_run))

    # 3. Slash commands (Claude Code)
    commands_dir = src / "commands"
    if commands_dir.is_dir():
        for cmd in sorted(commands_dir.glob("*.md")):
            methods.add(link_path(cmd, claude_home / "commands" / cmd.name, ts, args.dry_run))

    # 4. Codex command rules
    codex_rules = src / "integrations" / "codex.rules"
    if codex_rules.is_file():
        methods.add(link_path(codex_rules, codex_home / "rules" / "shared.rules", ts, args.dry_run))

    # 5. Cline global integration
    #    - ~/.agents/AGENTS.md       (cross-tool global instructions)
    #    - ~/.agents/skills/<name>/  (cross-tool global skills, linked above)
    #    - ~/.cline/rules/*.md       (global rules)
    #    - ~/.cline/rules/lang/*.md  (conditional language rules via YAML `paths:` frontmatter)
    methods.add(link_path(src / "AGENTS.md", agents_home / "AGENTS.md", ts, args.dry_run))

    rules_dir = src / "rules"
    if rules_dir.is_dir():
        for rule in sorted(rules_dir.glob("*.md")):
            methods.add(link_path(rule, cline_home / "rules" / rule.name, ts, args.dry_run))
        lang_dir = rules_dir / "lang"
        if lang_dir.is_dir():
            for lang_rule in sorted(lang_dir.glob("*.md")):
                methods.add(
                    link_path(lang_rule, cline_home / "rules" / "lang" / lang_rule.name, ts, args.dry_run)
                )

    print()
    if "hardlink" in methods or "junction" in methods:
        print(
            "Windows note: NTFS junctions (dirs) and hardlinks (files) were used because "
            "symlink privileges are not enabled. Edits in ~/dev/.agents stay live-synced, "
            "except editors/git operations that replace files atomically may break a "
            "hardlink -- re-run this script after `git pull`, or enable Windows Developer Mode "
            "for native symlinks."
        )
        print()
    if "copy" in methods:
        print(
            "Warning: Some files were copied (likely across different drives). "
            "Re-run this script whenever you edit files in ~/dev/.agents."
        )
        print()

    claude_snippet = (
        src / "integrations" / ("claude-settings.windows.snippet.json" if IS_WINDOWS else "claude-settings.snippet.json")
    )
    print("Manual step (not automated on purpose, so your existing settings aren't rewritten):")
    print(f"  merge {claude_snippet}")
    print(f"  into  {claude_home / 'settings.json'}")
    print("  to enable the hard command guard for Claude Code.")
    print()
    print(
        "Cline note: Cline automatically discovers global AGENTS.md in ~/.agents/AGENTS.md, "
        "skills in ~/.agents/skills/, and rules in ~/.cline/rules/ (including conditional "
        "language rules in ~/.cline/rules/lang/). Review and toggle them in Cline's Rules & Skills panel."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
