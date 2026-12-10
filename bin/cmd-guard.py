#!/usr/bin/env python3
"""Shell-command guard for coding agents.

Two modes:
  1. Hook (default): reads a Claude Code PreToolUse JSON payload on stdin and prints a
     permission decision. Wire it up via integrations/claude-settings.snippet.json.
  2. Test:  cmd-guard.py --test '<command>'   -> prints deny/ask/allow/pass + reason.

Policy lives in ../policy/commands.policy (override with AGENT_GUARD_POLICY).
Set AGENT_GUARD_AUTO_ALLOW=1 to auto-approve commands matching `allow` rules.
Fails open (no opinion) if the payload or policy can't be read, and logs why.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICY = Path(os.environ.get("AGENT_GUARD_POLICY", HERE.parent / "policy" / "commands.policy"))
LOG = Path(os.environ.get("AGENT_GUARD_LOG", Path.home() / ".cache" / "agent-guard.log"))
AUTO_ALLOW = os.environ.get("AGENT_GUARD_AUTO_ALLOW") == "1"

GIT = r"\bgit(?:\s+(?:-C\s+\S+|-c\s+\S+|--no-pager))*\s+"
RANK = {"allow": 0, "pass": 1, "ask": 2, "deny": 3}


def load_rules():
    rules = []
    for n, raw in enumerate(POLICY.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(" :: ", 2)]
        if len(parts) != 3 or parts[0] not in ("allow", "ask", "deny"):
            print(f"[cmd-guard] policy line {n} ignored: {line}", file=sys.stderr)
            continue
        decision, reason, rx = parts
        try:
            rules.append((decision, reason, re.compile(rx.replace("{GIT}", GIT), re.I)))
        except re.error as e:
            print(f"[cmd-guard] bad regex on line {n}: {e}", file=sys.stderr)
    return rules


def evaluate(cmd, rules):
    pieces = [p.strip() for p in re.split(r"&&|\|\||[;|\n]", cmd) if p.strip()]
    worst = ("pass", "no policy match")
    for text in [cmd] + pieces:
        for decision, reason, rx in rules:
            if decision != "allow" and rx.search(text) and RANK[decision] > RANK[worst[0]]:
                worst = (decision, reason)
    if worst[0] == "pass" and AUTO_ALLOW and pieces:
        has_meta = re.search(r"[<>`]|\$\(", cmd)
        allow_rx = [rx for d, _, rx in rules if d == "allow"]
        if not has_meta and all(any(rx.search(p) for rx in allow_rx) for p in pieces):
            worst = ("allow", "read-only command")
    return worst


def log(decision, reason, cmd):
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{decision}\t{reason}\t{cmd[:300]!r}\n")
    except OSError:
        pass


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--test":
        decision, reason = evaluate(sys.argv[2], load_rules())
        print(f"{decision}: {reason}")
        return

    try:
        payload = json.load(sys.stdin)
        cmd = (payload.get("tool_input") or {}).get("command", "")
        rules = load_rules()
    except Exception as e:  # fail open, but leave a trace
        log("error", str(e), "")
        return
    if not cmd:
        return

    decision, reason = evaluate(cmd, rules)
    if decision != "pass":
        log(decision, reason, cmd)
    if decision == "deny":
        why = (f"Blocked by command policy: {reason}. Do not retry with a reworded, split, "
               "or wrapped version. Tell the user what you were trying to do and ask, or "
               "choose a non-destructive alternative.")
    elif decision == "ask":
        why = f"Needs confirmation: {reason}."
    elif decision == "allow":
        why = reason
    else:
        return  # no opinion: the agent's normal permission flow and rules apply
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": why,
    }}))


if __name__ == "__main__":
    main()
