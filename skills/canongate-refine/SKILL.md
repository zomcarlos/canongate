---
name: canongate-refine
description: Run the Canongate middlegate between technical refinement and implementation. Orchestrates mattpocock/skills (grill-with-docs, grilling, domain-modeling, to-questionnaire, to-spec) anchored in domain-context with rule conflict detection and a Confidence Gate, then compiles validated decisions into a native OpenSpec change. Use after canongate-intake on business-critical work.
license: MIT
compatibility: Requires OpenSpec (`openspec/schemas/canongate`) and mattpocock/skills (`grilling`, `domain-modeling`, `grill-with-docs`, `to-questionnaire`, `to-spec`) installed via canongate-setup.
---

# Canongate Refine (Middlegate)

Bridge technical refinement and Spec-Driven Development without allowing unverified assumptions into the specification.

## Language

Infer the working language from the user, ticket, and `domain-context/`. Conduct the interview, question brief, and OpenSpec prose in that language.

## Mandatory Prerequisites (Zero Degradation)

Verify before starting:
1. `<openspecDir>/schemas/canongate/schema.yaml` and OpenSpec skills/commands are installed.
2. `grilling`, `domain-modeling`, `grill-with-docs`, `to-questionnaire`, and `to-spec` from `mattpocock/skills` are installed in the active AI client.

If any prerequisite is missing, **STOP** and instruct the user to run `canongate-setup` first. Never fall back to a degraded refinement flow.

## Inputs

- `<contextDir>/staging/<CARD-ID>-dossier.md` (run `canongate-intake` first if missing).
- Relevant `<contextDir>/domains/<domain>/rules.md`, `invariants.md`, and `GLOSSARY.md`.

## Procedure

1. **Domain-Anchored Interview via `grill-with-docs`**
   - Invoke/orchestrate `grill-with-docs` (`mattpocock/skills`), feeding it `<contextDir>/staging/<CARD-ID>-dossier.md`, relevant `domains/<domain>/` files, and `GLOSSARY.md` as grounding.
   - Do not re-ask facts already confirmed in the dossier or codebase; focus rounds on resolving `PENDING` unknowns and edge cases.
   - Enforce canonical terminology from `GLOSSARY.md`. If the user introduces a new term or contradicts a glossary definition, pause and clarify.

2. **Conflict Detection**
   - Continuously compare user answers against active rules and invariants.
   - If an answer conflicts with an active rule `[RULE-ID]`, stop immediately and ask:
     - Does this change **modify/supersede** `[RULE-ID]`?
     - Is it a bounded **exception**?
     - Or was the assumption mistaken?

3. **Confidence Gate (Hard Stop on Unresolved Critical Unknowns)**
   - Tag every requirement with either `[CONFIRMED: <source or named validator>]` or `[PENDING: <who/what must confirm>]`.
   - If any critical business rule, invariant impact, or acceptance criterion remains `[PENDING]`:
     - **Refuse** to generate the OpenSpec change.
     - Orchestrate `to-questionnaire` (`mattpocock/skills`) to produce a prioritized Markdown discovery questionnaire targeting the senior engineer, tech lead, or product owner who holds the missing context, saved at `<contextDir>/staging/<CARD-ID>-questionnaire.md`.
     - Save updated answers in `<contextDir>/staging/<CARD-ID>-dossier.md` so refinement resumes cleanly once the questionnaire is returned.

4. **Compile Native OpenSpec Change via `to-spec` + OpenSpec**
   - Once all critical items are `[CONFIRMED]`, orchestrate `to-spec` (`mattpocock/skills`) to synthesize decisions and materialize them as a native OpenSpec change via `/openspec-propose` using the `canongate` schema (`<openspecDir>/changes/<change-slug>/`):
     - `proposal.md`: intent, scope, impacted rule IDs (`[RULE-ID]`, `[NEW]`, `[MODIFIED]`), and confidence summary.
     - `specs/<capability>/spec.md`: delta specs (`ADDED`, `MODIFIED`, `REMOVED`) with Given/When/Then scenarios traceable to rule IDs.
     - `design.md`: technical design, invariants/compliance checklist, rollback plan.
     - `tasks.md`: small, ordered implementation and verification steps.
   - Never modify canonical `<contextDir>/domains/` or `<contextDir>/ledger/` during refinement. Stage any candidate glossary or ADR drafts in `<contextDir>/staging/<CARD-ID>-notes.md`.

## Stop Condition

Confirm the OpenSpec change path is ready for `canongate-build` (or stop with the Validation Brief if gated by `[PENDING]` unknowns).
