---
name: "check-spec-coverage"
description: "Check that every functional requirement (FR-###) in a feature spec is linked to at least one test (T-###) and that each linked test exists in the test code. Read-only: reports gaps, changes nothing."
argument-hint: "Feature folder, for example 001-dcf-valuation (optional; defaults to every folder under specs/)"
user-invocable: true
disable-model-invocation: false
---

# Check spec coverage

Purpose: enforce constitution principle III ("every requirement proven by a test") before a feature is marked done. This skill only reads files and reports. It never edits a spec, a test or code.

## Inputs

- `specs/<feature>/spec.md`: requirements in the table under "Functional Requirements", each row like `| FR-001 | ... | T-001, T-006 |`.
- `specs/<feature>/tests.md`: test list, each row like `| T-001 | Normal | FR-002, FR-003 | ... |`.
- Test code: `tests/unit/test_*.py` (and any other `tests/` file). A test counts as existing when a function or comment named with its ID exists. Accept both spellings of the ID: `T-001` in comments and `T001` in function names, for example `def test_T001_...` or `# T-001`. Both forms refer to the same test.

If the feature argument is empty, run the check for every folder in `specs/`.

## Steps

1. Read `spec.md` and collect every FR-### ID and the T-### IDs in its "Proven by" column.
2. Read `tests.md` and collect every T-### ID with the FR-### IDs it covers.
3. Search the test code for each T-### ID.
4. Compare the three lists and report the findings below.

## Findings to report

| Check | Pass when | Report as |
|---|---|---|
| Every FR has a test | Each FR-### appears in at least one "Proven by" cell | `FR-### has no test` |
| Every linked test is defined | Each T-### named in a "Proven by" cell is in `tests.md` | `FR-### points to T-### which is not in tests.md` |
| Every test has code | Each T-### in `tests.md` appears in the test code | `T-### has no test code` |
| Test and spec agree | The FRs a test covers in `tests.md` match its "Proven by" links | `T-### covers FR-### in tests.md but the spec does not link it` (and the reverse) |
| No orphan tests | Each T-### covers at least one FR, or is marked Structural | `T-### covers no requirement` |

## Output format

```text
Feature: <folder>
Requirements: <n>   Tests: <n>   Test code found: <n>

Result: PASS | FAIL (<n> gaps)

Gaps:
- ...
```

Print PASS only when there are zero gaps. Do not round a FAIL to PASS, and do not hide a gap because it seems small. If a file is missing or a table cannot be parsed, report that as its own gap and say which file.

## Rules

- Read-only. Never edit specs, tests or code to make the check pass.
- Quote each gap with its file and ID so a person can fix it.
- Treat the spec as the source of truth for which FR a test should prove; report mismatches rather than choosing one side.
- Run it before the feature is marked done and before each session tag.
