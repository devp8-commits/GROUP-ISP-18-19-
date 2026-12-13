"""Tests for swap_ratio.py. One group per task in tasks.md. Made-up numbers only."""

import csv
import datetime
import hashlib
import os
import shutil
import tempfile
import unittest

import swap_ratio as sr

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "data", "sample_companies.csv")
HEADER = [
    "company", "role", "shares_outstanding", "net_assets_inr", "window_days",
    "weight_market_pct", "weight_nav_pct", "date", "close", "volume",
]


def make_days(count, end=datetime.date(2026, 12, 10)):
    """Return `count` consecutive dates, oldest first, ending on `end`."""
    start = end - datetime.timedelta(days=count - 1)
    return [start + datetime.timedelta(days=i) for i in range(count)]


def company_rows(name, role, shares, net, window, wm, wn, prices):
    """prices: list of (close, volume), oldest first, one per day."""
    days = make_days(len(prices))
    rows = []
    for day, (close, volume) in zip(days, prices):
        rows.append([name, role, shares, net, window, wm, wn,
                     day.isoformat(), close, volume])
    return rows


class CsvCase(unittest.TestCase):
    """Base class: writes made-up CSV files into a temp folder."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def write_csv(self, rows, header=HEADER, name="input.csv"):
        path = os.path.join(self.folder, name)
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)
        return path

    def standard_pair(self, acq_prices=None, tgt_prices=None, wm=50, wn=50):
        acq_prices = acq_prices or [(100, 1)] * 60
        tgt_prices = tgt_prices or [(200, 1)] * 60
        return (
            company_rows("Acquirer Ltd", "acquirer", 100, 1000, 60, wm, wn, acq_prices)
            + company_rows("Target Ltd", "target", 100, 4000, 60, wm, wn, tgt_prices)
        )


class Task1LoadAndValidate(CsvCase):
    """MUST 1 and MUST 8: input is read, and bad input stops the run."""

    def test_sample_file_loads(self):
        companies = sr.load_companies(SAMPLE)
        self.assertEqual(len(companies), 2)

    def test_missing_column_stops(self):
        header = [h for h in HEADER if h != "volume"]
        rows = [r[:9] for r in self.standard_pair()]
        path = self.write_csv(rows, header=header)
        with self.assertRaisesRegex(sr.ValidationError, "missing these columns: volume"):
            sr.load_companies(path)

    def test_empty_field_stops(self):
        rows = self.standard_pair()
        rows[5][8] = ""
        path = self.write_csv(rows)
        with self.assertRaisesRegex(sr.ValidationError, "the field 'close' is empty"):
            sr.load_companies(path)

    def test_weights_not_100_stops(self):
        path = self.write_csv(self.standard_pair(wm=60, wn=30))
        with self.assertRaisesRegex(sr.ValidationError, "add up to 90%"):
            sr.load_companies(path)

    def test_fewer_than_30_days_stops(self):
        rows = company_rows("Acquirer Ltd", "acquirer", 100, 1000, 30, 50, 50, [(100, 1)] * 20)
        rows += company_rows("Target Ltd", "target", 100, 4000, 30, 50, 50, [(200, 1)] * 30)
        path = self.write_csv(rows)
        with self.assertRaisesRegex(sr.ValidationError, "only 20 trading days"):
            sr.load_companies(path)

    def test_out_of_order_dates_stop(self):
        rows = self.standard_pair()
        rows[0], rows[1] = rows[1], rows[0]
        path = self.write_csv(rows)
        with self.assertRaisesRegex(sr.ValidationError, "out of order"):
            sr.load_companies(path)

    def test_duplicate_dates_stop(self):
        rows = self.standard_pair()
        rows[1][7] = rows[0][7]
        path = self.write_csv(rows)
        with self.assertRaisesRegex(sr.ValidationError, "appears twice"):
            sr.load_companies(path)

    def test_zero_net_assets_stop(self):
        rows = self.standard_pair()
        for row in rows:
            if row[1] == "target":
                row[3] = 0
        path = self.write_csv(rows)
        with self.assertRaisesRegex(sr.ValidationError, "net assets are zero or negative"):
            sr.load_companies(path)

    def test_run_produces_no_output_on_bad_input(self):
        path = self.write_csv(self.standard_pair(wm=60, wn=30))
        out = os.path.join(self.folder, "report.txt")
        with self.assertRaises(sr.ValidationError):
            sr.run(path, out)
        self.assertFalse(os.path.exists(out))


class Task2VwapAndNav(CsvCase):
    """MUST 2 and MUST 3: VWAP over the window, NAV per share."""

    def test_vwap_hand_example(self):
        # 30 days, window 30. Day 1 to 29 at 100 with volume 1; last day 130 with volume 1.
        # VWAP = (29 * 100 * 1 + 130 * 1) / 30 = 3030 / 30 = 101.00
        prices = [(100, 1)] * 29 + [(130, 1)]
        rows = company_rows("Acquirer Ltd", "acquirer", 100, 1000, 30, 50, 50, prices)
        rows += company_rows("Target Ltd", "target", 100, 4000, 30, 50, 50, [(200, 1)] * 30)
        companies = sr.load_companies(self.write_csv(rows))
        acquirer = [c for c in companies.values() if c["meta"]["role"] == "acquirer"][0]
        self.assertAlmostEqual(sr.vwap(acquirer["days"], 30), 101.0, places=6)

    def test_vwap_uses_only_the_window(self):
        # 40 days; window 30 takes the last 30. Old days at 999 must be ignored.
        prices = [(999, 1)] * 10 + [(100, 1)] * 30
        rows = company_rows("Acquirer Ltd", "acquirer", 100, 1000, 30, 50, 50, prices)
        rows += company_rows("Target Ltd", "target", 100, 4000, 30, 50, 50, [(200, 1)] * 40)
        companies = sr.load_companies(self.write_csv(rows))
        acquirer = [c for c in companies.values() if c["meta"]["role"] == "acquirer"][0]
        self.assertAlmostEqual(sr.vwap(acquirer["days"], 30), 100.0, places=6)

    def test_nav_per_share(self):
        self.assertEqual(sr.nav_per_share(1000, 100), 10.0)
        self.assertEqual(sr.nav_per_share(4000, 100), 40.0)


class Task3WeightedValueAndRatio(CsvCase):
    """MUST 4 and MUST 5: weighted value, swap ratio, rounding."""

    def test_weighted_value_half_and_half(self):
        # Acquirer: VWAP 100, NAV 10 -> 55. Target: VWAP 200, NAV 40 -> 120.
        self.assertAlmostEqual(sr.weighted_value(100, 10, 50), 55.0)
        self.assertAlmostEqual(sr.weighted_value(200, 40, 50), 120.0)

    def test_swap_ratio_half_and_half(self):
        ratio = sr.swap_ratio(55.0, 120.0)
        self.assertEqual(ratio, 2.1818)

    def test_ratio_full_run_on_hand_example(self):
        path = self.write_csv(self.standard_pair())
        result = sr.compute(sr.load_companies(path), path)
        # Acquirer VWAP 100, NAV 10 -> 55. Target VWAP 200, NAV 40 -> 120. Ratio 120 / 55.
        self.assertEqual(result["ratio"], 2.1818)

    def test_ratio_is_rounded_to_4_places(self):
        self.assertEqual(sr.swap_ratio(3.0, 1.0), 0.3333)


class Task4Sensitivity(CsvCase):
    """MUST 6: 11 rows, 0% to 100% market weight in 10% steps."""

    def test_eleven_rows_in_steps_of_ten(self):
        path = self.write_csv(self.standard_pair())
        result = sr.compute(sr.load_companies(path), path)
        table = result["sensitivity"]
        self.assertEqual(len(table), 11)
        self.assertEqual([r["market_pct"] for r in table], list(range(0, 101, 10)))

    def test_end_rows_match_single_method_ratios(self):
        path = self.write_csv(self.standard_pair())
        result = sr.compute(sr.load_companies(path), path)
        table = result["sensitivity"]
        # 100% market: target 200 / acquirer 100 = 2.0. 0% market (NAV): 40 / 10 = 4.0.
        self.assertEqual(table[-1]["ratio"], 2.0)
        self.assertEqual(table[0]["ratio"], 4.0)
        self.assertEqual(table[0]["nav_pct"], 100)


class Task5TracesAndWarnings(CsvCase):
    """MUST 7 and MUST 9, and MUST NOT 3: sources, warnings, input untouched."""

    def test_every_figure_line_has_a_source(self):
        path = self.write_csv(self.standard_pair())
        out = os.path.join(self.folder, "report.txt")
        sr.run(path, out)
        with open(out, encoding="utf-8") as handle:
            text = handle.read()
        figure_lines = [l for l in text.splitlines()
                        if "INR" in l or l.startswith("SWAP RATIO:")]
        self.assertTrue(figure_lines)
        for line in figure_lines:
            self.assertIn("Source", line, msg=line)

    def test_warning_when_windows_differ_and_output_still_written(self):
        rows = company_rows("Acquirer Ltd", "acquirer", 100, 1000, 60, 50, 50, [(100, 1)] * 60)
        rows += company_rows("Target Ltd", "target", 100, 4000, 30, 50, 50, [(200, 1)] * 30)
        path = self.write_csv(rows)
        out = os.path.join(self.folder, "report.txt")
        result = sr.run(path, out)
        self.assertTrue(any("60-day" in w and "30-day" in w for w in result["warnings"]))
        self.assertTrue(os.path.exists(out))

    def test_input_file_is_unchanged_after_run(self):
        path = self.write_csv(self.standard_pair())
        def digest():
            with open(path, "rb") as handle:
                return hashlib.sha256(handle.read()).hexdigest()

        before = digest()
        sr.run(path, os.path.join(self.folder, "report.txt"))
        after = digest()
        self.assertEqual(before, after)

    def test_output_cannot_overwrite_input(self):
        path = self.write_csv(self.standard_pair())
        with self.assertRaisesRegex(sr.ValidationError, "must not be the input file"):
            sr.run(path, path)


class SampleRun(unittest.TestCase):
    """End to end on the made-up sample file."""

    def test_sample_runs_and_reports_a_ratio(self):
        folder = tempfile.mkdtemp()
        try:
            out = os.path.join(folder, "sample_report.txt")
            result = sr.run(SAMPLE, out)
            self.assertGreater(result["ratio"], 0)
            self.assertEqual(len(result["sensitivity"]), 11)
            self.assertEqual(result["warnings"], [])
            with open(out, encoding="utf-8") as handle:
                self.assertIn("made-up data", handle.read())
        finally:
            shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
