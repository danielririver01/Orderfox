
import sqlalchemy
from sqlalchemy import create_engine, text
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://orderfox:orderfox2026@localhost:5432/orderfox")
engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    try:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm;"))
        conn.commit()
        print("pg_trgm extension created successfully.")
    except Exception as e:
        print(f"Error: {e}")
