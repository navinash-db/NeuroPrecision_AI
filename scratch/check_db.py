import sqlite3
import os

db_path = "neuroprecision.db"
if not os.path.exists(db_path):
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
try:
    cursor = conn.execute("SELECT scan_id, patient_id, scan_date FROM scan_history ORDER BY scan_date DESC LIMIT 5")
    rows = cursor.fetchall()
    print("Recent scans in DB:")
    for row in rows:
        print(dict(row))
except Exception as e:
    print(f"Error querying DB: {e}")
finally:
    conn.close()
