# Canongate

**Canongate** is a 100% free, local-first **Agent Skills** refinement harness and factual domain-memory layer that runs natively inside AI coding clients (**Claude Code**, **Antigravity / AGY**, **Kiro**, **Cursor**, **Codex**).

It sits as an upper orchestration layer on top of **[OpenSpec](https://openspec.dev)** and **[`mattpocock/skills`](https://github.com/mattpocock/skills)** to solve a recurring bottleneck in engineering teams with high turnover or complex legacy domains: critical business rules live only in senior engineers' heads, causing new developers and AI agents to translate wrong assumptions into formal specs.

Canongate ships as a **domain-agnostic base**. Install the skills into your AI client, run `/canongate-setup` (which installs OpenSpec and `mattpocock/skills` together with zero degraded mode), connect your private `domain-context` repository, and customize it for any company, domain, or language.

## Core Principles

- **Skills-Native, No Dedicated CLI:** Installed directly into your AI coding client via the open [`agentskills.io`](https://agentskills.io) standard. Deterministic checks live as zero-dependency Python 3.10+ scripts bundled inside the skills that need them.
- **Strict Upper Layer (No Degraded Mode):** Canongate requires and installs **OpenSpec** and **`mattpocock/skills`** (`grilling`, `domain-modeling`, `grill-with-docs`, `to-spec`, `to-questionnaire`, `research`, `writing-for-agents`, `tdd`, `code-review`, `handoff`) as first-class foundations.
- **Separation of Engine and Domain:** Canongate contains zero proprietary business logic. Company rules live exclusively in your private local/internal Git repository.
- **Compiled Truth + Atomic Ledger:** Active rules live compiled in `domains/<domain>/rules.md` (preventing rule drift and contradictions), while historical deltas and technical lessons append to `ledger/`.
- **Deterministic Post-Delivery Gate:** Learnings and rule changes stay in `staging/` during refinement and coding. They promote into canonical context only after `skills/canongate-harvest/scripts/check_gate.py` verifies the PR is merged and the OpenSpec change is archived.
- **Language-Agnostic at Runtime:** Repository files and documentation are written in English for portability, while every skill infers and operates in the working language of your tickets, team, and `domain-context/`.

## Architecture

```mermaid
flowchart LR
    Ticket["Ticket + MCPs (read-only)"] --> Intake["1. canongate-intake\n(Dossier + Gap Report)"]
    Ctx["domain-context/\n(INDEX, GLOSSARY, domains, ledger)"] --> Intake
    Intake --> Refine["2. canongate-refine\n(grill-with-docs + Conflict Check + Confidence Gate)"]
    Refine -->|"Critical PENDING"| Brief["Validation Brief\nfor Senior / PO"]
    Refine -->|"All CONFIRMED"| OpenSpec["Native OpenSpec Change\n(to-spec + /openspec-propose)"]
    OpenSpec --> Build["3. canongate-build\n(OpenSpec apply/verify + tdd + code-review)"]
    Build -.->|"Legacy traps"| Staging["staging/ (unverified)"]
    Build --> Gate{"check_gate.py\n(PR Merged + OpenSpec Archived)"}
    Gate -->|"PASS"| Harvest["4. canongate-harvest\n(Compile rules + append ledger)"]
    Staging -.-> Harvest
    Harvest -->|"Small PR"| Ctx
```

## Upstream References & Layered Stack

Canongate is explicitly built as an **upper orchestration layer** rather than reinventing specifications or engineering prompts. Every layer below is credited and referenced directly:

| Layer | Project / Specification | Role in Canongate |
| :--- | :--- | :--- |
| **Upper Layer (This Repo)** | **Canongate** | Domain-context compilation (`domains/` + `ledger/`), read-only multi-MCP intake, rule-conflict detection, Confidence Gate, and deterministic post-delivery Hard Gate. |
| **SDD Specification Layer** | **[OpenSpec](https://github.com/Fission-AI/OpenSpec)** ([openspec.dev](https://openspec.dev)) | Source-of-truth specs (`openspec/specs/`), behavioral deltas (`ADDED`/`MODIFIED`/`REMOVED`), custom workflow schema (`openspec/schemas/canongate/`), verification (`/openspec-verify-change`), and archiving (`/openspec-archive-change`). |
| **Engineering Skills Layer** | **[`mattpocock/skills`](https://github.com/mattpocock/skills)** | Core skills orchestrated directly by Canongate: `research`, `domain-modeling`, `grilling`, `to-questionnaire`, and `writing-for-agents` (context seeding & intake); `grill-with-docs`, `to-questionnaire`, and `to-spec` (refinement middlegate); `tdd`, `code-review`, and `handoff` (build & verification). |
| **Skill Portability Spec** | **[Agent Skills](https://agentskills.io)** & **[`AGENTS.md`](https://agents.md)** | Open cross-client skill specification (`SKILL.md` + `scripts/`) enabling identical execution across Claude Code, Antigravity (AGY), Kiro, Cursor, and Codex. |
| **Memory & Hygiene Patterns** | **[Compound Engineering](https://github.com/EveryInc/compound-engineering-plugin)** & LLM Wiki | Post-delivery compounding feedback loop (`canongate-harvest`) and periodic contradiction/bloat auditing (`canongate-lint`). |

## Repository Structure

```text
canongate/
├── AGENTS.md                                    # Root rules for coding agents
├── skills/                                      # Portable Agent Skills (agentskills.io)
│   ├── canongate-setup/
│   │   ├── SKILL.md                             # Installs OpenSpec + mattpocock/skills + domain-context
│   │   └── assets/                              # Self-contained OpenSpec schema & domain-context starter
│   │       ├── domain-context/                  # Generic starter pack for any domain/language
│   │       ├── openspec/schemas/canongate/      # Custom OpenSpec v1 schema and templates
│   │       └── openspec-config.yaml             # Drop-in OpenSpec config activating `schema: canongate`
│   ├── canongate-seed/SKILL.md                  # Bootstraps domain-context via research/domain-modeling/questionnaires
│   ├── canongate-intake/SKILL.md                # Read-only primary-source dossier & gap report (via research)
│   ├── canongate-refine/SKILL.md                # Middlegate over grill-with-docs, to-questionnaire, to-spec & OpenSpec
│   ├── canongate-build/SKILL.md                 # Orchestrator over OpenSpec apply/verify & TDD/review
│   ├── canongate-harvest/
│   │   ├── SKILL.md                             # Post-delivery factual promotion loop
│   │   └── scripts/check_gate.py                # Deterministic delivery Hard Gate (gh + OpenSpec archive)
│   └── canongate-lint/
│       ├── SKILL.md                             # Periodic context hygiene & semantic audit
│       └── scripts/lint_context.py              # Deterministic rule, budget, secret & skill linter
└── tests/                                       # Stdlib unittest suite for bundled scripts and skills
```

## Quickstart

### 1. Install Canongate Skills into Your AI Client

Install directly via `npx skills` targeting your AI coding client (`claude-code`, `antigravity`, `kiro-cli`, `cursor`, `codex`):

```bash
npx skills add zomcarlos/canongate --agent claude-code --skill "*" --copy --yes
```

*(Replace `--agent claude-code` with `antigravity`, `kiro-cli`, `cursor`, or `codex` as needed, or clone this repo and copy `skills/canongate-*` into your client's skills directory.)*

### 2. Bootstrap the Full Stack Inside Your Project

Open your target project in your AI client and run:

```text
/canongate-setup
```

`canongate-setup` installs and verifies the complete required stack:
1. Disables OpenSpec telemetry (`telemetry.enabled false`), initializes **OpenSpec** for your AI client, and enables the `verify` workflow (`openspec-verify-change`);
2. Installs all required **`mattpocock/skills`** (`grilling`, `domain-modeling`, `grill-with-docs`, `to-spec`, `to-questionnaire`, `research`, `writing-for-agents`, `tdd`, `code-review`, `handoff`);
3. Activates and validates the `canongate` OpenSpec schema (`openspec/schemas/canongate/` + `openspec/config.yaml`);
4. Scaffolds `domain-context/` (either locally or in a separate private Git repository) and `canongate.json`.

### 3. Seed Your `domain-context` (No Hand-Authoring Required)

Run `/canongate-seed <domain>` instead of writing Markdown from scratch. It combines `research` (mining primary sources like code and merged PR reviews), `domain-modeling` + `grilling` (live interviews or meeting transcripts), `to-questionnaire` (short async discovery questionnaires for domain experts), and `writing-for-agents` (progressive disclosure without bloat) to compile and lint:
- `INDEX.md` — routing table listing your 3–6 core domains and owners.
- `GLOSSARY.md` — canonical terms new engineers frequently misunderstand.
- `domains/<your-domain>/rules.md` and `invariants.md` — non-discoverable business rules using canonical ASCII metadata keys:

```markdown
### [PAY-001] Nighttime transfer cap
- `status`: active
- `type`: business-rule
- `source`: ENG-412 / PR #89

Transactions outside business hours are capped at the customer's configured limit.
```

> Keep metadata keys (`` `status` ``, `` `type` ``, `` `source` ``, `` `superseded-by` ``) in ASCII so deterministic linting works regardless of the prose language.

### 4. Daily Workflow (Inside Your AI Client)

1. **`/canongate-intake <CARD-ID>`** — orchestrates `research` to collect read-only facts across `domain-context/`, local code, OpenSpec specs, and configured MCPs into `staging/<CARD-ID>-dossier.md` and classifies work as `trivial` or `business-critical`.
2. **`/canongate-refine <CARD-ID>`** — orchestrates `grill-with-docs`, detects conflicts against active rules, enforces the Confidence Gate (generating a `to-questionnaire` async brief if blocked), and delegates spec creation to `to-spec` + `/openspec-propose`.
3. **`/canongate-build`** — orchestrates `/openspec-apply-change`, `tdd`, `/openspec-verify-change`, and `code-review` while isolating newly discovered edge cases in `staging/`.
4. **`/canongate-harvest <CARD-ID>`** — after PR merge and `/openspec-archive-change`, runs `check_gate.py`; if it passes, compiles verified rule deltas into `domains/`, appends an atomic record to `ledger/`, validates with `lint_context.py`, and prepares a reviewable PR.
5. **`/canongate-lint`** — periodic deterministic and semantic audit to prevent context rot.

## Scaling Local Search (Optional)

For most squads, `INDEX.md` + `ripgrep` (`rg`) excluding `staging/` is deterministic and fast enough. When `ledger/` grows past a few hundred files and offline semantic recall is needed, mount `domain-context/` as a local collection in [QMD](https://github.com/tobi/qmd) (`qmd mcp`).

## Verification

```bash
python3 -m unittest discover -s tests -v
python3 skills/canongate-lint/scripts/lint_context.py skills/canongate-setup/assets/domain-context --skills-dir skills --strict
```

## License

[MIT](LICENSE)
