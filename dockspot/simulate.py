"""Simulate one full cleaning run from a dock spot.

The robot cleans the nearest uncleaned cell next (a greedy coverage path),
drives home when the battery or the mop-wash timer says so, and comes back
to the cell where it stopped. Every spot on a plan is simulated with the same
planner, so the comparison between spots is fair even though real robots plan
routes in their own ways.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .floorplan import Cell, FloorPlan

INF = float("inf")


@dataclass(frozen=True)
class RobotConfig:
    clean_s_per_cell: float = 3.5      # about 1.07 m2 per minute at 25 cm cells
    travel_m_per_s: float = 0.3        # driving over floor that is already clean
    battery_min: float = 150.0
    reserve_min: float = 5.0           # always keep this much to get home
    recharge_min: float = 120.0        # time to charge enough to finish
    wash_every_min: float | None = 15.0  # None means vacuum only
    wash_min: float = 2.0

    @classmethod
    def for_mode(cls, mode: str, **overrides) -> "RobotConfig":
        if mode == "vacuum":
            overrides.setdefault("wash_every_min", None)
        elif mode != "mop":
            raise ValueError("mode must be 'mop' or 'vacuum'")
        return cls(**overrides)


@dataclass(frozen=True)
class RunResult:
    dock: Cell
    floor_cells: int
    cleaned_cells: int
    clean_min: float
    transit_min: float      # driving between cleaning spots
    deadhead_min: float     # driving to and from the dock mid-run, and home at the end
    dock_service_min: float  # time at the dock washing pads or charging
    wash_trips: int
    charge_trips: int
    farthest_return_m: float

    @property
    def coverage(self) -> float:
        return self.cleaned_cells / self.floor_cells if self.floor_cells else 0.0

    @property
    def total_min(self) -> float:
        return self.clean_min + self.transit_min + self.deadhead_min + self.dock_service_min

    @property
    def dock_trips(self) -> int:
        return self.wash_trips + self.charge_trips


def bfs(plan: FloorPlan, start: Cell) -> dict[Cell, int]:
    dist = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        for n in plan.neighbours(cur):
            if n not in dist:
                dist[n] = dist[cur] + 1
                q.append(n)
    return dist


def _nearest_unclean(plan: FloorPlan, start: Cell, unclean: set[Cell]) -> tuple[Cell, int] | None:
    """Closest uncleaned cell by driving distance. Ties go to the first found,
    which is deterministic because neighbour order is fixed."""
    seen = {start}
    q = deque([(start, 0)])
    while q:
        cur, d = q.popleft()
        for n in plan.neighbours(cur):
            if n in seen:
                continue
            if n in unclean:
                return n, d + 1
            seen.add(n)
            q.append((n, d + 1))
    return None


def simulate_run(plan: FloorPlan, dock: Cell, cfg: RobotConfig | None = None) -> RunResult:
    cfg = cfg or RobotConfig()
    if not plan.is_floor(dock):
        raise ValueError(f"Dock cell {dock} is not floor.")

    travel_s = plan.cell_m / cfg.travel_m_per_s
    home = bfs(plan, dock)
    floor_total = len(plan.floor_cells())
    unclean = set(home) - {dock}

    clean_s = cfg.clean_s_per_cell  # the dock cell is cleaned on the way out
    transit_s = deadhead_s = service_s = 0.0
    wash_trips = charge_trips = 0
    battery_s = cfg.battery_min * 60
    reserve_s = cfg.reserve_min * 60
    used_s = clean_s
    since_wash_s = clean_s
    wash_s = cfg.wash_every_min * 60 if cfg.wash_every_min else None
    cur = dock
    just_serviced = False

    while unclean:
        found = _nearest_unclean(plan, cur, unclean)
        if found is None:  # cannot happen: unclean only holds reachable cells
            break
        target, d = found
        step_s = (d - 1) * travel_s + cfg.clean_s_per_cell

        need_wash = wash_s is not None and since_wash_s + cfg.clean_s_per_cell > wash_s
        need_charge = used_s + step_s + home[target] * travel_s + reserve_s > battery_s
        if need_wash or need_charge:
            if just_serviced:
                raise ValueError(
                    "The battery is too small to reach every part of this home "
                    "and get back. Raise --battery-min."
                    if need_charge
                    else "The mop-wash interval is too short to clean anything. "
                    "Raise --wash-every-min."
                )
            leg = home[cur] * travel_s
            deadhead_s += 2 * leg
            if need_charge:
                charge_trips += 1
                service_s += cfg.recharge_min * 60
                used_s = leg   # charged at the dock, then drives back out
            else:
                wash_trips += 1
                service_s += cfg.wash_min * 60
                used_s += 2 * leg
            since_wash_s = 0.0
            just_serviced = True
            continue          # re-check from the same cell with fresh counters

        just_serviced = False
        transit_s += (d - 1) * travel_s
        clean_s += cfg.clean_s_per_cell
        used_s += step_s
        since_wash_s += cfg.clean_s_per_cell
        unclean.discard(target)
        cur = target

    deadhead_s += home[cur] * travel_s  # final drive home
    return RunResult(
        dock=dock,
        floor_cells=floor_total,
        cleaned_cells=len(home),
        clean_min=clean_s / 60,
        transit_min=transit_s / 60,
        deadhead_min=deadhead_s / 60,
        dock_service_min=service_s / 60,
        wash_trips=wash_trips,
        charge_trips=charge_trips,
        farthest_return_m=max(home.values()) * plan.cell_m,
    )
