# Canongate — Agent Instructions

Canongate is a local-first refinement harness and factual domain-memory layer that sits between technical refinement and Spec-Driven Development (OpenSpec).

## Language Inference (Mandatory at Runtime)

- This repository is authored in English for public portability.
- When executing any `canongate-*` skill for a user, **infer the working language** from the user's messages, ticket text, and `domain-context/` files.
- Write all conversation turns, dossiers, refinement questions, OpenSpec artifacts, and `domain-context` prose in that inferred language.
- Keep canonical machine metadata keys (`` `status` ``, `` `type` ``, `` `source` ``, `` `superseded-by` ``) and rule ID tags (`[PREFIX-NNN]`) in ASCII so deterministic linting works across every language.

## Core Invariants

1. **Progressive Disclosure:** Load `INDEX.md` and `GLOSSARY.md` first. Open `domains/<name>/` files only when the task touches that domain.
2. **Non-Discoverable Knowledge Only:** Never duplicate code-obvious details into `domain-context/`. Store only business intent, invariants, regulatory/contract constraints, legacy traps, and historical decisions.
3. **Read-Only Discovery:** During `canongate-intake` and `canongate-refine`, treat all external MCPs (issue trackers, wikis, Git hosts, observability, scanners) as strictly read-only. Never mutate external systems without explicit user confirmation.
4. **Factual Promotion Only:** Never promote unverified hypotheses or in-progress notes directly into `domains/` or `ledger/`. Write drafts to `staging/` and promote only after `canongate check-gate` passes.
5. **No Sensitive Data:** Never write credentials, API tokens, PII, or production payloads into `domain-context/` or OpenSpec files.

## Development Commands (This Repository)

- Run unit tests: `python3 -m unittest discover -s tests -v`
- Validate bundled skills and starter template:
  `python3 -m canongate lint templates/domain-context --skills-dir skills --strict`
