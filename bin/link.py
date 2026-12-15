#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Cross-platform installer for ~/dev/.agents.

Idempotent: links the shared agent config into the selected agent harnesses'
expected locations on macOS, Linux, and Windows.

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

Usage (same command on Windows, macOS, and Linux):
  uv run bin/link.py                          # interactive harness selector
  uv run bin/link.py --dry-run                # interactive selector + preview
  uv run bin/link.py --harness cline,copilot  # non-interactive selection
  uv run bin/link.py --all                    # link all supported harnesses
  uv run bin/link.py --list                   # show supported harnesses
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

IS_WINDOWS = os.name == "nt"


@dataclass(frozen=True)
class HarnessSpec:
    key: str
    label: str
    summary: str


HARNESSES: tuple[HarnessSpec, ...] = (
    HarnessSpec(
        key="claude",
        label="Claude Code",
        summary="~/dev/AGENTS.md + CLAUDE.md, ~/.claude/skills/, ~/.claude/commands/",
    ),
    HarnessSpec(
        key="codex",
        label="Codex",
        summary="~/dev/AGENTS.md, ~/.codex/skills/, ~/.codex/rules/shared.rules",
    ),
    HarnessSpec(
        key="cline",
        label="Cline",
        summary="~/dev/AGENTS.md, ~/.agents/{AGENTS.md,skills/}, ~/.cline/{skills/,rules/}",
    ),
    HarnessSpec(
        key="copilot",
        label="GitHub Copilot",
        summary="~/dev/AGENTS.md, ~/.copilot/{copilot-instructions.md,skills/}, ~/.agents/skills/",
    ),
)

HARNESS_KEYS: tuple[str, ...] = tuple(h.key for h in HARNESSES)
HARNESS_BY_KEY: dict[str, HarnessSpec] = {h.key: h for h in HARNESSES}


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


def resolve_tool_homes(home: Path) -> dict[str, Path]:
    return {
        "claude": Path(os.environ.get("CLAUDE_HOME", home / ".claude")),
        "codex": Path(os.environ.get("CODEX_HOME", home / ".codex")),
        "cline": Path(os.environ.get("CLINE_HOME", home / ".cline")),
        "copilot": Path(os.environ.get("COPILOT_HOME", home / ".copilot")),
        "agents": Path(os.environ.get("AGENTS_HOME", home / ".agents")),
    }


def detect_installed_harnesses(homes: dict[str, Path]) -> set[str]:
    """Return harness keys whose config home directory already exists."""
    return {key for key in HARNESS_KEYS if homes[key].exists()}


def _enable_windows_ansi() -> bool:
    """Enable virtual terminal processing on Windows so ANSI cursor codes work."""
    if not IS_WINDOWS:
        return True
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_ulong()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        if mode.value & ENABLE_VIRTUAL_TERMINAL_PROCESSING:
            return True
        return bool(kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING))
    except Exception:
        return False


def _read_key() -> str:
    """Read a single keypress in a cross-platform way."""
    if IS_WINDOWS:
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            code = msvcrt.getwch()
            return {"H": "UP", "P": "DOWN"}.get(code, "")
        if ch == "\r":
            return "ENTER"
        if ch == "\x03":
            raise KeyboardInterrupt
        if ch == "\x1b":
            return "ESC"
        return ch

    import termios
    import tty

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x03":
            raise KeyboardInterrupt
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == "\x1b":
            nxt = sys.stdin.read(1)
            if nxt == "[":
                arrow = sys.stdin.read(1)
                return {"A": "UP", "B": "DOWN"}.get(arrow, "")
            return "ESC"
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def parse_selection_text(raw: str, items: tuple[HarnessSpec, ...]) -> list[str]:
    """Parse numbered or named selections (e.g. '1,3', 'cline copilot', 'all')."""
    text = raw.strip()
    if not text:
        return []
    tokens = [t.strip().lower() for t in text.replace(",", " ").split() if t.strip()]
    if "all" in tokens or "*" in tokens:
        return [item.key for item in items]

    selected: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        if token.isdigit():
            idx = int(token) - 1
            if 0 <= idx < len(items):
                key = items[idx].key
                if key not in seen:
                    seen.add(key)
                    selected.append(key)
                continue
            raise ValueError(f"Unknown option number: {token}")
        if token in HARNESS_BY_KEY:
            if token not in seen:
                seen.add(token)
                selected.append(token)
            continue
        raise ValueError(f"Unknown harness: {token}")
    return selected


def prompt_harnesses_fallback(detected: set[str]) -> list[str]:
    """Line-based fallback prompt when raw TTY mode is unavailable."""
    print("Select one or more agent harnesses to link:\n")
    for idx, spec in enumerate(HARNESSES, 1):
        tag = " (detected)" if spec.key in detected else ""
        print(f"  {idx}. {spec.label} [{spec.key}]{tag}")
        print(f"     {spec.summary}")
    print("\nEnter numbers or names separated by spaces/commas (e.g. '3,4' or 'cline copilot'), or 'all'.")
    print("Press Ctrl+C or enter 'q' to cancel.")

    while True:
        try:
            raw = input("\nSelection: ")
        except EOFError:
            return []
        if raw.strip().lower() in ("q", "quit", "exit"):
            return []
        try:
            chosen = parse_selection_text(raw, HARNESSES)
        except ValueError as err:
            print(f"Invalid selection: {err}")
            continue
        if not chosen:
            print("Please select at least one harness (or enter 'q' to cancel).")
            continue
        return chosen


def _fit_line(text: str, max_width: int) -> str:
    """Truncate a single line so it never wraps past max_width columns."""
    if max_width <= 0:
        return ""
    if len(text) <= max_width:
        return text
    if max_width <= 3:
        return text[:max_width]
    return text[: max_width - 3] + "..."


def _visual_row_count(lines: list[str], cols: int) -> int:
    """Return total visual terminal rows occupied by lines at width cols."""
    width = max(1, cols)
    return sum(max(1, (len(line) + width - 1) // width) for line in lines)


def prompt_harnesses_tui(detected: set[str]) -> list[str]:
    """Interactive checkbox menu using arrow keys / j,k + Space + Enter."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return prompt_harnesses_fallback(detected)
    if not _enable_windows_ansi():
        return prompt_harnesses_fallback(detected)

    cursor = 0
    selected = [h.key in detected for h in HARNESSES]
    notice = ""
    last_lines: list[str] = []

    def render() -> None:
        nonlocal last_lines
        cols = shutil.get_terminal_size((80, 24)).columns
        max_width = max(1, cols - 1)

        raw_lines = [
            "Select agent harnesses to link:",
            "(Up/Down move, Space toggle, a all/none, Enter confirm, q cancel)",
            "",
        ]
        for idx, spec in enumerate(HARNESSES):
            pointer = ">" if idx == cursor else " "
            box = "[x]" if selected[idx] else "[ ]"
            tag = " (detected)" if spec.key in detected else ""
            raw_lines.append(f"  {pointer} {box} {spec.label}{tag}")
            raw_lines.append(f"      {spec.summary}")
        raw_lines.append("")
        selected_labels = ", ".join(HARNESSES[i].label for i, on in enumerate(selected) if on) or "none"
        raw_lines.append(f"  {notice}" if notice else f"  Selected: {selected_labels}")

        fitted_lines = [_fit_line(line, max_width) for line in raw_lines]

        chunks: list[str] = []
        if last_lines:
            rows_up = _visual_row_count(last_lines, cols)
            chunks.append(f"\x1b[{rows_up}A\r")
        for line in fitted_lines:
            chunks.append(f"\x1b[2K{line}\n")
        chunks.append("\x1b[J")

        sys.stdout.write("".join(chunks))
        sys.stdout.flush()
        last_lines = fitted_lines

    sys.stdout.write("\x1b[?25l")  # hide cursor
    try:
        render()
        while True:
            key = _read_key()
            changed = True
            prev_notice = notice
            notice = ""
            if key in ("UP", "k", "K"):
                cursor = (cursor - 1) % len(HARNESSES)
            elif key in ("DOWN", "j", "J"):
                cursor = (cursor + 1) % len(HARNESSES)
            elif key == " ":
                selected[cursor] = not selected[cursor]
            elif key in ("a", "A"):
                target_state = not all(selected)
                selected = [target_state] * len(HARNESSES)
            elif key in ("q", "Q", "ESC"):
                return []
            elif key == "ENTER":
                chosen = [HARNESSES[i].key for i, on in enumerate(selected) if on]
                if not chosen:
                    notice = "Select at least one harness (Space to toggle, q to cancel)."
                else:
                    if prev_notice:
                        render()
                    return chosen
            else:
                changed = bool(prev_notice)
            if changed:
                render()
    finally:
        sys.stdout.write("\x1b[?25h")  # restore cursor
        sys.stdout.flush()



def parse_harness_args(values: list[str]) -> list[str]:
    """Parse repeatable, comma-, or space-separated --harness values preserving order."""
    selected: list[str] = []
    seen: set[str] = set()
    for val in values:
        for raw_token in val.replace(",", " ").split():
            token = raw_token.strip().lower()
            if not token:
                continue
            if token == "all":
                for key in HARNESS_KEYS:
                    if key not in seen:
                        seen.add(key)
                        selected.append(key)
                continue
            if token not in HARNESS_BY_KEY:
                valid = ", ".join(HARNESS_KEYS)
                raise ValueError(f"Unknown harness '{token}'. Accepted harnesses: {valid}")
            if token not in seen:
                seen.add(token)
                selected.append(token)
    return selected


def plan_links(
    selected: list[str],
    src: Path,
    dev: Path,
    homes: dict[str, Path],
) -> tuple[list[tuple[Path, Path]], bool]:
    """Build the deduplicated ordered list of (target, dest) links for selected harnesses.

    Returns (links, needs_claude_import).
    """
    selected_set = set(selected)
    links: list[tuple[Path, Path]] = []
    seen_dests: set[Path] = set()

    def add(target: Path, dest: Path) -> None:
        if dest not in seen_dests:
            seen_dests.add(dest)
            links.append((target, dest))

    skills_dir = src / "skills"
    skills = sorted(p for p in skills_dir.iterdir() if p.is_dir()) if skills_dir.is_dir() else []

    if selected_set:
        add(src / "AGENTS.md", dev / "AGENTS.md")

    needs_claude_import = "claude" in selected_set

    if "claude" in selected_set:
        claude_home = homes["claude"]
        for skill in skills:
            add(skill, claude_home / "skills" / skill.name)
        commands_dir = src / "commands"
        if commands_dir.is_dir():
            for cmd in sorted(commands_dir.glob("*.md")):
                add(cmd, claude_home / "commands" / cmd.name)

    if "codex" in selected_set:
        codex_home = homes["codex"]
        for skill in skills:
            add(skill, codex_home / "skills" / skill.name)
        codex_rules = src / "integrations" / "codex.rules"
        if codex_rules.is_file():
            add(codex_rules, codex_home / "rules" / "shared.rules")

    if "cline" in selected_set:
        agents_home = homes["agents"]
        cline_home = homes["cline"]
        add(src / "AGENTS.md", agents_home / "AGENTS.md")
        for skill in skills:
            add(skill, agents_home / "skills" / skill.name)
            add(skill, cline_home / "skills" / skill.name)
        rules_dir = src / "rules"
        if rules_dir.is_dir():
            for rule in sorted(rules_dir.glob("*.md")):
                add(rule, cline_home / "rules" / rule.name)
            lang_dir = rules_dir / "lang"
            if lang_dir.is_dir():
                for lang_rule in sorted(lang_dir.glob("*.md")):
                    add(lang_rule, cline_home / "rules" / "lang" / lang_rule.name)

    if "copilot" in selected_set:
        copilot_home = homes["copilot"]
        agents_home = homes["agents"]
        add(src / "AGENTS.md", copilot_home / "copilot-instructions.md")
        for skill in skills:
            add(skill, copilot_home / "skills" / skill.name)
            add(skill, agents_home / "skills" / skill.name)

    return links, needs_claude_import


def print_harness_list() -> None:
    print("Supported agent harnesses:\n")
    for spec in HARNESSES:
        print(f"  {spec.key:<10} {spec.label}")
        print(f"             {spec.summary}")



def print_post_notes(
    selected: list[str],
    methods: set[str],
    src: Path,
    homes: dict[str, Path],
) -> None:
    selected_set = set(selected)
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

    if "claude" in selected_set:
        claude_snippet = (
            src
            / "integrations"
            / ("claude-settings.windows.snippet.json" if IS_WINDOWS else "claude-settings.snippet.json")
        )
        print("Claude Code manual step (not automated so your existing settings aren't rewritten):")
        print(f"  merge {claude_snippet}")
        print(f"  into  {homes['claude'] / 'settings.json'}")
        print("  to enable the hard command guard for Claude Code.")
        print()

    if "cline" in selected_set:
        print(
            "Cline note: Cline automatically discovers global AGENTS.md in ~/.agents/AGENTS.md, "
            "skills in ~/.agents/skills/ and ~/.cline/skills/, and rules in ~/.cline/rules/ "
            "(including conditional language rules in ~/.cline/rules/lang/). Review and toggle "
            "them in Cline's Rules & Skills panel."
        )
        print()

    if "copilot" in selected_set:
        print(
            "GitHub Copilot note: Personal skills are linked to ~/.copilot/skills/ and "
            "~/.agents/skills/, and global instructions to ~/.copilot/copilot-instructions.md "
            "(plus ~/dev/AGENTS.md for workspaces under ~/dev)."
        )
        print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Link shared ~/dev/.agents config into selected coding agent harnesses.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without touching the filesystem.",
    )
    parser.add_argument(
        "-H",
        "--harness",
        action="append",
        metavar="NAME",
        help=(
            "Harness to link (repeatable or comma-separated). "
            f"Accepted values: {', '.join(HARNESS_KEYS)}, or 'all'."
        ),
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Link all supported harnesses without prompting.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List supported harnesses and what each links, then exit.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list:
        print_harness_list()
        return 0

    src = Path(__file__).resolve().parent.parent  # ~/dev/.agents
    dev = src.parent                              # ~/dev
    home = Path.home()
    homes = resolve_tool_homes(home)
    ts = time.strftime("%Y%m%d%H%M%S")

    if args.all:
        selected = list(HARNESS_KEYS)
    elif args.harness:
        try:
            selected = parse_harness_args(args.harness)
        except ValueError as err:
            parser.error(str(err))
        if not selected:
            parser.error("At least one harness must be specified.")
    else:
        detected = detect_installed_harnesses(homes)
        try:
            selected = prompt_harnesses_tui(detected)
        except KeyboardInterrupt:
            print("\nCancelled.")
            return 130
        if not selected:
            print("Cancelled. No links were created.")
            return 0

    labels = ", ".join(HARNESS_BY_KEY[k].label for k in selected)
    mode = " (dry-run)" if args.dry_run else ""
    print(f"\nLinking for: {labels}{mode}\n")

    links, needs_claude_import = plan_links(selected, src, dev, homes)
    methods: set[str] = set()

    for target, dest in links:
        methods.add(link_path(target, dest, ts, args.dry_run))
        if needs_claude_import and dest == dev / "AGENTS.md":
            ensure_claude_import(dev, args.dry_run)
            needs_claude_import = False

    if needs_claude_import:
        ensure_claude_import(dev, args.dry_run)

    print_post_notes(selected, methods, src, homes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
