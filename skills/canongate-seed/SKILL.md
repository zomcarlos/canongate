---
name: canongate-seed
description: Bootstrap or expand a domain inside domain-context without writing Markdown by hand. Orchestrates mattpocock/skills (research, domain-modeling, grilling, to-questionnaire, writing-for-agents) to mine primary sources, interview domain experts or process transcripts, generate async questionnaires for gaps, compile canonical rules/glossary/ADRs, and validate with lint_context.py. Use after canongate-setup or when onboarding a new business domain.
license: MIT
compatibility: Requires mattpocock/skills (`research`, `domain-modeling`, `grilling`, `to-questionnaire`, `writing-for-agents`) installed via canongate-setup and Python 3.10+.
---

# Canongate Seed

Populate `domain-context/` with non-discoverable business rules, invariants, ubiquitous language, and system maps without forcing engineers to author documentation from scratch.

## Language

Infer the working language from the user's messages, transcripts, and `domain-context/`. Author all questionnaires, glossary definitions, rule prose, and ADRs in that language while keeping canonical metadata keys (`` `status` ``, `` `type` ``, `` `source` ``, `` `superseded-by` ``) in ASCII.

## Mandatory Prerequisites (Zero Degradation)

Verify before starting:
1. `research`, `domain-modeling`, `grilling`, `to-questionnaire`, and `writing-for-agents` from `mattpocock/skills` are installed in the active AI client.
2. `canongate.json` and `<contextDir>/INDEX.md` exist (run `canongate-setup` first if missing).

If any prerequisite is missing, **STOP** and instruct the user to run `canongate-setup` first.

## Inputs

- Target domain name (e.g., `payments`, `billing`, `onboarding`), plus one or more knowledge sources:
  - Repository codebase, existing specs, and read-only MCPs (merged PR reviews, docs/wiki, incident logs);
  - Local meeting transcript or raw notes;
  - A live interview session or filled questionnaire from a senior engineer / domain owner.

## Procedure

Choose the active entry mode(s) based on what the user provides (they can be combined):

1. **Mode A — Passive Archaeology via `research`**
   - Orchestrate `research` (`mattpocock/skills`) in an isolated context against primary sources: repository code, `<openspecDir>/specs/`, merged PRs with substantial review discussions (via `gh` / GitHub MCP), and linked docs/incidents (strictly read-only).
   - Extract only **non-discoverable** candidate facts (business intent, invariants, legacy quirks, regulatory or external constraints) with exact source citations. Discard code-obvious details.

2. **Mode B — Live Interview or Transcript via `domain-modeling` + `grilling`**
   - When interviewing a domain expert live or processing a local meeting transcript/notes:
     - Orchestrate `domain-modeling` and `grilling` (`mattpocock/skills`) to challenge fuzzy terms, cross-reference claims against actual code, resolve edge cases, and crystallize canonical vocabulary and architectural decisions.

3. **Mode C — Async Expert Extraction via `to-questionnaire`**
   - For tribal knowledge that neither code nor the current user can answer:
     - Orchestrate `to-questionnaire` (`mattpocock/skills`) to produce a short, prioritized Markdown questionnaire aimed at the domain expert.
     - Save it under `<contextDir>/staging/seed-<domain>-questionnaire.md` so the user can send it async or fill it during a short sync.
     - Once returned filled in, ingest the answers into Step 4.

4. **Compile Canonical Context Following `writing-for-agents`**
   - Apply `writing-for-agents` (`mattpocock/skills`) discipline: sharp context pointers in `INDEX.md`, progressive disclosure, co-location of rules with caveats, and zero sprawl.
   - Update/create inside `<contextDir>/`:
     - `INDEX.md`: register the domain, scope, and owners.
     - `GLOSSARY.md`: pure domain vocabulary with zero implementation details.
     - `domains/<domain>/rules.md` and `invariants.md`: rules using canonical `[PREFIX-NNN]` headings and ASCII metadata keys (`` `status` ``, `` `type` ``, `` `source` ``).
     - `domains/<domain>/map.md`: services, legacy quirks, and read-only diagnostic pointers.
     - `adrs/`: numbered ADRs only for structural architectural decisions.
   - Never include PII, secrets, credentials, or production payloads.

5. **Validate and Propose Reviewable Diff**
   - Run the deterministic linter:
     ```bash
     python3 <canongate-lint-dir>/scripts/lint_context.py <contextDir> --strict
     ```
   - Fix every schema, duplicate ID, budget, or secret finding.
   - Present the concise diff (or open a reviewable PR against `domain-context` when confirmed) so a senior domain owner validates it in minutes instead of writing docs from scratch.

## Stop Condition

Report files populated or updated, any pending async questionnaire written to `staging/`, and the passing `lint_context.py --strict` status.
