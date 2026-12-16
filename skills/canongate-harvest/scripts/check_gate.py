#!/usr/bin/env python3
"""Deterministic post-delivery Hard Gate executed by canongate-harvest."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import subprocess
from typing import Callable

CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]
UNCHECKED_TASK_RE = re.compile(r"^\s*-\s+\[\s\]\s+", re.MULTILINE)
DEFAULT_DONE_STATUSES = frozenset({"done", "released", "closed", "deployed"})


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class GateResult:
    card: str
    passed: bool
    checks: list[CheckResult]

    def to_dict(self) -> dict[str, object]:
        return {
            "card": self.card,
            "passed": self.passed,
            "checks": [c.to_dict() for c in self.checks],
        }


def _default_runner(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def check_merged_pr(
    card: str,
    pr: int | None = None,
    repo: str | None = None,
    runner: CommandRunner = _default_runner,
) -> CheckResult:
    """Verify via GitHub CLI that an associated PR is merged."""
    base_cmd = ["gh", "pr"]
    repo_args = ["-R", repo] if repo else []

    if pr is not None:
        cmd = [*base_cmd, "view", str(pr), *repo_args, "--json", "number,state,mergedAt,baseRefName,url"]
    else:
        cmd = [
            *base_cmd,
            "list",
            *repo_args,
            "--state",
            "merged",
            "--search",
            card,
            "--limit",
            "5",
            "--json",
            "number,title,state,mergedAt,baseRefName,url",
        ]

    try:
        proc = runner(cmd)
    except FileNotFoundError:
        return CheckResult("merged-pr", False, "gh CLI not found in PATH")

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip() or f"exit code {proc.returncode}"
        return CheckResult("merged-pr", False, f"gh query failed: {err}")

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return CheckResult("merged-pr", False, f"invalid JSON from gh: {exc}")

    if pr is not None:
        if payload.get("state") == "MERGED" and payload.get("mergedAt"):
            return CheckResult(
                "merged-pr",
                True,
                f"PR #{payload['number']} merged into {payload.get('baseRefName', 'default')} at {payload['mergedAt']}",
            )
        return CheckResult(
            "merged-pr",
            False,
            f"PR #{pr} is not merged (state={payload.get('state', 'UNKNOWN')})",
        )

    matches = [item for item in payload if item.get("state") == "MERGED" and item.get("mergedAt")]
    if matches:
        first = matches[0]
        return CheckResult(
            "merged-pr",
            True,
            f"PR #{first['number']} matching '{card}' merged at {first['mergedAt']}",
        )
    return CheckResult("merged-pr", False, f"no merged PR found matching '{card}'")


def check_openspec_archive(card: str, openspec_dir: Path) -> CheckResult:
    """Verify an archived OpenSpec change exists for the card with no unchecked tasks."""
    archive_root = openspec_dir / "changes" / "archive"
    if not archive_root.is_dir():
        return CheckResult("openspec-archive", False, f"archive directory not found: {archive_root}")

    needle = card.lower()
    matched_dir: Path | None = None
    for entry in sorted(archive_root.iterdir(), reverse=True):
        if not entry.is_dir():
            continue
        if needle in entry.name.lower():
            matched_dir = entry
            break
        proposal = entry / "proposal.md"
        if proposal.is_file() and needle in proposal.read_text(encoding="utf-8").lower():
            matched_dir = entry
            break

    if matched_dir is None:
        return CheckResult("openspec-archive", False, f"no archived OpenSpec change matching '{card}' in {archive_root}")

    tasks_file = matched_dir / "tasks.md"
    if tasks_file.is_file():
        unchecked = UNCHECKED_TASK_RE.findall(tasks_file.read_text(encoding="utf-8"))
        if unchecked:
            return CheckResult(
                "openspec-archive",
                False,
                f"archived change '{matched_dir.name}' still has {len(unchecked)} unchecked task(s)",
            )

    return CheckResult("openspec-archive", True, f"verified archived change '{matched_dir.name}'")


def check_ticket_status(status: str, done_statuses: set[str]) -> CheckResult:
    """Verify ticket status belongs to the configured set of completed states."""
    normalized = status.strip().lower()
    if normalized in done_statuses:
        return CheckResult("ticket-status", True, f"ticket status '{status}' is complete")
    allowed = ", ".join(sorted(done_statuses))
    return CheckResult("ticket-status", False, f"ticket status '{status}' is not in completed states ({allowed})")


def evaluate_gate(
    card: str,
    *,
    pr: int | None = None,
    repo: str | None = None,
    openspec_dir: Path = Path("openspec"),
    ticket_status: str | None = None,
    done_statuses: set[str] | None = None,
    runner: CommandRunner = _default_runner,
) -> GateResult:
    """Run all mandatory delivery checks; fails closed if any check fails."""
    checks: list[CheckResult] = [
        check_merged_pr(card, pr=pr, repo=repo, runner=runner),
        check_openspec_archive(card, openspec_dir),
    ]

    if ticket_status is not None:
        valid_states = {s.lower() for s in (done_statuses or set(DEFAULT_DONE_STATUSES))}
        checks.append(check_ticket_status(ticket_status, valid_states))

    return GateResult(card=card, passed=all(c.passed for c in checks), checks=checks)


def _load_config() -> dict[str, object]:
    cfg = Path("canongate.json")
    if cfg.is_file():
        return json.loads(cfg.read_text(encoding="utf-8"))
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify delivery Hard Gate before canongate-harvest.")
    parser.add_argument("--card", required=True, help="Ticket or change identifier (e.g., ENG-123)")
    parser.add_argument("--pr", type=int, help="Specific GitHub PR number")
    parser.add_argument("--repo", help="GitHub repository in owner/name format")
    parser.add_argument("--openspec-dir", help="Path to openspec directory")
    parser.add_argument("--ticket-status", help="Current ticket status fetched from tracker/MCP")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    cfg = _load_config()
    openspec_dir = Path(args.openspec_dir or str(cfg.get("openspecDir", "openspec")))
    done_statuses = {str(s).lower() for s in cfg.get("doneStatuses", DEFAULT_DONE_STATUSES)}

    result = evaluate_gate(
        args.card,
        pr=args.pr,
        repo=args.repo,
        openspec_dir=openspec_dir,
        ticket_status=args.ticket_status,
        done_statuses=done_statuses,
    )

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        label = "PASS" if result.passed else "BLOCKED"
        print(f"Gate [{label}] for {result.card}")
        for check in result.checks:
            marker = "OK" if check.passed else "FAIL"
            print(f"  [{marker}] {check.name}: {check.detail}")

    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
