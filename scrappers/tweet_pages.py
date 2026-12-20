"""Shared page reader for the two CSV collectors."""
import os

import requests


def pages(path, params, legacy_key, max_pages):
    if os.getenv("TWEET_SCRAPER_PROVIDER") == "blipbird":
        key = os.getenv("BLIPBIRD_API_KEY", "").strip()
        if not key:
            raise ValueError("Set BLIPBIRD_API_KEY before collecting")
        # A paid run reads one page unless the operator explicitly raises the limit.
        limit = int(os.getenv("BLIPBIRD_MAX_PAGES", "1"))
        if not 1 <= limit <= max_pages:
            raise ValueError(f"BLIPBIRD_MAX_PAGES must be between 1 and {max_pages}")
        origin = "https://api.blipbird.com"
    else:
        key = legacy_key
        limit = max_pages
        origin = "https://api.twitterapi.io"

    params = dict(params)
    seen = set()
    for _ in range(limit):
        response = requests.get(
            origin + path, headers={"X-API-Key": key}, params=params.copy(),
            timeout=30, allow_redirects=False,
        )
        if response.status_code != 200:
            raise RuntimeError(f"Request failed: HTTP {response.status_code}")
        data = response.json()
        tweets = data.get("tweets")
        if data.get("status") == "error" or not isinstance(tweets, list):
            raise ValueError("Invalid tweet response")
        if not tweets:
            return
        yield tweets
        cursor = data.get("next_cursor")
        if not data.get("has_next_page", True) or not cursor or cursor in seen:
            return
        seen.add(cursor)
        params["cursor"] = cursor
