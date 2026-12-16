"""Build the upload templates and the sample upload files.

Run from the repo root:  python templates/make_templates.py

Writes:
  templates/company_template.xlsx        blank workbook to fill in for each company
  templates/share_prices_template.csv    header row of the share price file
  templates/samples/sample_company_a.xlsx, sample_company_b.xlsx    the data/ sample companies
  templates/samples/sample_prices_a.csv, sample_prices_b.csv         made-up price history
  templates/samples/peers.csv            copy of data/peers.csv
"""
import json
import os
import shutil
import sys
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402

from src.ingest import FCF_SHEET, FIELDS, KV_SHEET, PBT_SHEET  # noqa: E402

HEAD = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F3A5F")
SECTION = Font(bold=True)
SECTION_FILL = PatternFill("solid", fgColor="E7ECF3")
INPUT_FILL = PatternFill("solid", fgColor="FFF7D6")
KEY = Font(color="808080", size=9)
HELP = Font(italic=True, color="555555")


def header(ws, titles, widths):
    for i, (t, w) in enumerate(zip(titles, widths), start=1):
        cell = ws.cell(row=1, column=i, value=t)
        cell.font, cell.fill = HEAD, HEAD_FILL
        ws.column_dimensions[cell.column_letter].width = w
    ws.freeze_panes = "A2"


def workbook(company=None):
    """Blank template when company is None, else filled with that company's data."""
    wb = Workbook()
    ws = wb.active
    ws.title = KV_SHEET
    header(ws, ["Item", "Value", "Field key (do not change)", "Help"], [48, 22, 26, 70])
    row, section = 2, None
    for key, label, sec, kind, required, help_text in FIELDS:
        if sec != section:
            section = sec
            ws.cell(row=row, column=1, value=sec).font = SECTION
            for col in range(1, 5):
                ws.cell(row=row, column=col).fill = SECTION_FILL
            row += 1
        ws.cell(row=row, column=1, value=label + ("" if required else " (optional)"))
        value = None
        if company is not None and key in company:
            value = company[key]
            if kind == "date":
                value = date.fromisoformat(value)
            if kind == "bool":
                value = "Yes" if value else "No"
        v = ws.cell(row=row, column=2, value=value)
        v.fill = INPUT_FILL
        if kind == "rate":
            v.number_format = "0.00%"
        elif kind == "date":
            v.number_format = "yyyy-mm-dd"
        elif kind == "number":
            v.number_format = "#,##0.00"
        ws.cell(row=row, column=3, value=key).font = KEY
        h = ws.cell(row=row, column=4, value=help_text)
        h.font, h.alignment = HELP, Alignment(wrap_text=True)
        row += 1

    ws = wb.create_sheet(PBT_SHEET)
    header(ws, ["Year (oldest first)", "Profit before tax (INR crore)", "Adjustment (+ add back / - deduct)",
                "Reason for adjustment"], [20, 30, 34, 60])
    if company is not None:
        adj = {a["year"]: a for a in company.get("pbt_adjustments", [])}
        for i, pbt in enumerate(company["pbt_history"], start=1):
            a = adj.get(i)
            ws.append([f"Year {i}", pbt, a["amount"] if a else None, a["reason"] if a else None])
    else:
        for i in range(1, 4):
            ws.append([f"FY20XX-{i}", None, None, None])

    ws = wb.create_sheet(FCF_SHEET)
    header(ws, ["Forecast year", "Free cash flow to firm (INR crore)"], [20, 34])
    if company is not None:
        for i, f in enumerate(company["fcf_forecast"], start=1):
            ws.append([f"Year {i}", f])
    else:
        for i in range(1, 6):
            ws.append([f"Year {i}", None])

    ws = wb.create_sheet("How to fill")
    ws.column_dimensions["A"].width = 110
    for line in [
        "One workbook per company. Fill the yellow cells on the 'Company' sheet, then the two year tables.",
        "Amounts are INR crore; per-share amounts are INR; share counts are crore.",
        "Rates: type 12% or 0.12. Dates: YYYY-MM-DD.",
        "Both companies must use the same valuation date.",
        "PBT history: oldest year first. Use the adjustment column for abnormal losses (+) or non-recurring gains (-).",
        "Market price: upload the share price CSV from NSE or BSE and leave the VWAP cells blank;",
        "  the app works out the 90-trading-day VWAP and the 240-day frequency test itself.",
        "Do not rename sheets or change the 'Field key' column: the app reads values by those keys.",
    ]:
        ws.append([line])
    return wb


def sample_prices(vwap, daily_volume, end=date(2026, 12, 31), days=260):
    """Made-up daily prices whose 90-day VWAP is exactly `vwap` (alternating +/- moves, equal volume)."""
    out, d = [], end
    while len(out) < days:
        if d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    out.reverse()
    lines = ["Date,Close Price,Average Price,Total Traded Quantity"]
    for i, day in enumerate(out):
        move = 6.0 if i % 2 == 0 else -6.0
        avg = vwap + move
        lines.append(f"{day.strftime('%d-%b-%Y')},{avg + 0.5:.2f},{avg:.2f},{daily_volume}")
    return "\n".join(lines) + "\n"


DESCRIPTIONS = {
    "a": "Made-up listed textile company that spins and weaves cotton yarn and fabric (sample data).",
    "b": "Made-up listed fabric processing company that dyes and finishes fabric (sample data).",
}


def main():
    out = os.path.join(ROOT, "templates")
    samples = os.path.join(out, "samples")
    os.makedirs(samples, exist_ok=True)
    workbook().save(os.path.join(out, "company_template.xlsx"))
    with open(os.path.join(out, "share_prices_template.csv"), "w") as f:
        f.write("Date,Close Price,Average Price,Total Traded Quantity\n")

    for slot, volume in (("a", 60000), ("b", 25000)):
        with open(os.path.join(ROOT, "data", f"company_{slot}.json")) as f:
            company = json.load(f)
        company = {k: v for k, v in company.items() if k not in ("market_price_vwap", "infrequently_traded")}
        company["business_description"] = DESCRIPTIONS[slot]
        workbook(company).save(os.path.join(samples, f"sample_company_{slot}.xlsx"))
        with open(os.path.join(ROOT, "data", f"company_{slot}.json")) as f:
            vwap = json.load(f)["market_price_vwap"]
        with open(os.path.join(samples, f"sample_prices_{slot}.csv"), "w") as f:
            f.write(sample_prices(vwap, volume))
    shutil.copy(os.path.join(ROOT, "data", "peers.csv"), os.path.join(samples, "peers.csv"))
    print("Templates written to templates/ and templates/samples/")


if __name__ == "__main__":
    main()
