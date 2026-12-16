"""Reading uploaded files: company workbook, share price CSV, peers CSV (src/ingest.py)."""
import io
import os
import unittest
from datetime import date, timedelta

import support  # noqa: F401  (puts the repo root on sys.path)
from support import ROOT, load_pair
from src.ingest import (InputError, build_company, market_from_prices, read_peers,
                        read_price_history)

try:
    import openpyxl  # noqa: F401
    HAVE_XLSX = True
except ImportError:
    HAVE_XLSX = False

SAMPLES = os.path.join(ROOT, "templates", "samples")


def days(n, end=date(2026, 12, 31)):
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    return out[::-1]


@unittest.skipUnless(HAVE_XLSX, "openpyxl not installed")
class WorkbookTests(unittest.TestCase):
    def test_sample_workbooks_read_back_to_the_data_folder_values(self):
        for slot, expected in zip("ab", load_pair()):
            c = build_company(os.path.join(SAMPLES, f"sample_company_{slot}.xlsx"), slot,
                              os.path.join(SAMPLES, f"sample_prices_{slot}.csv"))
            for key in ("name", "valuation_date", "face_value", "shares_outstanding_crore", "ebitda", "net_debt",
                        "realisable_assets", "external_liabilities", "pbt_history", "fcf_forecast", "wacc",
                        "terminal_growth", "tax_rate", "capitalisation_rate", "future_recurring_expense",
                        "market_price_vwap", "infrequently_traded"):
                self.assertEqual(c[key], expected[key], f"{slot}: {key}")
            self.assertEqual([x["amount"] for x in c["pbt_adjustments"]],
                             [x["amount"] for x in expected["pbt_adjustments"]])

    def edited(self, slot="a", **changes):
        from openpyxl import load_workbook
        wb = load_workbook(os.path.join(SAMPLES, f"sample_company_{slot}.xlsx"))
        ws = wb["Company"]
        for row in ws.iter_rows(min_row=2):
            key = row[2].value
            if key in changes:
                row[1].value = changes[key]
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    def test_missing_required_value_is_reported_not_guessed(self):
        with self.assertRaises(InputError) as ctx:
            build_company(self.edited(ebitda=None), "a", xlsx_name="a.xlsx", prices=None)
        self.assertTrue(any("EBITDA" in p and "empty" in p for p in ctx.exception.problems))

    def test_rate_typed_as_whole_number_is_rejected_with_hint(self):
        with self.assertRaises(InputError) as ctx:
            build_company(self.edited(wacc=12), "a", xlsx_name="a.xlsx", prices=None)
        self.assertTrue(any("WACC" in p and "12%" in p for p in ctx.exception.problems))

    def test_rate_typed_with_percent_sign_is_accepted(self):
        c = build_company(self.edited(wacc="12%", market_price_vwap=400), "a", xlsx_name="a.xlsx")
        self.assertAlmostEqual(c["wacc"], 0.12)

    def test_no_price_file_and_no_vwap_is_an_error(self):
        with self.assertRaises(InputError) as ctx:
            build_company(self.edited(), "a", xlsx_name="a.xlsx")
        self.assertIn("no share price file", ctx.exception.problems[0])

    def test_unlisted_company_needs_no_price_file(self):
        c = build_company(self.edited(listed="No", fixed_assets=900, total_assets=1300), "b", xlsx_name="b.xlsx")
        self.assertFalse(c["listed"])
        self.assertEqual(c["market_notes"], ["Not listed: no market price"])
        self.assertAlmostEqual(c["fixed_assets"] / c["total_assets"], 900 / 1300)

    def test_not_an_excel_file(self):
        with self.assertRaises(InputError):
            build_company(b"not a workbook", "a", xlsx_name="bad.xlsx")


class PriceFileTests(unittest.TestCase):
    def csv(self, rows, header="Date,Close Price,Average Price,Total Traded Quantity"):
        return header + "\n" + "\n".join(rows) + "\n"

    def test_vwap_uses_last_90_trading_days_weighted_by_volume(self):
        ds = days(100)
        # first 10 days at 1000 (outside the window), then 90 days alternating 100 x 1 and 200 x 3
        rows = [f"{d:%d-%b-%Y},1000,1000,500" for d in ds[:10]]
        rows += [f"{d:%d-%b-%Y},0,{100 if i % 2 == 0 else 200},{1 if i % 2 == 0 else 3}" for i, d in enumerate(ds[10:])]
        m = market_from_prices(read_price_history(self.csv(rows)), "2026-12-31", 0.001)
        self.assertAlmostEqual(m["market_price_vwap"], 175.0)  # (100*1 + 200*3) / 4

    def test_days_after_valuation_date_are_ignored(self):
        ds = days(30, end=date(2027, 1, 15))
        rows = [f"{d:%d-%b-%Y},0,{999 if d > date(2026, 12, 31) else 50},10" for d in ds]
        m = market_from_prices(read_price_history(self.csv(rows)), "2026-12-31", 0.001)
        self.assertAlmostEqual(m["market_price_vwap"], 50.0)

    def test_frequency_test_at_ten_percent_of_shares_in_240_days(self):
        ds = days(240)
        shares_crore = 1.0  # 10,000,000 shares; 10% = 1,000,000 over 240 days
        just_below = [f"{d:%d-%b-%Y},0,10,4166" for d in ds]    # 999,840
        just_at = [f"{d:%d-%b-%Y},0,10,4167" for d in ds]       # 1,000,080
        self.assertTrue(market_from_prices(read_price_history(self.csv(just_below)), "2026-12-31",
                                           shares_crore)["infrequently_traded"])
        self.assertFalse(market_from_prices(read_price_history(self.csv(just_at)), "2026-12-31",
                                            shares_crore)["infrequently_traded"])

    def test_bse_column_names_and_commas_are_read(self):
        rows = [f'{d:%d-%B-%Y},"1,050.00","1,040.00","2,000"' for d in days(20)]
        hist = read_price_history(self.csv(rows, header="Date,Close Price,WAP,No.of Shares"))
        self.assertEqual(hist[0][1:], (1040.0, 2000.0, None))

    def test_close_price_used_when_no_average_price(self):
        rows = [f"{d:%Y-%m-%d},77,100" for d in days(20)]
        m = market_from_prices(read_price_history(self.csv(rows, header="Date,Close,Volume")), "2026-12-31", 0.001)
        self.assertAlmostEqual(m["market_price_vwap"], 77.0)

    def test_issuer_price_is_higher_of_90_and_10_day_vwap_using_turnover(self):
        ds = days(100)
        # last 10 days trade at 120, earlier at 100; turnover column given in rupees
        rows = [f"{d:%d-%b-%Y},0,{120 if i >= 90 else 100},10,{(120 if i >= 90 else 100) * 10}" for i, d in enumerate(ds)]
        hist = read_price_history(self.csv(rows, header="Date,Close Price,Average Price,No. of Shares,Total Turnover (Rs.)"))
        issuer = market_from_prices(hist, "2026-12-31", 0.001, issuer=True)
        other = market_from_prices(hist, "2026-12-31", 0.001)
        self.assertAlmostEqual(issuer["market_price_vwap"], 120.0)   # 10-day is higher
        self.assertAlmostEqual(other["market_price_vwap"], 102.22, places=2)   # 90-day
        self.assertIn("total turnover / shares traded", issuer["market_notes"][0])
        self.assertIn("regulation 164", issuer["market_notes"][1])

    def test_turnover_in_other_units_is_ignored(self):
        ds = days(20)
        rows = [f"{d:%d-%b-%Y},0,100,10,0.01" for d in ds]   # turnover in lakhs, not rupees
        hist = read_price_history(self.csv(rows, header="Date,Close Price,Average Price,Volume,Turnover"))
        m = market_from_prices(hist, "2026-12-31", 0.001)
        self.assertAlmostEqual(m["market_price_vwap"], 100.0)
        self.assertIn("average price x volume", m["market_notes"][0])

    def test_missing_volume_column_is_reported(self):
        with self.assertRaises(InputError) as ctx:
            read_price_history("Date,Close Price\n31-Dec-2026,10\n")
        self.assertIn("volume", ctx.exception.problems[0])

    def test_fewer_than_ten_trading_days_is_an_error(self):
        rows = [f"{d:%d-%b-%Y},0,10,100" for d in days(5)]
        with self.assertRaises(InputError):
            market_from_prices(read_price_history(self.csv(rows)), "2026-12-31", 1.0)


class PeersTests(unittest.TestCase):
    def test_reads_peer_multiples(self):
        peers = read_peers(b"peer,ev_ebitda\nP1,8\nP2,9.5\n")
        self.assertEqual([p["ev_ebitda"] for p in peers], [8.0, 9.5])

    def test_wrong_columns(self):
        with self.assertRaises(InputError):
            read_peers(b"name,multiple\nP1,8\n")


if __name__ == "__main__":
    unittest.main()
