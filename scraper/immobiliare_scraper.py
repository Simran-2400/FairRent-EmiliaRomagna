# scraper/immobiliare_scraper.py
# FairRent — Immobiliare.it Scraper
# Fetches rental listings for Emilia-Romagna cities
# Author: Simran Vishnoi | GitHub: Simran-2400

import time
import random
import requests
import pandas as pd
from datetime import datetime
from pathlib import Path

from scraper.parser import parse_search_page, get_next_page_url

# ── Config ─────────────────────────────────────────────────────────────────────

# Search URLs per city — affitti = rentals, appartamento = apartment
CITY_URLS = {
    "Parma":         "https://www.immobiliare.it/affitti/appartamento/parma/",
    "Bologna":       "https://www.immobiliare.it/affitti/appartamento/bologna/",
    "Modena":        "https://www.immobiliare.it/affitti/appartamento/modena/",
    "Reggio Emilia": "https://www.immobiliare.it/affitti/appartamento/reggio-emilia/",
    "Piacenza":      "https://www.immobiliare.it/affitti/appartamento/piacenza/",
    "Ferrara":       "https://www.immobiliare.it/affitti/appartamento/ferrara/",
    "Ravenna":       "https://www.immobiliare.it/affitti/appartamento/ravenna/",
}

# Rotating User-Agent pool — mimics real browsers
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:124.0) Gecko/20100101 Firefox/124.0",
]

DATA_DIR = Path(__file__).parent.parent / "data"
RAW_DIR  = DATA_DIR / "raw"


# ── Request helper ─────────────────────────────────────────────────────────────

def _get_headers() -> dict:
    """Return a randomised header set to reduce bot detection."""
    return {
        "User-Agent":      random.choice(USER_AGENTS),
        "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection":      "keep-alive",
        "Referer":         "https://www.immobiliare.it/",
        "DNT":             "1",
    }


def _polite_sleep(V_min: float = 2.0, V_max: float = 4.5):
    """Random delay between requests — polite scraping."""
    time.sleep(random.uniform(V_min, V_max))


def fetch_page(S_url: str, V_timeout: int = 15) -> str | None:
    """
    Fetch a single page. Returns HTML string or None on failure.
    Handles: timeouts, 403 blocks, connection errors.
    """
    try:
        V_resp = requests.get(S_url, headers=_get_headers(), timeout=V_timeout)

        if V_resp.status_code == 200:
            return V_resp.text
        elif V_resp.status_code == 403:
            print(f"    ⛔ 403 Blocked — {S_url}")
            return None
        elif V_resp.status_code == 429:
            print(f"    ⏳ 429 Rate limited — waiting 30s...")
            time.sleep(30)
            return None
        else:
            print(f"    ⚠️  HTTP {V_resp.status_code} — {S_url}")
            return None

    except requests.exceptions.Timeout:
        print(f"    ⏱ Timeout — {S_url}")
        return None
    except requests.exceptions.ConnectionError:
        print(f"    🔌 Connection error — {S_url}")
        return None
    except Exception as V_e:
        print(f"    ❌ Unexpected error — {V_e}")
        return None


# ── City scraper ───────────────────────────────────────────────────────────────

def scrape_city(
    S_city: str,
    V_max_pages: int = 5,
    V_log_fn=None,
) -> pd.DataFrame:
    """
    Scrape rental listings for one city.
    Returns DataFrame of all collected listings.

    Args:
        S_city:      City name (must match CITY_URLS key)
        V_max_pages: Max pages to scrape (3–5 recommended for polite scraping)
        V_log_fn:    Optional callback fn(str) for progress messages (used by Streamlit)
    """
    def _log(S_msg: str):
        if V_log_fn:
            V_log_fn(S_msg)
        else:
            print(S_msg)

    V_base_url = CITY_URLS.get(S_city)
    if not V_base_url:
        _log(f"❌ Unknown city: {S_city}")
        return pd.DataFrame()

    _log(f"\n🏙️  Scraping {S_city}...")
    V_all_listings = []
    V_current_url  = V_base_url
    V_page_num     = 1

    while V_current_url and V_page_num <= V_max_pages:
        _log(f"  📄 Page {V_page_num} — {V_current_url}")

        V_html = fetch_page(V_current_url)
        if not V_html:
            _log(f"  ⚠️  Failed to fetch page {V_page_num} — stopping city")
            break

        V_listings = parse_search_page(V_html, S_city)
        _log(f"  ✅ Found {len(V_listings)} listings on page {V_page_num}")
        V_all_listings.extend(V_listings)

        # Save after every page — so partial data isn't lost on a block
        if V_all_listings:
            _save_partial(S_city, V_all_listings, V_page_num)

        # Get next page URL
        V_next = get_next_page_url(V_html)
        if V_next and V_next != V_current_url:
            V_current_url = V_next
            V_page_num   += 1
            _polite_sleep()
        else:
            break

    _log(f"  🏁 {S_city} done — {len(V_all_listings)} total listings")
    return pd.DataFrame(V_all_listings)


# ── Save helpers ───────────────────────────────────────────────────────────────

def _save_partial(S_city: str, V_listings: list, V_page: int):
    """Save in-progress data so we don't lose it if scraper gets blocked."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    V_path = RAW_DIR / f"{S_city.lower().replace(' ', '_')}_partial.csv"
    pd.DataFrame(V_listings).to_csv(V_path, index=False)


def save_city_data(S_city: str, V_df: pd.DataFrame) -> Path:
    """Save final city DataFrame to timestamped CSV."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    V_ts   = datetime.now().strftime("%Y%m%d_%H%M")
    V_path = RAW_DIR / f"{S_city.lower().replace(' ', '_')}_{V_ts}.csv"
    V_df.to_csv(V_path, index=False)
    return V_path


# ── Full Emilia-Romagna run ────────────────────────────────────────────────────

def scrape_all_cities(
    V_cities: list[str] | None = None,
    V_max_pages: int = 3,
    V_log_fn=None,
) -> pd.DataFrame:
    """
    Scrape all (or selected) cities and return merged DataFrame.
    Saves individual city CSVs + combined master CSV.
    """
    def _log(S_msg):
        if V_log_fn:
            V_log_fn(S_msg)
        else:
            print(S_msg)

    V_target_cities = V_cities or list(CITY_URLS.keys())
    V_all_dfs = []

    for S_city in V_target_cities:
        V_df = scrape_city(S_city, V_max_pages=V_max_pages, V_log_fn=V_log_fn)
        if not V_df.empty:
            V_df["scraped_at"] = datetime.now().isoformat()
            V_path = save_city_data(S_city, V_df)
            _log(f"  💾 Saved → {V_path.name}")
            V_all_dfs.append(V_df)

        # Longer pause between cities
        if S_city != V_target_cities[-1]:
            _log("  ⏸  Pausing 8–12s between cities...")
            time.sleep(random.uniform(8, 12))

    if V_all_dfs:
        V_master = pd.concat(V_all_dfs, ignore_index=True)
        V_master_path = DATA_DIR / "cleaned" / "master_listings.csv"
        V_master_path.parent.mkdir(parents=True, exist_ok=True)
        V_master.to_csv(V_master_path, index=False)
        _log(f"\n✅ Master CSV saved → {V_master_path}")
        _log(f"   Total listings: {len(V_master)}")
        return V_master

    _log("⚠️  No data collected.")
    return pd.DataFrame()
