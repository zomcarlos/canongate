#!/usr/bin/env python3
"""Deterministic linter for domain-context packs and Agent Skills."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re

RULE_HEADER_RE = re.compile(r"^###\s+\[([A-Z][A-Z0-9_-]*-\d+)\]\s+(.+?)\s*$")
META_LINE_RE = re.compile(r"^-\s+`([a-z][a-z0-9-]*)`\s*:\s*(.+?)\s*$")
SKILL_NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")

VALID_STATUSES = frozenset({"active", "deprecated", "superseded"})
VALID_TYPES = frozenset({"business-rule", "invariant"})
REQUIRED_RULE_FIELDS = ("status", "type", "source")

# ponytail: baseline regex guard for obvious tokens; pair with gitleaks in pre-commit for full secret scanning.
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("API secret token", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
)


@dataclass(frozen=True)
class Finding:
    level: str
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _parse_rules(path: Path, root: Path, seen_ids: dict[str, str]) -> list[Finding]:
    findings: list[Finding] = []
    rel_path = _rel(path, root)
    lines = path.read_text(encoding="utf-8").splitlines()

    blocks: list[tuple[str, int, list[str]]] = []
    current_id: str | None = None
    current_line = 0
    current_lines: list[str] = []

    for idx, line in enumerate(lines, start=1):
        match = RULE_HEADER_RE.match(line)
        if match:
            if current_id is not None:
                blocks.append((current_id, current_line, current_lines))
            current_id = match.group(1)
            current_line = idx
            current_lines = []
        elif line.startswith("### ") and current_id is not None:
            blocks.append((current_id, current_line, current_lines))
            current_id = None
            current_lines = []
        elif current_id is not None:
            current_lines.append(line)

    if current_id is not None:
        blocks.append((current_id, current_line, current_lines))

    for rule_id, line_no, block_lines in blocks:
        if rule_id in seen_ids:
            findings.append(
                Finding(
                    "error",
                    f"{rel_path}:{line_no}",
                    f"duplicate rule ID [{rule_id}] (already defined in {seen_ids[rule_id]})",
                )
            )
        else:
            seen_ids[rule_id] = f"{rel_path}:{line_no}"

        meta: dict[str, str] = {}
        body_lines: list[str] = []
        for raw in block_lines:
            meta_match = META_LINE_RE.match(raw)
            if meta_match:
                meta[meta_match.group(1)] = meta_match.group(2)
            elif raw.strip() and not raw.strip().startswith("<!--"):
                body_lines.append(raw.strip())

        for field in REQUIRED_RULE_FIELDS:
            if not meta.get(field):
                findings.append(
                    Finding("error", f"{rel_path}:{line_no}", f"[{rule_id}] missing required field `{field}`")
                )

        status = meta.get("status", "")
        if status and status not in VALID_STATUSES:
            findings.append(
                Finding(
                    "error",
                    f"{rel_path}:{line_no}",
                    f"[{rule_id}] invalid status '{status}' (expected: {', '.join(sorted(VALID_STATUSES))})",
                )
            )
        if status == "superseded" and meta.get("superseded-by", "").strip().lower() in {"", "none"}:
            findings.append(
                Finding(
                    "error",
                    f"{rel_path}:{line_no}",
                    f"[{rule_id}] status is 'superseded' but `superseded-by` is missing",
                )
            )

        rule_type = meta.get("type", "")
        if rule_type and rule_type not in VALID_TYPES:
            findings.append(
                Finding(
                    "error",
                    f"{rel_path}:{line_no}",
                    f"[{rule_id}] invalid type '{rule_type}' (expected: {', '.join(sorted(VALID_TYPES))})",
                )
            )

        if not body_lines:
            findings.append(
                Finding("error", f"{rel_path}:{line_no}", f"[{rule_id}] missing rule description body")
            )

    return findings


def _scan_secrets(path: Path, root: Path) -> list[Finding]:
    findings: list[Finding] = []
    rel_path = _rel(path, root)
    text = path.read_text(encoding="utf-8")
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            findings.append(Finding("error", rel_path, f"potential {label} detected; remove sensitive data"))
    return findings


def lint_context(context_dir: Path, max_lines: int = 300) -> list[Finding]:
    """Validate structure, rule schema, context budget, and secret hygiene."""
    findings: list[Finding] = []
    if not context_dir.is_dir():
        return [Finding("error", str(context_dir), "context directory does not exist")]

    for required_file in ("INDEX.md", "GLOSSARY.md"):
        if not (context_dir / required_file).is_file():
            findings.append(Finding("error", required_file, "required context file is missing"))

    for required_dir in ("domains", "ledger"):
        if not (context_dir / required_dir).is_dir():
            findings.append(Finding("error", required_dir, "required context directory is missing"))

    seen_ids: dict[str, str] = {}
    domains_dir = context_dir / "domains"
    if domains_dir.is_dir():
        for domain_file in sorted(domains_dir.glob("*/*.md")):
            if domain_file.name in {"rules.md", "invariants.md"}:
                findings.extend(_parse_rules(domain_file, context_dir, seen_ids))

    for md_file in sorted(context_dir.rglob("*.md")):
        if "staging" in md_file.relative_to(context_dir).parts:
            continue
        findings.extend(_scan_secrets(md_file, context_dir))

        rel = md_file.relative_to(context_dir)
        in_budget_scope = rel.parts[0] in {"INDEX.md", "GLOSSARY.md", "domains"}
        if in_budget_scope:
            line_count = len(md_file.read_text(encoding="utf-8").splitlines())
            if line_count > max_lines:
                findings.append(
                    Finding(
                        "warning",
                        str(rel),
                        f"exceeds context budget ({line_count} lines > {max_lines}); compact or split",
                    )
                )

    return findings


def _parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text

    meta: dict[str, str] = {}
    current_key: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw[0].isspace() and current_key is not None:
            meta[current_key] = f"{meta[current_key]} {raw.strip()}".strip()
            continue
        if ":" in raw:
            key, val = raw.split(":", 1)
            current_key = key.strip()
            cleaned = val.strip()
            if cleaned in {">", "|", ">-", "|-"}:
                meta[current_key] = ""
            else:
                meta[current_key] = cleaned.strip("'\"")

    body = "\n".join(lines[end_idx + 1 :]).strip()
    return meta, body


def lint_skills(skills_dir: Path) -> list[Finding]:
    """Validate bundled Agent Skills against the agentskills.io specification."""
    findings: list[Finding] = []
    if not skills_dir.is_dir():
        return [Finding("error", str(skills_dir), "skills directory does not exist")]

    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not skill_dirs:
        return [Finding("error", str(skills_dir), "no skill directories found")]

    for skill_dir in skill_dirs:
        skill_file = skill_dir / "SKILL.md"
        rel = _rel(skill_file, skills_dir)
        if not skill_file.is_file():
            findings.append(Finding("error", rel, "missing SKILL.md"))
            continue

        meta, body = _parse_frontmatter(skill_file.read_text(encoding="utf-8"))
        if meta is None:
            findings.append(Finding("error", rel, "missing or unterminated YAML frontmatter"))
            continue

        name = meta.get("name", "")
        if not name:
            findings.append(Finding("error", rel, "frontmatter missing required `name`"))
        elif not SKILL_NAME_RE.match(name) or "--" in name:
            findings.append(Finding("error", rel, f"invalid skill name '{name}' (must be lowercase alphanumeric/hyphens)"))
        elif name != skill_dir.name:
            findings.append(Finding("error", rel, f"skill name '{name}' does not match directory '{skill_dir.name}'"))

        description = meta.get("description", "")
        if not description:
            findings.append(Finding("error", rel, "frontmatter missing required `description`"))
        elif len(description) > 1024:
            findings.append(Finding("error", rel, f"description exceeds 1024 chars ({len(description)})"))

        compatibility = meta.get("compatibility", "")
        if len(compatibility) > 500:
            findings.append(Finding("error", rel, f"compatibility exceeds 500 chars ({len(compatibility)})"))

        if not body:
            findings.append(Finding("error", rel, "skill instructions body is empty"))

    return findings


def _load_config() -> dict[str, object]:
    cfg = Path("canongate.json")
    if cfg.is_file():
        return json.loads(cfg.read_text(encoding="utf-8"))
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate domain-context rules, budget, secrets, and skills.")
    parser.add_argument("context_dir", nargs="?", help="Path to domain-context directory")
    parser.add_argument("--skills-dir", help="Also validate Agent Skills directory")
    parser.add_argument("--max-lines", type=int, help="Context line budget per domain file")
    parser.add_argument("--strict", action="store_true", help="Fail on warnings as well as errors")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    cfg = _load_config()
    max_lines = args.max_lines if args.max_lines is not None else int(cfg.get("maxContextLines", 300))
    findings: list[Finding] = []

    if args.context_dir or not args.skills_dir:
        ctx_path = Path(args.context_dir or str(cfg.get("contextDir", "domain-context")))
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


if __name__ == "__main__":
    raise SystemExit(main())
