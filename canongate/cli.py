"""Command-line interface for Canongate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from canongate import __version__
from canongate.gate import evaluate_gate
from canongate.linter import lint_context, lint_skills

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = {
    "contextDir": "domain-context",
    "openspecDir": "openspec",
    "maxContextLines": 300,
    "doneStatuses": ["done", "released", "closed", "deployed"],
}


def _copy_tree(src: Path, dst: Path, force: bool = False) -> list[Path]:
    copied: list[Path] = []
    for item in sorted(src.rglob("*")):
        rel = item.relative_to(src)
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        if target.exists() and not force:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        copied.append(target)
    return copied


def _load_config(start_dir: Path) -> dict[str, object]:
    cfg_path = start_dir / "canongate.json"
    if not cfg_path.is_file():
        return dict(DEFAULT_CONFIG)
    loaded = json.loads(cfg_path.read_text(encoding="utf-8"))
    return {**DEFAULT_CONFIG, **loaded}


def cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.target).resolve()
    target.mkdir(parents=True, exist_ok=True)

    context_tpl = REPO_ROOT / "templates" / "domain-context"
    schema_tpl = REPO_ROOT / "openspec" / "schemas" / "canongate"
    skills_src = REPO_ROOT / "skills"

    context_dest = target / args.context_dir
    schema_dest = target / "openspec" / "schemas" / "canongate"

    created: list[Path] = []
    created.extend(_copy_tree(context_tpl, context_dest, force=args.force))
    created.extend(_copy_tree(schema_tpl, schema_dest, force=args.force))

    openspec_cfg = target / "openspec" / "config.yaml"
    if not openspec_cfg.exists() or args.force:
        openspec_cfg.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / "templates" / "openspec-config.yaml", openspec_cfg)
        created.append(openspec_cfg)

    cfg_path = target / "canongate.json"
    if not cfg_path.exists() or args.force:
        cfg = {**DEFAULT_CONFIG, "contextDir": args.context_dir}
        cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        created.append(cfg_path)

    if args.install_skills:
        skills_dest = target / args.install_skills
        created.extend(_copy_tree(skills_src, skills_dest, force=args.force))

    print(f"Initialized Canongate in {target} ({len(created)} file(s) written).")
    print(f"  Context pack:    {context_dest}")
    print(f"  OpenSpec schema: {schema_dest}")
    if args.install_skills:
        print(f"  Agent skills:    {target / args.install_skills}")
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    cfg = _load_config(Path.cwd())
    max_lines = args.max_lines if args.max_lines is not None else int(cfg["maxContextLines"])
    findings = []

    if args.context_dir or not args.skills_dir:
        ctx_path = Path(args.context_dir or str(cfg["contextDir"]))
        findings.extend(lint_context(ctx_path, max_lines=max_lines))

    if args.skills_dir:
        findings.extend(lint_skills(Path(args.skills_dir)))

    errors = [f for f in findings if f.level == "error"]
    warnings = [f for f in findings if f.level == "warning"]
    failed = bool(errors or (args.strict and warnings))

    if args.json:
        print(json.dumps({"passed": not failed, "findings": [f.to_dict() for f in findings]}, indent=2))
    else:
        for finding in findings:
            print(f"[{finding.level.upper()}] {finding.path}: {finding.message}")
        if not findings:
            print("OK: no findings.")

    return 1 if failed else 0


def _search_python(query: str, context_dir: Path, include_staging: bool) -> list[str]:
    pattern = re.compile(query, re.IGNORECASE)
    hits: list[str] = []
    for md_file in sorted(context_dir.rglob("*.md")):
        rel = md_file.relative_to(context_dir)
        if not include_staging and "staging" in rel.parts:
            continue
        for idx, line in enumerate(md_file.read_text(encoding="utf-8").splitlines(), start=1):
            if pattern.search(line):
                hits.append(f"{rel}:{idx}:{line}")
    return hits


def cmd_search(args: argparse.Namespace) -> int:
    cfg = _load_config(Path.cwd())
    context_dir = Path(args.context_dir or str(cfg["contextDir"]))
    if not context_dir.is_dir():
        print(f"Error: context directory not found: {context_dir}", file=sys.stderr)
        return 1

    rg_bin = shutil.which("rg")
    if rg_bin:
        cmd = [rg_bin, "-n", "-i", "--glob", "*.md"]
        if not args.include_staging:
            cmd.extend(["--glob", "!staging/**"])
        cmd.extend([args.query, "."])
        proc = subprocess.run(cmd, cwd=context_dir, capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            print(proc.stdout.rstrip())
            return 0
        if proc.returncode == 1:
            return 0
        print(proc.stderr.strip(), file=sys.stderr)
        return proc.returncode

    try:
        hits = _search_python(args.query, context_dir, args.include_staging)
    except re.error as exc:
        print(f"Error: invalid regex pattern: {exc}", file=sys.stderr)
        return 2
    if hits:
        print("\n".join(hits))
    return 0


def cmd_check_gate(args: argparse.Namespace) -> int:
    cfg = _load_config(Path.cwd())
    openspec_dir = Path(args.openspec_dir or str(cfg["openspecDir"]))
    done_statuses = {str(s).lower() for s in cfg.get("doneStatuses", DEFAULT_CONFIG["doneStatuses"])}

    result = evaluate_gate(
        args.card,
        pr=args.pr,
        repo=args.repo,
        openspec_dir=openspec_dir,
        require_archive=not args.skip_archive_check,
        ticket_status=args.ticket_status,
        done_statuses=done_statuses,
    )

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        status_label = "PASS" if result.passed else "BLOCKED"
        print(f"Gate [{status_label}] for {result.card}")
        for check in result.checks:
            marker = "OK" if check.passed else "FAIL"
            print(f"  [{marker}] {check.name}: {check.detail}")

    return 0 if result.passed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="canongate",
        description="Local-first refinement harness and factual domain-memory CLI.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold domain-context, OpenSpec schema, and optional skills")
    p_init.add_argument("target", nargs="?", default=".", help="Target repository directory (default: .)")
    p_init.add_argument("--context-dir", default="domain-context", help="Relative path for domain-context pack")
    p_init.add_argument(
        "--install-skills",
        metavar="DIR",
        help="Also copy Agent Skills into DIR (e.g., .agents/skills or .claude/skills)",
    )
    p_init.add_argument("--force", action="store_true", help="Overwrite existing files")
    p_init.set_defaults(func=cmd_init)

    p_lint = sub.add_parser("lint", help="Validate domain-context rules, budget, secrets, and skills")
    p_lint.add_argument("context_dir", nargs="?", help="Path to domain-context directory")
    p_lint.add_argument("--skills-dir", help="Also validate Agent Skills directory")
    p_lint.add_argument("--max-lines", type=int, help="Context line budget per domain file")
    p_lint.add_argument("--strict", action="store_true", help="Fail on warnings as well as errors")
    p_lint.add_argument("--json", action="store_true", help="Emit JSON output")
    p_lint.set_defaults(func=cmd_lint)

    p_search = sub.add_parser("search", help="Search canonical domain-context (excludes staging by default)")
    p_search.add_argument("query", help="Search pattern (case-insensitive regex)")
    p_search.add_argument("context_dir", nargs="?", help="Path to domain-context directory")
    p_search.add_argument("--include-staging", action="store_true", help="Include unverified staging drafts")
    p_search.set_defaults(func=cmd_search)

    p_gate = sub.add_parser("check-gate", help="Verify delivery Hard Gate before harvesting learnings")
    p_gate.add_argument("--card", required=True, help="Ticket or change identifier (e.g., ENG-123)")
    p_gate.add_argument("--pr", type=int, help="Specific GitHub PR number")
    p_gate.add_argument("--repo", help="GitHub repository in owner/name format")
    p_gate.add_argument("--openspec-dir", help="Path to openspec directory")
    p_gate.add_argument("--skip-archive-check", action="store_true", help="Skip OpenSpec archive check")
    p_gate.add_argument("--ticket-status", help="Current ticket status fetched from tracker/MCP")
    p_gate.add_argument("--json", action="store_true", help="Emit JSON output")
    p_gate.set_defaults(func=cmd_check_gate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
