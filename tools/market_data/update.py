#!/usr/bin/env python3
"""FinValue market data: NSE end-of-day prices, one CSV per ISIN, for the automatic VWAP.

Runs in GitHub Actions (see .github/workflows/market-data.yml). Each run:
  1. loads the existing store (prices/<ISIN>.csv) from the market-data branch, if any;
  2. downloads every missing trading day's public bhavcopy from NSE (CM-UDiFF Common Bhavcopy),
     plus BSE's bhavcopy for shares that trade only on BSE;
  3. keeps about one year of rows per ISIN and writes the store back.

The website reads https://raw.githubusercontent.com/<repo>/market-data/prices/<ISIN>.csv.
Columns match what the site's price reader expects: Date, close, VOLUME, VALUE (turnover in rupees), exchange.

Usage: python update.py STORE_DIR [--backfill DAYS]
Uses only the Python standard library.
"""
import csv, io, json, os, sys, time, zipfile, datetime as dt
import urllib.request, urllib.error

KEEP_DAYS = 400            # calendar days kept per ISIN (covers 240+ trading days)
SERIES = {"EQ", "BE", "BZ", "SM", "ST"}   # equity series that trade normally (incl. trade-for-trade and SME)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/",
}

class Blocked(Exception):
    pass

def fetch(url, tries=3):
    """bytes, or None when the file doesn't exist (holiday / not yet published). Raises Blocked when refused."""
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (401, 403, 429) and k == tries - 1:
                raise Blocked(f"{url}: HTTP {e.code}")
        except Exception as e:  # timeouts, resets
            if k == tries - 1:
                raise Blocked(f"{url}: {e}")
        time.sleep(3 * (k + 1))
    return None

def udiff_rows(raw, exchange):
    """Rows from a UDiFF common bhavcopy (zip or plain CSV)."""
    if raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw))
        raw = z.read(z.namelist()[0])
    out = []
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))):
        r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
        isin, ser, tp = r.get("ISIN", ""), r.get("SctySrs", ""), r.get("FinInstrmTp", "")
        if not isin.startswith("INE") or (tp and tp != "STK"):      # INE…: Indian company equity (INF… are funds/ETFs)
            continue
        if exchange == "NSE" and ser and ser not in SERIES:          # NSE series; BSE uses groups (A, B, T…) instead
            continue
        try:
            close, vol, val = float(r["ClsPric"]), float(r["TtlTradgVol"]), float(r["TtlTrfVal"])
        except (KeyError, ValueError):
            continue
        if vol <= 0:
            continue
        out.append((isin, r.get("TckrSymb", ""), r.get("FinInstrmNm", ""), close, int(vol), round(val, 2), exchange))
    return out

def nse_day(d):
    raw = fetch(f"https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{d:%Y%m%d}_F_0000.csv.zip")
    return None if raw is None else udiff_rows(raw, "NSE")

def bse_day(d):
    try:
        raw = fetch(f"https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{d:%Y%m%d}_F_0000.CSV", tries=2)
    except Blocked as e:
        print(f"  BSE not available for {d}: {e}")
        return None
    return None if raw is None else udiff_rows(raw, "BSE")

def main():
    store = sys.argv[1]
    backfill = int(sys.argv[sys.argv.index("--backfill") + 1]) if "--backfill" in sys.argv else 380
    pdir = os.path.join(store, "prices"); os.makedirs(pdir, exist_ok=True)
    state_f, sym_f = os.path.join(store, "state.json"), os.path.join(store, "symbols.json")
    state = json.load(open(state_f)) if os.path.exists(state_f) else {}
    symbols = json.load(open(sym_f)) if os.path.exists(sym_f) else {}

    data = {}   # isin -> {date: row}
    for fn in os.listdir(pdir):
        if fn.endswith(".csv"):
            with open(os.path.join(pdir, fn)) as f:
                data[fn[:-4]] = {r["Date"]: r for r in csv.DictReader(f)}

    today = (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).date()   # India date
    last = dt.date.fromisoformat(state["last_date"]) if state.get("last_date") else today - dt.timedelta(days=backfill)
    day, added, holidays = last + dt.timedelta(days=1), 0, 0
    while day <= today:
        if day.weekday() < 5:
            try:
                nse = nse_day(day)
            except Blocked as e:
                print(f"NSE refused the download for {day}: {e}. Stopping; the next run retries from here.")
                break
            if nse is None:
                if day == today:
                    print(f"{day}: not published yet"); break
                holidays += 1
            else:
                seen = set()
                for isin, sym, name, close, vol, val, ex in nse:
                    data.setdefault(isin, {})[day.isoformat()] = {"Date": day.isoformat(), "close": close, "VOLUME": vol, "VALUE": val, "exchange": ex}
                    symbols[isin] = {"symbol": sym, "name": name, "exchange": "NSE"}; seen.add(isin)
                bse = bse_day(day) or []
                for isin, sym, name, close, vol, val, ex in bse:     # shares that trade only on BSE
                    if isin in seen or symbols.get(isin, {}).get("exchange") == "NSE":
                        continue
                    data.setdefault(isin, {})[day.isoformat()] = {"Date": day.isoformat(), "close": close, "VOLUME": vol, "VALUE": val, "exchange": ex}
                    symbols[isin] = {"symbol": sym, "name": name, "exchange": "BSE"}
                added += 1
                print(f"{day}: {len(nse)} NSE + {len(bse)} BSE rows")
            state["last_date"] = day.isoformat()
            time.sleep(1)   # be gentle with the exchanges' servers
        day += dt.timedelta(days=1)

    cutoff = (today - dt.timedelta(days=KEEP_DAYS)).isoformat()
    for isin, rows in data.items():
        keep = sorted((r for d, r in rows.items() if d >= cutoff), key=lambda r: r["Date"])
        if not keep:
            p = os.path.join(pdir, isin + ".csv")
            if os.path.exists(p): os.remove(p)
            continue
        with open(os.path.join(pdir, isin + ".csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["Date", "close", "VOLUME", "VALUE", "exchange"]); w.writeheader(); w.writerows(keep)
    state["updated"] = dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    state["isins"] = len(data)
    json.dump(state, open(state_f, "w"), indent=1)
    json.dump(symbols, open(sym_f, "w"), separators=(",", ":"))
    print(f"Added {added} trading days ({holidays} holidays skipped); {len(data)} ISINs; data up to {state.get('last_date')}")
    if added == 0 and not state.get("last_date"):
        sys.exit("No data could be downloaded.")

if __name__ == "__main__":
    main()
