import csv

from playwright.sync_api import sync_playwright

URL = "https://courselistings.gvltec.edu/"
HEADERS = ["Course", "Title", "Method", "Credits", "Dates", "Days", "Time",
           "Drop Date", "Withdraw Date", "Location", "Seats"]
ROWS_JS = """rows => rows.map(r => [...r.querySelectorAll('td')]
    .map(c => c.textContent.replace(/\\s+/g, ' ').trim()))
    .filter(r => r.length > 1)"""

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
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows to courses.csv")
    browser.close()
