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

Figures are Yahoo's consolidated statements, in Rs crore (1 crore = 10 million). For accuracy:
  - borrowings exclude lease liabilities, to match 'borrowings' in the annual reports the site reads;
  - shares are today's count (market cap uses a recent price), cross-checked with the year-end count;
  - EBITDA and market cap are cross-checked against Yahoo's own figures, and old financials are flagged;
    a peer whose data looks wrong is marked 'exclude:' in the quality column and the site leaves it out.
EBITDA = profit before tax + finance costs + depreciation - other (non-operating) income, the same formula the
site uses for the companies being valued.

Usage: python peers.py STORE_DIR [--max-age-days 7] [--only SYMBOL,SYMBOL]
Needs: pip install yfinance
"""
import csv, hashlib, io, json, os, sys, time, datetime as dt
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CRORE = 1e7
HEADER = ["isin", "company", "sector", "fy_end", "shares_cr", "ye_shares_cr", "borrowings_cr", "cash_cr", "ebitda_cr",
          "minority_interest_cr", "lease_liabilities_cr", "quality", "source"]
COMMENT = ("# FinValue peers dataset, fetched automatically by tools/market_data/peers.py. Rs crore; shares in crore. "
           "EBITDA = profit before tax + finance costs + depreciation - other income. Consolidated figures, latest full year (Yahoo Finance; US-dollar reporters converted to rupees). "
           "Borrowings exclude lease liabilities. shares_cr is today's count, ye_shares_cr the year-end count (used for dates before a split or bonus). "
           "quality: data checks; the site leaves out a peer marked 'exclude:'.")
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


def fx_rates(fy, ccy):
    """(average rate over the financial year, rate at year end) in INR per unit of ccy, from Yahoo's daily rates."""
    import yfinance as yf
    h = yf.Ticker(f"{ccy}INR=X").history(start=str(fy - dt.timedelta(days=365)), end=str(fy + dt.timedelta(days=5)), interval="1d")
    if h is None or h.empty:
        raise ValueError(f"no {ccy}/INR rate for the year to {fy}")
    closes = h["Close"].dropna()
    closes.index = [d.date() for d in closes.index]
    upto = closes[[d <= fy for d in closes.index]]
    return float(closes.mean()), float((upto if len(upto) else closes).iloc[-1])


def fundamentals(tk, today=None):
    """Latest full-year figures in Rs crore from a yfinance Ticker, with data-quality checks.

    Raises ValueError when the peer can't be used at all. Returns the figures plus 'quality': a list of notes;
    a note starting with 'exclude:' makes the website leave the peer out of the multiple.
    """
    today = today or dt.date.today()
    try:
        info = tk.info or {}
    except Exception:
        info = {}
    cur = (info.get("financialCurrency") or "INR").upper()
    inc, bs = tk.income_stmt, tk.balance_sheet
    if inc is None or inc.empty or bs is None or bs.empty:
        raise ValueError("no annual statements on Yahoo")
    col = max(inc.columns)                                   # latest financial year
    bcol = col if col in bs.columns else max(bs.columns)
    quality = []

    # EBITDA, defined as on the site: PBT + finance costs + depreciation - other (non-operating) income
    pbt = first(inc, ["Pretax Income"], col)
    fin = first(inc, ["Interest Expense", "Interest Expense Non Operating"], col)
    dep = first(inc, ["Reconciled Depreciation", "Depreciation And Amortization In Income Statement",
                      "Depreciation Amortization Depletion"], col)
    yahoo_ebitda = first(inc, ["EBITDA", "Normalized EBITDA"], col)
    if pbt is not None and dep is not None:
        oi = sum(max(first(inc, [n], col) or 0, 0) for n in ["Interest Income Non Operating", "Other Non Operating Income Expenses"])
        ebitda = pbt + abs(fin or 0) + abs(dep) - oi
        how = "PBT + finance costs + depreciation - other income"
        if yahoo_ebitda and ebitda > 0:
            gap = abs(ebitda / yahoo_ebitda - 1)
            if gap > 0.5:
                quality.append(f"exclude: EBITDA is {gap:.0%} away from Yahoo's own EBITDA figure")
            elif gap > 0.2:
                quality.append(f"EBITDA {gap:.0%} away from Yahoo's own figure (other income is large or exceptional items)")
    else:
        ebitda, how = yahoo_ebitda, "Yahoo EBITDA"
    if ebitda is None:
        raise ValueError("EBITDA not available")
    if ebitda <= 0:
        quality.append("exclude: EBITDA not positive")

    # financial year: the multiple should use the same year as the companies being valued
    fy = col.date() if hasattr(col, "date") else dt.date.fromisoformat(str(col)[:10])
    age = (today - fy).days
    if age > 550:
        quality.append(f"exclude: latest financials are for the year to {fy}, over 18 months old")
    elif age > 400:
        quality.append(f"financials are for the year to {fy}; a newer year may be out")

    # some Indian companies (Infosys, HCL) report to Yahoo in US dollars: convert to rupees at the year's
    # average rate for profit figures and the year-end rate for balance sheet figures (as in Ind AS 21)
    r_inc = r_bs = 1.0
    if cur != "INR":
        r_inc, r_bs = fx_rates(fy, cur)
        quality.append(f"converted from {cur}: profit at the year's average {r_inc:.2f}, balance sheet at the year-end {r_bs:.2f} INR per {cur}")

    # shares: today's count, because market cap uses a recent price; year-end count as a cross-check
    ye_shares = first(bs, ["Ordinary Shares Number", "Share Issued"], bcol)
    now_shares = None
    for k in ("sharesOutstanding", "impliedSharesOutstanding"):
        try:
            now_shares = float(info.get(k) or 0) or None
        except (TypeError, ValueError):
            now_shares = None
        if now_shares:
            break
    shares = now_shares or ye_shares
    if not shares:
        raise ValueError("number of shares not available")
    # market cap cross-check: shares x last price against Yahoo's own market cap
    try:
        px = float(info.get("currentPrice") or info.get("regularMarketPrice") or 0)
        mc = float(info.get("marketCap") or 0)
    except (TypeError, ValueError):
        px = mc = 0
    mc_gap = abs(shares * px / mc - 1) if px and mc else None
    if mc_gap is not None and mc_gap > 0.25:
        quality.append(f"exclude: shares x price is {mc_gap:.0%} away from Yahoo's market cap")
    elif mc_gap is not None and mc_gap > 0.05:
        quality.append(f"shares x price is {mc_gap:.0%} away from Yahoo's market cap")
    if now_shares and ye_shares:
        ch = now_shares / ye_shares - 1
        if abs(ch) > 0.5 and mc_gap is None:      # a split or bonus can't be confirmed against the market cap
            quality.append(f"exclude: share count {now_shares/CRORE:,.2f} cr today vs {ye_shares/CRORE:,.2f} cr at year end, and no market cap to confirm it")
        elif abs(ch) > 0.02:
            quality.append(f"share count changed {ch:+.1%} since year end (issue, buyback, split or bonus); today's count used, confirmed against market cap" if mc_gap is not None and mc_gap <= 0.05
                           else f"share count changed {ch:+.1%} since year end (issue, buyback, split or bonus); today's count used")

    # borrowings without lease liabilities, to match 'borrowings' in the annual reports FinValue reads
    leases = first(bs, ["Capital Lease Obligations"], bcol)
    if leases is None:
        parts = [first(bs, [n], bcol) for n in ["Long Term Capital Lease Obligation", "Current Capital Lease Obligation"]]
        leases = sum(v for v in parts if v) if any(parts) else 0
    total = first(bs, ["Total Debt"], bcol)
    if total is not None:
        debt = max(total - (leases or 0), 0)
    else:
        debt = (first(bs, ["Long Term Debt"], bcol) or 0) + (first(bs, ["Current Debt"], bcol) or 0)
    cash = first(bs, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"], bcol) or 0
    mi = first(bs, ["Minority Interest"], bcol) or 0

    # sanity check on the multiple, using Yahoo's market cap (always in rupees for an NSE listing)
    def multiple(ri, rb):
        e = ebitda * ri
        return (mc + (debt + mi - cash) * rb) / e if mc and e > 0 else None
    if cur != "INR" and mc:
        m_conv, m_raw = multiple(r_inc, r_bs), multiple(1.0, 1.0)
        ok = lambda m: m is not None and 1.5 <= m <= 100
        if not ok(m_conv) and ok(m_raw):     # Yahoo labels the statements in another currency, but the numbers are in rupees
            r_inc = r_bs = 1.0
            quality[:] = [q for q in quality if not q.startswith("converted from")]
            quality.append(f"Yahoo labels the accounts in {cur} but the figures are in rupees (EV/EBITDA {m_raw:.1f}x unconverted vs {m_conv:.2f}x converted); not converted")
    m = multiple(r_inc, r_bs)
    if m is not None and not (1 <= m <= 150):
        quality.append(f"exclude: implied EV/EBITDA {m:.2f}x is implausible; the figures are probably in the wrong unit")
    return {
        "fy_end": str(fy),
        "shares_cr": round(shares / CRORE, 4),
        "ye_shares_cr": round((ye_shares or shares) / CRORE, 4),
        "borrowings_cr": round(debt * r_bs / CRORE, 2),
        "lease_liabilities_cr": round((leases or 0) * r_bs / CRORE, 2),
        "cash_cr": round(cash * r_bs / CRORE, 2),
        "ebitda_cr": round(ebitda * r_inc / CRORE, 2),
        "minority_interest_cr": round(mi * r_bs / CRORE, 2),
        "how": how,
        "quality": quality,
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
    universe = {k: v for k, v in json.load(open(os.path.join(HERE, "peers_universe.json"))).items() if not k.startswith("_")}
    # a changed peer list is fetched at once, not after the data turns a week old
    listing = hashlib.sha256(json.dumps(universe, sort_keys=True).encode()).hexdigest()[:16]
    if os.path.exists(out_f) and state.get("peers_updated") and state.get("peers_list") == listing and not only:
        age = (now - dt.datetime.fromisoformat(state["peers_updated"].rstrip("Z"))).total_seconds() / 86400
        if age < max_age:
            print(f"Peers dataset is {age:.1f} days old (refresh every {max_age:g}); nothing to do.")
            return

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
                          "shares_cr": f["shares_cr"], "ye_shares_cr": f["ye_shares_cr"], "borrowings_cr": f["borrowings_cr"], "cash_cr": f["cash_cr"],
                          "ebitda_cr": f["ebitda_cr"], "minority_interest_cr": f["minority_interest_cr"],
                          "lease_liabilities_cr": f["lease_liabilities_cr"], "quality": "; ".join(f["quality"]),
                          "source": f"Yahoo Finance {sym}.NS, consolidated, year to {f['fy_end']}; EBITDA = {f['how']}; fetched {now:%Y-%m-%d}"}
            ok += 1
            print(f"{sector}: {p['name']} {isin} EBITDA Rs {f['ebitda_cr']:,.0f} cr, shares {f['shares_cr']} cr"
                  + (f" | {'; '.join(f['quality'])}" if f["quality"] else ""))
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
        if not only:
            state["peers_list"] = listing
    state["peers"] = len(rows)
    json.dump(state, open(state_f, "w"), indent=1)
    print(f"Peers: {ok} fetched, {len(failed)} failed, {len(rows)} in the dataset; prices from Yahoo for {priced} new ISINs")
    for m in failed:
        print("  skipped:", m)
    if not rows:
        sys.exit("No peer data could be fetched.")


if __name__ == "__main__":
    main()
