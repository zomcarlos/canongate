---
name: canongate-build
description: Orchestrate implementation and verification of a refined OpenSpec change on top of OpenSpec (apply-change, verify-change) and mattpocock/skills (tdd, code-review, handoff), isolating newly discovered legacy edge cases in staging for post-delivery harvesting. Use after canongate-refine produces an approved OpenSpec change.
license: MIT
compatibility: Requires OpenSpec (`openspec-apply-change`, `openspec-verify-change`) and mattpocock/skills (`tdd`, `code-review`, `handoff`) installed via canongate-setup.
---

# Canongate Build

Execute the validated OpenSpec change without reinventing implementation workflows, keeping business rules enforced and newly discovered legacy traps isolated in staging.

## Language

Match the working language of the user and OpenSpec artifacts; match existing repository language conventions for code identifiers and comments.

## Mandatory Prerequisites (Zero Degradation)

Verify before starting:
1. OpenSpec skills/commands (`/openspec-apply-change`, `/openspec-verify-change`) are installed.
2. `tdd`, `code-review`, and `handoff` from `mattpocock/skills` are installed in the active AI client.

If any prerequisite is missing, **STOP** and instruct the user to run `canongate-setup` first. Never fall back to an ad-hoc build flow.

## Inputs

- Approved OpenSpec change directory under `<openspecDir>/changes/<change-slug>/`.

## Procedure

1. **Execute Change via OpenSpec + `tdd` (`mattpocock/skills`)**
   - Drive implementation through `/openspec-apply-change` strictly adhering to delta `specs/`, `design.md`, and `tasks.md`.
   - Orchestrate `tdd` (`mattpocock/skills`) so every behavioral change and impacted domain rule ID has a failing test before implementation.
   - If the session spans multiple context windows, orchestrate `handoff` (`mattpocock/skills`) to preserve state cleanly.

2. **Enforce Rule & Invariant Alignment**
   - For every impacted rule ID referenced in `proposal.md` and `specs/`, verify a concrete automated test covers the scenario.
   - If implementation uncovers a hidden legacy constraint or behavior contradicting the spec:
     - Pause and confirm the resolution with the user.
     - Update the active OpenSpec change so spec and code never diverge.
     - Record the factual discovery in `<contextDir>/staging/<CARD-ID>-notes.md` — **never** write directly into canonical `domains/` or `ledger/` before delivery.

3. **Deterministic Verification + `code-review`**
   - Run local project sensors: unit/integration tests, linters, type checks, and available security/quality checks (e.g., static analyzers or scanner MCPs).
   - Run `/openspec-verify-change` to verify every task and delta requirement is satisfied.
   - Orchestrate `code-review` (`mattpocock/skills`) to review the diff against project standards and domain invariants before opening the PR.

## Stop Condition

Report tests/checks executed, any staged notes captured for future harvesting, and remind the user to run `canongate-harvest` only after the PR is merged and the change is archived.
