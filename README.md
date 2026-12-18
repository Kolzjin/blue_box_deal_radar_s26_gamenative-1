# Blue Box Deal Radar

Static web app + local Python enricher that cross-references your Steam library (`steam_owned_games.csv`) against live **CheapShark** deals, weighted toward **Indie titles** and games tailored to **The Blue Box** (`i5-8400T` + `AMD Radeon Pro WX 3100 4GB` on `Bazzite`).

## Files
1. **`index.html`** — Zero-dependency static web app. Works locally or deployed directly to Netlify.
   - Auto-loads `./steam_owned_games_enriched.json` or `./steam_owned_games.csv` if placed in the same folder, or lets you pick either file via the file input.
   - Queries CheapShark's public CORS-enabled `/api/1.0/deals` endpoint directly in the browser.
   - Filters out all 326 owned titles, boosts Indie/AA price tiers, and classifies deals into **Tier 1 (Native 60–120 FPS)**, **Tier 2 (Tunable 1080p / Gamescope FSR)**, and **Tier 3 (Heavy 4GB VRAM / UE5)** so heavy AAA ports don't clutter your results.
2. **`enrich_library.py`** — Optional local script using Python's standard library (`urllib`, `csv`, `json`).
   - Resolves `steam_appid`, Steam genres, and top 12 SteamSpy tags for your 326 titles with checkpoint caching (`.enrich_cache.json`).
   - Outputs `steam_owned_games_enriched.json`, which dynamically tunes the web app's taste profile weights from your actual tag distribution.

## Quick Start
```bash
# Option A: Use immediately with steam_owned_games.csv
python3 -m http.server 8080
# Open http://localhost:8080 and click "Scan CheapShark Deals"

# Option B: Enrich your library with AppIDs & SteamSpy tags first
python3 enrich_library.py
```
