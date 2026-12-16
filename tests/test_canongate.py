"""Focused test suite for Canongate CLI, linter, and delivery gate."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from canongate.cli import REPO_ROOT, main
from canongate.gate import evaluate_gate
from canongate.linter import lint_context, lint_skills


def _make_proc(returncode: int = 0, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=["gh"], returncode=returncode, stdout=stdout, stderr=stderr)


class TestBundledAssets(unittest.TestCase):
    def test_bundled_templates_and_skills_pass_strict_lint(self) -> None:
        ctx_findings = lint_context(REPO_ROOT / "templates" / "domain-context")
        skill_findings = lint_skills(REPO_ROOT / "skills")
        self.assertEqual(ctx_findings, [], f"unexpected context findings: {ctx_findings}")
        self.assertEqual(skill_findings, [], f"unexpected skill findings: {skill_findings}")


class TestLinter(unittest.TestCase):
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
            self.assertEqual(lint_context(ctx), [])

    def test_detects_duplicate_ids_and_invalid_rule_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self._write_minimal_context(
                Path(tmp),
                (
                    "### [PAY-001] First rule\n"
                    "- `status`: superseded\n"
                    "- `type`: unknown-type\n\n"
                    "### [PAY-001] Duplicate rule\n"
                    "- `status`: invalid\n"
                    "- `type`: business-rule\n"
                    "- `source`: ENG-2\n\n"
                    "Valid body.\n"
                ),
            )
            messages = [f.message for f in lint_context(ctx)]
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
            # Staging drafts must not trigger secret or budget findings
            (ctx / "staging").mkdir()
            (ctx / "staging" / "draft.md").write_text("AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")

            findings = lint_context(ctx, max_lines=10)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].level, "warning")

            # Secret in canonical file must fail as error
            (ctx / "GLOSSARY.md").write_text("Token: AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
            findings = lint_context(ctx, max_lines=100)
            self.assertTrue(any(f.level == "error" and "AWS access key" in f.message for f in findings))

    def test_skill_linter_rejects_bad_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_skill = Path(tmp) / "Bad_Skill"
            bad_skill.mkdir()
            (bad_skill / "SKILL.md").write_text(
                "---\nname: Bad_Skill\ndescription: Test\n---\n\nBody.\n",
                encoding="utf-8",
            )
            findings = lint_skills(Path(tmp))
            self.assertTrue(any("invalid skill name" in f.message for f in findings))


class TestCliInitAndSearch(unittest.TestCase):
    def test_init_scaffolds_and_preserves_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample-repo"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["init", str(target), "--install-skills", ".agents/skills"])
            self.assertEqual(rc, 0)

            self.assertTrue((target / "canongate.json").is_file())
            self.assertTrue((target / "domain-context" / "INDEX.md").is_file())
            self.assertTrue((target / "openspec" / "schemas" / "canongate" / "schema.yaml").is_file())
            self.assertTrue((target / "openspec" / "config.yaml").is_file())
            self.assertTrue((target / ".agents" / "skills" / "canongate-refine" / "SKILL.md").is_file())

            # Customize glossary and ensure re-running init without --force preserves it
            glossary = target / "domain-context" / "GLOSSARY.md"
            glossary.write_text("# Custom Glossary\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main(["init", str(target)])
            self.assertEqual(rc, 0)
            self.assertEqual(glossary.read_text(encoding="utf-8"), "# Custom Glossary\n")

            # Lint scaffolded context and installed skills via CLI
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main(
                    [
                        "lint",
                        str(target / "domain-context"),
                        "--skills-dir",
                        str(target / ".agents" / "skills"),
                        "--strict",
                    ]
                )
            self.assertEqual(rc, 0)

    def test_search_excludes_staging_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = Path(tmp) / "domain-context"
            (ctx / "domains" / "billing").mkdir(parents=True)
            (ctx / "staging").mkdir(parents=True)
            (ctx / "domains" / "billing" / "rules.md").write_text("Canonical needle\n", encoding="utf-8")
            (ctx / "staging" / "draft.md").write_text("Unverified needle\n", encoding="utf-8")

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = main(["search", "needle", str(ctx)])
            self.assertEqual(rc, 0)
            self.assertIn("Canonical needle", out.getvalue())
            self.assertNotIn("Unverified needle", out.getvalue())

            out_all = io.StringIO()
            with contextlib.redirect_stdout(out_all):
                rc = main(["search", "needle", str(ctx), "--include-staging"])
            self.assertEqual(rc, 0)
            self.assertIn("Unverified needle", out_all.getvalue())


class TestDeliveryGate(unittest.TestCase):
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
            res = evaluate_gate(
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
            res = evaluate_gate(
                "ENG-42",
                pr=77,
                openspec_dir=openspec,
                ticket_status="In Progress",
                runner=lambda _cmd: _make_proc(0, open_json),
            )
            self.assertFalse(res.passed)
            self.assertTrue(all(not c.passed for c in res.checks))

    def test_gate_fails_closed_when_gh_missing_and_allows_skip_archive(self) -> None:
        def missing_gh(_cmd: list[str]) -> subprocess.CompletedProcess[str]:
            raise FileNotFoundError("gh")

        res_missing = evaluate_gate("ENG-42", require_archive=False, runner=missing_gh)
        self.assertFalse(res_missing.passed)
        self.assertIn("gh CLI not found", res_missing.checks[0].detail)

        list_json = json.dumps(
            [{"number": 88, "title": "feat: ENG-42", "state": "MERGED", "mergedAt": "2026-12-16T11:00:00Z"}]
        )
        res_skip = evaluate_gate(
            "ENG-42",
            require_archive=False,
            runner=lambda _cmd: _make_proc(0, list_json),
        )
        self.assertTrue(res_skip.passed)


if __name__ == "__main__":
    unittest.main()
