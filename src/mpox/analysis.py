"""Analysis functions: weekly series, growth, Carnival effect, scenarios, rates.

Everything here uses only the standard library and numpy, so the results are
easy to audit. Each function documents its assumptions.
"""
from __future__ import annotations

import csv
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "who_mpox_brazil_daily.csv"
SNAP = ROOT / "data" / "sources" / "official_snapshots.csv"
REF = ROOT / "data" / "sources" / "reference.csv"

# Serial interval of mpox (clade IIb, 2022): about 8.5 days (Madewell et al., 2023).
SERIAL_INTERVAL_DAYS = 8.5


# ---------------------------------------------------------------- loading

def weekly_who(path: Path = RAW) -> list[tuple[date, int]]:
    """WHO weekly series for Brazil: (Monday of the week, confirmed + probable)."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            n = int(float(r["NEW_CONF_CASES"] or 0)) + int(float(r["NEW_PROB_CASES"] or 0))
            out.append((date.fromisoformat(r["DATE"]), n))
    return sorted(out)


def snapshots(path: Path = SNAP) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["value"] = float(r["value"])
    return rows


def reference(path: Path = REF) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out.setdefault(r["table"], {})[r["key"]] = r["value"]
    return out


# ---------------------------------------------------------------- growth

def doubling_time_weeks(series: list[tuple[date, int]], start: date, end: date) -> dict:
    """Log-linear fit of weekly cases between two dates (inclusive).

    Returns weekly growth rate, doubling time in weeks and the implied
    reproduction number R = exp(r * SI) for a serial interval SI (in weeks).
    """
    pts = [(d, n) for d, n in series if start <= d <= end and n > 0]
    if len(pts) < 3:
        raise ValueError("need at least 3 weeks with cases")
    x = np.array([(d - pts[0][0]).days / 7 for d, _ in pts])
    y = np.log([n for _, n in pts])
    slope, intercept = np.polyfit(x, y, 1)
    r_week = float(slope)
    si_weeks = SERIAL_INTERVAL_DAYS / 7
    return {
        "weeks": len(pts),
        "growth_per_week": math.exp(r_week) - 1,
        "doubling_weeks": math.log(2) / r_week if r_week > 0 else None,
        "R_implied": math.exp(r_week * si_weeks),
    }


def cumulative_growth(rows: list[dict], geo: str, metric_prefix: str = "confirmed") -> list[dict]:
    """Cumulative official counts for one place, with average new cases per day between snapshots."""
    pts = sorted((r for r in rows if r["geo"] == geo and r["metric"].startswith(metric_prefix)),
                 key=lambda r: r["date"])
    out = []
    for i, r in enumerate(pts):
        item = {"date": r["date"], "value": int(r["value"]), "per_day": None}
        if i:
            days = (date.fromisoformat(r["date"]) - date.fromisoformat(pts[i - 1]["date"])).days
            if days > 0:
                item["per_day"] = round((r["value"] - pts[i - 1]["value"]) / days, 1)
        out.append(item)
    return out


# ---------------------------------------------------------------- Carnival

def _week_index(series, t: date) -> int:
    for i, (d, _) in enumerate(series):
        if d <= t < d + timedelta(days=7):
            return i
    raise ValueError(f"{t} outside series")


def event_ratio(series, t: date, before: int = 6, gap: int = 2, after: int = 4) -> dict:
    """Cases in weeks +gap..+gap+after-1 after an event against a trend fitted on the
    `before` weeks before it.

    The gap of 2 weeks covers incubation (about a week) plus diagnosis and report.
    `ratio_raw` compares means; `ratio_trend` compares with a log-linear trend projected
    from the baseline, so a falling or rising epidemic is not mistaken for an effect.
    """
    i = _week_index(series, t)
    base = np.array([n for _, n in series[i - before:i]], dtype=float)
    post = np.array([n for _, n in series[i + gap:i + gap + after]], dtype=float)
    x = np.arange(-before, 0)
    a, b = np.polyfit(x, np.log(base + 1), 1)
    pred = np.exp(b + a * np.arange(gap, gap + after)) - 1
    return {
        "baseline_mean": float(base.mean()),
        "post_mean": float(post.mean()),
        "ratio_raw": float(post.mean() / base.mean()) if base.mean() else None,
        "ratio_trend": float(post.sum() / pred.sum()) if pred.sum() > 0 else None,
    }


def carnival_effect(series, carnivals: dict[int, date], n_perm: int = 20000, seed: int = 7) -> dict:
    """Compare the post-Carnival ratio with 'placebo' dates in the same years.

    Placebo dates: every Tuesday from mid-January to July that is more than six
    weeks away from Carnival. The p-value is the share of random sets of placebo
    dates (one per year) whose mean ratio is at least the real mean ratio.
    """
    real = {y: event_ratio(series, t) for y, t in carnivals.items()}
    placebo: dict[int, list[float]] = {}
    for y, t in carnivals.items():
        d = date(y, 1, 15)
        while d.weekday() != 1:
            d += timedelta(days=1)
        vals = []
        while d <= date(y, 7, 31):
            if abs((d - t).days) > 42:
                try:
                    vals.append(event_ratio(series, d)["ratio_raw"])
                except (ValueError, IndexError):
                    pass
            d += timedelta(days=7)
        placebo[y] = [v for v in vals if v is not None]
    rng = np.random.default_rng(seed)
    real_mean = float(np.mean([v["ratio_raw"] for v in real.values()]))
    sims = np.mean([rng.choice(placebo[y], n_perm) for y in carnivals], axis=0)
    pooled = [v for vals in placebo.values() for v in vals]
    return {
        "by_year": real,
        "real_mean_ratio": real_mean,
        "placebo_median": float(np.median(pooled)),
        "placebo_p10": float(np.percentile(pooled, 10)),
        "placebo_p90": float(np.percentile(pooled, 90)),
        "p_value": float((sims >= real_mean).mean()),
        "n_placebo": len(pooled),
    }


# ---------------------------------------------------------------- scenarios

def scenario(start: date, weekly_cases: float, R: float, weeks: int,
             event_week: date | None = None, event_multiplier: float = 1.0,
             vaccine_coverage: float = 0.0, ve: float = 0.75, coverage_ramp_weeks: int = 6) -> list[dict]:
    """Simple weekly growth model (not a forecast).

    Weekly cases grow by g = R_eff ** (7 / SI) each week, where
    R_eff = R * (1 - coverage(t) * VE). Coverage ramps up linearly over
    `coverage_ramp_weeks` (people still need about 2 weeks after the dose).
    In the event week, transmission is multiplied by `event_multiplier`;
    its effect appears in the cases of the following weeks.
    """
    si_weeks = SERIAL_INTERVAL_DAYS / 7
    out = []
    cases = weekly_cases
    for k in range(weeks):
        d = start + timedelta(days=7 * k)
        cov = vaccine_coverage * min(1.0, k / max(1, coverage_ramp_weeks))
        r_eff = R * (1 - cov * ve)
        g = r_eff ** (1 / si_weeks)
        out.append({"week": d.isoformat(), "cases": round(cases, 1), "R_eff": round(r_eff, 3)})
        boost = event_multiplier if event_week and d <= event_week < d + timedelta(days=7) else 1.0
        cases = cases * g * boost
    return out


# ---------------------------------------------------------------- rates

def per_100k(cases: float, population: float) -> float:
    return round(cases / population * 1e5, 2)


def vaccination_deadlines(event: date) -> dict:
    """Last dates to be vaccinated so that protection is in place by the event.

    Protection is counted from 14 days after a dose (standard in effectiveness
    studies); the second dose comes 28 days after the first.
    """
    full = event - timedelta(days=14)
    return {
        "one_dose_by": full.isoformat(),
        "two_doses_second_by": full.isoformat(),
        "two_doses_first_by": (full - timedelta(days=28)).isoformat(),
    }
