---
name: canongate-lint
description: Run deterministic and semantic hygiene over domain-context using the bundled lint script to prevent context rot, conflicting business rules, broken references, and oversized files. Use periodically or before major domain refactoring.
license: MIT
compatibility: Requires Python 3.10+.
---

# Canongate Lint

Keep the domain-context repository accurate, compact, and contradiction-free over time.

## Language

Respond and propose edits in the language used by `domain-context/`.

## Procedure

1. **Deterministic Validation**
   - Run this skill's bundled script (`<skill-dir>/scripts/lint_context.py`):
     ```bash
     python3 <skill-dir>/scripts/lint_context.py <contextDir> --json
     ```
   - List every error (duplicate IDs, missing metadata, invalid statuses, leaked secret patterns) and warning (files exceeding the context line budget).

2. **Semantic Audit**
   - Scan `domains/*/rules.md` and `domains/*/invariants.md` for:
     - **Contradictions:** two `active` rules asserting incompatible behavior.
     - **Stale references:** code paths, services, or test files cited in rules that no longer exist in the repository.
     - **Glossary drift:** domain terms used repeatedly in rules but absent from `GLOSSARY.md`.
     - **Discoverable bloat:** entries that merely restate obvious code structure and should be trimmed.
     - **Compaction opportunities:** files nearing or exceeding the line budget that should be split by sub-domain or archived into `ledger/`.

3. **Propose Minimal Cleanup Diff**
   - Never silently delete rules. Produce a concise report grouped by severity and propose a reviewable cleanup PR for domain-owner sign-off.

## Stop Condition

Report deterministic lint output, semantic findings with exact file/rule citations, and proposed next actions.
