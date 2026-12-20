// Sample run exported from the FinValue Python engine (devp8-commits/GROUP-ISP-18-19-, templates/samples).
// Values are made-up test companies. Regenerate this file from the engine rather than editing numbers by hand.
import type { Sample } from "../lib/types";

export const SAMPLE: Sample = {
  "companies": {
    "a": {
      "slot": "a",
      "name": "Alpha Textiles Ltd",
      "short": "Alpha",
      "role": "transferee (issues new shares)",
      "faceValue": 10.0,
      "sharesCrore": 5.0,
      "valuationDate": "2026-12-31",
      "currency": "INR crore",
      "wacc": 0.12,
      "terminalGrowth": 0.05,
      "forecastYears": 5,
      "description": "Made-up listed textile company that spins and weaves cotton yarn and fabric (sample data).",
      "marketNotes": [
        "90-day VWAP 420.00 (2026-08-28 to 2026-12-31) and 10-day VWAP 420.00, computed as average price x volume / volume, from sample_prices_a.csv",
        "Market price = higher of the two = 420.00 (SEBI ICDR regulation 164 minimum price; relevant date taken as the valuation date)",
        "Traded 14,400,000 shares in 240 trading days = 28.8% of 50,000,000 shares; frequently traded (test: at least 10% in 240 trading days)"
      ],
      "values": {
        "market": 420.0,
        "ccm": 469.2,
        "dcf": 592.19,
        "ecv": 434.0,
        "nav": 220.0
      },
      "workings": {
        "market": "VWAP share price = 420.00",
        "ccm": "Median peer EV/EBITDA 7.80 x EBITDA 320.0 - net debt 150.0, / 5.0 cr shares = 469.20",
        "dcf": "PV of 5-year FCF 812.85 + PV of terminal value 2298.08 (WACC 12.0%, growth 5.0%) - net debt 150.0 = equity 2960.93 cr; / 5.0 cr shares = 592.19",
        "ecv": "Normalised PBT [300.0, 320.0, 340.0] (average 320.00) - future recurring expense 10.0, less tax 30% = FMP 217.00 cr; capitalised at 10% = 2170.00 cr; / 5.0 cr shares = 434.00",
        "nav": "Realisable assets 1250.0 - external liabilities 150.0 + notional calls 0.0 - preference capital 0.0 = 1100.00 cr; / 5.0 cr shares = 220.00"
      }
    },
    "b": {
      "slot": "b",
      "name": "Beta Fabrics Ltd",
      "short": "Beta",
      "role": "transferor (merges in)",
      "faceValue": 10.0,
      "sharesCrore": 2.0,
      "valuationDate": "2026-12-31",
      "currency": "INR crore",
      "wacc": 0.13,
      "terminalGrowth": 0.05,
      "forecastYears": 5,
      "description": "Made-up listed fabric processing company that dyes and finishes fabric (sample data).",
      "marketNotes": [
        "90-day VWAP 310.00 (2026-08-28 to 2026-12-31) and 10-day VWAP 310.00, computed as average price x volume / volume, from sample_prices_b.csv",
        "Traded 6,000,000 shares in 240 trading days = 30.0% of 20,000,000 shares; frequently traded (test: at least 10% in 240 trading days)"
      ],
      "values": {
        "market": 310.0,
        "ccm": 350.5,
        "dcf": 371.77,
        "ecv": 250.83,
        "nav": 190.0
      },
      "workings": {
        "market": "VWAP share price = 310.00",
        "ccm": "Median peer EV/EBITDA 7.80 x EBITDA 95.0 - net debt 40.0, / 2.0 cr shares = 350.50",
        "dcf": "PV of 5-year FCF 227.90 + PV of terminal value 555.65 (WACC 13.0%, growth 5.0%) - net debt 40.0 = equity 743.55 cr; / 2.0 cr shares = 371.77",
        "ecv": "Normalised PBT [70.0, 85.0, 75.0] (average 76.67) - future recurring expense 5.0, less tax 30% = FMP 50.17 cr; capitalised at 10% = 501.67 cr; / 2.0 cr shares = 250.83",
        "nav": "Realisable assets 500.0 - external liabilities 120.0 + notional calls 0.0 - preference capital 0.0 = 380.00 cr; / 2.0 cr shares = 190.00"
      }
    }
  },
  "peers": 5,
  "sources": [
    {
      "file": "sample_company_a.xlsx",
      "what": "financial information of Alpha Textiles Ltd"
    },
    {
      "file": "sample_prices_a.csv",
      "what": "daily share prices and volumes of Alpha Textiles Ltd"
    },
    {
      "file": "sample_company_b.xlsx",
      "what": "financial information of Beta Fabrics Ltd"
    },
    {
      "file": "sample_prices_b.csv",
      "what": "daily share prices and volumes of Beta Fabrics Ltd"
    },
    {
      "file": "peers.csv",
      "what": "EV/EBITDA multiples of listed peers"
    }
  ],
  "advice": {
    "a": {
      "weights": {
        "market": 0.3,
        "ccm": 0.3,
        "dcf": 0.2,
        "ecv": 0.2,
        "nav": 0.0
      },
      "reasons": {
        "market": "Adopted (30%, strong basis): the share is listed and frequently traded, so the price reflects informed buyers and sellers.",
        "ccm": "Adopted (30%, strong basis): 5 comparable listed peers and positive EBITDA.",
        "dcf": "Adopted (20%, reasonable basis): a 5-year forecast and 3 years of history to test it against.",
        "ecv": "Adopted (20%, reasonable basis): 3 years of stable profits.",
        "nav": "Not adopted: the company is a profitable going concern whose assets are used to earn, not to be sold, so earnings and market methods are more relevant."
      },
      "confidence": "Medium",
      "wouldChange": [
        "If the company proved asset-heavy (give fixed and total assets), net asset value would carry weight.",
        "Give fixed assets and total assets so the advisor can test whether the company is asset-heavy."
      ]
    },
    "b": {
      "weights": {
        "market": 0.3,
        "ccm": 0.3,
        "dcf": 0.2,
        "ecv": 0.2,
        "nav": 0.0
      },
      "reasons": {
        "market": "Adopted (30%, strong basis): the share is listed and frequently traded, so the price reflects informed buyers and sellers.",
        "ccm": "Adopted (30%, strong basis): 5 comparable listed peers and positive EBITDA.",
        "dcf": "Adopted (20%, reasonable basis): a 5-year forecast and 3 years of history to test it against.",
        "ecv": "Adopted (20%, reasonable basis): 3 years of stable profits.",
        "nav": "Not adopted: the company is a profitable going concern whose assets are used to earn, not to be sold, so earnings and market methods are more relevant."
      },
      "confidence": "Medium",
      "wouldChange": [
        "If the company proved asset-heavy (give fixed and total assets), net asset value would carry weight.",
        "Give fixed assets and total assets so the advisor can test whether the company is asset-heavy."
      ]
    }
  },
  "scenarios": {
    "equal": {
      "market": 0.25,
      "ccm": 0.25,
      "dcf": 0.25,
      "ecv": 0.25,
      "nav": 0.0
    },
    "market_heavy": {
      "market": 0.5,
      "ccm": 0.2,
      "dcf": 0.1,
      "ecv": 0.2,
      "nav": 0.0
    },
    "dcf_heavy": {
      "market": 0.2,
      "ccm": 0.1,
      "dcf": 0.5,
      "ecv": 0.2,
      "nav": 0.0
    }
  },
  "engineReview": {
    "verdict": "Fair",
    "confidence": "High",
    "findings": [
      {
        "severity": "pass",
        "title": "Consistent assumptions",
        "detail": "Same valuation date, currency, growth and forecast period; WACC gap within 3 points."
      },
      {
        "severity": "pass",
        "title": "Earnings multiples comparable",
        "detail": "Implied P/E 10.9x (Alpha Textiles Ltd) and 12.9x (Beta Fabrics Ltd)."
      }
    ],
    "questions": []
  }
};
