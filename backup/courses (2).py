import csv
import re

from playwright.sync_api import sync_playwright

URL = "https://courselistings.gvltec.edu/"
HEADERS = ["Course", "Title", "Method", "Credits", "Dates", "Days", "Time",
           "Drop Date", "Withdraw Date", "Location",
           "Available", "Capacity", "Waitlisted"]
ROWS_JS = """rows => rows.map(r => [...r.querySelectorAll('td')]
    .map(c => c.textContent.replace(/\\s+/g, ' ').trim()))
    .filter(r => r.length > 1)"""

def split_seats(row):
    """Turn the last cell (like 4/16/0 plus label text) into three cells."""
    match = re.search(r"(-?\d+)\s*/\s*(-?\d+)\s*/\s*(-?\d+)", row[-1])
    seats = list(match.groups()) if match else [row[-1], "", ""]
    return row[:-1] + seats


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(URL, timeout=60000)

    print("Page loaded, waiting 30 seconds...", flush=True)
    page.wait_for_timeout(30000)

    rows = page.locator("table tr").evaluate_all(ROWS_JS)

    # Saved for troubleshooting
    with open("/out/page.html", "w", encoding="utf-8") as f:
        f.write(page.content())

    with open("/out/courses.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        writer.writerows(split_seats(row) for row in rows)

    print(f"Saved {len(rows)} rows to courses.csv")
    browser.close()
