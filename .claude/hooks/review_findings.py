"""Findings-Log für /implement-workflow: reviewer priorisiert, implementer quittiert, Gate prüft.

Das Log liegt in `.review/findings.json` (gitignored). Aufruf immer aus dem Projektordner:

    uv run python .claude/hooks/review_findings.py <befehl> ...

Befehle:
    init <issue>                         Log für ein Issue anlegen (Orchestrator)
    round                                nächste Fix-Runde zählen, bricht nach MAX_FIX_ROUNDS ab
    add --severity S --axis A --where W --text T   Finding anlegen (reviewer), gibt die ID aus
    fix <id> --note N                    als behoben melden (implementer)
    dispute <id> --note N                als nicht zutreffend begründen (implementer)
    close <id> [--note N]                Behebung/Begründung bestätigen (reviewer; User-Entscheid)
    reopen <id> --note N                 Behebung/Begründung zurückweisen (reviewer)
    list [--unresolved]                  Findings als Tabelle
    gate                                 Exit 0, wenn kein critical/major mehr offen ist
    hook                                 Hook für .claude/settings.json:
                                         SubagentStop des reviewer: lässt ihn den Gate-Bericht
                                         an seine Rückgabe hängen
                                         (PostToolUse feuert bei Hintergrund-Agents
                                         schon beim Start)
                                         PreToolUse vor dem committer: blockt bei rotem Gate
    archive                              Log nach `.review/archive/` verschieben (nach dem Commit)

Status: open → fixed | disputed → closed (oder per reopen zurück auf open).
Das Gate verlangt für jedes critical/major-Finding den Status closed; minor darf offen bleiben.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, NoReturn

MAX_FIX_ROUNDS = 3
SEVERITIES = ("critical", "major", "minor")
BLOCKING = ("critical", "major")
AXES = ("standards", "spec", "checks", "human")

ROOT = Path(__file__).resolve().parents[2]
LOG = Path(os.environ.get("REVIEW_FINDINGS_FILE", ROOT / ".review" / "findings.json"))

Finding = dict[str, Any]
Log = dict[str, Any]


def fail(message: str, code: int = 1) -> NoReturn:
    print(message, file=sys.stderr)
    sys.exit(code)


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load() -> Log:
    if not LOG.exists():
        fail(f"Kein Findings-Log unter {LOG}. Erst `init <issue>` ausführen.")
    return json.loads(LOG.read_text(encoding="utf-8"))


def save(log: Log) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(log, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def find(log: Log, finding_id: str) -> Finding:
    for finding in log["findings"]:
        if finding["id"] == finding_id.upper():
            return finding
    fail(f"Finding {finding_id} gibt es nicht.")


def transition(log: Log, finding_id: str, allowed: tuple[str, ...], status: str, note: str) -> None:
    finding = find(log, finding_id)
    if finding["status"] not in allowed:
        fail(f"{finding['id']} ist {finding['status']}; {status} geht nur aus {'/'.join(allowed)}.")
    finding["status"] = status
    finding["history"].append(
        {"status": status, "round": log["fix_rounds"], "note": note, "at": now()}
    )
    save(log)
    print(f"{finding['id']}: {status}")


def blocking(log: Log) -> list[Finding]:
    return [f for f in log["findings"] if f["severity"] in BLOCKING and f["status"] != "closed"]


def table(findings: list[Finding]) -> str:
    if not findings:
        return "(keine Findings)"
    rows = [
        "| ID | Prio | Achse | Status | Ort | Befund | Letzte Notiz |",
        "|---|---|---|---|---|---|---|",
    ]
    for f in findings:
        note = f["history"][-1]["note"] if f["history"] else ""
        rows.append(
            f"| {f['id']} | {f['severity']} | {f['axis']} | {f['status']} | {f['where']} "
            f"| {f['text']} | {note} |"
        )
    return "\n".join(rows)


def gate_report(log: Log) -> tuple[bool, str]:
    open_blocking = blocking(log)
    head = f"Issue #{log['issue']}, Fix-Runden {log['fix_rounds']}/{MAX_FIX_ROUNDS}"
    if not open_blocking:
        minors = [f for f in log["findings"] if f["status"] != "closed"]
        return True, f"GATE: PASS ({head}); nicht geschlossene minor-Findings: {len(minors)}"
    lines = [
        f"GATE: FAIL ({head}); nicht geschlossene critical/major-Findings:",
        table(open_blocking),
    ]
    if log["fix_rounds"] >= MAX_FIX_ROUNDS:
        lines.append("Fix-Runden ausgeschöpft: ins Human Review, der User entscheidet je Finding.")
    else:
        lines.append("Nächste Fix-Runde starten (`round`, dann implementer mit diesen IDs).")
    return False, "\n".join(lines)


def cmd_init(args: argparse.Namespace) -> None:
    if LOG.exists():
        log = load()
        if log["issue"] == args.issue:
            print(
                f"Log für Issue #{args.issue} existiert bereits (Fix-Runden {log['fix_rounds']})."
            )
            return
        fail(f"Log für Issue #{log['issue']} ist noch aktiv. Erst `archive` ausführen.")
    save({"issue": args.issue, "fix_rounds": 0, "created": now(), "findings": []})
    print(f"Log für Issue #{args.issue} angelegt: {LOG}")


def cmd_round(_: argparse.Namespace) -> None:
    log = load()
    if log["fix_rounds"] >= MAX_FIX_ROUNDS:
        fail(
            f"Bereits {MAX_FIX_ROUNDS} Fix-Runden. Weiter ins Human Review.\n" + gate_report(log)[1]
        )
    log["fix_rounds"] += 1
    save(log)
    print(f"Fix-Runde {log['fix_rounds']}/{MAX_FIX_ROUNDS}")


def cmd_add(args: argparse.Namespace) -> None:
    log = load()
    finding_id = f"R{len(log['findings']) + 1}"
    log["findings"].append(
        {
            "id": finding_id,
            "severity": args.severity,
            "axis": args.axis,
            "where": args.where,
            "text": args.text,
            "status": "open",
            "found_in_round": log["fix_rounds"],
            "history": [{"status": "open", "round": log["fix_rounds"], "note": "", "at": now()}],
        }
    )
    save(log)
    print(finding_id)


def cmd_fix(args: argparse.Namespace) -> None:
    transition(load(), args.id, ("open",), "fixed", args.note)


def cmd_dispute(args: argparse.Namespace) -> None:
    transition(load(), args.id, ("open",), "disputed", args.note)


def cmd_close(args: argparse.Namespace) -> None:
    transition(load(), args.id, ("open", "fixed", "disputed"), "closed", args.note)


def cmd_reopen(args: argparse.Namespace) -> None:
    transition(load(), args.id, ("fixed", "disputed", "closed"), "open", args.note)


def cmd_list(args: argparse.Namespace) -> None:
    log = load()
    findings = log["findings"]
    if args.unresolved:
        findings = [f for f in findings if f["status"] != "closed"]
    print(f"Issue #{log['issue']}, Fix-Runden {log['fix_rounds']}/{MAX_FIX_ROUNDS}")
    print(table(findings))


def cmd_gate(_: argparse.Namespace) -> None:
    passed, report = gate_report(load())
    print(report)
    sys.exit(0 if passed else 1)


def cmd_hook(_: argparse.Namespace) -> None:
    event: dict[str, Any] = json.loads(sys.stdin.read() or "{}")
    if not LOG.exists():
        sys.exit(0)
    hook_event = event.get("hook_event_name")
    if hook_event == "SubagentStop" and event.get("agent_type") == "reviewer":
        # Die Ausgabe von SubagentStop erreicht nur den reviewer, nicht den Orchestrator.
        # Beim ersten Stopp hält "block" ihn an und lässt ihn den Gate-Bericht anhängen;
        # beim zweiten Stopp (stop_hook_active) darf er enden. Entscheiden tut der
        # Orchestrator trotzdem mit einem eigenen `gate`-Aufruf.
        if event.get("stop_hook_active"):
            sys.exit(0)
        _, report = gate_report(load())
        reason = (
            "Findings-Gate nach deinem Review. Schreib keine Findings mehr. Gib deinen "
            "Abschlussbericht erneut aus und beende ihn mit diesem Block, wörtlich:\n\n" + report
        )
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
        sys.exit(0)
    tool_input: dict[str, Any] = event.get("tool_input") or {}
    agent = tool_input.get("subagent_type")
    if hook_event == "PreToolUse" and agent == "committer":
        passed, report = gate_report(load())
        if not passed:
            fail("committer blockiert durch das Findings-Gate.\n" + report, code=2)
    sys.exit(0)


def cmd_archive(_: argparse.Namespace) -> None:
    log = load()
    target = LOG.parent / "archive" / f"f{log['issue']}-{datetime.now():%Y%m%d-%H%M%S}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    LOG.replace(target)
    print(f"Archiviert: {target}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init")
    p.add_argument("issue", type=int)
    p.set_defaults(func=cmd_init)

    sub.add_parser("round").set_defaults(func=cmd_round)

    p = sub.add_parser("add")
    p.add_argument("--severity", required=True, choices=SEVERITIES)
    p.add_argument("--axis", required=True, choices=AXES)
    p.add_argument("--where", required=True, help="datei:zeile oder Befehl")
    p.add_argument("--text", required=True)
    p.set_defaults(func=cmd_add)

    for name, func, note_required in (
        ("fix", cmd_fix, True),
        ("dispute", cmd_dispute, True),
        ("close", cmd_close, False),
        ("reopen", cmd_reopen, True),
    ):
        p = sub.add_parser(name)
        p.add_argument("id")
        p.add_argument("--note", required=note_required, default="")
        p.set_defaults(func=func)

    p = sub.add_parser("list")
    p.add_argument("--unresolved", action="store_true")
    p.set_defaults(func=cmd_list)

    sub.add_parser("gate").set_defaults(func=cmd_gate)
    sub.add_parser("hook").set_defaults(func=cmd_hook)
    sub.add_parser("archive").set_defaults(func=cmd_archive)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
