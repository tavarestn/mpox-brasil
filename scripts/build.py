"""Build every processed file and the JSON used by the interactive page.

    python scripts/fetch_who.py   # refresh WHO data (optional)
    python scripts/build.py
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mpox import analysis as A  # noqa: E402

PROC = ROOT / "data" / "processed"
WEB = ROOT / "docs" / "data"

SURGE_START, SURGE_END = date(2026, 9, 7), date(2026, 10, 26)
SCENARIO_START = date(2026, 12, 7)          # week of the latest onset-based figure (6-12 Dec)
FIVE_UF_SHARE_NOV30 = (695 + 622 + 285 + 91 + 87) / 2053   # SP+RJ+CE+MG+DF share of Brazil on 30/11
SCENARIO_WEEKS = 18
CARNIVAL_2027 = date(2027, 2, 9)


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> dict:
    ref = A.reference()
    series = A.weekly_who()
    snaps = A.snapshots()
    pop = {k: float(v) for k, v in ref["population"].items()}
    carnivals = {int(y): date.fromisoformat(d) for y, d in ref["carnival_tuesday"].items() if int(y) <= 2026}

    # 1. national weekly series
    weekly = [{"week": d.isoformat(), "cases": n} for d, n in series]
    write_csv(PROC / "brazil_weekly_who.csv", weekly)

    # 2. growth of the 2026 surge (WHO weekly, Sep-Oct)
    surge = A.doubling_time_weeks(series, SURGE_START, SURGE_END)

    # 3. Carnival effect
    carn = A.carnival_effect(series, carnivals)
    write_csv(PROC / "carnival_effect.csv", [
        {"year": y, **{k: round(v, 3) for k, v in r.items()}} for y, r in carn["by_year"].items()])

    # 4. official snapshots by place
    geos = ["BR", "SP", "RJ", "CE"]
    cumul = {g: A.cumulative_growth(snaps, g) for g in geos}

    # 5. rates per 100k (latest snapshot of each place)
    latest = {}
    for r in snaps:
        if r["metric"].startswith("confirmed") and r["level"] in ("state", "capital", "country"):
            if r["geo"] not in latest or r["date"] >= latest[r["geo"]]["date"]:
                latest[r["geo"]] = r
    rates = []
    for g, r in latest.items():
        if g in pop:
            rates.append({"geo": g, "level": r["level"], "date": r["date"], "cases": int(r["value"]),
                          "population": int(pop[g]), "per_100k": A.per_100k(r["value"], pop[g])})
    rates.sort(key=lambda x: -x["per_100k"])
    write_csv(PROC / "rates_per_100k.csv", rates)

    # 6. vaccine doses applied in 2026 per confirmed case (same date: 20-22/12)
    doses = ref["vaccine_doses_applied_2026"]
    vacc = []
    for uf in ("RJ", "SP", "CE"):
        cases = latest[uf]["value"]
        vacc.append({"uf": uf, "doses_2026": int(doses[uf]), "cases_2026": int(cases),
                     "doses_per_case": round(int(doses[uf]) / cases, 1),
                     "doses_per_100k": A.per_100k(int(doses[uf]), pop[uf])})
    write_csv(PROC / "vaccine_per_case.csv", vacc)

    # 7. onset-based trend in the five biggest states (MoH, 22/12)
    onset = [r for r in snaps if r["metric"] == "onset_week_cases"]
    onset.sort(key=lambda r: r["date"])
    weekly_factor = (onset[-1]["value"] / onset[0]["value"]) ** (1 / 2)   # two weeks apart
    r_onset = weekly_factor ** (A.SERIAL_INTERVAL_DAYS / 7)
    start_cases = round(onset[-1]["value"] / FIVE_UF_SHARE_NOV30)

    # 8. scenarios to Carnival 2027 and after
    scen = {}
    for name, R in (("queda", 0.8), ("plato", 1.0), ("repique", 1.2)):
        for mult in (1.0, 1.5):
            key = f"{name}_carnaval{mult:g}"
            rows = A.scenario(SCENARIO_START, start_cases, R, SCENARIO_WEEKS, CARNIVAL_2027, mult)
            scen[key] = {"R": R, "event_multiplier": mult, "rows": rows,
                         "total": round(sum(x["cases"] for x in rows))}

    deadlines = A.vaccination_deadlines(date(2027, 2, 5))   # Friday, first day of the festivities

    sp_regions = [{"region": k, "cases_2025": int(v),
                   "cases_2022_2025": int(ref["sp_city_region_cases_2022_2025"][k])}
                  for k, v in ref["sp_city_region_cases_2025"].items()]

    summary = {
        "generated": date.today().isoformat(),
        "who_last_week": series[-1][0].isoformat(),
        "latest": {g: {"date": r["date"], "cases": int(r["value"])} for g, r in latest.items()},
        "deaths_2026": 5, "hospitalizations_2026": 351,
        "profile": {k: float(v) for k, v in ref["profile_2026"].items()},
        "surge": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in surge.items()},
        "carnival": {k: v for k, v in carn.items() if k != "by_year"} | {
            "by_year": {str(y): {k: round(x, 3) for k, x in r.items()} for y, r in carn["by_year"].items()}},
        "onset": {"from": onset[0]["value"], "to": onset[-1]["value"],
                  "weekly_factor": round(weekly_factor, 3), "R_implied": round(r_onset, 2),
                  "national_start_estimate": start_cases},
        "rates": rates, "vaccine": vacc, "deadlines": deadlines,
        "doses": {k: int(v) for k, v in ref["vaccine_doses"].items()},
        "ve": {k: float(v) for k, v in ref["vaccine_effectiveness"].items()},
        "scenarios": {k: {"R": v["R"], "event_multiplier": v["event_multiplier"], "total": v["total"]}
                      for k, v in scen.items()},
        "serial_interval_days": A.SERIAL_INTERVAL_DAYS,
    }

    WEB.mkdir(parents=True, exist_ok=True)
    site = {"summary": summary, "weekly": weekly, "cumulative": cumul, "sp_regions": sp_regions,
            "scenarios": scen, "scenario_start": SCENARIO_START.isoformat(),
            "carnivals": {str(k): v.isoformat() for k, v in carnivals.items()} | {"2027": CARNIVAL_2027.isoformat()},
            "sources": sorted({(r["source"], r["url"]) for r in snaps})}
    (WEB / "site.json").write_text(json.dumps(site, ensure_ascii=False, indent=1), encoding="utf-8")
    (PROC / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


if __name__ == "__main__":
    s = main()
    print(json.dumps({k: s[k] for k in ("surge", "carnival", "onset", "deadlines")}, indent=1, ensure_ascii=False))
    print({k: v["total"] for k, v in s["scenarios"].items()})
    print(s["rates"])
    print(s["vaccine"])
