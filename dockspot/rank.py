"""Rank dock spots and compare them."""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass

from .floorplan import Cell, FloorPlan
from .rules import DIRECTIONS, Candidate, Rules, check, find_candidates
from .simulate import RobotConfig, RunResult, simulate_run


@dataclass(frozen=True)
class Spot:
    candidate: Candidate
    run: RunResult


@dataclass(frozen=True)
class Ranking:
    spots: list[Spot]                 # valid spots, best first
    rejected: list[Candidate]
    rules: Rules
    config: RobotConfig

    @property
    def best(self) -> Spot:
        if not self.spots:
            raise LookupError("No spot passes every placement rule.")
        return self.spots[0]

    @property
    def median_total_min(self) -> float:
        return statistics.median(s.run.total_min for s in self.spots)

    @property
    def worst(self) -> Spot:
        return self.spots[-1]

    def rejection_counts(self) -> Counter:
        return Counter(r for c in self.rejected for r in c.reasons)

    def rank_of(self, cell: Cell) -> int | None:
        for i, s in enumerate(self.spots, 1):
            if s.candidate.cell == cell:
                return i
        return None


def sort_key(spot: Spot):
    r = spot.run
    return (-round(r.coverage, 9), round(r.total_min, 6), r.farthest_return_m,
            spot.candidate.cell, spot.candidate.back)


def rank_spots(plan: FloorPlan, rules: Rules | None = None,
               config: RobotConfig | None = None) -> Ranking:
    rules = rules or Rules()
    config = config or RobotConfig()
    candidates = find_candidates(plan, rules)
    runs: dict[Cell, RunResult] = {}
    spots = []
    for cand in candidates:
        if not cand.valid:
            continue
        if cand.cell not in runs:
            runs[cand.cell] = simulate_run(plan, cand.cell, config)
        spots.append(Spot(cand, runs[cand.cell]))
    spots.sort(key=sort_key)
    rejected = [c for c in candidates if not c.valid]
    return Ranking(spots, rejected, rules, config)


@dataclass(frozen=True)
class CurrentSpot:
    cell: Cell
    rank: int | None
    total_valid: int
    run: RunResult
    reasons: tuple[str, ...]
    minutes_lost: float


def assess_current(plan: FloorPlan, ranking: Ranking, cell: Cell) -> CurrentSpot:
    """How does the owner's current dock spot compare with the best one?"""
    if not plan.is_floor(cell):
        raise ValueError(f"Row {cell[0]}, col {cell[1]} is not a floor cell.")
    backs = [b for b, (dr, dc) in DIRECTIONS.items()
             if plan.is_wall((cell[0] + dr, cell[1] + dc))]
    if backs:
        checks = [check(plan, cell, b, ranking.rules) for b in backs]
        best_check = min(checks, key=lambda c: len(c.reasons))
        reasons = best_check.reasons
    else:
        reasons = ("not against a wall",)
    run = simulate_run(plan, cell, ranking.config)
    return CurrentSpot(
        cell=cell,
        rank=ranking.rank_of(cell),
        total_valid=len(ranking.spots),
        run=run,
        reasons=reasons,
        minutes_lost=run.total_min - ranking.best.run.total_min,
    )
