#!/usr/bin/env python3
# scraper/run_scraper.py
# FairRent — CLI Scraper Runner
# Usage: python scraper/run_scraper.py [--cities parma bologna] [--pages 3]
# Author: Simran Vishnoi | GitHub: Simran-2400

import argparse
import sys
from pathlib import Path

# Make sure project root is on path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper.immobiliare_scraper import scrape_all_cities, CITY_URLS
from scraper.cleaner import clean, save_clean, get_summary


def main():
    V_parser = argparse.ArgumentParser(
        description="FairRent — Scrape Immobiliare.it rental listings",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape just Parma (3 pages)
  python scraper/run_scraper.py --cities parma --pages 3

  # Scrape Parma + Bologna (5 pages each)
  python scraper/run_scraper.py --cities parma bologna --pages 5

  # Scrape ALL cities (default 3 pages each)
  python scraper/run_scraper.py --all
        """
    )

    V_parser.add_argument(
        "--cities", nargs="+",
        help="City names to scrape (case-insensitive). E.g. --cities parma bologna"
    )
    V_parser.add_argument(
        "--all", action="store_true",
        help="Scrape all Emilia-Romagna cities"
    )
    V_parser.add_argument(
        "--pages", type=int, default=3,
        help="Max pages per city (default: 3). Higher = more data but slower."
    )

    V_args = V_parser.parse_args()

    # ── Resolve city list ──────────────────────────────────────────────────────
    V_available = list(CITY_URLS.keys())

    if V_args.all:
        V_target = V_available
    elif V_args.cities:
        V_target = []
        for S_input in V_args.cities:
            # Case-insensitive match
            V_match = next(
                (c for c in V_available if c.lower() == S_input.lower()),
                None
            )
            if V_match:
                V_target.append(V_match)
            else:
                print(f"⚠️  Unknown city '{S_input}'. Available: {V_available}")
        if not V_target:
            print("❌ No valid cities specified. Exiting.")
            sys.exit(1)
    else:
        # Default: Parma only
        print("ℹ️  No city specified — defaulting to Parma only.")
        print("   Use --all for all cities or --cities <name> for specific ones.\n")
        V_target = ["Parma"]

    # ── Run ────────────────────────────────────────────────────────────────────
    print("=" * 60)
    print("  FairRent — Immobiliare.it Scraper")
    print(f"  Cities : {', '.join(V_target)}")
    print(f"  Pages  : up to {V_args.pages} per city")
    print("=" * 60)

    V_raw_df = scrape_all_cities(
        V_cities=V_target,
        V_max_pages=V_args.pages,
    )

    if V_raw_df.empty:
        print("\n⚠️  No data collected. Check your connection or try again later.")
        print("   Immobiliare.it may have blocked the requests.")
        sys.exit(1)

    # ── Clean ──────────────────────────────────────────────────────────────────
    print("\n🧹 Cleaning data...")
    V_clean_df = clean(V_raw_df)
    V_path     = save_clean(V_clean_df)

    # ── Summary ────────────────────────────────────────────────────────────────
    V_summary = get_summary(V_clean_df)
    print("\n📊 Summary:")
    print(f"   Total listings : {V_summary['total_listings']}")
    print(f"   Cities covered : {V_summary['cities_covered']}")
    print(f"   Avg price      : €{V_summary['price_mean']:.0f}/month")
    print(f"   Median price   : €{V_summary['price_median']:.0f}/month")
    print(f"   Avg size       : {V_summary['avg_size_sqm']} m²")
    if V_summary["pct_furnished"]:
        print(f"   Furnished      : {V_summary['pct_furnished']}%")
    print(f"\n✅ Clean data saved → {V_path}")
    print("   Ready for Phase 3 — ML model training!")


if __name__ == "__main__":
    main()
