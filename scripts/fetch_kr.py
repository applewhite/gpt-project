import argparse
import pandas as pd
from tqdm import tqdm
from datetime import datetime
from sqlalchemy import text
from scripts.utils import get_engine

from pykrx import stock

def all_kr_tickers(markets):
    tickers = []
    if 'KOSPI' in markets:
        tickers += stock.get_market_ticker_list(market="KOSPI")
    if 'KOSDAQ' in markets:
        tickers += stock.get_market_ticker_list(market="KOSDAQ")
    return sorted(set(tickers))

def fetch_kr_ticker(ticker: str, start: str):
    # pykrx expects YYYYMMDD
    start_dt = start.replace('-', '')
    today = datetime.today().strftime('%Y%m%d')
    df = stock.get_market_ohlcv_by_date(start_dt, today, ticker)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.reset_index().rename(columns={
        '날짜': 'date', '시가': 'open', '고가':'high', '저가':'low', '종가':'close', '거래량':'volume'
    })
    # Adjusted close: use 종가 for now, or fetch adjusted via get_market_fundamental_by_date if needed
    df['adj_close'] = df['close']
    df['date'] = pd.to_datetime(df['date']).dt.date
    df['source'] = 'KR'
    df['ticker'] = ticker
    df['symbol'] = ticker  # you can map name via get_market_ticker_name
    df['currency'] = 'KRW'
    return df[['source','ticker','symbol','date','open','high','low','close','adj_close','volume','currency']]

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

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--markets', nargs='*', default=['KOSPI','KOSDAQ'])
    ap.add_argument('--start', default='2000-01-01')
    args = ap.parse_args()

    tickers = all_kr_tickers(args.markets)
    for tck in tqdm(tickers, desc="KR tickers"):
        try:
            df = fetch_kr_ticker(tck, args.start)
            if not df.empty:
                upsert_prices(df)
        except Exception as e:
            print(f"[WARN] {tck}: {e}")

    print("Done KR ingestion.")

if __name__ == "__main__":
    main()
