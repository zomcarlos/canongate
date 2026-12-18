# Canongate — Agent Instructions

Canongate is a pure **Agent Skills** (`agentskills.io`) refinement harness and factual domain-memory layer designed to run natively inside AI coding clients (Claude Code, Antigravity, Kiro, Cursor, Codex).

It operates strictly as an upper orchestration layer over **OpenSpec** and **`mattpocock/skills`**. Installing Canongate via `canongate-setup` installs both upstream layers together; never run Canongate in a degraded or partial mode.

## Language Inference (Mandatory at Runtime)

- This repository is authored in English for public portability.
- When executing any `canongate-*` skill for a user, **infer the working language** from the user's messages, ticket text, and `domain-context/` files.
- Write all conversation turns, dossiers, refinement questions, OpenSpec artifacts, and `domain-context` prose in that inferred language.
- Keep canonical machine metadata keys (`` `status` ``, `` `type` ``, `` `source` ``, `` `superseded-by` ``) and rule ID tags (`[PREFIX-NNN]`) in ASCII so deterministic linting works across every language.

## Core Invariants

1. **No Degraded Mode:** `canongate-seed`, `canongate-intake`, `canongate-refine`, `canongate-build`, and `canongate-harvest` require OpenSpec and `mattpocock/skills` (`grilling`, `domain-modeling`, `grill-with-docs`, `to-spec`, `to-questionnaire`, `research`, `writing-for-agents`, `tdd`, `code-review`, `handoff`). Stop and run `canongate-setup` if any foundation skill or OpenSpec schema is missing.
2. **Progressive Disclosure:** Load `INDEX.md` and `GLOSSARY.md` first. Open `domains/<name>/` files only when the task touches that domain.
3. **Non-Discoverable Knowledge Only:** Never duplicate code-obvious details into `domain-context/`. Store only business intent, invariants, regulatory/contract constraints, legacy traps, and historical decisions.
4. **Read-Only Discovery:** During `canongate-intake` and `canongate-refine`, treat all external MCPs (issue trackers, wikis, Git hosts, observability, scanners) as strictly read-only. Never mutate external systems without explicit user confirmation.
5. **Factual Promotion Only:** Never promote unverified hypotheses or in-progress notes directly into `domains/` or `ledger/`. Write drafts to `staging/` and promote only after `skills/canongate-harvest/scripts/check_gate.py` passes.
6. **No Sensitive Data:** Never write credentials, API tokens, PII, or production payloads into `domain-context/` or OpenSpec files.

## Development Commands (This Repository)

- Run unit tests: `python3 -m unittest discover -s tests -v`
- Validate bundled skills and starter template:
  `python3 skills/canongate-lint/scripts/lint_context.py skills/canongate-setup/assets/domain-context --skills-dir skills --strict`
