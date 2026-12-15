# CLAUDE.md: rules for the coding assistant

This project builds an agent and app that helps a registered valuer (IBBI) prepare a share swap-ratio valuation. Read `.specify/memory/constitution.md` before any change. The specification for each feature lives in `specs/NNN-name/spec.md`.

## Hard rules (never break these)

1. **Never sign or approve a valuation.** The valuer's name and registration number are typed inputs. No code path may mark a report as signed or approved by the system.
2. **Numbers come from the engine only.** Do not write a number into a report or a response unless the engine produced it and it is traceable to an input. If a number is missing, stop and ask.
3. **Spec first.** Before writing code for a feature, check that `specs/NNN-name/spec.md` exists and is approved. If it is missing, write it and stop for approval.
4. **Every requirement has a test.** Tests come from the spec's FR and T numbers. Never weaken, skip or delete a test to make it pass. If a test is wrong, say so and ask.
5. **No real data, no secrets.** Use only synthetic data (names starting with `SYNTH-`) or public information with a source. Never write API keys, passwords or tokens into any file. Keys go only in `.env`, which is git-ignored.
6. **Stop on missing input.** Do not fill gaps with default values silently. Report the gap by name.
7. **Show changes before saving** when the change touches the constitution, a spec, a decision record or the data.

## Working style

- Plan first (Plan Mode), then implement one requirement at a time.
- After each change, run the tests and report the result.
- Keep the engine free of any language-model calls. The agent calls the engine through tools; it does not replace it.
- Use Indian units and formats: INR, crore, lakh, PAN, GSTIN, IBBI registration numbers. Do not invent identifiers.
- Record each decision that changes the product, the stack, the data or the rules as a numbered file in `decisions/` (for example `decisions/0002-dcf-end-of-year.md`) before the code changes.

## Commands

- Tests: `pytest` (once the Python project is set up in session 3).
- Secret scan: `gitleaks detect` (from session 11; run earlier if available).
- Spec Kit: use the `/speckit-*` skills in `.claude/skills/`.

## Folders

- `.specify/` Spec Kit templates, scripts and the constitution.
- `specs/` one folder per feature: `spec.md`, later `plan.md`, `tasks.md` and `tests.md`.
- `product/` product brief, users, value proposition and baseline (hours per valuation, error rate).
- `design/` screens, workflow diagram (AI, code, person).
- `planning/` the project plan and schedule (`PLAN.md` is the master copy).
- `decisions/` numbered decision records.
- `engine/`, `agent/`, `api/`, `web/`, `tests/`, `data/synthetic/` added as features arrive.
