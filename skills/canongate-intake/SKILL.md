---
name: canongate-intake
description: Collect read-only factual context across domain-context, local code, and available MCPs before technical refinement. Use when starting a ticket or change request to build a cited dossier, classify complexity, and surface real business unknowns.
license: MIT
compatibility: Runs inside AI coding clients (Claude Code, Antigravity, Kiro, Cursor, Codex) with file/shell access; optional read-only MCPs.
---

# Canongate Intake

Gather factual grounding before interviewing the developer so new team members do not guess domain rules or pollute specs with assumptions.

## Language

Infer the working language from the user's input, ticket, and `domain-context/`. Write the dossier and response in that language.

## Inputs

- Ticket / change identifier (e.g., `ENG-123`) or raw problem statement.
- Project configuration in `canongate.json` (defaults to `contextDir: "domain-context"` and `openspecDir: "openspec"`).

## Procedure

1. **Bootstrap Context (Low Token Budget)**
   - Read `<contextDir>/INDEX.md` and `<contextDir>/GLOSSARY.md`. If missing, stop and run `canongate-setup` first.
   - Identify candidate domains touched by the ticket. Open only matching `<contextDir>/domains/<domain>/` files.
   - Search `<contextDir>` for related rules, invariants, and past `ledger/` entries while excluding `staging/`:
     ```bash
     rg -n -i --glob '*.md' --glob '!staging/**' "<keywords>" <contextDir>
     ```
     (Or use the client's native file search excluding `staging/`.) Never treat `staging/` as canonical truth.

2. **Isolated Multi-Source Collection (Strictly Read-Only)**
   - Inspect relevant local repository files and existing `<openspecDir>/specs/`.
   - If MCPs are configured in the environment, query only sources relevant to this ticket (issue tracker description/comments, linked docs, recent PRs touching the same files, and logs/scanners only for bugs or security-sensitive changes).
   - Keep main context clean: if subagents are available, delegate noisy MCP queries and return only cited summaries. Never dump raw MCP payloads into the dossier.

3. **Classify Complexity (Anti-Bureaucracy)**
   - **`trivial`**: copy edit, obvious localized bug, dependency bump, or change touching zero business rules or invariants. Recommend fast-track directly to execution or minimal OpenSpec.
   - **`business-critical`**: adds, modifies, or interacts with domain rules, invariants, external contracts, security, or unclear requirements. Require `canongate-refine`.

4. **Write Staging Dossier**
   Save `<contextDir>/staging/<CARD-ID>-dossier.md` with four sections:
   - **Classification**: `trivial` or `business-critical` with one-line rationale.
   - **Confirmed Facts**: bullet list, each item citing an exact source (`domains/x/rules.md#RULE-ID`, `file:line`, PR, or ticket).
   - **Impacted Invariants & Risks**: non-negotiable constraints, security/compliance boundaries, and linked integrations.
   - **Real Unknowns (`PENDING`)**: specific questions that cannot be answered from code, MCPs, or `domain-context/`.

## Stop Condition

Present a concise summary of confirmed facts, impacted invariants, and real unknowns. Do not invent answers to unknowns and do not generate OpenSpec artifacts yet.
