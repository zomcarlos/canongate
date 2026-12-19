"""Focused test suite for Canongate bundled skill scripts and assets."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_script(name: str, rel_path: str) -> ModuleType:
    script_path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


linter = _load_script("canongate_lint_script", "skills/canongate-lint/scripts/lint_context.py")
gate = _load_script("canongate_gate_script", "skills/canongate-harvest/scripts/check_gate.py")


def _make_proc(returncode: int = 0, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=["gh"], returncode=returncode, stdout=stdout, stderr=stderr)


class TestBundledAssets(unittest.TestCase):
    def test_bundled_templates_and_all_seven_skills_pass_strict_lint(self) -> None:
        setup_assets = REPO_ROOT / "skills" / "canongate-setup" / "assets"
        ctx_findings = linter.lint_context(setup_assets / "domain-context")
        skill_findings = linter.lint_skills(REPO_ROOT / "skills")
        self.assertEqual(ctx_findings, [], f"unexpected context findings: {ctx_findings}")
        self.assertEqual(skill_findings, [], f"unexpected skill findings: {skill_findings}")
        self.assertTrue((setup_assets / "openspec" / "schemas" / "canongate" / "schema.yaml").is_file())
        self.assertTrue((setup_assets / "openspec-config.yaml").is_file())

        skill_names = sorted(p.name for p in (REPO_ROOT / "skills").iterdir() if p.is_dir())
        self.assertEqual(
            skill_names,
            [
                "canongate-build",
                "canongate-harvest",
                "canongate-intake",
                "canongate-lint",
                "canongate-refine",
                "canongate-seed",
                "canongate-setup",
            ],
        )

    def test_openspec_schema_templates_and_setup_invariants(self) -> None:
        schema_dir = REPO_ROOT / "skills" / "canongate-setup" / "assets" / "openspec" / "schemas" / "canongate"
        schema_text = (schema_dir / "schema.yaml").read_text(encoding="utf-8")
        template_refs = re.findall(r"^\s*template:\s*(.+?)\s*$", schema_text, re.MULTILINE)
        self.assertEqual(len(template_refs), 4)
        for ref in template_refs:
            self.assertFalse(ref.startswith("templates/"), f"redundant templates/ prefix in schema.yaml: {ref}")
            self.assertTrue((schema_dir / "templates" / ref).is_file(), f"missing template file: {ref}")

        proposal_text = (schema_dir / "templates" / "proposal.md").read_text(encoding="utf-8")
        self.assertIn("## Why", proposal_text)
        self.assertIn("## What Changes", proposal_text)

        spec_text = (schema_dir / "templates" / "spec.md").read_text(encoding="utf-8")
        self.assertIn("use ONLY `## ADDED Requirements`", spec_text)

        tasks_text = (schema_dir / "templates" / "tasks.md").read_text(encoding="utf-8")
        self.assertIn("## Workflow Follow-Up", tasks_text)
        follow_up = tasks_text.split("## Workflow Follow-Up", 1)[1]
        self.assertNotRegex(follow_up, r"^\s*-\s+\[\s\]", "post-merge follow-up must use plain bullets, not checkboxes")

        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn('--skill "*"', readme_text)
        self.assertNotRegex(readme_text, r"--agent\s+\S+\s+--all\b")

        setup_text = (REPO_ROOT / "skills" / "canongate-setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("telemetry.enabled false", setup_text)
        self.assertIn('"verify"', setup_text)
        self.assertIn("openspec schema validate canongate", setup_text)


class TestLintScript(unittest.TestCase):
    def _write_minimal_context(self, root: Path, rules_body: str) -> Path:
        ctx = root / "domain-context"
        (ctx / "domains" / "payments").mkdir(parents=True)
        (ctx / "ledger").mkdir(parents=True)
        (ctx / "INDEX.md").write_text("# Index\n", encoding="utf-8")
        (ctx / "GLOSSARY.md").write_text("# Glossary\n", encoding="utf-8")
        (ctx / "domains" / "payments" / "rules.md").write_text(rules_body, encoding="utf-8")
        return ctx

    def test_non_english_rule_prose_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self._write_minimal_context(
                Path(tmp),
                (
                    "# Pagamentos\n\n"
                    "### [PAY-001] Janela de liquidação noturna\n"
                    "- `status`: active\n"
                    "- `type`: business-rule\n"
                    "- `source`: BANK-101 / PR #12\n\n"
                    "Transferências acima do teto entre 20h e 06h exigem aprovação.\n"
                ),
            )
            self.assertEqual(linter.lint_context(ctx), [])

    def test_detects_duplicate_ids_and_invalid_rule_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self._write_minimal_context(
                Path(tmp),
                (
                    "### [PAY-001] First rule\n"
                    "- `status`: superseded\n"
                    "- `superseded-by`: none\n"
                    "- `type`: unknown-type\n\n"
                    "### [PAY-001] Duplicate rule\n"
                    "- `status`: invalid\n"
                    "- `type`: business-rule\n"
                    "- `source`: ENG-2\n\n"
                    "Valid body.\n"
                ),
            )
            messages = [f.message for f in linter.lint_context(ctx)]
            self.assertTrue(any("duplicate rule ID [PAY-001]" in m for m in messages))
            self.assertTrue(any("missing required field `source`" in m for m in messages))
            self.assertTrue(any("superseded-by" in m for m in messages))
            self.assertTrue(any("invalid type" in m for m in messages))
            self.assertTrue(any("invalid status" in m for m in messages))
            self.assertTrue(any("missing rule description body" in m for m in messages))

    def test_enforces_context_budget_and_secret_hygiene(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            long_rules = "\n".join(
                [
                    "### [PAY-001] Rule",
                    "- `status`: active",
                    "- `type`: business-rule",
                    "- `source`: ENG-1",
                    "",
                    *[f"Detail line {i}" for i in range(15)],
                ]
            )
            ctx = self._write_minimal_context(Path(tmp), long_rules)
            (ctx / "staging").mkdir()
            (ctx / "staging" / "draft.md").write_text("AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")

            findings = linter.lint_context(ctx, max_lines=10)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].level, "warning")

            (ctx / "GLOSSARY.md").write_text("Token: AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
            findings = linter.lint_context(ctx, max_lines=100)
            self.assertTrue(any(f.level == "error" and "AWS access key" in f.message for f in findings))

    def test_skill_linter_rejects_bad_name_and_cli_json_works(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_skill = Path(tmp) / "Bad_Skill"
            bad_skill.mkdir()
            (bad_skill / "SKILL.md").write_text(
                "---\nname: Bad_Skill\ndescription: Test\n---\n\nBody.\n",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = linter.main(["--skills-dir", str(tmp), "--json"])
            self.assertEqual(rc, 1)
            payload = json.loads(buf.getvalue())
            self.assertFalse(payload["passed"])
            self.assertTrue(any("invalid skill name" in f["message"] for f in payload["findings"]))


class TestDeliveryGateScript(unittest.TestCase):
    def _create_archive(self, root: Path, folder: str, tasks_content: str) -> Path:
        openspec = root / "openspec"
        archived = openspec / "changes" / "archive" / folder
        archived.mkdir(parents=True)
        (archived / "proposal.md").write_text("# Proposal\nCard: ENG-42\n", encoding="utf-8")
        (archived / "tasks.md").write_text(tasks_content, encoding="utf-8")
        return openspec

    def test_gate_passes_when_merged_archived_and_done(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            openspec = self._create_archive(Path(tmp), "2026-12-16-eng-42-limits", "- [x] Done\n")
            merged_json = json.dumps(
                {"number": 77, "state": "MERGED", "mergedAt": "2026-12-16T10:00:00Z", "baseRefName": "main"}
            )
            res = gate.evaluate_gate(
                "ENG-42",
                pr=77,
                openspec_dir=openspec,
                ticket_status="Done",
                runner=lambda _cmd: _make_proc(0, merged_json),
            )
            self.assertTrue(res.passed)
            self.assertEqual(len(res.checks), 3)

    def test_gate_fails_closed_on_unmerged_pr_or_incomplete_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            openspec = self._create_archive(Path(tmp), "2026-12-16-eng-42-limits", "- [ ] Still open\n")
            open_json = json.dumps({"number": 77, "state": "OPEN", "mergedAt": None})
            res = gate.evaluate_gate(
                "ENG-42",
                pr=77,
                openspec_dir=openspec,
                ticket_status="In Progress",
                runner=lambda _cmd: _make_proc(0, open_json),
            )
            self.assertFalse(res.passed)
            self.assertTrue(all(not c.passed for c in res.checks))

    def test_gate_fails_closed_when_gh_or_archive_missing(self) -> None:
        def missing_gh(_cmd: list[str]) -> subprocess.CompletedProcess[str]:
            raise FileNotFoundError("gh")

        with tempfile.TemporaryDirectory() as tmp:
            res = gate.evaluate_gate("ENG-42", openspec_dir=Path(tmp) / "openspec", runner=missing_gh)
            self.assertFalse(res.passed)
            self.assertIn("gh CLI not found", res.checks[0].detail)
            self.assertIn("archive directory not found", res.checks[1].detail)


if __name__ == "__main__":
    unittest.main()
