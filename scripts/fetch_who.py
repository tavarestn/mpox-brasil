"""Download WHO validated mpox data (xMart public API) and keep Brazil.

    python scripts/fetch_who.py

Writes data/raw/who_mpox_brazil_daily.csv. WHO dates are reporting dates,
validated by WHO, and lag the Brazilian bulletins by several weeks.
"""
from __future__ import annotations

import csv
import io
import time
import urllib.request
from pathlib import Path

URL = "https://xmart-api-public.who.int/MPX/V_MPX_VALIDATED_DAILY?$format=csv"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "who_mpox_brazil_daily.csv"
KEEP = ["DATE", "ISO3", "TOTAL_CONF_CASES", "TOTAL_PROB_CASES", "TOTAL_CONF_DEATHS",
        "NEW_CONF_CASES", "NEW_PROB_CASES", "NEW_CONF_DEATHS"]


def get(url: str, tries: int = 4) -> str:
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read().decode("utf-8")
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))
    return ""


def main() -> None:
    rows = list(csv.DictReader(io.StringIO(get(URL))))
    br = sorted((r for r in rows if r["ISO3"] == "BRA"), key=lambda r: r["DATE"])
    if len(br) < 100:
        raise SystemExit(f"Too few Brazil rows from WHO ({len(br)}); not overwriting.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=KEEP)
        w.writeheader()
        for r in br:
            w.writerow({k: r.get(k, "") for k in KEEP})
    print(f"{len(br)} rows, last date {br[-1]['DATE']} -> {OUT}")


if __name__ == "__main__":
    main()
