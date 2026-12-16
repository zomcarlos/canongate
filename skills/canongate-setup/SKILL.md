---
name: canongate-setup
description: Bootstrap Canongate in a project inside your AI coding client (Claude Code, Antigravity, Kiro, Cursor, Codex). Installs required upstream foundations (OpenSpec and mattpocock/skills), activates the Canongate OpenSpec schema, and scaffolds the domain-context pack. Run once per repository before using any other canongate-* skill.
license: MIT
compatibility: Requires Node.js 22+ (npx), Git, GitHub CLI (gh), and Python 3.10+.
---

# Canongate Setup

Install Canongate's complete layered stack into the current project. Canongate operates strictly as an upper layer over **OpenSpec** and **`mattpocock/skills`** — do not skip either dependency or leave a partial setup.

## Language

Infer the working language from the user's messages and project context. Communicate setup prompts and status in that language.

## Supported AI Clients

Detect the active AI client (or ask the user once if ambiguous) and map it to its OpenSpec tool ID and `npx skills` agent ID:

| Client | OpenSpec `--tools` | `npx skills --agent` | Project Skills Directory |
| :--- | :--- | :--- | :--- |
| Claude Code | `claude` | `claude-code` | `.claude/skills` |
| Antigravity (AGY) | `antigravity` | `antigravity` | `.agents/skills` |
| Kiro | `kiro` | `kiro-cli` | `.kiro/skills` |
| Cursor | `cursor` | `cursor` | `.cursor/skills` |
| Codex | `codex` | `codex` | `.agents/skills` |

## Procedure

1. **Install Required Foundation Layer 1 — OpenSpec**
   - Check if `openspec` is installed (`which openspec`).
   - Initialize OpenSpec for the target AI client in the project root:
     ```bash
     openspec init --tools <openspec_tool>
     # or, if openspec is not installed globally:
     npx -y @fission-ai/openspec@latest init --tools <openspec_tool>
     ```
   - **Fail fast:** If this step fails, stop and resolve the error before continuing.

2. **Install Required Foundation Layer 2 — `mattpocock/skills`**
   - Install the exact foundation skills orchestrated by Canongate into the target AI client (including `grilling` and `domain-modeling`, which `grill-with-docs` invokes directly):
     ```bash
     npx -y skills add mattpocock/skills \
       --agent <skills_cli_agent> \
       --skill grilling \
       --skill domain-modeling \
       --skill grill-with-docs \
       --skill to-spec \
       --skill to-questionnaire \
       --skill research \
       --skill writing-for-agents \
       --skill tdd \
       --skill code-review \
       --skill handoff \
       --copy --yes
     ```
   - **Fail fast:** If this step fails, stop and resolve the error before continuing.

3. **Install Canongate OpenSpec Schema & Config**
   - Ensure `openspec/schemas/canongate/` exists with `schema.yaml` and `templates/{proposal,spec,design,tasks}.md` (copy from the Canongate repository's `openspec/schemas/canongate/` if available locally, or scaffold matching the Canongate v1 schema).
   - Set `schema: canongate` in `openspec/config.yaml` (preserving any existing project rules/context).

4. **Scaffold `domain-context` Pack & `canongate.json`**
   - Ask the user where `domain-context` should live:
     - Separate private Git repository (recommended for regulated/enterprise environments, e.g., `../company-domain-context`), or
     - Local directory inside this repository (`domain-context`).
   - If the target `domain-context` directory does not yet have `INDEX.md` and `GLOSSARY.md`, scaffold it with:
     - `INDEX.md`, `GLOSSARY.md`, `domains/_example/{rules,invariants,map}.md`, `adrs/0000-template.md`, `ledger/0000-template.md`, and `staging/.gitignore` (`*\n!.gitignore`).
   - Never overwrite existing `domain-context` files.
   - Write `canongate.json` at the project root:
     ```json
     {
       "contextDir": "<resolved-context-dir>",
       "openspecDir": "openspec",
       "maxContextLines": 300,
       "doneStatuses": ["done", "released", "closed", "deployed"]
     }
     ```

5. **Verify Complete Stack**
   - Confirm all three layers exist: OpenSpec (`openspec/schemas/canongate/schema.yaml` + `openspec/config.yaml`), `mattpocock/skills` (`grilling`, `domain-modeling`, `grill-with-docs`, `to-spec`, `to-questionnaire`, `research`, `writing-for-agents`, `tdd`, `code-review`, `handoff`), and Canongate skills (`canongate-*`).
   - Confirm `gh --version` succeeds (required for `canongate-harvest` delivery gating).

## Stop Condition

Report installed layers, paths written, and guide the user to run `canongate-seed` to populate their first domain (without hand-authoring Markdown) before starting `canongate-intake`.
