import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

def get_engine() -> Engine:
    url = os.environ.get("DATABASE_URL")
    if not url:
        # fallback to local SQLite
        url = "sqlite:///data/price.db"
    engine = create_engine(url, future=True)
    return engine
