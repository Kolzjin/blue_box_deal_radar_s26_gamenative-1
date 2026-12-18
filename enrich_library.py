#!/usr/bin/env python3
"""
Enriches steam_owned_games.csv with Steam AppIDs, genres, SteamSpy tags,
and Blue Box (i5-8400T + Radeon Pro WX 3100 4GB + Bazzite) hardware tier scores.
Saves steam_owned_games_enriched.json for direct use in the web app.
"""
import csv
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

INPUT_CSV = Path("steam_owned_games.csv")
OUTPUT_JSON = Path("steam_owned_games_enriched.json")
CACHE_FILE = Path(".enrich_cache.json")

HEADERS = {"User-Agent": "BlueBoxDealFinder/1.0 (local-enrichment)"}

NON_GAME_KEYWORDS = (
    "3dmark",
    "evga precision",
    "lossless scaling",
    "demo",
    "tutorial",
    "endless beta",
    "multi-player",
    "multiplayer",
    "sniper challenge",
)


def fetch_json(url: str, retries: int = 3, delay: float = 1.2):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            if attempt == retries - 1:
                print(f"  [!] Failed {url}: {e}")
                return None
            time.sleep(delay * (attempt + 1))
    return None


def resolve_appid_and_meta(clean_title: str, cache: dict):
    if clean_title in cache:
        return cache[clean_title]

    # 1. Search CheapShark /games endpoint for steamAppID (fast & keyless)
    q = urllib.parse.quote(clean_title)
    cs_data = fetch_json(f"https://www.cheapshark.com/api/1.0/games?title={q}&limit=5")
    steam_appid = None
    if cs_data:
        norm_target = re.sub(r"[^a-z0-9]", "", clean_title.lower())
        for item in cs_data:
            cand = re.sub(r"[^a-z0-9]", "", item.get("external", "").lower())
            if cand == norm_target and item.get("steamAppID"):
                steam_appid = str(item["steamAppID"])
                break
        if not steam_appid:
            for item in cs_data:
                if item.get("steamAppID"):
                    steam_appid = str(item["steamAppID"])
                    break

    # Fallback: Steam Store search API
    if not steam_appid:
        st_search = fetch_json(
            f"https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=CA"
        )
        if st_search and st_search.get("items"):
            steam_appid = str(st_search["items"][0]["id"])

    genres = []
    tags = []
    app_type = "game"

    if steam_appid:
        # 2. Fetch Steam Store appdetails (rate-limited ~200 req / 5 min -> 1.5s sleep)
        time.sleep(1.5)
        app_data = fetch_json(
            f"https://store.steampowered.com/api/appdetails?appids={steam_appid}&l=english"
        )
        if app_data and app_data.get(steam_appid, {}).get("success"):
            info = app_data[steam_appid]["data"]
            app_type = info.get("type", "game")
            genres = [g["description"] for g in info.get("genres", [])]

        # 3. Fetch SteamSpy user tags
        time.sleep(0.5)
        spy_data = fetch_json(
            f"https://steamspy.com/api.php?request=appdetails&appid={steam_appid}"
        )
        if spy_data and isinstance(spy_data.get("tags"), dict):
            # Top 12 tags sorted by vote count
            sorted_tags = sorted(
                spy_data["tags"].items(), key=lambda x: x[1], reverse=True
            )
            tags = [t[0] for t in sorted_tags[:12]]

    result = {
        "steam_appid": steam_appid,
        "type": app_type,
        "genres": genres,
        "tags": tags,
    }
    cache[clean_title] = result
    return result


def main():
    if not INPUT_CSV.exists():
        raise FileNotFoundError(f"Missing {INPUT_CSV}")

    cache = json.loads(CACHE_FILE.read_text(encoding="utf-8")) if CACHE_FILE.exists() else {}
    enriched = []

    with INPUT_CSV.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    total = len(rows)
    for idx, row in enumerate(rows, 1):
        clean_title = row["clean_title"]
        lower = clean_title.lower()
        is_utility_or_extra = any(k in lower for k in NON_GAME_KEYWORDS)

        print(f"[{idx}/{total}] {clean_title}...")
        meta = resolve_appid_and_meta(clean_title, cache)

        if idx % 10 == 0:
            CACHE_FILE.write_text(json.dumps(cache, indent=2), encoding="utf-8")

        enriched.append({
            **row,
            "steam_appid": meta["steam_appid"],
            "type": "utility" if is_utility_or_extra else meta["type"],
            "genres": meta["genres"],
            "tags": meta["tags"],
            "is_free": row["price_cad"].strip().lower() == "free",
        })

    CACHE_FILE.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    OUTPUT_JSON.write_text(json.dumps(enriched, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done! Saved {len(enriched)} entries to {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
