"""Annual results of NSE-listed companies from their XBRL filings, for FinValue.

Since 2025 listed companies file their results with the exchanges as "Integrated Filing - Financials" in XBRL:
every figure carries the same tag whatever the annual report's layout (ProfitBeforeTax, BorrowingsNoncurrent, ...).
This script lists the filings for the last two March year-ends, downloads each company's XBRL once, and writes

    store/fundamentals/<ISIN>.json

which the website reads by the ISIN in the uploaded annual report. The report's PDF is then only a cross-check,
so a listed company's figures no longer depend on how its report is laid out.

Run: python3 tools/market_data/fundamentals.py store [--max-files 1500] [--max-minutes 30]
Each run downloads only filings it hasn't seen (store/fundamentals/_seen.json), newest year and standalone first,
so the first run's backlog is spread over a few days and later runs only pick up new filings and revisions.
Standard library only.
"""
import argparse, datetime as dt, http.cookiejar, json, os, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

SITE = "https://www.nseindia.in"
PAGE = SITE + "/companies-listing/corporate-integrated-filing"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}
CRORE = 1e7

# FinValue figure -> XBRL element names (Ind AS results taxonomy), first one present wins
TAGS = {
    "equity": ["Equity", "EquityAttributableToOwnersOfParent"],
    "cap": ["EquityShareCapital", "PaidUpValueOfEquityShareCapital"],
    "oeq": ["OtherEquity"],
    "debt_nc": ["BorrowingsNoncurrent", "NoncurrentBorrowings"],
    "debt_c": ["BorrowingsCurrent", "CurrentBorrowings"],
    "cash": ["CashAndCashEquivalents"],
    "revenue": ["RevenueFromOperations"],
    "oi": ["OtherIncome"],
    "fin": ["FinanceCosts"],
    "dep": ["DepreciationDepletionAndAmortisationExpense", "DepreciationAndAmortisationExpense"],
    "pbtx": ["ProfitBeforeExceptionalItemsAndTax"],
    "exc": ["ExceptionalItemsBeforeTax", "ExceptionalItems"],
    "pbt": ["ProfitBeforeTax"],
    "pat": ["ProfitLossForPeriod"],
    "eps": ["BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations", "BasicEarningsLossPerShareFromContinuingOperations"],
    "face": ["FaceValueOfEquityShareCapital"],
}
INSTANT = {"equity", "cap", "oeq", "debt_nc", "debt_c", "cash"}      # balance sheet: at the year end
PER_SHARE = {"eps", "face"}                                         # rupees, not scaled to crore


class NSE:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.warm()

    def warm(self):
        """the API answers only with the cookies the site sets when its page is opened"""
        self.op.open(urllib.request.Request(PAGE, headers={**HEADERS, "Accept": "text/html"}), timeout=40).read()

    def get(self, url, accept="*/*", tries=3):
        for k in range(tries):
            try:
                req = urllib.request.Request(url, headers={**HEADERS, "Accept": accept, "Referer": PAGE})
                with self.op.open(req, timeout=60) as r:
                    return r.read()
            except Exception as e:
                code = getattr(e, "code", None)
                if code == 404:
                    return None
                print(f"  retry {k + 1}: {url[:110]} ({e})", file=sys.stderr)
                time.sleep(4 * (k + 1))
                if code in (401, 403):
                    try: self.warm()
                    except Exception: pass
        raise RuntimeError(f"failed: {url}")

    def listing(self, period_ended):
        """all Integrated Filing - Financials rows for one quarter end, e.g. 31-MAR-2026"""
        rows, page, size = [], 1, 500
        while True:
            q = urllib.parse.urlencode({"index": "equities", "period_ended": period_ended,
                                        "type": "Integrated Filing- Financials", "page": page, "size": size})
            j = json.loads(self.get(f"{SITE}/api/integrated-filing-results?{q}", "application/json") or b"{}")
            data = j.get("data") or []
            rows += data
            if not data or len(rows) >= int(j.get("totalCount") or 0):
                return rows
            page += 1
            time.sleep(1)


def parse(xml_bytes, year_end):
    """the figures for the year to year_end (a date), from contexts with no dimensions"""
    root = ET.fromstring(xml_bytes)
    local = lambda t: t.rsplit("}", 1)[-1]
    ctx = {}
    for c in root.iter():
        if local(c.tag) != "context":
            continue
        if any(local(x.tag) in ("explicitMember", "typedMember") for x in c.iter()):
            continue                                                   # a breakdown (segment, member), not the total
        p = {local(x.tag): (x.text or "").strip() for x in c.iter() if local(x.tag) in ("startDate", "endDate", "instant")}
        ctx[c.get("id")] = p
    want = {name: key for key, names in TAGS.items() for name in names}
    found, isin = {}, None
    for e in root.iter():
        name, cref = local(e.tag), e.get("contextRef")
        if name == "ISIN" and (e.text or "").strip() and not isin:
            isin = e.text.strip()
        if not cref or name not in want or cref not in ctx or not (e.text or "").strip():
            continue
        key, p = want[name], ctx[cref]
        try: v = float(e.text.strip())
        except ValueError: continue
        if key == "cap" and p.get("endDate") == year_end.isoformat():
            pass                                                       # paid-up capital is filed against the year, not the year-end date
        elif key in INSTANT:
            if p.get("instant") != year_end.isoformat(): continue
        else:
            if p.get("endDate") != year_end.isoformat() or not p.get("startDate"): continue
            days = (year_end - dt.date.fromisoformat(p["startDate"])).days
            if key not in ("face",) and days < 350: continue          # the full year, not the last quarter
        rank = TAGS[key].index(name)
        if key not in found or rank < found[key][1]:
            found[key] = (v, rank)
    out = {k: (v if k in PER_SHARE else round(v / CRORE, 4)) for k, (v, _) in found.items()}
    if "debt_nc" in out or "debt_c" in out:
        out["debt"] = round(out.get("debt_nc", 0) + out.get("debt_c", 0), 4)
    if "equity" not in out and "cap" in out and "oeq" in out:
        out["equity"] = round(out["cap"] + out["oeq"], 4)
    if "exc" not in out and "pbt" in out and "pbtx" in out:
        out["exc"] = round(out["pbt"] - out["pbtx"], 4)
    if out.get("cap") and out.get("face"):
        out["shares"] = round(out["cap"] / out["face"], 4)              # crore shares
    return out, isin


def year_ends(today):
    """the last two 31 March year-ends whose results can be out (results are due by the end of May)"""
    last = today.year if today >= dt.date(today.year, 4, 1) else today.year - 1
    return [dt.date(last, 3, 31), dt.date(last - 1, 3, 31)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("store")
    ap.add_argument("--max-files", type=int, default=1500)
    ap.add_argument("--max-minutes", type=float, default=30)
    a = ap.parse_args()
    t0, out_dir = time.time(), os.path.join(a.store, "fundamentals")
    os.makedirs(out_dir, exist_ok=True)
    seen_path = os.path.join(out_dir, "_seen.json")
    seen = json.load(open(seen_path)) if os.path.exists(seen_path) else {}
    nse = NSE()

    todo = []
    for ye in year_ends(dt.date.today()):
        rows = nse.listing(ye.strftime("%d-%b-%Y").upper())
        print(f"{ye}: {len(rows)} filings listed")
        for r in rows:
            basis = "standalone" if str(r.get("consolidated", "")).lower().startswith("stand") else "consolidated"
            xbrl = r.get("xbrl") or ""
            if not xbrl.endswith(".xml") or xbrl in seen:
                continue
            todo.append((ye, basis, int(r.get("seq_Id") or 0), r))
    # newest year first, standalone first (FinValue values standalone statements), then in filing order so a revision lands last
    todo.sort(key=lambda x: (-x[0].year, x[1] != "standalone", x[2]))
    print(f"{len(todo)} new filings to read; this run reads up to {a.max_files}")

    done = 0
    for ye, basis, seq, r in todo:
        if done >= a.max_files or time.time() - t0 > a.max_minutes * 60:
            break
        figs, isin = {}, None
        try:
            raw = nse.get(r["xbrl"])
            if raw: figs, isin = parse(raw, ye)                         # the listing row has no ISIN: it comes from the filing
        except Exception as e:
            print(f"  {r.get('symbol')}: {e}", file=sys.stderr)
        seen[r["xbrl"]] = 1
        done += 1
        if not isin or (figs.get("pat") is None and figs.get("pbt") is None):
            continue                                                    # e.g. a bank's filing in another format: nothing usable
        path = os.path.join(out_dir, f"{isin}.json")
        doc = json.load(open(path)) if os.path.exists(path) else {"isin": isin, "years": {}}
        doc.update({"symbol": r.get("symbol"), "name": r.get("cmName") or r.get("smName")})
        year = doc["years"].setdefault(ye.isoformat(), {})
        year[basis] = {**figs, "unit": "₹ crore (EPS and face value in ₹)", "revision": r.get("type_Sub") == "Revision",
                       "filed": r.get("broadcast_Date") or r.get("creation_Date"), "xbrl": r["xbrl"], "ixbrl": r.get("ixbrl"), "seq": seq}
        doc["years"] = dict(sorted(doc["years"].items(), reverse=True)[:3])
        json.dump(doc, open(path, "w"), indent=1, ensure_ascii=False)
        if done % 100 == 0:
            print(f"  {done} read, {time.time() - t0:.0f} s"); json.dump(seen, open(seen_path, "w"))
        time.sleep(0.4)                                                # be gentle with the exchange's servers
    json.dump(seen, open(seen_path, "w"))
    n = len([f for f in os.listdir(out_dir) if f.startswith("INE") or f.startswith("INF")])
    print(f"read {done} filings this run; {len(todo) - done} left for the next runs; {n} companies on file")


if __name__ == "__main__":
    main()
