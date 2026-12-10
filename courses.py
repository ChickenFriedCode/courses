import csv
import re

from playwright.sync_api import sync_playwright

URL = "https://courselistings.gvltec.edu/"
CATALOG = "https://catalog.gvltec.edu/"
HEADERS = ["Course", "Program", "Title", "Method", "Credits", "Dates", "Days", "Time",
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


def short_name(title):
    """'Mechatronics I Certificate in Applied Science' -> 'Mechatronics'"""
    name = re.sub(r"\s+(Associate (in|of) |Bachelor of |Certificate\b|Diploma\b).*$",
                  "", title.strip())
    return re.sub(r"\s+(I{1,3}|IV)$", "", name)


def program_map(page):
    """Crawl the public catalog: which programs list each course?"""
    todo = [CATALOG,
            CATALOG + "school-advanced-manufacturing-transportation-technology/"]
    seen, courses = set(todo), {}
    while todo:
        url = todo.pop()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            links = page.eval_on_selector_all("a[href]", "a => a.map(x => x.href)")
            titles = page.locator("h1").all_text_contents()
            cells = " ; ".join(page.locator("table td").all_text_contents())
        except Exception as error:
            print(f"Skipped {url}: {error}", flush=True)
            continue

        for link in links:
            link = link.split("#")[0].split("?")[0]
            if (link.startswith(CATALOG + "school-") and link.endswith("/")
                    and link not in seen):
                seen.add(link)
                todo.append(link)

        for title in titles:
            if re.search(r"Associate (in|of) |Bachelor of |Certificate|Diploma", title):
                for subject, number in re.findall(r"\b([A-Z]{3})\s(\d{3})\b", cells):
                    courses.setdefault(f"{subject} {number}", set()).add(short_name(title))
                break
        page.wait_for_timeout(300)  # be gentle with the server

    print(f"Read {len(seen)} catalog pages, found {len(courses)} courses", flush=True)
    return courses


def program_for(course_cell, courses):
    match = re.search(r"[A-Z]{3}\s\d{3}", course_cell)
    names = courses.get(" ".join(match.group().split()), set()) if match else set()
    # Keep "Mechatronics" rather than also "Mechatronics Technology"
    names = {n for n in names
             if not (n.endswith(" Technology") and n.removesuffix(" Technology") in names)}
    if len(names) > 5:  # general courses like ENG 101
        return f"Shared ({len(names)} programs)"
    return "; ".join(sorted(names)) or "Not listed in a program"


with sync_playwright() as p:
    browser = p.chromium.launch()
    # The container runs on UTC, so tell the browser to use the college's time zone
    page = browser.new_page(timezone_id="America/New_York", locale="en-US")
    page.goto(URL, timeout=60000)

    print("Page loaded, waiting 30 seconds...", flush=True)
    page.wait_for_timeout(30000)

    rows = page.locator("table tr").evaluate_all(ROWS_JS)

    # Saved for troubleshooting
    with open("/out/page.html", "w", encoding="utf-8") as f:
        f.write(page.content())

    courses = program_map(page)

    # A row with no course code is an extra meeting for the section above
    sections = []
    for row in rows:
        row = split_seats(row)
        if row[0] or not sections:
            sections.append((row, []))
        else:  # keep its Method, Dates, Days and Time
            sections[-1][1].extend((row + [""] * 7)[i] for i in (2, 4, 5, 6))

    most = max((len(extra) for _, extra in sections), default=0) // 4
    extra_headers = [f"{name} {n}" for n in range(2, most + 2)
                     for name in ("Method", "Dates", "Days", "Time")]

    with open("/out/courses.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS + extra_headers)
        for row, extra in sections:
            writer.writerow([row[0], program_for(row[0], courses), *row[1:], *extra])

    print(f"Saved {len(sections)} course sections to courses.csv")
    browser.close()
