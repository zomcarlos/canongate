---
name: canongate-refine
description: Run the Canongate middlegate between refinement and implementation. Conducts a domain-anchored interview with rule conflict detection and a Confidence Gate, then compiles validated decisions into a native OpenSpec change. Use after canongate-intake on business-critical work.
license: MIT
compatibility: Works with OpenSpec (`openspec/schemas/canongate`) and composes with mattpocock/skills (`grill-with-docs`, `to-spec`) when installed.
---

# Canongate Refine (Middlegate)

Bridge technical refinement and Spec-Driven Development without allowing unverified assumptions into the specification.

## Language

Infer the working language from the user, ticket, and `domain-context/`. Conduct the interview, question brief, and OpenSpec prose in that language.

## Inputs

- `<contextDir>/staging/<CARD-ID>-dossier.md` (run `canongate-intake` first if missing).
- Relevant `<contextDir>/domains/<domain>/rules.md`, `invariants.md`, and `GLOSSARY.md`.

## Procedure

1. **Domain-Anchored Interview**
   - Follow the relentless, round-by-round questioning style of `grill-with-docs` (if `mattpocock/skills` is installed, invoke/compose it; otherwise apply the same focused Q&A discipline one decision branch at a time).
   - Anchor every question in the dossier so you never re-ask facts already confirmed in `domain-context/` or code.
   - Use exact terms from `GLOSSARY.md`. If the user introduces a new domain term or contradicts a glossary definition, pause and clarify.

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
     - Output a concise, copy-pasteable **Validation Brief** (3-6 sharp, contextualized questions) ready to send to a senior engineer, tech lead, or product owner.
     - Save updated answers in `<contextDir>/staging/<CARD-ID>-dossier.md` so refinement resumes cleanly once validated.

4. **Compile Native OpenSpec Change**
   - Once all critical items are `[CONFIRMED]` (compose with `to-spec` when available):
   - Create a native OpenSpec change under `<openspecDir>/changes/<change-slug>/` following `<openspecDir>/schemas/canongate/`:
     - `proposal.md`: intent, scope, impacted rule IDs (`[RULE-ID]`, `[NEW]`, `[MODIFIED]`), and confidence summary.
     - `specs/<capability>/spec.md`: delta specs (`ADDED`, `MODIFIED`, `REMOVED`) with Given/When/Then scenarios traceable to rule IDs.
     - `design.md`: technical design, invariants/compliance checklist, rollback plan.
     - `tasks.md`: small, ordered implementation and verification steps.
   - Never modify canonical `<contextDir>/domains/` or `<contextDir>/ledger/` during refinement. Stage any candidate glossary or ADR drafts in `<contextDir>/staging/<CARD-ID>-notes.md`.

## Stop Condition

Confirm the OpenSpec change path is ready for `canongate-build` (or stop with the Validation Brief if gated by `[PENDING]` unknowns).
