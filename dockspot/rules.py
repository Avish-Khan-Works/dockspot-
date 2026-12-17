"""Find possible dock spots and check them against placement rules."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .floorplan import SOCKET, STAIR, WINDOW, Cell, FloorPlan

# Direction the dock's back points to (towards the wall).
DIRECTIONS = {"N": (-1, 0), "E": (0, 1), "S": (1, 0), "W": (0, -1)}

R_CLEARANCE = "not enough clear space around the dock"
R_SOCKET = "no power socket within cord reach"
R_SUN = "next to a sunny window"
R_STAIRS = "too close to a stair drop"


@dataclass(frozen=True)
class Rules:
    side_clearance_m: float = 0.5   # AEG charge station guidance
    front_clearance_m: float = 1.5  # AEG charge station guidance
    cord_reach_m: float = 1.5       # assumption
    stair_keepaway_m: float = 1.0   # assumption
    avoid_sun: bool = True          # eufy dock placement guide


@dataclass(frozen=True)
class Candidate:
    cell: Cell
    back: str  # wall side: N, E, S or W; the dock faces the opposite way
    reasons: tuple[str, ...] = field(default=())

    @property
    def valid(self) -> bool:
        return not self.reasons

    @property
    def facing(self) -> str:
        return {"N": "S", "S": "N", "E": "W", "W": "E"}[self.back]

    def label(self) -> str:
        r, c = self.cell
        return f"row {r}, col {c}, facing {self.facing}"


def _cells_needed(m: float, cell_m: float) -> int:
    return max(0, math.ceil(round(m / cell_m, 6)))


def _clear(plan: FloorPlan, cell: Cell, back: str, rules: Rules) -> bool:
    br, bc = DIRECTIONS[back]
    fr, fc = -br, -bc          # front vector
    lr, lc = fc, fr            # lateral vector (perpendicular)
    side = _cells_needed(rules.side_clearance_m, plan.cell_m)
    front = _cells_needed(rules.front_clearance_m, plan.cell_m)
    r, c = cell
    for depth in range(0, front + 1):
        for lat in range(-side, side + 1):
            if depth == 0 and lat == 0:
                continue
            probe = (r + depth * fr + lat * lr, c + depth * fc + lat * lc)
            if not plan.is_floor(probe):
                return False
    return True


def _min_dist_m(plan: FloorPlan, cell: Cell, targets: list[Cell]) -> float:
    if not targets:
        return math.inf
    r, c = cell
    return min(math.hypot(r - tr, c - tc) for tr, tc in targets) * plan.cell_m


def check(plan: FloorPlan, cell: Cell, back: str, rules: Rules) -> Candidate:
    reasons = []
    if not _clear(plan, cell, back, rules):
        reasons.append(R_CLEARANCE)
    # Socket distance is measured from the dock's back edge, on the wall.
    br, bc = DIRECTIONS[back]
    back_point = (cell[0] + br * 0.5, cell[1] + bc * 0.5)
    if _min_dist_m(plan, back_point, plan.cells(SOCKET)) > rules.cord_reach_m + 1e-9:
        reasons.append(R_SOCKET)
    if rules.avoid_sun:
        r, c = cell
        near = [(r + dr, c + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)]
        if any(plan.at(n) == WINDOW for n in near):
            reasons.append(R_SUN)
    if _min_dist_m(plan, cell, plan.cells(STAIR)) < rules.stair_keepaway_m - 1e-9:
        reasons.append(R_STAIRS)
    return Candidate(cell, back, tuple(reasons))


def find_candidates(plan: FloorPlan, rules: Rules | None = None) -> list[Candidate]:
    """Every floor cell with a wall behind it, once per wall side, checked against the rules."""
    rules = rules or Rules()
    out = []
    for cell in plan.floor_cells():
        for back, (dr, dc) in DIRECTIONS.items():
            if plan.is_wall((cell[0] + dr, cell[1] + dc)):
                out.append(check(plan, cell, back, rules))
    return out
