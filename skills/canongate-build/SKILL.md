---
name: canongate-build
description: Orchestrate implementation and verification of a refined OpenSpec change using native OpenSpec execution, TDD/review practices, and deterministic local checks while staging newly discovered edge cases for post-delivery harvesting. Use after canongate-refine produces an approved OpenSpec change.
license: MIT
compatibility: Works with OpenSpec (`apply-change`, `verify-change`) and composes with mattpocock/skills (`tdd`, `code-review`, `handoff`) when installed.
---

# Canongate Build

Execute the validated OpenSpec change without reinventing implementation workflows, keeping business rules enforced and newly discovered legacy traps isolated in staging.

## Language

Match the working language of the user and OpenSpec artifacts; match existing repository language conventions for code identifiers and comments.

## Inputs

- Approved OpenSpec change directory under `<openspecDir>/changes/<change-slug>/`.

## Procedure

1. **Delegate Execution to Native OpenSpec**
   - Execute tasks from `tasks.md` using the native OpenSpec apply workflow (`/openspec-apply-change` when available) strictly adhering to delta `specs/` and `design.md`.
   - When `mattpocock/skills` is installed, compose with `tdd` (test-first for behavior changes) and `handoff` if context compaction or session transfer is needed.

2. **Enforce Rule & Invariant Alignment**
   - For every impacted rule ID referenced in `proposal.md` and `specs/`, verify a concrete automated test covers the scenario.
   - If implementation uncovers a hidden legacy constraint or behavior contradicting the spec:
     - Pause and confirm the resolution with the user.
     - Update the active OpenSpec change so spec and code never diverge.
     - Record the factual discovery in `<contextDir>/staging/<CARD-ID>-notes.md` — **never** write directly into canonical `domains/` or `ledger/` before delivery.

3. **Deterministic Verification**
   - Run local project sensors: unit/integration tests, linters, type checks, and available security/quality checks (e.g., static analyzers or scanner MCPs).
   - Run OpenSpec verification (`/openspec-verify-change`) to ensure every task and delta requirement is satisfied.
   - Compose with `code-review` (`mattpocock/skills`) to inspect diffs before opening the PR.

## Stop Condition

Report tests/checks executed, any staged notes captured for future harvesting, and remind the user to run `canongate-harvest` only after the PR is merged and the change is archived.
