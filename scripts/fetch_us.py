import argparse
import pandas as pd
import yfinance as yf
from tqdm import tqdm
from datetime import datetime
from sqlalchemy import text
from scripts.utils import get_engine

def upsert_prices(df: pd.DataFrame):
    eng = get_engine()
    with eng.begin() as con:
        records = df.to_dict(orient='records')
        for r in records:
            con.execute(text('''
                INSERT INTO prices (source, ticker, symbol, date, open, high, low, close, adj_close, volume, currency)
                VALUES (:source, :ticker, :symbol, :date, :open, :high, :low, :close, :adj_close, :volume, :currency)
                ON CONFLICT(source, ticker, date) DO UPDATE SET
                    open=excluded.open, high=excluded.high, low=excluded.low, close=excluded.close,
                    adj_close=excluded.adj_close, volume=excluded.volume, currency=excluded.currency;
            '''), r)

def fetch_ticker(ticker: str, start: str):
    data = yf.download(ticker, start=start, progress=False, interval="1d", auto_adjust=False)
    if data.empty:
        return pd.DataFrame()
    data = data.reset_index().rename(columns={
        'Date': 'date', 'Open': 'open', 'High': 'high', 'Low': 'low',
        'Close': 'close', 'Adj Close': 'adj_close', 'Volume': 'volume'
    })
    data['date'] = pd.to_datetime(data['date']).dt.date
    data['source'] = 'US'
    data['ticker'] = ticker
    data['symbol'] = ticker
    data['currency'] = 'USD'
    return data[['source','ticker','symbol','date','open','high','low','close','adj_close','volume','currency']]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tickers', nargs='*', help='Optional tickers list. If omitted, read data/us_tickers.csv')
    ap.add_argument('--start', default='2000-01-01')
    args = ap.parse_args()

    if args.tickers:
        tickers = args.tickers
    else:
        tickers = [t.strip() for t in open('data/us_tickers.csv').read().splitlines() if t.strip()]

    all_frames = []
    for tck in tqdm(tickers, desc="US tickers"):
        try:
            df = fetch_ticker(tck, args.start)
            if not df.empty:
                upsert_prices(df)
        except Exception as e:
            print(f"[WARN] {tck}: {e}")

    print("Done US ingestion.")

if __name__ == "__main__":
    main()
