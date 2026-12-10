import csv
import sqlite3
import sys

CSV_FILE = sys.argv[1] if len(sys.argv) > 1 else "/out/courses.csv"
DB_FILE = sys.argv[2] if len(sys.argv) > 2 else "/out/courses.db"
NUMBERS = {"Credits", "Available", "Capacity", "Waitlisted"}

with open(CSV_FILE, newline="", encoding="utf-8") as f:
    header, *rows = list(csv.reader(f))

if not rows:
    sys.exit("The CSV has no classes, so the database was left unchanged.")

# Classes without a second meeting have shorter rows
rows = [row + [""] * (len(header) - len(row)) for row in rows]
columns = ", ".join(f'"{name}" {"INTEGER" if name in NUMBERS else "TEXT"}'
                    for name in header)
marks = ", ".join("?" * len(header))

db = sqlite3.connect(DB_FILE, isolation_level=None)
db.execute("BEGIN")  # if anything fails, the old table is kept
db.execute("DROP TABLE IF EXISTS courses")
db.execute(f"CREATE TABLE courses ({columns})")
db.executemany(f"INSERT INTO courses VALUES ({marks})", rows)
db.execute("COMMIT")
db.close()

print(f"Loaded {len(rows)} classes into {DB_FILE}")
