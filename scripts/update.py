#!/usr/bin/env python3
"""Refresh the BTC Analyst dashboard data snapshot.

Pulls public, keyless sources:
  - Coinbase exchange ticker (live BTC-USD price)
  - Coinbase daily candles (200-day moving average -> Mayer Multiple)
  - Binance public depth mirror (liquidity heatmap snapshot)
  - Yahoo Finance chart (IBIT quote)
  - FINRA public Reg SHO consolidated daily short-sale volume file (IBIT short volume)

Writes data/latest.json. Never prints secrets. Honest labeling:
  - IBIT short interest is curated (last published FINRA-based figure),
    not live: no public keyless live short-interest feed exists.
"""
import json, os, sys, time, datetime, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "latest.json")
SNAPSHOT = os.path.join(ROOT, "assets", "snapshot.js")
UA = {"User-Agent": "Mozilla/5.0 (compatible; Bitcoin-Analyst/1.0)",
      "Accept": "application/json"}

def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def fetch_ticker():
    txt = get("https://api.coinbase.com/v2/prices/BTC-USD/spot")
    d = json.loads(txt)
    return {"price": float(d["data"]["amount"]), "source": "Coinbase spot"}

def fetch_candles(limit=200):
    txt = get(f"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400&limit={limit}")
    rows = json.loads(txt)  # Coinbase returns most-recent-first
    rows = rows[:200]
    closes = [float(r[4]) for r in rows]
    ma200 = sum(closes) / len(closes) if closes else None
    return {"closes_count": len(closes), "ma200": ma200,
            "series": closes[:45],
            "last_candle": {"time": rows[0][0] if rows else None,
                            "close": closes[0] if closes else None} if rows else None}

def fetch_depth(limit=100):
    txt = get("https://data-api.binance.vision/api/v3/depth?symbol=BTCUSDT&limit=100")
    d = json.loads(txt)
    bids = [[float(p), float(q)] for p, q in d.get("bids", [])]
    asks = [[float(p), float(q)] for p, q in d.get("asks", [])]
    return {"lastUpdateId": d.get("lastUpdateId"),
            "bids": bids, "asks": asks,
            "source": "Binance public depth (data-api.binance.vision)"}

def fetch_ibit():
    txt = get("https://query1.finance.yahoo.com/v8/finance/chart/IBIT?range=1d&interval=15m")
    d = json.loads(txt)
    meta = d["chart"]["result"][0]["meta"]
    price = meta.get("regularMarketPrice")
    return {"price": float(price) if price is not None else None,
            "change_pct": meta.get("regularMarketChangePercent"),
            "day_high": meta.get("regularMarketDayHigh"),
            "day_low": meta.get("regularMarketDayLow"),
            "prev_close": meta.get("chartPreviousClose"),
            "fiftyTwoWeekHigh": meta.get("fiftyTwoWeekHigh"),
            "fiftyTwoWeekLow": meta.get("fiftyTwoWeekLow"),
            "time": meta.get("regularMarketTime"),
            "source": "Yahoo Finance (IBIT)"}

def fetch_finra_short_sale(symbol="IBIT", max_days_back=7):
    """Daily short-sale volume (Reg SHO) consolidated file from FINRA -- public, keyless.
    Walks back from today to find the most recent file that exists and contains the symbol."""
    today = datetime.date.today()
    for back in range(max_days_back):
        d = today - datetime.timedelta(days=back)
        if d.weekday() >= 5:
            continue  # skip weekends
        date_str = d.strftime("%Y%m%d")
        url = f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{date_str}.txt"
        try:
            txt = get(url, timeout=30)
        except Exception:
            continue  # file not posted yet / holiday -- keep walking back
        for line in txt.splitlines():
            parts = line.strip().split("|")
            if len(parts) >= 6 and parts[0] == date_str and parts[1].strip() == symbol:
                tv = float(parts[4])
                return {"date": d.isoformat(), "symbol": symbol,
                        "short_volume": float(parts[2]),
                        "short_exempt": float(parts[3]),
                        "total_volume": tv,
                        "short_pct": round(100.0 * float(parts[2]) / tv, 2) if tv else None,
                        "url": url,
                        "source": "FINRA Reg SHO consolidated daily short sale volume (public file)"}
        return None  # file exists but no IBIT row: nothing to report
    return None

# Curated, clearly dated: no public keyless live short-interest feed exists.
IBIT_SHORT = {
    "latest_reported": 79_445_403,
    "as_of": "Dec 15, 2026 settlement",
    "prev_reported": 51_303_332,
    "prev_as_of": "Nov 30, 2026 settlement",
    "change_pct": 54.85,
    "float_pct": 6.4,
    "source": "FINRA data via media reporting (Crypto Briefing / Finansinspektionen et al.); verify against official FINRA/exchange filings before relying.",
    "note": "Media-reported estimate; not a reconciled live feed.",
}

CYCLE = {
    "low": {"price": 43_021, "date": "Dec 5, 2026"},
    "top_reference": {"price": 124_000, "date": "Oct 2025",
                       "note": "Indicative peak prior to the 2026 drawdown; verify with exchange data before citing."},
    "halving_date": "Apr 2028 (estimated)",
    "next_peak_window": "Late 2029 (commonly cited, not confirmed)",
    "phase": "Drawdown / bottoming phase. Four-year cycle; low ~65% below the prior top.",
    "note": "Cycle position is a framework, not a forecast. No date is certain.",
}

def main():
    warnings = []
    data = {"updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "timezone_display": "America/New_York (ET)",
            "sources": {},
            "ibit_short": IBIT_SHORT,
            "cycle": CYCLE,
            "warnings": warnings}

    try:
        data["btc_price"] = fetch_ticker()
        data["sources"]["btc_price"] = "Coinbase exchange ticker"
    except Exception as e:
        warnings.append(f"BTC price fetch failed: {e}")
        data["btc_price"] = None

    try:
        candles = fetch_candles(200)
        data["btc_candles"] = candles
        data["sources"]["btc_ma200"] = "Coinbase daily candles (200-day close MA)"
        ma200 = candles.get("ma200")
        price = (data["btc_price"] or {}).get("price")
        data["mayer"] = None
        if price and ma200:
            data["mayer"] = {"value": round(price / ma200, 3),
                             "price": price,
                             "ma200": round(ma200, 2),
                             "band": "below 0.6 (oversold / accumulation zone)" if price/ma200 < 0.6 else
                                     "0.6-1.0 (fair value band)" if price/ma200 < 1.0 else
                                     "1.0-2.4 (bullish phase)" if price/ma200 < 2.4 else
                                     "above 2.4 (very elevated)",
                             "note": "Mayer Multiple = price / 200-day MA. Trace Mayer's simulations found optimal accumulation below 2.4."}
    except Exception as e:
        warnings.append(f"200-day MA fetch failed: {e}")
        data["btc_candles"] = None
        data["mayer"] = None

    try:
        data["depth"] = fetch_depth(100)
        data["sources"]["liquidity"] = "Binance public depth mirror (BTCUSDT)"
    except Exception as e:
        warnings.append(f"Liquidity depth fetch failed: {e}")
        data["depth"] = None

    try:
        data["ibit"] = fetch_ibit()
        data["sources"]["ibit"] = "Yahoo Finance"
    except Exception as e:
        warnings.append(f"IBIT fetch failed: {e}")
        data["ibit"] = None

    try:
        finra = fetch_finra_short_sale("IBIT")
        data["finra"] = finra
        if finra:
            data["sources"]["finra"] = "FINRA Reg SHO (public file)"
    except Exception as e:
        warnings.append(f"FINRA short-sale fetch failed: {e}")
        data["finra"] = None

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Wrote {OUT} ({os.path.getsize(OUT)} bytes)")
    os.makedirs(os.path.dirname(SNAPSHOT), exist_ok=True)
    with open(SNAPSHOT, "w", encoding="utf-8") as f:
        f.write("window.DATA = ")
        f.write(json.dumps(data))
        f.write(";\n")
    print(f"Wrote {SNAPSHOT} ({os.path.getsize(SNAPSHOT)} bytes)")
    if warnings:
        print("Warnings:")
        for w in warnings:
            print("  -", w)

if __name__ == "__main__":
    main()
