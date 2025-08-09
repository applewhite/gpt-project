# Quant Prices Project (KR + US) — DB + Backtesting (VectorBT)

## What you get
- **Data ingestion**
  - **US**: yfinance (AAPL, MSFT, NVDA ... or full list via a CSV)
  - **KR**: pykrx (KOSPI/KOSDAQ, 2000-01-01 → today)
- **Database**
  - Default: SQLite (`data/price.db`)
  - Optional: PostgreSQL (set `DATABASE_URL`)
- **Backtesting**
  - VectorBT sample: SMA crossover on DB data

## Quickstart
```bash
# 1) Create venv (Python 3.10+ recommended)
python -m venv .venv && source .venv/bin/activate  # (Windows) .venv\Scripts\activate

# 2) Install deps
pip install -r requirements.txt

# 3) (Optional) Use PostgreSQL
# export DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/quantdb

# 4) Initialize DB schema
python scripts/init_db.py

# 5) Fetch tickers
# US (sample tickers included). To use your own, edit data/us_tickers.csv
python scripts/fetch_us.py --start 2000-01-01

# KR (KOSPI+KOSDAQ full universe, daily)
python scripts/fetch_kr.py --start 2000-01-01

# 6) Run example backtest (SMA crossover, daily)
python backtests/backtest_vectorbt.py --ticker NVDA --fast 20 --slow 60 --from 2015-01-01 --to 2025-08-08
```

## Data Model
Table: `prices`
- `source` (TEXT) — 'US' or 'KR'
- `ticker` (TEXT) — raw ticker (e.g., NVDA, 005930)
- `symbol` (TEXT) — display-friendly (e.g., NVDA, 005930.KS)
- `date` (DATE, PRIMARY KEY on (ticker,date,source))
- `open, high, low, close, adj_close` (REAL), `volume` (INTEGER), `currency` (TEXT)

Index: `(source, ticker, date)`

## Notes
- **KR** uses `pykrx` (Naver 기반). Corporate actions handled by `Adj Close` calc from pykrx.
- **US** uses `yfinance`. `Adj Close` is adjusted for splits/dividends.
- If you need **minute bars** or **tick**, swap to paid APIs (Polygon, Intrinio) and add a new loader under `scripts/adapters/`.
