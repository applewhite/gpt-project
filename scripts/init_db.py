import os
import pathlib
from sqlalchemy import text
from scripts.utils import get_engine

def main():
    os.makedirs('data', exist_ok=True)
    schema = '''
    CREATE TABLE IF NOT EXISTS prices (
        source TEXT NOT NULL,
        ticker TEXT NOT NULL,
        symbol TEXT NOT NULL,
        date DATE NOT NULL,
        open REAL,
        high REAL,
        low REAL,
        close REAL,
        adj_close REAL,
        volume INTEGER,
        currency TEXT,
        PRIMARY KEY (source, ticker, date)
    );
    CREATE INDEX IF NOT EXISTS idx_prices_source_ticker_date ON prices(source, ticker, date);
    '''
    eng = get_engine()
    with eng.begin() as con:
        for stmt in schema.strip().split(';'):
            if stmt.strip():
                con.execute(text(stmt))

    print("Initialized DB schema.")

if __name__ == "__main__":
    main()
