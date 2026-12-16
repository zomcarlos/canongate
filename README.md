# Canongate

**Canongate** is a 100% free, local-first refinement harness and factual domain-memory layer that sits between technical refinement and Spec-Driven Development ([OpenSpec](https://openspec.dev)).

It solves a recurring bottleneck in engineering teams with high turnover or complex legacy domains: critical business rules live in senior engineers' heads, causing new developers and AI coding agents to translate wrong assumptions into formal specs.

Canongate ships as a **domain-agnostic base** (the cake base). Clone it, point it at your private `domain-context` repository, and customize it for any company, domain, or language.

## Core Principles

- **Separation of Engine and Domain:** Canongate itself holds zero proprietary business logic. Company rules live exclusively in your private local/internal Git repository.
- **Compiled Truth + Atomic Ledger:** Active rules live compiled in `domains/<domain>/rules.md` (preventing rule drift and contradictions), while historical deltas and technical lessons append to `ledger/`.
- **Deterministic Post-Delivery Gate:** Learnings and rule changes never enter canonical context during refinement or coding. They stay in `staging/` until `canongate check-gate` verifies the PR is merged and the OpenSpec change is archived.
- **Language-Agnostic at Runtime:** Repository code and docs are in English, while all Agent Skills infer and operate in the working language of your tickets, team, and `domain-context/`.
- **Zero External Dependencies:** Pure Python 3.10+ standard library CLI + open-standard [`agentskills.io`](https://agentskills.io) skills + native OpenSpec custom schema.

## Architecture

```mermaid
flowchart LR
    Ticket["Ticket + MCPs (read-only)"] --> Intake["1. canongate-intake\n(Dossier + Gap Report)"]
    Ctx["domain-context/\n(INDEX, GLOSSARY, domains, ledger)"] --> Intake
    Intake --> Refine["2. canongate-refine\n(Conflict Check + Confidence Gate)"]
    Refine -->|"Critical PENDING"| Brief["Validation Brief\nfor Senior / PO"]
    Refine -->|"All CONFIRMED"| OpenSpec["Native OpenSpec Change\n(proposal, specs, design, tasks)"]
    OpenSpec --> Build["3. canongate-build\n(OpenSpec apply/verify + TDD + Review)"]
    Build -.->|"Legacy traps"| Staging["staging/ (unverified)"]
    Build --> Gate{"canongate check-gate\n(PR Merged + Archived)"}
    Gate -->|"PASS"| Harvest["4. canongate-harvest\n(Compile rules + append ledger)"]
    Staging -.-> Harvest
    Harvest -->|"Small PR"| Ctx
```

## Repository Structure

```text
canongate/
├── AGENTS.md                        # Root rules for coding agents
├── canongate/                       # Zero-dependency Python CLI
│   ├── cli.py                       # init, lint, search, check-gate
│   ├── linter.py                    # Rule schema, budget, secret, and skill linter
│   └── gate.py                      # Deterministic delivery Hard Gate (gh + OpenSpec archive)
├── skills/                          # Portable Agent Skills (agentskills.io standard)
│   ├── canongate-intake/SKILL.md
│   ├── canongate-refine/SKILL.md
│   ├── canongate-build/SKILL.md
│   ├── canongate-harvest/SKILL.md
│   └── canongate-lint/SKILL.md
├── openspec/schemas/canongate/      # Custom OpenSpec v1 schema and templates
└── templates/
    ├── domain-context/              # Generic starter pack copied by `canongate init`
    └── openspec-config.yaml         # Drop-in OpenSpec config snippet
```

## Quickstart

### 1. Install locally

```bash
git clone https://github.com/zomcarlos/canongate.git
cd canongate
pip install -e .
```

*(You can also run directly without installing via `python3 -m canongate`.)*

### 2. Initialize inside your target project

```bash
canongate init /path/to/your-project --install-skills .agents/skills
```

Use `--context-dir ../private-domain-context` to keep your domain rules in a separate private Git repository instead of inside the application repo.

Optional companion skill stacks that Canongate composes with automatically when installed:
- [OpenSpec](https://github.com/Fission-AI/OpenSpec) (`openspec/schemas/canongate` is installed automatically by `canongate init`)
- [`mattpocock/skills`](https://github.com/mattpocock/skills) (`grill-with-docs`, `to-spec`, `tdd`, `code-review`, `handoff`)

### 3. Customize your `domain-context`

Edit the scaffolded files in any language your team prefers:
- `INDEX.md` — routing table listing your 3-6 core domains and owners.
- `GLOSSARY.md` — canonical terms that new engineers frequently misunderstand.
- `domains/<your-domain>/rules.md` and `invariants.md` — non-discoverable business rules using the canonical metadata format:

```markdown
### [PAY-001] Nighttime transfer cap
- `status`: active
- `type`: business-rule
- `source`: ENG-412 / PR #89

Transactions outside business hours are capped at the customer's configured limit.
```

> Keep metadata keys (`` `status` ``, `` `type` ``, `` `source` ``, `` `superseded-by` ``) in ASCII so deterministic linting works regardless of the prose language.

### 4. Daily Workflow (Inside Your Coding Agent)

1. **`canongate-intake <CARD-ID>`** — collects read-only facts across `domain-context/`, local code, and configured MCPs into `staging/<CARD-ID>-dossier.md` and classifies work as `trivial` or `business-critical`.
2. **`canongate-refine <CARD-ID>`** — runs a domain-anchored interview, flags conflicts against active rules, enforces the Confidence Gate, and outputs a native OpenSpec change.
3. **`canongate-build`** — orchestrates native OpenSpec execution, tests, and reviews while isolating newly discovered edge cases in `staging/`.
4. **`canongate-harvest <CARD-ID>`** — runs `canongate check-gate` after merge and archive; if it passes, compiles verified rule deltas into `domains/`, appends an atomic record to `ledger/`, and prepares a reviewable PR.
5. **`canongate-lint`** — periodic deterministic and semantic audit to prevent context rot.

## CLI Reference

```bash
canongate init [target] [--context-dir PATH] [--install-skills DIR] [--force]
canongate lint [context-dir] [--skills-dir DIR] [--max-lines N] [--strict] [--json]
canongate search <regex> [context-dir] [--include-staging]
canongate check-gate --card <ID> [--pr N] [--repo OWNER/NAME] [--openspec-dir PATH] [--ticket-status STATUS] [--json]
```

## Scaling Local Search (Optional)

For most squads, `INDEX.md` + `canongate search` (`ripgrep` with stdlib fallback) is deterministic and fast enough. When `ledger/` grows past a few hundred files and semantic recall is needed completely offline, mount `domain-context/` as a local collection in [QMD](https://github.com/tobi/qmd) (`qmd mcp`).

## Verification

```bash
python3 -m unittest discover -s tests -v
python3 -m canongate lint templates/domain-context --skills-dir skills --strict
```

## License

[MIT](LICENSE)
