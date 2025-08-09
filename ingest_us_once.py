# ingest_us_once.py  — US 단일 티커 적재 테스트 (NVDA 5천행 제한)
import os, sys, sqlite3
sys.path.append(os.path.dirname(__file__))  # 루트 import 가능하게
from sqlalchemy import create_engine, text
import pandas as pd
import yfinance as yf

DB_URL = os.environ.get("DATABASE_URL") or "sqlite:///data/price.db"
eng = create_engine(DB_URL, future=True)

def fetch_nvda(start="2000-01-01"):
    tk = yf.Ticker("NVDA")
    df = tk.history(start=start, interval="1d", auto_adjust=False, actions=False)
    if df is None or df.empty:
        raise SystemExit("history() empty")

    # (안전) 멀티인덱스 → 1단계
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    keep = ["Open","High","Low","Close","Adj Close","Volume"]
    df = df[keep].copy()

    # 표준화
    df = df.reset_index().rename(columns={
        "Date":"date","Open":"open","High":"high","Low":"low",
        "Close":"close","Adj Close":"adj_close","Volume":"volume"
    })
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["source"] = "US"
    df["ticker"] = "NVDA"
    df["symbol"] = "NVDA"
    df["currency"] = "USD"
    cols = ["source","ticker","symbol","date","open","high","low","close","adj_close","volume","currency"]
    df = df[cols].astype({
        "source":"string","ticker":"string","symbol":"string","currency":"string"
    })
    print("COLUMNS:", df.columns.tolist())
    print("SAMPLE ROW:", df.iloc[0].to_dict())
    return df

def normalize_record(rec: dict):
    out = {}
    for k, v in rec.items():
        if isinstance(k, tuple):
            k = k[0]
        out[str(k)] = v
    return out

def upsert(df: pd.DataFrame, limit=5000):
    recs = [normalize_record(r) for r in df.to_dict(orient="records")][:limit]
    with eng.begin() as con:
        for r in recs:
            con.execute(text("""
                INSERT INTO prices
                  (source,ticker,symbol,date,open,high,low,close,adj_close,volume,currency)
                VALUES
                  (:source,:ticker,:symbol,:date,:open,:high,:low,:close,:adj_close,:volume,:currency)
                ON CONFLICT(source, ticker, date) DO UPDATE SET
                  open=excluded.open, high=excluded.high, low=excluded.low, close=excluded.close,
                  adj_close=excluded.adj_close, volume=excluded.volume, currency=excluded.currency
            """), r)
    print(f"UPSERT OK: {len(recs)} rows")

if __name__ == "__main__":
    df = fetch_nvda("2000-01-01")
    upsert(df, limit=10**9)
    with eng.begin() as con:
        rows = con.execute(text(
            "select source,ticker,min(date),max(date),count(*) from prices where source='US' group by source,ticker"
        )).fetchall()
    print("DB CHECK:", rows)
