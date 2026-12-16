---
name: canongate-harvest
description: Promote delivery-verified business rules, glossary updates, ADRs, and atomic learnings into canonical domain-context after a card is shipped. Runs the bundled deterministic Hard Gate script first and aborts if the PR is not merged or the OpenSpec change is not archived.
license: MIT
compatibility: Requires OpenSpec (`/openspec-archive-change`), Git, GitHub CLI (gh), and Python 3.10+.
---

# Canongate Harvest

Close the compounding feedback loop by turning **only delivered, verified facts** into canonical domain memory.

## Language

Infer the working language from `domain-context/` and the archived change. Write ledger entries, rule descriptions, glossary terms, and ADR prose in that language while keeping canonical metadata keys (`` `status` ``, `` `type` ``, `` `source` ``, `` `superseded-by` ``) in ASCII.

## Mandatory Precondition — Deterministic Hard Gate

Before editing any file in `domains/`, `GLOSSARY.md`, `adrs/`, or `ledger/`:

1. Run the bundled gate script from this skill's directory (`<skill-dir>/scripts/check_gate.py`):
   ```bash
   python3 <skill-dir>/scripts/check_gate.py --card <CARD-ID> [--pr <PR_NUM>] [--ticket-status <STATUS>] --json
   ```
   (Fetch ticket status via read-only tracker MCP if configured.)
2. **If exit code is non-zero, STOP IMMEDIATELY.** Report the failing checks and leave all canonical files untouched. Never bypass or rationalize around a failed gate.

## Procedure (Only After Gate Passes)

1. **Collect Factual Evidence**
   - Archived OpenSpec change under `<openspecDir>/changes/archive/`.
   - Actual merged PR diff and substantive PR review comments (via `gh` CLI or GitHub MCP).
   - Any staged notes in `<contextDir>/staging/<CARD-ID>-notes.md`.

2. **Filter Signal vs. Noise (Anti-Bloat Rule)**
   - **Keep:** new/modified/revoked business rules, confirmed invariants, legacy traps, non-obvious integration behaviors, glossary terms, architectural decisions.
   - **Discard:** routine refactors, syntax tweaks, or details trivially discoverable by reading the code.
   - If nothing non-discoverable changed, delete `<contextDir>/staging/<CARD-ID>*` and conclude with zero canonical edits.

3. **Compile Canonical State + Append Atomic Ledger**
   - **Ledger (append-only):** Create `<contextDir>/ledger/YYYY-MM-DD-<CARD-ID>-<slug>.md` capturing factual delta, root cause/lesson learned, and links to PR and archived change.
   - **Domains (compiled truth):** Update `<contextDir>/domains/<domain>/rules.md` or `invariants.md`:
     - Add new rules with the next sequential `[PREFIX-NNN]` ID;
     - Update modified rules with the new `source` ticket/PR;
     - Mark revoked rules `` `status`: superseded `` with `` `superseded-by`: [PREFIX-MMM] `` (or `` `status`: deprecated ``).
   - **Glossary / ADRs:** Update `GLOSSARY.md` or add a numbered ADR under `adrs/` only if warranted.
   - **Cleanup:** Remove processed `<contextDir>/staging/<CARD-ID>*` files.

4. **Validate and Propose Reviewable Change**
   - Run `python3 <canongate-lint-dir>/scripts/lint_context.py <contextDir> --strict`. Fix any schema, duplicate ID, budget, or secret-hygiene findings.
   - Present the exact diff for review and, when confirmed by the user, open a small PR against the `domain-context` repository for domain-owner approval.

## Stop Condition

Output the gate result, exact files updated, lint status, and PR status (or confirmation that no canonical knowledge needed updating).
