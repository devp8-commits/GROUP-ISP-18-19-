Daily NSE end-of-day prices (BSE for BSE-only shares), one CSV per ISIN, about one year.
Written by .github/workflows/market-data.yml on main. Source: public exchange bhavcopy files
(Yahoo Finance for a peer the bhavcopy job hasn't covered yet).
Columns: Date, close, VOLUME (shares traded), VALUE (turnover in rupees), exchange.
peers_fundamentals.csv: each peer's shares, borrowings, cash and EBITDA (Rs crore, Yahoo Finance),
used by the site's comparable companies method.
