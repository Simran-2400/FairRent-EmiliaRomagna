# scraper/playwright_scraper.py
# FairRent — Playwright Headless Browser Scraper
# Bypasses Immobiliare.it 403 blocks by rendering like a real browser
# Author: Simran Vishnoi | GitHub: Simran-2400

import time
import random
import pandas as pd
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

from scraper.parser import parse_search_page, get_next_page_url
from scraper.cleaner import clean, save_clean, get_summary

# ── Config ─────────────────────────────────────────────────────────────────────
CITY_URLS = {
    "Parma":         "https://www.immobiliare.it/affitti/appartamento/parma/",
    "Bologna":       "https://www.immobiliare.it/affitti/appartamento/bologna/",
    "Modena":        "https://www.immobiliare.it/affitti/appartamento/modena/",
    "Reggio Emilia": "https://www.immobiliare.it/affitti/appartamento/reggio-emilia/",
    "Piacenza":      "https://www.immobiliare.it/affitti/appartamento/piacenza/",
    "Ferrara":       "https://www.immobiliare.it/affitti/appartamento/ferrara/",
    "Ravenna":       "https://www.immobiliare.it/affitti/appartamento/ravenna/",
}

DATA_DIR = Path(__file__).parent.parent / "data"
RAW_DIR  = DATA_DIR / "raw"


def _random_delay(V_min=2.0, V_max=5.0):
    time.sleep(random.uniform(V_min, V_max))


# ── Single city scraper ────────────────────────────────────────────────────────

def scrape_city_playwright(
    S_city: str,
    V_page,          # Playwright page object
    V_max_pages: int = 5,
    V_log_fn=None,
) -> list[dict]:
    """Scrape one city using an existing Playwright page."""

    def _log(S_msg):
        print(S_msg)
        if V_log_fn:
            V_log_fn(S_msg)

    V_base_url = CITY_URLS.get(S_city)
    if not V_base_url:
        _log(f"❌ Unknown city: {S_city}")
        return []

    V_all      = []
    V_url      = V_base_url
    V_page_num = 1

    while V_url and V_page_num <= V_max_pages:
        _log(f"  📄 Page {V_page_num} — {V_url}")
        try:
            V_page.goto(V_url, wait_until="domcontentloaded", timeout=30000)

            # Wait for listing cards to appear
            try:
                V_page.wait_for_selector(
                    '[data-cy*="result"], article, [class*="listing"], [class*="nd-list"]',
                    timeout=12000
                )
            except PlaywrightTimeout:
                _log(f"  ⚠️  Listings did not load on page {V_page_num}")

            # Accept cookie banner if present
            try:
                V_page.click("button:has-text('Accetta')", timeout=3000)
                _random_delay(0.5, 1.2)
            except Exception:
                pass

            # Scroll down to trigger lazy-loading
            V_page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            _random_delay(1.0, 2.0)
            V_page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            _random_delay(1.0, 1.5)

            V_html     = V_page.content()
            V_listings = parse_search_page(V_html, S_city)
            _log(f"  ✅ Found {len(V_listings)} listings")

            V_all.extend(V_listings)

            # Save partial progress
            if V_all:
                RAW_DIR.mkdir(parents=True, exist_ok=True)
                V_path = RAW_DIR / f"{S_city.lower().replace(' ','_')}_partial.csv"
                pd.DataFrame(V_all).to_csv(V_path, index=False)

            # Next page
            V_next = get_next_page_url(V_html)
            if V_next and V_next != V_url:
                V_url       = V_next
                V_page_num += 1
                _random_delay(2.5, 5.0)
            else:
                break

        except PlaywrightTimeout:
            _log(f"  ⏱ Timeout on page {V_page_num} — stopping city")
            break
        except Exception as V_e:
            _log(f"  ❌ Error: {V_e}")
            break

    _log(f"  🏁 {S_city}: {len(V_all)} total listings")
    return V_all


# ── Full run ───────────────────────────────────────────────────────────────────

def run(
    V_cities: list[str] | None = None,
    V_max_pages: int = 3,
    V_headless: bool = True,
    V_log_fn=None,
) -> pd.DataFrame:
    """
    Main entry point. Launches Playwright, scrapes all cities, cleans + saves data.

    Args:
        V_cities:    List of city names. None = all cities.
        V_max_pages: Max pages per city.
        V_headless:  True = invisible browser. False = shows browser window (for debugging).
        V_log_fn:    Optional log callback for Streamlit.
    """

    def _log(S_msg):
        print(S_msg)
        if V_log_fn:
            V_log_fn(S_msg)

    V_target = V_cities or list(CITY_URLS.keys())
    V_all_dfs = []

    with sync_playwright() as V_pw:
        V_browser = V_pw.chromium.launch(
            headless=V_headless,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ]
        )

        # ── Browser context — mimic real Chrome on macOS ──────────────────────
        V_ctx = V_browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1440, "height": 900},
            locale="it-IT",
            timezone_id="Europe/Rome",
            extra_http_headers={
                "Accept-Language": "it-IT,it;q=0.9,en-US;q=0.8",
                "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            }
        )

        # Hide webdriver flag (reduces bot detection)
        V_ctx.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1,2,3] });
        """)

        V_page = V_ctx.new_page()

        # ── Warm-up visit to homepage ─────────────────────────────────────────
        _log("🌐 Warming up browser on Immobiliare.it homepage...")
        try:
            V_page.goto("https://www.immobiliare.it/", wait_until="domcontentloaded", timeout=20000)
            try:
                V_page.click("button:has-text('Accetta')", timeout=4000)
            except Exception:
                pass
            _random_delay(2.0, 4.0)
        except Exception:
            pass

        # ── Scrape each city ──────────────────────────────────────────────────
        for S_city in V_target:
            V_listings = scrape_city_playwright(
                S_city, V_page, V_max_pages=V_max_pages, V_log_fn=V_log_fn
            )
            if V_listings:
                V_df = pd.DataFrame(V_listings)
                V_df["scraped_at"] = datetime.now().isoformat()

                # Save raw city file
                RAW_DIR.mkdir(parents=True, exist_ok=True)
                V_ts   = datetime.now().strftime("%Y%m%d_%H%M")
                V_path = RAW_DIR / f"{S_city.lower().replace(' ','_')}_{V_ts}.csv"
                V_df.to_csv(V_path, index=False)
                _log(f"  💾 Raw saved → {V_path.name}")
                V_all_dfs.append(V_df)

            # Pause between cities
            if S_city != V_target[-1]:
                _log("  ⏸  Pausing between cities...")
                _random_delay(6, 10)

        V_browser.close()

    # ── Clean & save master ───────────────────────────────────────────────────
    if V_all_dfs:
        V_raw    = pd.concat(V_all_dfs, ignore_index=True)
        V_clean  = clean(V_raw)
        V_path   = save_clean(V_clean)
        V_summary = get_summary(V_clean)

        _log(f"\n✅ Done!")
        _log(f"   Total listings : {V_summary['total_listings']}")
        _log(f"   Avg price      : €{V_summary['price_mean']:.0f}/month")
        _log(f"   Clean CSV      : {V_path}")
        return V_clean

    _log("⚠️  No data collected.")
    return pd.DataFrame()


# ── CLI entry point ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse, sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    V_p = argparse.ArgumentParser(description="FairRent Playwright Scraper")
    V_p.add_argument("--cities", nargs="+", default=["Parma"])
    V_p.add_argument("--pages",  type=int,  default=3)
    V_p.add_argument("--show-browser", action="store_true",
                     help="Show browser window (useful for debugging)")
    V_args = V_p.parse_args()

    V_city_list = [c.title() for c in V_args.cities]
    print(f"Cities: {V_city_list} | Pages: {V_args.pages}")

    run(
        V_cities=V_city_list,
        V_max_pages=V_args.pages,
        V_headless=not V_args.show_browser,
    )
