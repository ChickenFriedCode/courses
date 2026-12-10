import csv

from playwright.sync_api import sync_playwright

URL = "https://courselistings.gvltec.edu/"
HEADERS = ["Course", "Title", "Method", "Credits", "Dates", "Days", "Time",
           "Drop Date", "Withdraw Date", "Location", "Seats"]
ROWS_JS = """rows => rows.map(r => [...r.querySelectorAll('td')]
    .map(c => c.textContent.replace(/\\s+/g, ' ').trim()))
    .filter(r => r.length > 1)"""


def settle(page):
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2000)  # also keeps requests gentle


def walk(page, index, chosen, found):
    """Try every option of every dropdown, then collect the table rows."""
    selects = page.locator("select:visible")
    if index >= selects.count():
        button = page.locator(
            "button:has-text('Search'), button:has-text('Submit'), input[type=submit]")
        if button.count() and button.first.is_visible():
            button.first.click()
            settle(page)
        for row in page.locator("table tr").evaluate_all(ROWS_JS):
            found.setdefault(tuple(row), " | ".join(chosen))
        print(f"{' | '.join(chosen)}: {len(found)} unique rows so far", flush=True)
        return

    box = selects.nth(index)
    options = box.locator("option:not([disabled])").evaluate_all(
        "os => os.map(o => [o.value, o.textContent.trim()])")
    for value, label in options:
        try:
            box.select_option(value=value, timeout=5000)
            settle(page)
            walk(page, index + 1, chosen + [label], found)
        except Exception as error:
            print(f"Skipped {label}: {error}", flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    calls = set()
    page.on("request", lambda r: calls.add(f"{r.method} {r.url}")
            if r.resource_type in ("xhr", "fetch") else None)
    page.goto(URL, wait_until="networkidle", timeout=60000)
    settle(page)

    # Saved for troubleshooting
    with open("/out/page.html", "w", encoding="utf-8") as f:
        f.write(page.content())

    found = {}
    walk(page, 0, [], found)

    with open("/out/courses.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Filters"] + HEADERS)
        for row, filters in found.items():
            writer.writerow([filters, *row])

    print(f"Saved {len(found)} rows to courses.csv")
    print("Data requests seen:", *sorted(calls), sep="\n")
    browser.close()
