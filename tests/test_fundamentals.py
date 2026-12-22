"""The XBRL reader for listed companies' filed results (tools/market_data/fundamentals.py).
The facts below are Bharti Airtel's standalone filing for the year to 31 March 2026 (NSE Integrated Filing),
which also carries the January-March quarter; a segment breakdown is added to check it is ignored."""
import datetime as dt, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "market_data"))
import fundamentals  # noqa: E402

FACTS = """ISIN|2026-01-01|2026-03-31||INE397D01024
RevenueFromOperations|2026-01-01|2026-03-31||312964000000
OtherIncome|2026-01-01|2026-03-31||7874000000
FinanceCosts|2026-01-01|2026-03-31||40746000000
DepreciationDepletionAndAmortisationExpense|2026-01-01|2026-03-31||88103000000
ProfitBeforeExceptionalItemsAndTax|2026-01-01|2026-03-31||59483000000
ExceptionalItemsBeforeTax|2026-01-01|2026-03-31||-31362000000
ProfitBeforeTax|2026-01-01|2026-03-31||28121000000
ProfitLossForPeriod|2026-01-01|2026-03-31||13445000000
BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations|2026-01-01|2026-03-31||2.3
RevenueFromOperations|2025-04-01|2026-03-31||1214927000000
OtherIncome|2025-04-01|2026-03-31||26770000000
FinanceCosts|2025-04-01|2026-03-31||155786000000
DepreciationDepletionAndAmortisationExpense|2025-04-01|2026-03-31||345710000000
ProfitBeforeExceptionalItemsAndTax|2025-04-01|2026-03-31||227916000000
ExceptionalItemsBeforeTax|2025-04-01|2026-03-31||-33461000000
ProfitBeforeTax|2025-04-01|2026-03-31||194455000000
ProfitLossForPeriod|2025-04-01|2026-03-31||137445000000
PaidUpValueOfEquityShareCapital|2025-04-01|2026-03-31||30468000000
FaceValueOfEquityShareCapital|2025-04-01|2026-03-31||5
BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations|2025-04-01|2026-03-31||23.65
CashAndCashEquivalents|||2026-03-31|69578000000
EquityShareCapital|||2026-03-31|30468000000
OtherEquity|||2026-03-31|1574881000000
Equity|||2026-03-31|1605349000000
BorrowingsNoncurrent|||2026-03-31|854411000000
BorrowingsCurrent|||2026-03-31|96305000000"""


def build(facts, segment=True, drop=()):
    ctx, body, ids = [], [], {}
    for line in facts.splitlines():
        name, s, e, i, v = line.split("|")
        if name in drop:
            continue
        key = (s, e, i)
        if key not in ids:
            ids[key] = f"c{len(ids)}"
            per = f"<xbrli:instant>{i}</xbrli:instant>" if i else f"<xbrli:startDate>{s}</xbrli:startDate><xbrli:endDate>{e}</xbrli:endDate>"
            ctx.append(f'<xbrli:context id="{ids[key]}"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier></xbrli:entity><xbrli:period>{per}</xbrli:period></xbrli:context>')
        body.append(f'<in-capmkt:{name} contextRef="{ids[key]}" decimals="-5" unitRef="INR">{v}</in-capmkt:{name}>')
    if segment:   # one segment's profit for the year: carries a dimension, so it must not replace the company total
        ctx.append('<xbrli:context id="seg"><xbrli:entity><xbrli:identifier scheme="x">1</xbrli:identifier><xbrli:segment>'
                   '<xbrldi:explicitMember dimension="in-capmkt:SegmentsAxis">in-capmkt:Segment1Member</xbrldi:explicitMember>'
                   '</xbrli:segment></xbrli:entity><xbrli:period><xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate></xbrli:period></xbrli:context>')
        body.insert(0, '<in-capmkt:ProfitBeforeTax contextRef="seg" decimals="-5" unitRef="INR">999000000000</in-capmkt:ProfitBeforeTax>')
    return ('<?xml version="1.0"?><xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" '
            'xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:in-capmkt="http://www.sebi.gov.in/xbrl/2025-01-01/in-capmkt">'
            + "".join(ctx) + "".join(body) + "</xbrli:xbrl>").encode()


class FundamentalsTest(unittest.TestCase):
    def test_bharti_year(self):
        f, isin = fundamentals.parse(build(FACTS), dt.date(2026, 3, 31))
        self.assertEqual(isin, "INE397D01024")
        want = {"pat": 13744.5, "pbt": 19445.5, "pbtx": 22791.6, "exc": -3346.1, "fin": 15578.6, "dep": 34571.0, "oi": 2677.0,
                "equity": 160534.9, "cap": 3046.8, "cash": 6957.8, "debt": 95071.6, "eps": 23.65, "face": 5, "shares": 609.36}
        for k, v in want.items():
            self.assertAlmostEqual(f[k], v, places=2, msg=k)   # the full year, not the January-March quarter or the segment

    def test_totals_worked_out_when_not_tagged(self):
        f, _ = fundamentals.parse(build(FACTS, segment=False, drop=("Equity", "ExceptionalItemsBeforeTax")), dt.date(2026, 3, 31))
        self.assertAlmostEqual(f["equity"], 160534.9, places=2)        # share capital + other equity
        self.assertAlmostEqual(f["exc"], -3346.1, places=2)            # PBT - profit before exceptional items

    def test_other_year_end_gives_nothing(self):
        f, _ = fundamentals.parse(build(FACTS), dt.date(2025, 3, 31))
        self.assertNotIn("pat", f)

    def test_year_ends(self):
        self.assertEqual(fundamentals.year_ends(dt.date(2026, 12, 21)), [dt.date(2026, 3, 31), dt.date(2025, 3, 31)])
        self.assertEqual(fundamentals.year_ends(dt.date(2026, 2, 1)), [dt.date(2025, 3, 31), dt.date(2024, 3, 31)])


if __name__ == "__main__":
    unittest.main()
