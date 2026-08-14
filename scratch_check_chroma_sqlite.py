import sqlite3
import os

db_path = 'chroma_db/chroma.sqlite3'
if not os.path.exists(db_path):
    print("Database file not found at", db_path)
    exit(0)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get tables
tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()
print("Tables in database:", [t[0] for t in tables])

for table in [t[0] for t in tables]:
    try:
        count = cursor.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0]
        print(f"  Table '{table}': {count} rows")
        if table == 'collections':
            rows = cursor.execute("SELECT * FROM collections;").fetchall()
            print("  Collections rows:", rows)
    except Exception as e:
        print(f"  Error reading table '{table}': {e}")
