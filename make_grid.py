import glob
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone

DB_FILE = sys.argv[1] if len(sys.argv) > 1 else "/out/courses.db"
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else "/out/html/data"
DAYS = {"Sun": "U", "Mon": "M", "Tue": "T", "Wed": "W", "Thu": "R", "Fri": "F", "Sat": "S"}


def season(month):
    return "spring" if month <= 3 else "summer" if month <= 7 else "fall"


def clock(text):
    return datetime.strptime(text.replace(" ", ""), "%I:%M%p").strftime("%H%M")


db = sqlite3.connect(DB_FILE)
db.row_factory = sqlite3.Row
terms = {}  # "2027-spring" -> (titles, sections)

for row in db.execute("SELECT * FROM courses"):
    start = re.search(r"\d\d/\d\d/\d{4}", row["Dates"])
    parts = row["Course"].split()
    if not start or len(parts) != 3:
        continue
    first = datetime.strptime(start.group(), "%m/%d/%Y")
    key = f"{first.year}-{season(first.month)}"
    course, section = f"{parts[0]} {parts[1]}", parts[2]
    meetings = {}  # (day, time) -> (first date, last date) or None
    for name in row.keys():  # Days, Days 2, Days 3...
        if name == "Days" or name.startswith("Days "):
            times = re.findall(r"\d{1,2}:\d\d\s*[AP]M", row["Time" + name[4:]])
            dates = (re.findall(r"\d\d/\d\d/\d{4}", row["Dates" + name[4:]])
                     or re.findall(r"\d\d/\d\d/\d{4}", row["Dates"]))
            span = tuple(datetime.strptime(d, "%m/%d/%Y").strftime("%Y%m%d")
                         for d in dates[:2]) if len(dates) >= 2 else None
            if len(times) == 2:
                for day in re.findall("Sun|Mon|Tue|Wed|Thu|Fri|Sat", row[name]):
                    slot = (DAYS[day], f"{clock(times[0])}-{clock(times[1])}")
                    old = meetings.get(slot)
                    meetings[slot] = ((min(old[0], span[0]), max(old[1], span[1]))
                                      if old and span else old or span)
    if not meetings and not any((row[n] or "").strip() for n in row.keys()
                                if n == "Days" or n.startswith("Days ")):
        meetings[("O", "0000-0000")] = None  # no set days or times: online column
    if meetings:
        ordered = sorted(meetings.items(), key=lambda m: ("UMTWRFSO".index(m[0][0]), m[0][1]))
        seats = "/".join(str(row[k] or 0) for k in ("Available", "Capacity", "Waitlisted"))
        programs = {"Shared by many programs" if p.startswith("Shared (") else p
                    for p in row["Program"].split("; ")} - {"Not listed in a program", ""}
        titles, sections = terms.setdefault(key, ({}, {}))
        titles[course] = row["Title"]
        sections[(course, section)] = (
            f"{course}|{section}|{','.join(f'{d} {t}' + (f' {s[0]}-{s[1]}' if s else '') for (d, t), s in ordered)}|{seats}|{row['Location']}|{';'.join(sorted(programs))}")

if not terms:
    sys.exit("No classes with Monday-Thursday meeting times were found.")

os.makedirs(OUT_DIR, exist_ok=True)
for old in glob.glob(os.path.join(OUT_DIR, "*.js")):
    os.remove(old)


def write(name, variable, value):
    with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
        f.write(f"window.{variable}={json.dumps(value)};\n")


updated = datetime.now(timezone.utc).isoformat()
years = {}
for key, (titles, sections) in sorted(terms.items()):
    year, name = key.split("-")
    years.setdefault(year, []).append(name)
    write(f"{key}.js", "GRID", {"T": titles, "D": [sections[k] for k in sorted(sections)],
                               "updated": updated})
    print(f"{name.title()} {year}: {len(sections)} sections")
write("terms.js", "TERMS", years)
