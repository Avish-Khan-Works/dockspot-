"""DockSpot: find the best place for a robot vacuum's dock."""

from .floorplan import FloorPlan, PlanError, parse_plan, load_plan
from .rules import Rules, Candidate, find_candidates
from .simulate import RobotConfig, RunResult, simulate_run
from .rank import Ranking, rank_spots

__all__ = [
    "FloorPlan", "PlanError", "parse_plan", "load_plan",
    "Rules", "Candidate", "find_candidates",
    "RobotConfig", "RunResult", "simulate_run",
    "Ranking", "rank_spots",
]
__version__ = "1.0.0"
