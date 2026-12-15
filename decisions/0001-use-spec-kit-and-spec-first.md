# 0001: Use GitHub Spec Kit and write the specification before the code

Status: Accepted (team draft, session 3)

## Context

The course requires spec-driven development with GitHub Spec Kit for every feature. Our product makes valuation numbers that a registered valuer must sign, so a wrong or undocumented rule has real consequences.

## Decision

- We use GitHub Spec Kit (`specify-cli`, Claude integration). Its constitution lives in `.specify/memory/constitution.md`; each feature has a folder `specs/NNN-name/` with `spec.md`, and later `plan.md`, `tasks.md` and `tests.md`.
- No feature code starts until its spec is written and approved.
- Each requirement has a number (FR-###) and at least one test (T-###).

## Consequences

- Slower start in week 1; faster, safer changes from session 4 onward.
- Spec Kit commands run through Claude Code's skills in `.claude/skills/`.
- The constitution and specs are reviewed at each session checkpoint.
