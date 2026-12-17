"""US-3 and US-5: ranking and the current spot."""

import time

import pytest

from dockspot import load_plan, parse_plan, rank_spots
from dockspot.rank import assess_current


def test_coverage_beats_speed():  # AC-3.2 and the guardrail
    # A tiny closed room on the right has its own socket: a dock there is quick
    # but leaves the big room uncleaned, so it must rank last.
    rows = ["#" * 40]
    for _ in range(14):
        rows.append("#" + "." * 30 + "#" + "." * 7 + "#")
    rows.append("#" * 40)
    rows[0] = rows[0][:15] + "P" + rows[0][16:35] + "P" + rows[0][36:]
    plan = parse_plan("\n".join(rows))
    ranking = rank_spots(plan)
    coverages = [s.run.coverage for s in ranking.spots]
    assert coverages == sorted(coverages, reverse=True)
    assert ranking.best.run.coverage > ranking.worst.run.coverage


def test_ranking_is_sorted_and_deterministic(examples_dir):  # AC-3.2, AC-3.3
    plan = load_plan(examples_dir / "apartment_2bhk.txt")
    a, b = rank_spots(plan), rank_spots(plan)
    assert [s.candidate for s in a.spots] == [s.candidate for s in b.spots]
    totals = [round(s.run.total_min, 6) for s in a.spots if s.run.coverage == 1.0]
    assert totals == sorted(totals)


@pytest.mark.parametrize("name", ["apartment_2bhk", "open_plan_with_stairs", "studio"])
def test_best_spot_cuts_dock_driving(examples_dir, name):  # goal metric
    ranking = rank_spots(load_plan(examples_dir / f"{name}.txt"))
    best = ranking.best.run
    median_deadhead = sorted(s.run.deadhead_min for s in ranking.spots)[len(ranking.spots) // 2]
    assert best.total_min < ranking.median_total_min
    assert best.deadhead_min <= 0.75 * median_deadhead   # at least 25% less driving to/from the dock


def test_100_m2_home_ranks_fast():  # goal: under 10 s
    rows = ["#" * 42] + ["#" + "." * 40 + "#"] * 40 + ["#" * 42]
    rows[0] = "#" * 5 + "P" + "#" * 14 + "P" + "#" * 21
    rows[-1] = "#" * 30 + "P" + "#" * 11
    plan = parse_plan("\n".join(rows))
    assert plan.area_m2() == pytest.approx(100)
    start = time.perf_counter()
    rank_spots(plan)
    assert time.perf_counter() - start < 10


def test_current_valid_spot(examples_dir):  # AC-5.1
    plan = load_plan(examples_dir / "apartment_2bhk.txt")
    ranking = rank_spots(plan)
    worst = ranking.worst.candidate.cell
    cur = assess_current(plan, ranking, worst)
    assert cur.rank == len(ranking.spots)
    assert cur.minutes_lost > 0
    assert cur.reasons == ()


def test_current_rule_breaking_spot(examples_dir):  # AC-5.2
    plan = load_plan(examples_dir / "apartment_2bhk.txt")
    ranking = rank_spots(plan)
    cur = assess_current(plan, ranking, (10, 10))   # middle of a bedroom
    assert cur.rank is None
    assert cur.reasons == ("not against a wall",)
    cur = assess_current(plan, ranking, (1, 1))     # tight corner, no socket
    assert cur.rank is None and cur.reasons


def test_current_must_be_floor(examples_dir):
    plan = load_plan(examples_dir / "apartment_2bhk.txt")
    with pytest.raises(ValueError):
        assess_current(plan, rank_spots(plan), (0, 0))
