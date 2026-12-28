import json
import math
from datetime import date
from pathlib import Path

import pytest

from mpox import analysis as A

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def series():
    return A.weekly_who()


def test_who_series_is_weekly_and_reaches_2026(series):
    assert series[0][0] < date(2022, 7, 1)
    assert series[-1][0] >= date(2026, 10, 1)
    gaps = {(b[0] - a[0]).days for a, b in zip(series, series[1:])}
    assert gaps == {7}


def test_2022_peak_is_in_july_august(series):
    peak = max(series[:30], key=lambda x: x[1])
    assert date(2022, 7, 1) <= peak[0] <= date(2022, 8, 31)


def test_doubling_time_on_synthetic_exponential():
    start = date(2026, 1, 5)
    s = [(date.fromordinal(start.toordinal() + 7 * k), int(round(10 * 2 ** (k / 2)))) for k in range(8)]
    out = A.doubling_time_weeks(s, s[0][0], s[-1][0])
    assert out["doubling_weeks"] == pytest.approx(2.0, rel=0.05)


def test_event_ratio_detects_a_real_jump():
    start = date(2025, 1, 6)
    vals = [20] * 10 + [60] * 6 + [20] * 10
    s = [(date.fromordinal(start.toordinal() + 7 * k), v) for k, v in enumerate(vals)]
    event = date.fromordinal(start.toordinal() + 7 * 8 + 1)   # Tuesday of week 8; jump starts week 10
    r = A.event_ratio(s, event)
    assert r["ratio_raw"] == pytest.approx(3.0)


def test_carnival_effect_is_not_distinguishable_from_noise(series):
    ref = A.reference()
    carn = {int(y): date.fromisoformat(d) for y, d in ref["carnival_tuesday"].items() if int(y) <= 2026}
    out = A.carnival_effect(series, carn)
    assert out["p_value"] > 0.1   # documented finding: no consistent national post-Carnival jump


def test_scenario_plateau_is_flat_and_vaccine_lowers_cases():
    flat = A.scenario(date(2026, 12, 7), 100, 1.0, 10)
    assert all(abs(r["cases"] - 100) < 1e-6 for r in flat)
    vac = A.scenario(date(2026, 12, 7), 100, 1.0, 10, vaccine_coverage=0.3)
    assert vac[-1]["cases"] < 100


def test_scenario_event_multiplier_applies_after_event_week():
    rows = A.scenario(date(2027, 1, 4), 100, 1.0, 8, date(2027, 2, 9), 1.5)
    weeks = [r["week"] for r in rows]
    i = weeks.index("2027-02-08")
    assert rows[i]["cases"] == pytest.approx(100)
    assert rows[i + 1]["cases"] == pytest.approx(150)


def test_vaccination_deadlines():
    d = A.vaccination_deadlines(date(2027, 2, 5))
    assert d["one_dose_by"] == "2027-01-22" and d["two_doses_first_by"] == "2026-12-25"


def test_snapshots_are_monotonic_per_place():
    snaps = A.snapshots()
    for g in ("BR", "SP", "RJ", "CE"):
        vals = [x["value"] for x in A.cumulative_growth(snaps, g)]
        assert vals == sorted(vals), g


def test_every_snapshot_has_a_source_url():
    for r in A.snapshots():
        assert r["url"].startswith("https://"), r


def test_site_json_matches_python_scenarios():
    site = json.loads((ROOT / "docs" / "data" / "site.json").read_text(encoding="utf-8"))
    s = site["scenarios"]["plato_carnaval1.5"]
    rows = A.scenario(date.fromisoformat(site["scenario_start"]), site["summary"]["onset"]["national_start_estimate"],
                      1.0, len(s["rows"]), date(2027, 2, 9), 1.5)
    assert [r["cases"] for r in rows] == [r["cases"] for r in s["rows"]]


def test_rates_are_per_100k():
    assert A.per_100k(100, 1_000_000) == 10.0
    assert math.isclose(A.per_100k(3379, 203080756), 1.66, abs_tol=0.01)
