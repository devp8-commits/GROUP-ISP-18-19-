# Engineering

## Setup

- Python 3.9 or later. No packages to install ([ADR 0002](../decisions/0002-python-standard-library-only.md)).
- Clone the repo and run commands from its root folder.

## Run

```
python main.py
```

Prints the share exchange ratio and writes `reports/swap_ratio_report.md`. To try other inputs or weights, edit the files in `data/`.

## Test

```
python -m unittest discover -s tests
```

| Test file | Covers |
|---|---|
| `test_methods.py` | Method formulas against the FAC 112 notes |
| `test_fac112_gaps.py` | Face value, partly paid NAV, infrequently traded market price |
| `test_consistency.py` | Consistency checks between the two companies |
| `test_terms.py` | Report wording and terms |
| `test_report.py`, `test_report_builder.py`, `test_report_sections.py` | Report content and sections against the committed draft |
| `support.py` | Shared helpers and a fixed report date |

When you change a method or the report, run the tests and regenerate the committed report with `python main.py` so they agree.

## Valuation rules

The rules each method follows, and what is not modelled yet: [valuation-rules.md](../valuation-rules.md).

## Conventions

- One function per valuation method, returning `(value per share, workings text)`. Workings must show the inputs and the arithmetic.
- Keep file reading and writing in `main.py`; `src/` functions take data and return data.
- Company amounts in INR crore, shares in crore, per-share values in INR.
- Add a test with every new rule or check.
- Don't commit `__pycache__/` folders (add them to `.gitignore`).

## Git workflow

- Work on a branch, open a pull request, and have another member review it before merging.
- Update [LOG.md](../../LOG.md) at the end of each session.
- Record important choices as ADRs in [decisions/](../decisions/).
