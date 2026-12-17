"""Floor plan parsing.

A plan is a text grid, one character per 25 cm x 25 cm cell:

    #  wall
    .  floor
    P  power socket (a wall cell)
    W  sunny window (a wall cell)
    S  stair drop (the robot must never drive here)

Blank lines at the start and end are ignored. Lines starting with ``;`` are comments.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

WALL, FLOOR, SOCKET, WINDOW, STAIR = "#", ".", "P", "W", "S"
WALL_LIKE = frozenset({WALL, SOCKET, WINDOW})
KNOWN = frozenset({WALL, FLOOR, SOCKET, WINDOW, STAIR})

Cell = tuple[int, int]


class PlanError(ValueError):
    """The floor plan text cannot be used."""


@dataclass(frozen=True)
class FloorPlan:
    rows: tuple[str, ...]
    cell_m: float = 0.25

    @property
    def height(self) -> int:
        return len(self.rows)

    @property
    def width(self) -> int:
        return len(self.rows[0])

    def at(self, cell: Cell) -> str:
        r, c = cell
        if 0 <= r < self.height and 0 <= c < self.width:
            return self.rows[r][c]
        return WALL  # outside the plan behaves like a wall

    def is_floor(self, cell: Cell) -> bool:
        return self.at(cell) == FLOOR

    def is_wall(self, cell: Cell) -> bool:
        return self.at(cell) in WALL_LIKE

    def cells(self, symbol: str) -> list[Cell]:
        return [
            (r, c)
            for r, row in enumerate(self.rows)
            for c, ch in enumerate(row)
            if ch == symbol
        ]

    def floor_cells(self) -> list[Cell]:
        return self.cells(FLOOR)

    def neighbours(self, cell: Cell) -> list[Cell]:
        r, c = cell
        return [
            n
            for n in ((r - 1, c), (r, c + 1), (r + 1, c), (r, c - 1))
            if self.is_floor(n)
        ]

    def area_m2(self) -> float:
        return len(self.floor_cells()) * self.cell_m * self.cell_m


def parse_plan(text: str, cell_m: float = 0.25) -> FloorPlan:
    lines = [ln.rstrip("\r\n") for ln in text.splitlines()]
    lines = [ln for ln in lines if not ln.lstrip().startswith(";")]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise PlanError("The floor plan is empty.")

    width = len(lines[0])
    for r, line in enumerate(lines):
        if len(line) != width:
            raise PlanError(
                f"Row {r} has {len(line)} cells but row 0 has {width}. "
                "Every row must be the same width."
            )
        for c, ch in enumerate(line):
            if ch not in KNOWN:
                raise PlanError(
                    f"Unknown symbol {ch!r} at row {r}, column {c}. "
                    "Use # . P W S."
                )

    plan = FloorPlan(tuple(lines), cell_m)
    if not plan.floor_cells():
        raise PlanError("The floor plan has no floor cells ('.').")
    if not plan.cells(SOCKET):
        raise PlanError("The floor plan has no power socket ('P').")
    return plan


def load_plan(path: str | Path, cell_m: float = 0.25) -> FloorPlan:
    return parse_plan(Path(path).read_text(encoding="utf-8"), cell_m)
