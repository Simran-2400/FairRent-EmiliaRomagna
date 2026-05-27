#!/usr/bin/env python3
# scraper/debug_html.py
# Dumps the raw HTML from Immobiliare.it so we can find the real selectors
# Author: Simran Vishnoi

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from playwright.sync_api import sync_playwright
import time, random

URL = "https://www.immobiliare.it/affitti/appartamento/parma/"

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, args=[
        "--no-sandbox",
        "--disable-blink-features=AutomationControlled",
    ])
    ctx = browser.new_context(
        user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1440, "height": 900},
        locale="it-IT",
        timezone_id="Europe/Rome",
    )
    ctx.add_init_script(
        "Object.defineProperty(navigator, 'webdriver', { get: () => undefined });"
    )
    page = ctx.new_page()

    print("Loading homepage first...")
    page.goto("https://www.immobiliare.it/", wait_until="domcontentloaded", timeout=20000)
    try:
        page.click("button:has-text('Accetta')", timeout=4000)
        print("✅ Cookie banner accepted")
    except Exception:
        print("ℹ️  No cookie banner")
    time.sleep(random.uniform(2, 3))

    print("Loading Parma search page...")
    page.goto(URL, wait_until="networkidle", timeout=30000)
    time.sleep(3)

    # Scroll to load lazy content
    page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
    time.sleep(1.5)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(1.5)

    html = page.content()
    browser.close()

# Save full HTML
out = Path("data/debug_page.html")
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf-8")
print(f"\n💾 Full HTML saved → {out}  ({len(html):,} bytes)")

# Print candidate selectors found in the page
from bs4 import BeautifulSoup
soup = BeautifulSoup(html, "html.parser")

print("\n🔍 Searching for listing containers...")

# Check common patterns
checks = {
    "data-cy result":      soup.find_all(attrs={"data-cy": True})[:5],
    "<article> tags":      soup.find_all("article")[:5],
    "nd-list__item":       soup.find_all(class_=lambda c: c and "nd-list__item" in c)[:5],
    "realEstate":          soup.find_all(class_=lambda c: c and "realEstate" in c)[:5],
    "listing":             soup.find_all(class_=lambda c: c and "listing" in c)[:5],
    "<li> with price €":   [t.find_parent("li") for t in soup.find_all(string=lambda s: s and "€" in str(s))][:5],
}

for V_name, V_tags in checks.items():
    V_valid = [t for t in V_tags if t is not None]
    if V_valid:
        print(f"\n  ✅  {V_name}: {len(V_valid)} found")
        print(f"     Tag: <{V_valid[0].name}> | classes: {V_valid[0].get('class','')[:3]}")
        if V_valid[0].get("data-cy"):
            print(f"     data-cy: {V_valid[0].get('data-cy')}")
    else:
        print(f"  ❌  {V_name}: 0 found")

# Count price mentions
prices = soup.find_all(string=lambda s: s and "€" in str(s) and any(c.isdigit() for c in str(s)))
print(f"\n💶 Price-like strings found: {len(prices)}")
if prices:
    for p in prices[:8]:
        print(f"   '{p.strip()}'")
