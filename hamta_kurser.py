"""Börshajen: hämtar kurser från Yahoo Finance och sparar dem i data/kurser.json.

Körs av GitHub Actions. Läser tickers från tickers.txt (en per rad, # = kommentar).
Gissar aldrig: en ticker som inte går att hämta får "ok": false och ett felmeddelande.
"""
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range=3mo&interval=1d"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}


def las_tickers(fil="tickers.txt"):
    tickers = []
    with open(fil, encoding="utf-8") as f:
        for rad in f:
            rad = rad.split("#", 1)[0].strip()
            if rad and rad not in tickers:
                tickers.append(rad)
    return tickers


def hamta(ticker):
    url = URL.format(urllib.parse.quote(ticker, safe=""))
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as svar:
        return json.loads(svar.read().decode("utf-8"))


def tolka(data):
    res = data["chart"]["result"][0]
    meta = res["meta"]
    pris = meta.get("regularMarketPrice")
    if pris is None:
        raise ValueError("regularMarketPrice saknas")
    regular = meta.get("currentTradingPeriod", {}).get("regular", {})
    return {
        "ok": True,
        "pris": pris,
        "tid_unix": meta.get("regularMarketTime"),
        "valuta": meta.get("currency"),
        "borstid_zon": meta.get("exchangeTimezoneName"),
        "period_start": regular.get("start"),
        "period_slut": regular.get("end"),
        "namn": meta.get("longName") or meta.get("shortName"),
        # Rådata så att Börshajen själv kan räkna 50-dagars medelvärde
        "dagar_unix": res.get("timestamp", []),
        "stangning": res.get("indicators", {}).get("quote", [{}])[0].get("close", []),
    }


def main():
    tickers = las_tickers()
    start = datetime.now(timezone.utc)
    kurser = {}
    for t in tickers:
        senaste_fel = None
        for forsok in range(3):
            try:
                kurser[t] = tolka(hamta(t))
                senaste_fel = None
                break
            except Exception as e:  # noqa: BLE001 - felet sparas, inget gissas
                senaste_fel = f"{type(e).__name__}: {e}"
                time.sleep(2 + forsok * 3)
        if senaste_fel:
            kurser[t] = {"ok": False, "fel": senaste_fel}
        time.sleep(0.5)

    klar = datetime.now(timezone.utc)
    ut = {
        "kalla": "Yahoo Finance v8 chart API (range=3mo, interval=1d)",
        "hamtad_start_utc": start.isoformat(timespec="seconds"),
        "hamtad_klar_utc": klar.isoformat(timespec="seconds"),
        "hamtad_klar_unix": int(klar.timestamp()),
        "antal_ok": sum(1 for v in kurser.values() if v["ok"]),
        "antal_fel": sum(1 for v in kurser.values() if not v["ok"]),
        "kurser": kurser,
    }
    os.makedirs("data", exist_ok=True)
    tmp = "data/kurser.json.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(ut, f, ensure_ascii=False, indent=1)
    os.replace(tmp, "data/kurser.json")
    print(f"Klart: {ut['antal_ok']} ok, {ut['antal_fel']} fel")
    for t, v in kurser.items():
        if not v["ok"]:
            print(f"  FEL {t}: {v['fel']}")


if __name__ == "__main__":
    main()
