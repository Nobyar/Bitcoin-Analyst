# 🐴 BTC Analyst — Bitcoin Market Dashboard

A single-page, self-hosted BTC dashboard that refreshes its data on a schedule and can optionally be served from GitHub Pages.

## What it shows

- **BTC spot price** (Coinbase v2 spot) with a 200-candle rolling series
- **Mayer Multiple** — price / 200-day MA (fair value band 0.6–1.0; accumulation below ~2.4)
- **IBIT price** (Yahoo Finance)
- **IBIT short interest** — curated, clearly dated (media-reported; not a live feed — no keyless live short-interest source exists)
- **IBIT short volume (FINRA)** — from the public FINRA Reg SHO consolidated daily short-sale volume file (real, public, keyless)
- **Liquidity heatmap** — Binance public depth mirror (BTCUSDT, top 100 levels per side)
- **Four-year cycle position** — relative to the ~Dec 2026 low and the ~April 2028 halving

## Run locally

```bash
# refresh the data
python3 scripts/update.py

# serve and open
python3 -m http.server 8137
# then open http://127.0.0.1:8137/
```

Or double-click `BTC-Analyst.bat` (Windows) / `BTC-Analyst.sh` (Linux/macOS) — it starts the server and opens the browser. A desktop shortcut named **BTC Analyst** can be created pointing at the same file.

## Daily refresh (GitHub Actions)

`.github/workflows/refresh.yml` runs `scripts/update.py` daily at 12:00 UTC (~7 AM ET), then commits and pushes `data/latest.json` and `assets/snapshot.js`. Enable GitHub Pages (Settings → Pages → Deploy from branch → `main` / root) to publish the dashboard at `https://<owner>.github.io/Bitcoin-Analyst/`.

## Data sources (public, keyless)

| Feed | Source |
|------|--------|
| BTC price | Coinbase v2 spot |
| 200-day MA / Mayer Multiple | Coinbase daily candles (limit 200) |
| Liquidity depth | Binance public depth mirror |
| IBIT price | Yahoo Finance chart |
| IBIT short volume | FINRA Reg SHO consolidated daily short sale volume (public file) |
| IBIT short interest | Curated, media-reported (no keyless live source exists) |

## Honesty notes

- The four-year cycle view is a framework, not a forecast. Actual top/bottom dates are analyst estimates, not certainties.
- The Mayer Multiple is a mechanical metric; it is not a buy/sell signal.
- IBIT short interest here is a dated, media-reported figure, not a realtime position.
- **Nothing here is personalized financial advice.**
