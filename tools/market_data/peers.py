#!/usr/bin/env python3
"""FinValue peers dataset: fetches each peer company's shares, borrowings, cash and EBITDA automatically.

Runs in GitHub Actions after update.py (see .github/workflows/market-data.yml). For every company in
peers_universe.json it:
  1. finds the ISIN (NSE's public list of listed equities, then the bhavcopy symbols, then Yahoo);
  2. reads the latest full-year financials from Yahoo Finance (free, through the yfinance package);
  3. writes one row to STORE/peers_fundamentals.csv, which the website reads from the market-data branch;
  4. if the bhavcopy job has no prices for that ISIN yet, writes about a year of daily prices from Yahoo
     to STORE/prices/<ISIN>.csv, so the site can still work out each peer's market cap on the valuation date.

The site then picks the peers in the company's sector, computes market cap = closing price on the valuation
date x shares, EV = market cap + borrowings + minority interest - cash, and takes the median EV/EBITDA.

Figures are Yahoo's consolidated statements, in Rs crore (1 crore = 10 million).
EBITDA = profit before tax + finance costs + depreciation - other (non-operating) income, the same formula the
site uses for the companies being valued.

Usage: python peers.py STORE_DIR [--max-age-days 7] [--only SYMBOL,SYMBOL]
Needs: pip install yfinance
"""
import csv, io, json, os, sys, time, datetime as dt
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CRORE = 1e7
HEADER = ["isin", "company", "sector", "fy_end", "shares_cr", "borrowings_cr", "cash_cr", "ebitda_cr",
          "minority_interest_cr", "source"]
COMMENT = ("# FinValue peers dataset, fetched automatically by tools/market_data/peers.py. Rs crore; shares in crore. "
           "EBITDA = profit before tax + finance costs + depreciation - other income. Consolidated figures, latest full year (Yahoo Finance).")
NSE_LIST = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Referer": "https://www.nseindia.com/"}


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def nse_isins():
    """NSE symbol -> ISIN from NSE's public list of listed equities. Empty if NSE refuses."""
    try:
        with urllib.request.urlopen(urllib.request.Request(NSE_LIST, headers=UA), timeout=40) as r:
            text = r.read().decode("utf-8", "replace")
    except Exception as e:
        print(f"NSE equity list not available ({e}); using other ISIN sources")
        return {}
    out = {}
    for row in csv.DictReader(io.StringIO(text)):
        row = {(k or "").strip(): (v or "").strip() for k, v in row.items()}
        if row.get("SYMBOL") and row.get("ISIN NUMBER", "").startswith("INE"):
            out[row["SYMBOL"]] = row["ISIN NUMBER"]
    return out


def first(df, names, col):
    """First non-empty value among the row names, in column col of a yfinance statement."""
    for n in names:
        if n in df.index:
            v = df.at[n, col]
            try:
                v = float(v)
            except (TypeError, ValueError):
                continue
            if v == v:  # not NaN
                return v
    return None


def fundamentals(tk):
    """Latest full-year figures in Rs crore from a yfinance Ticker, or raises ValueError with the reason."""
    inc, bs = tk.income_stmt, tk.balance_sheet
    if inc is None or inc.empty or bs is None or bs.empty:
        raise ValueError("no annual statements on Yahoo")
    col = max(inc.columns)                                   # latest financial year
    bcol = col if col in bs.columns else max(bs.columns)
    pbt = first(inc, ["Pretax Income"], col)
    fin = first(inc, ["Interest Expense", "Interest Expense Non Operating"], col)
    dep = first(inc, ["Reconciled Depreciation", "Depreciation And Amortization In Income Statement",
                      "Depreciation Amortization Depletion"], col)
    if pbt is not None and dep is not None:
        oi = sum(max(first(inc, [n], col) or 0, 0) for n in ["Interest Income Non Operating", "Other Non Operating Income Expenses"])
        ebitda = pbt + abs(fin or 0) + abs(dep) - oi
        how = "PBT + finance costs + depreciation - other income"
    else:
        ebitda, how = first(inc, ["EBITDA", "Normalized EBITDA"], col), "Yahoo EBITDA"
    if ebitda is None:
        raise ValueError("EBITDA not available")
    shares = first(bs, ["Ordinary Shares Number", "Share Issued"], bcol)
    if not shares:
        try:
            shares = float(tk.info.get("sharesOutstanding") or 0) or None
        except Exception:
            shares = None
    if not shares:
        raise ValueError("number of shares not available")
    debt = first(bs, ["Total Debt"], bcol)
    if debt is None:
        debt = (first(bs, ["Long Term Debt And Capital Lease Obligation", "Long Term Debt"], bcol) or 0) + \
               (first(bs, ["Current Debt And Capital Lease Obligation", "Current Debt"], bcol) or 0)
    cash = first(bs, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"], bcol) or 0
    mi = first(bs, ["Minority Interest"], bcol) or 0
    return {
        "fy_end": str(col.date()) if hasattr(col, "date") else str(col)[:10],
        "shares_cr": round(shares / CRORE, 4),
        "borrowings_cr": round(debt / CRORE, 2),
        "cash_cr": round(cash / CRORE, 2),
        "ebitda_cr": round(ebitda / CRORE, 2),
        "minority_interest_cr": round(mi / CRORE, 2),
        "how": how,
    }


def write_prices(tk, path):
    """About 400 days of daily prices from Yahoo, in the same columns as the bhavcopy job."""
    h = tk.history(period="400d", interval="1d", auto_adjust=False)
    if h is None or h.empty:
        return 0
    rows = []
    for idx, r in h.iterrows():
        close, vol = float(r["Close"]), float(r["Volume"] or 0)
        if close > 0 and vol > 0:
            rows.append({"Date": idx.strftime("%Y-%m-%d"), "close": round(close, 2), "VOLUME": int(vol),
                         "VALUE": round(close * vol, 2), "exchange": "NSE (Yahoo)"})
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Date", "close", "VOLUME", "VALUE", "exchange"])
        w.writeheader(); w.writerows(rows)
    return len(rows)


def main():
    import yfinance as yf
    store = sys.argv[1]
    max_age = float(arg("--max-age-days", "7"))
    only = set(filter(None, (arg("--only", "") or "").split(",")))
    out_f = os.path.join(store, "peers_fundamentals.csv")
    state_f = os.path.join(store, "state.json")
    state = json.load(open(state_f)) if os.path.exists(state_f) else {}
    now = dt.datetime.utcnow()
    if os.path.exists(out_f) and state.get("peers_updated") and not only:
        age = (now - dt.datetime.fromisoformat(state["peers_updated"].rstrip("Z"))).total_seconds() / 86400
        if age < max_age:
            print(f"Peers dataset is {age:.1f} days old (refresh every {max_age:g}); nothing to do.")
            return

    universe = {k: v for k, v in json.load(open(os.path.join(HERE, "peers_universe.json"))).items() if not k.startswith("_")}
    old = {}
    if os.path.exists(out_f):
        with open(out_f) as f:
            old = {r["isin"]: r for r in csv.DictReader(l for l in f if not l.startswith("#"))}
    isins = nse_isins()
    sym_f = os.path.join(store, "symbols.json")
    if os.path.exists(sym_f):                      # bhavcopy job's ISIN -> symbol map, as a fallback
        for isin, v in json.load(open(sym_f)).items():
            isins.setdefault(v.get("symbol", ""), isin)
    pdir = os.path.join(store, "prices"); os.makedirs(pdir, exist_ok=True)

    rows, ok, failed, priced = dict(old), 0, [], 0
    for sector, peers in universe.items():
        for p in peers:
            sym = p["nse"]
            if only and sym not in only:
                continue
            tk = yf.Ticker(sym + ".NS")
            isin = isins.get(sym)
            if not isin:
                try:
                    isin = tk.isin if str(tk.isin).startswith("INE") else None
                except Exception:
                    isin = None
            if not isin:
                failed.append(f"{p['name']} ({sym}): ISIN not found"); continue
            try:
                f = fundamentals(tk)
            except Exception as e:
                failed.append(f"{p['name']} ({sym}): {e}"); continue
            rows[isin] = {"isin": isin, "company": p["name"], "sector": sector, "fy_end": f["fy_end"],
                          "shares_cr": f["shares_cr"], "borrowings_cr": f["borrowings_cr"], "cash_cr": f["cash_cr"],
                          "ebitda_cr": f["ebitda_cr"], "minority_interest_cr": f["minority_interest_cr"],
                          "source": f"Yahoo Finance {sym}.NS, consolidated, year to {f['fy_end']}; EBITDA = {f['how']}; fetched {now:%Y-%m-%d}"}
            ok += 1
            print(f"{sector}: {p['name']} {isin} EBITDA Rs {f['ebitda_cr']:,.0f} cr, shares {f['shares_cr']} cr")
            ppath = os.path.join(pdir, isin + ".csv")
            if not os.path.exists(ppath):
                try:
                    n = write_prices(tk, ppath); priced += n > 0
                except Exception as e:
                    print(f"  no Yahoo prices for {sym}: {e}")
            time.sleep(1)   # be gentle with Yahoo

    with open(out_f, "w", newline="") as fh:
        fh.write(COMMENT + "\n")
        w = csv.DictWriter(fh, fieldnames=HEADER, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows.values(), key=lambda r: (r["sector"], r["company"])))
    if ok:
        state["peers_updated"] = now.isoformat(timespec="seconds") + "Z"
    state["peers"] = len(rows)
    json.dump(state, open(state_f, "w"), indent=1)
    print(f"Peers: {ok} fetched, {len(failed)} failed, {len(rows)} in the dataset; prices from Yahoo for {priced} new ISINs")
    for m in failed:
        print("  skipped:", m)
    if not rows:
        sys.exit("No peer data could be fetched.")


if __name__ == "__main__":
    main()
