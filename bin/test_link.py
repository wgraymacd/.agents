#!/usr/bin/env python3
"""Unit tests for bin/link.py harness selection and linking behavior."""

from __future__ import annotations

import importlib.util
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock


def _load_link_module():
    link_path = Path(__file__).resolve().parent / "link.py"
    spec = importlib.util.spec_from_file_location("link_cli", link_path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


link = _load_link_module()


class TestHarnessSelectionParsing(unittest.TestCase):
    def test_parse_harness_args_comma_and_repeatable(self) -> None:
        self.assertEqual(
            link.parse_harness_args(["cline,copilot", "cline"]),
            ["cline", "copilot"],
        )

    def test_parse_harness_args_all(self) -> None:
        self.assertEqual(link.parse_harness_args(["all"]), list(link.HARNESS_KEYS))

    def test_parse_harness_args_rejects_unknown(self) -> None:
        with self.assertRaises(ValueError):
            link.parse_harness_args(["cline,nonexistent"])

    def test_parse_selection_text_numbers_names_and_all(self) -> None:
        self.assertEqual(
            link.parse_selection_text("3, 4", link.HARNESSES),
            ["cline", "copilot"],
        )
        self.assertEqual(
            link.parse_selection_text("copilot cline", link.HARNESSES),
            ["copilot", "cline"],
        )
        self.assertEqual(
            link.parse_selection_text("all", link.HARNESSES),
            list(link.HARNESS_KEYS),
        )
        with self.assertRaises(ValueError):
            link.parse_selection_text("99", link.HARNESSES)


class TestPlanLinksAndExecution(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.dev = self.root / "dev"
        self.src = self.dev / ".agents"
        self.home = self.root / "home"

        (self.src / "AGENTS.md").parent.mkdir(parents=True, exist_ok=True)
        (self.src / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
        (self.src / "skills" / "demo-skill").mkdir(parents=True)
        (self.src / "skills" / "demo-skill" / "SKILL.md").write_text("# demo\n", encoding="utf-8")
        (self.src / "commands").mkdir()
        (self.src / "commands" / "risk-check.md").write_text("# risk\n", encoding="utf-8")
        (self.src / "integrations").mkdir()
        (self.src / "integrations" / "codex.rules").write_text("# codex\n", encoding="utf-8")
        (self.src / "rules" / "lang").mkdir(parents=True)
        (self.src / "rules" / "general.md").write_text("# general\n", encoding="utf-8")
        (self.src / "rules" / "lang" / "python.md").write_text("# py\n", encoding="utf-8")

        self.homes = {
            "claude": self.home / ".claude",
            "codex": self.home / ".codex",
            "cline": self.home / ".cline",
            "copilot": self.home / ".copilot",
            "agents": self.home / ".agents",
        }

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_plan_cline_and_copilot_only(self) -> None:
        links, needs_claude_import = link.plan_links(
            ["cline", "copilot"], self.src, self.dev, self.homes
        )
        dests = [dest for _, dest in links]

        self.assertEqual(len(dests), len(set(dests)))
        self.assertFalse(needs_claude_import)

        self.assertIn(self.dev / "AGENTS.md", dests)
        self.assertIn(self.homes["agents"] / "AGENTS.md", dests)
        self.assertIn(self.homes["agents"] / "skills" / "demo-skill", dests)
        self.assertIn(self.homes["cline"] / "skills" / "demo-skill", dests)
        self.assertIn(self.homes["cline"] / "rules" / "general.md", dests)
        self.assertIn(self.homes["cline"] / "rules" / "lang" / "python.md", dests)
        self.assertIn(self.homes["copilot"] / "copilot-instructions.md", dests)
        self.assertIn(self.homes["copilot"] / "skills" / "demo-skill", dests)

        for dest in dests:
            self.assertFalse(str(dest).startswith(str(self.homes["claude"])))
            self.assertFalse(str(dest).startswith(str(self.homes["codex"])))

    def test_plan_claude_only_includes_claude_import(self) -> None:
        links, needs_claude_import = link.plan_links(
            ["claude"], self.src, self.dev, self.homes
        )
        dests = [dest for _, dest in links]
        self.assertTrue(needs_claude_import)
        self.assertIn(self.dev / "AGENTS.md", dests)
        self.assertIn(self.homes["claude"] / "skills" / "demo-skill", dests)
        self.assertIn(self.homes["claude"] / "commands" / "risk-check.md", dests)
        for key in ("codex", "cline", "copilot", "agents"):
            for dest in dests:
                self.assertFalse(str(dest).startswith(str(self.homes[key])))

    def test_end_to_end_real_linking_only_creates_selected_harnesses(self) -> None:
        links, needs_claude = link.plan_links(
            ["cline", "copilot"], self.src, self.dev, self.homes
        )
        self.assertFalse(needs_claude)

        buf = io.StringIO()
        with redirect_stdout(buf):
            for target, dest in links:
                link.link_path(target, dest, "20261215000000", dry_run=False)

        self.assertTrue((self.dev / "AGENTS.md").exists())
        self.assertFalse((self.dev / "CLAUDE.md").exists())
        self.assertFalse(self.homes["claude"].exists())
        self.assertFalse(self.homes["codex"].exists())
        self.assertTrue((self.homes["cline"] / "rules" / "general.md").exists())
        self.assertTrue((self.homes["cline"] / "skills" / "demo-skill" / "SKILL.md").exists())
        self.assertTrue((self.homes["copilot"] / "copilot-instructions.md").exists())
        self.assertTrue((self.homes["copilot"] / "skills" / "demo-skill" / "SKILL.md").exists())
        self.assertTrue((self.homes["agents"] / "skills" / "demo-skill" / "SKILL.md").exists())

        # Re-running is idempotent
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            for target, dest in links:
                method = link.link_path(target, dest, "20261215000001", dry_run=False)
                self.assertEqual(method, "ok")

    def test_fallback_prompt_cancel_returns_empty(self) -> None:
        buf = io.StringIO()
        with mock.patch("builtins.input", return_value="q"), redirect_stdout(buf):
            self.assertEqual(link.prompt_harnesses_fallback(set()), [])

    def test_fallback_prompt_selects_harnesses(self) -> None:
        buf = io.StringIO()
        with mock.patch("builtins.input", return_value="3,4"), redirect_stdout(buf):
            self.assertEqual(link.prompt_harnesses_fallback(set()), ["cline", "copilot"])

    def test_list_flag_exits_zero(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = link.main(["--list"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        for key in link.HARNESS_KEYS:
            self.assertIn(key, out)

    def test_interactive_dry_run_via_piped_stdin(self) -> None:
        env = {
            "CLAUDE_HOME": str(self.homes["claude"]),
            "CODEX_HOME": str(self.homes["codex"]),
            "CLINE_HOME": str(self.homes["cline"]),
            "COPILOT_HOME": str(self.homes["copilot"]),
            "AGENTS_HOME": str(self.homes["agents"]),
        }
        buf = io.StringIO()
        with (
            mock.patch.dict(os.environ, env, clear=False),
            mock.patch("builtins.input", return_value="cline,copilot"),
            mock.patch.object(link.sys.stdin, "isatty", return_value=False),
            redirect_stdout(buf),
        ):
            rc = link.main(["--dry-run"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("Linking for: Cline, GitHub Copilot (dry-run)", out)
        self.assertNotIn("Claude Code manual step", out)
        self.assertFalse(self.homes["cline"].exists())
        self.assertFalse(self.homes["copilot"].exists())

    def test_fit_line_and_visual_row_count(self) -> None:
        self.assertEqual(link._fit_line("hello", 10), "hello")
        self.assertEqual(link._fit_line("abcdefghij", 7), "abcd...")
        self.assertEqual(link._fit_line("abcdef", 3), "abc")
        self.assertEqual(link._visual_row_count(["", "abc", "abcdef"], 3), 4)

    def test_tui_redraw_fits_narrow_terminal_and_clears_in_place(self) -> None:
        keys = iter(["DOWN", " ", "ENTER"])
        buf = io.StringIO()
        term_size = os.terminal_size((60, 24))
        with (
            redirect_stdout(buf),
            mock.patch.object(link.sys.stdin, "isatty", return_value=True),
            mock.patch.object(link.sys.stdout, "isatty", return_value=True),
            mock.patch.object(link, "_enable_windows_ansi", return_value=True),
            mock.patch.object(link.shutil, "get_terminal_size", return_value=term_size),
            mock.patch.object(link, "_read_key", side_effect=lambda: next(keys)),
        ):
            chosen = link.prompt_harnesses_tui({"claude", "codex"})

        self.assertEqual(chosen, ["claude"])
        out = buf.getvalue()
        # Every rendered content line must be <= cols - 1 (59) so it never wraps.
        for chunk in out.split("\x1b[2K")[1:]:
            line = chunk.split("\n", 1)[0]
            self.assertLessEqual(len(line), 59, f"Line exceeded narrow width: {line!r}")
        # 13 rendered lines -> redraw moves cursor up 13 rows and clears below with ESC[J.
        self.assertIn("\x1b[13A\r", out)
        self.assertIn("\x1b[J", out)


if __name__ == "__main__":
    unittest.main()
