"""Render a review-only email campaign from public RolesAhead job-feed data.

No provider API calls, contacts, campaign creation, mail or scheduling.
"""
import argparse
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from newsletter_service import CATEGORIES, MARKETS, digest_html, digest_jobs, valid_https_origin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-origin", required=True, help="HTTPS origin of the RolesAhead board")
    parser.add_argument("--feed-file", type=Path, help="Use a downloaded public board feed instead of fetching it")
    parser.add_argument("--category", choices=CATEGORIES, default=CATEGORIES[0])
    parser.add_argument("--market", choices=MARKETS, default=MARKETS[0])
    parser.add_argument("--out", type=Path, required=True, help="Review-only HTML destination")
    args = parser.parse_args()
    origin = args.site_origin.rstrip("/")
    if not valid_https_origin(origin):
        parser.error("site-origin must be an HTTPS origin")
    if args.feed_file:
        raw = args.feed_file.read_bytes()
    else:
        url = origin + "/api/jobs?view=cards"
        with urlopen(Request(url, headers={"Accept": "application/json", "User-Agent": "VeylaneDigest/1.0"}), timeout=25) as res:
            raw = res.read(20_000_001)
    if len(raw) > 20_000_000:
        parser.error("Feed is larger than the 20 MB review limit.")
    feed = json.loads(raw)
    now = time.time()
    jobs = digest_jobs(feed, now, args.category, args.market)
    if not jobs:
        print("No fresh jobs; no campaign draft generated or sent.")
        return
    args.out.write_text(digest_html(feed, origin, now=now, category=args.category, market=args.market), encoding="utf-8")
    print(f"Review-only digest: {len(jobs)} actual jobs. No email sent.")


if __name__ == "__main__":
    main()
