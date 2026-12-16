# 0006. Excel uploads with openpyxl

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** the team (chosen when the upload app was requested)
- **Amends:** [ADR 0002](0002-python-standard-library-only.md)

## Context

The team wants the whole process automated from uploaded company files. Finance users keep financials in Excel, and share prices come from NSE/BSE as CSV. Python's standard library cannot read `.xlsx` files.

## Decision

- Company data is uploaded as an Excel workbook made from `templates/company_template.xlsx`, read with `openpyxl` (the only package in `requirements.txt`).
- Share prices are uploaded as the NSE/BSE CSV; the app computes the VWAP and the trading frequency test itself.
- The valuation engine (`src/valuation.py`, `src/swap_ratio.py`) and the web app stay standard-library only. `openpyxl` is imported only when a workbook is read, and tests that need it are skipped if it is missing.

## Options considered

- **CSV templates only:** no new package, but awkward for finance users with several tables per company.
- **Excel with openpyxl:** chosen.
- **pandas:** heavier install for no gain at this size.

## Consequences

- Setup is now `pip install -r requirements.txt`.
- Template layout is part of the contract: field keys live in column C of the `Company` sheet. `templates/make_templates.py` builds the template and samples from the same field list the reader uses.
