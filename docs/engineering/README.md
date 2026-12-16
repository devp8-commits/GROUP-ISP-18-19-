# Engineering

## Setup

- Python 3.9 or later.
- `pip install -r requirements.txt` (only `openpyxl`, for Excel uploads; [ADR 0006](../decisions/0006-excel-uploads-with-openpyxl.md)). The engine itself needs no packages.
- Clone the repo and run commands from its root folder.

## Run

**Web app (upload your own files):**

```
python app.py
```

Opens http://127.0.0.1:8000. Upload both company workbooks, their share price CSVs and the peers CSV, and everything runs: checks, five methods, weighting, ratio and the draft report. The valuer then approves the weights (gate 1), fills the report details and signs off (gate 2). Each run is saved in `runs/<id>/` (not committed). What to upload: [upload-files.md](upload-files.md). Report structure: [report-format.md](report-format.md).

**Sample data, no browser:**

```
python main.py
```

Writes `reports/share_exchange_ratio_report.md` (valuer format) and `reports/swap_ratio_report.md` (workings) from `data/`. It stamps today's date, so `test_report_builder` fails until you restore the committed workings report with `git checkout reports/swap_ratio_report.md` (or commit the new one on the same date the test pins).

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
| `test_ingest.py` | Reading the workbook, share price CSV (VWAP, frequency test) and peers CSV |
| `test_valuer_report.py` | Valuer-format report: sections, computation table, Rule 8(3) checklist, rounding |
| `test_app.py` | Web app end to end: upload, gate 1, report details, gate 2, lock after sign-off |
| `support.py` | Shared helpers and a fixed report date |

Tests that read Excel files are skipped if `openpyxl` is not installed.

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
