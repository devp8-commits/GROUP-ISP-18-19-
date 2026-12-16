"""Read uploaded company files into the company dicts the valuation engine uses.

Inputs per company:
- an Excel workbook made from templates/company_template.xlsx (needs openpyxl), and
- optionally, a share price history CSV downloaded from NSE or BSE.

Nothing here guesses a missing value: every problem is collected and raised together as
InputError, so the person uploading can fix the file. See docs/engineering/upload-files.md.
"""
import csv
import io
import os
from datetime import date, datetime

# (key, label, section, kind, required, help)
# kind: text, date, number, count, rate, bool. "rate" accepts 12% or 0.12.
FIELDS = [
    ("name", "Company name", "Company", "text", True, "Legal name, e.g. Alpha Textiles Ltd"),
    ("business_description", "Business description", "Company", "text", False,
     "One or two lines on what the company does (used in the report background)"),
    ("valuation_date", "Valuation date", "Company", "date", True, "Must be the same for both companies"),
    ("face_value", "Face value per share (INR)", "Company", "number", True, "e.g. 10"),
    ("shares_outstanding_crore", "Equity shares outstanding (crore)", "Company", "number", True,
     "Total equity shares, in crore (1 crore = 10,000,000)"),
    ("market_price_vwap", "Market price: VWAP per share (INR)", "Market", "number", False,
     "Leave blank if you upload a share price CSV; the VWAP is then worked out from it"),
    ("infrequently_traded", "Infrequently traded? (Yes/No)", "Market", "bool", False,
     "Leave blank if you upload a share price CSV; it is then tested on 240 trading days"),
    ("ebitda", "EBITDA, latest year (INR crore)", "Financials", "number", True, "From audited P&L"),
    ("net_debt", "Net debt (INR crore)", "Financials", "number", True, "Borrowings less cash and equivalents"),
    ("realisable_assets", "Realisable value of assets (INR crore)", "Financials", "number", True,
     "Excluding goodwill and fictitious assets"),
    ("external_liabilities", "External liabilities (INR crore)", "Financials", "number", True,
     "All outside liabilities"),
    ("notional_calls", "Notional calls on partly paid shares (INR crore)", "Financials", "number", True,
     "0 if all shares are fully paid"),
    ("partly_paid_shares", "Partly paid shares (crore)", "Financials", "number", True,
     "0 if all shares are fully paid"),
    ("preference_capital", "Preference share capital (INR crore)", "Financials", "number", True, "0 if none"),
    ("future_recurring_expense", "Future recurring expense, pre-tax (INR crore)", "Earnings (ECV)", "number", True,
     "Expected yearly cost not in past PBT; 0 if none"),
    ("tax_rate", "Tax rate", "Earnings (ECV)", "rate", True, "e.g. 25.17% or 0.2517"),
    ("capitalisation_rate", "Capitalisation rate", "Earnings (ECV)", "rate", True, "e.g. 10%"),
    ("wacc", "WACC", "DCF", "rate", True, "e.g. 12%"),
    ("terminal_growth", "Terminal growth rate", "DCF", "rate", True, "Must be below WACC"),
]
FIELD_KEYS = {f[0] for f in FIELDS}

ROLES = {"a": "transferee (issues new shares)", "b": "transferor (merges in)"}
CURRENCY = "INR crore (per-share values in INR)"

KV_SHEET, PBT_SHEET, FCF_SHEET = "Company", "PBT history", "FCF forecast"

VWAP_DAYS, FREQUENCY_DAYS, FREQUENT_SHARE = 90, 240, 0.10
SHARES_PER_CRORE = 10_000_000


class InputError(Exception):
    """One or more problems in an uploaded file. .problems holds a message for each."""

    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


# ---------- value parsing ----------

def _num(value):
    if isinstance(value, bool):
        raise ValueError("not a number")
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "").replace("₹", "")
    if s.endswith("%"):
        return float(s[:-1]) / 100
    return float(s)


def _date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d-%b-%y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"not a date: {s!r}")


def _bool(value):
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in ("yes", "y", "true", "1"):
        return True
    if s in ("no", "n", "false", "0"):
        return False
    raise ValueError("answer Yes or No")


def _blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def _convert(key, label, kind, raw):
    if kind == "text":
        return str(raw).strip()
    if kind == "date":
        return _date(raw).isoformat()
    if kind == "bool":
        return _bool(raw)
    v = _num(raw)
    if kind == "rate":
        if isinstance(raw, str) and raw.strip().endswith("%"):
            pass  # already divided by 100
        elif v > 1:
            raise ValueError(f"looks like a percentage; enter {v:g}% or {v / 100:g}")
        if v < 0:
            raise ValueError("cannot be negative")
    elif v < 0 and key not in ("net_debt", "ebitda"):
        raise ValueError("cannot be negative")
    return v


# ---------- Excel workbook ----------

def read_company_xlsx(path_or_bytes, slot, source_name=None):
    """Read one company workbook. slot is "a" (transferee) or "b" (transferor)."""
    try:
        from openpyxl import load_workbook
    except ImportError as e:  # pragma: no cover
        raise InputError(["Reading Excel files needs openpyxl: pip install -r requirements.txt"]) from e

    if isinstance(path_or_bytes, (bytes, bytearray)):
        src, name = io.BytesIO(path_or_bytes), source_name or "uploaded workbook"
    else:
        src, name = path_or_bytes, source_name or os.path.basename(path_or_bytes)
    try:
        wb = load_workbook(src, data_only=True, read_only=True)
    except Exception:
        raise InputError([f"{name}: not a readable .xlsx file. Start from templates/company_template.xlsx."])

    problems = []
    for sheet in (KV_SHEET, PBT_SHEET, FCF_SHEET):
        if sheet not in wb.sheetnames:
            problems.append(f"{name}: sheet '{sheet}' is missing")
    if problems:
        raise InputError(problems)

    c = {"role": ROLES[slot], "currency": CURRENCY, "source_note": f"Uploaded file {name}"}

    # Key-value sheet: column C holds the field key, column B the value.
    raw = {}
    for row in wb[KV_SHEET].iter_rows(min_row=2, values_only=True):
        row = list(row) + [None] * 3
        value, key = row[1], row[2]
        if isinstance(key, str) and key.strip() in FIELD_KEYS:
            raw[key.strip()] = value
    for key, label, _section, kind, required, _help in FIELDS:
        value = raw.get(key)
        if _blank(value):
            if required:
                problems.append(f"{name}: '{label}' is empty")
            continue
        try:
            c[key] = _convert(key, label, kind, value)
        except (ValueError, TypeError) as e:
            problems.append(f"{name}: '{label}' {e}")

    # PBT history: Year | PBT | Adjustment | Reason
    pbt, adjustments = [], []
    for row in wb[PBT_SHEET].iter_rows(min_row=2, values_only=True):
        row = list(row) + [None] * 4
        year, value, adj, reason = row[:4]
        if _blank(year) and _blank(value):
            continue
        label = str(year).strip() if not _blank(year) else f"row {len(pbt) + 2}"
        try:
            pbt.append(_num(value))
        except (ValueError, TypeError):
            problems.append(f"{name}: PBT for {label} is not a number")
            continue
        if not _blank(adj):
            try:
                amount = _num(adj)
            except (ValueError, TypeError):
                problems.append(f"{name}: adjustment for {label} is not a number")
                continue
            if amount:
                if _blank(reason):
                    problems.append(f"{name}: adjustment for {label} needs a reason")
                adjustments.append({"year": len(pbt), "amount": amount,
                                    "reason": f"{label}: {reason}" if not _blank(reason) else label})
    if not pbt:
        problems.append(f"{name}: '{PBT_SHEET}' has no years; enter at least one year's PBT")
    c["pbt_history"], c["pbt_adjustments"] = pbt, adjustments

    # FCF forecast: Year | FCF
    fcf = []
    for row in wb[FCF_SHEET].iter_rows(min_row=2, values_only=True):
        row = list(row) + [None] * 2
        year, value = row[:2]
        if _blank(year) and _blank(value):
            continue
        try:
            fcf.append(_num(value))
        except (ValueError, TypeError):
            problems.append(f"{name}: FCF for {year} is not a number")
    if not fcf:
        problems.append(f"{name}: '{FCF_SHEET}' has no years; enter the cash flow forecast")
    c["fcf_forecast"] = fcf

    if "wacc" in c and "terminal_growth" in c and c["wacc"] <= c["terminal_growth"]:
        problems.append(f"{name}: WACC must be above the terminal growth rate")
    if c.get("partly_paid_shares", 0) == 0 and c.get("notional_calls", 0) > 0:
        problems.append(f"{name}: notional calls are given but partly paid shares is 0")

    if problems:
        raise InputError(problems)
    return c


# ---------- share price CSV ----------

DATE_COLS = ("date",)
VOLUME_COLS = ("total traded quantity", "no.of shares", "no. of shares", "volume", "traded quantity",
               "quantity", "shares traded")
PRICE_COLS = ("average price", "wap", "vwap", "close price", "close", "closing price")


def _pick(headers, choices):
    norm = {h.strip().lower(): h for h in headers if h}
    for c in choices:
        if c in norm:
            return norm[c]
    return None


def read_price_history(path_or_text, source_name=None):
    """Return [(date, price, volume)] sorted by date from an NSE/BSE style CSV.

    Price is the day's average price (NSE 'Average Price', BSE 'WAP') when the file has it,
    otherwise the close.
    """
    if isinstance(path_or_text, (bytes, bytearray)):
        text, name = path_or_text.decode("utf-8-sig"), source_name or "price file"
    elif os.path.exists(str(path_or_text)):
        with open(path_or_text, encoding="utf-8-sig") as f:
            text = f.read()
        name = source_name or os.path.basename(path_or_text)
    else:
        text, name = path_or_text, source_name or "price file"

    reader = csv.DictReader(io.StringIO(text))
    headers = reader.fieldnames or []
    dcol, vcol, pcol = _pick(headers, DATE_COLS), _pick(headers, VOLUME_COLS), _pick(headers, PRICE_COLS)
    missing = [n for n, col in (("Date", dcol), ("volume (e.g. 'Total Traded Quantity')", vcol),
                                ("price (e.g. 'Average Price' or 'Close Price')", pcol)) if col is None]
    if missing:
        raise InputError([f"{name}: no column for " + ", ".join(missing)])

    rows, problems = [], []
    for i, r in enumerate(reader, start=2):
        if not any((v or "").strip() for v in r.values() if isinstance(v, str)):
            continue
        try:
            rows.append((_date(r[dcol]), _num(r[pcol]), _num(r[vcol])))
        except (ValueError, TypeError, KeyError):
            problems.append(f"{name}: line {i} could not be read")
    if problems:
        raise InputError(problems[:5] + ([f"{name}: {len(problems) - 5} more lines"] if len(problems) > 5 else []))
    rows.sort(key=lambda x: x[0])
    return rows


def market_from_prices(rows, valuation_date, shares_crore, name="price file"):
    """VWAP over the last 90 trading days up to the valuation date, and the trading frequency test.

    Frequency: shares traded in the 240 trading days before the valuation date must be at least
    10% of total shares (SEBI ICDR definition of frequently traded shares).
    """
    vdate = _date(valuation_date)
    upto = [r for r in rows if r[0] <= vdate]
    if len(upto) < 10:
        raise InputError([f"{name}: only {len(upto)} trading days on or before {vdate}; need at least 10"])

    def vwap(window):
        vol = sum(r[2] for r in window)
        if vol <= 0:
            raise InputError([f"{name}: no traded volume in the last {len(window)} trading days"])
        return sum(r[1] * r[2] for r in window) / vol

    w90, w10 = upto[-VWAP_DAYS:], upto[-10:]
    v90, v10 = vwap(w90), vwap(w10)
    freq_window = upto[-FREQUENCY_DAYS:]
    traded = sum(r[2] for r in freq_window)
    total = shares_crore * SHARES_PER_CRORE
    turnover = traded / total if total else 0.0
    infrequent = turnover < FREQUENT_SHARE

    notes = [f"VWAP over {len(w90)} trading days {w90[0][0]} to {w90[-1][0]} = {v90:.2f}"
             f" (10-day VWAP {v10:.2f}) from {name}",
             f"Traded {traded:,.0f} shares in {len(freq_window)} trading days = {turnover:.1%} of "
             f"{total:,.0f} shares; {'infrequently' if infrequent else 'frequently'} traded "
             f"(test: at least {FREQUENT_SHARE:.0%} in {FREQUENCY_DAYS} trading days)"]
    if len(w90) < VWAP_DAYS:
        notes.append(f"Only {len(w90)} trading days available for the {VWAP_DAYS}-day VWAP")
    if len(freq_window) < FREQUENCY_DAYS:
        notes.append(f"Only {len(freq_window)} trading days available for the {FREQUENCY_DAYS}-day frequency test")
    return {"market_price_vwap": round(v90, 2), "infrequently_traded": infrequent,
            "vwap_10_day": round(v10, 2), "market_notes": notes}


def build_company(xlsx, slot, prices=None, xlsx_name=None, prices_name=None):
    """Workbook (+ optional price CSV) -> company dict ready for the engine."""
    c = read_company_xlsx(xlsx, slot, source_name=xlsx_name)
    if prices_name is None and isinstance(prices, str) and os.path.exists(prices):
        prices_name = os.path.basename(prices)
    problems = []
    if prices is not None:
        try:
            rows = read_price_history(prices, source_name=prices_name)
            c.update(market_from_prices(rows, c["valuation_date"], c["shares_outstanding_crore"],
                                        name=prices_name or "price file"))
        except InputError as e:
            problems += e.problems
    else:
        if "market_price_vwap" not in c:
            problems.append(f"{c['name']}: no share price file uploaded and no VWAP in the workbook")
        c.setdefault("infrequently_traded", False)
        c["market_notes"] = ["VWAP taken from the workbook (no share price file uploaded)"]
    if problems:
        raise InputError(problems)
    return c


def read_peers(path_or_bytes, source_name=None):
    """Peer multiples CSV with columns peer, ev_ebitda."""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        text, name = path_or_bytes.decode("utf-8-sig"), source_name or "peers file"
    else:
        with open(path_or_bytes, encoding="utf-8-sig") as f:
            text = f.read()
        name = source_name or os.path.basename(path_or_bytes)
    reader = csv.DictReader(io.StringIO(text))
    cols = {(h or "").strip().lower(): h for h in reader.fieldnames or []}
    if "peer" not in cols or "ev_ebitda" not in cols:
        raise InputError([f"{name}: needs columns 'peer' and 'ev_ebitda'"])
    peers, problems = [], []
    for i, r in enumerate(reader, start=2):
        if not (r.get(cols["peer"]) or "").strip():
            continue
        try:
            peers.append({"peer": r[cols["peer"]].strip(), "ev_ebitda": _num(r[cols["ev_ebitda"]])})
        except (ValueError, TypeError):
            problems.append(f"{name}: line {i} EV/EBITDA is not a number")
    if not peers and not problems:
        problems.append(f"{name}: no peers listed")
    if problems:
        raise InputError(problems)
    return peers
