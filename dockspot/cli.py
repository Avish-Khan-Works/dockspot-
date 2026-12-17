"""Command line: dockspot PLAN.txt [options]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .floorplan import PlanError, load_plan
from .rank import assess_current, rank_spots
from .report import html_report, text_report
from .rules import Rules
from .simulate import RobotConfig


def _cell(text: str) -> tuple[int, int]:
    try:
        r, c = (int(x) for x in text.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use ROW,COL, for example 20,1") from exc
    return r, c


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="dockspot",
        description="Find the best place for a robot vacuum's dock on a floor plan.")
    p.add_argument("plan", type=Path, help="floor plan text file (see examples/)")
    p.add_argument("--mode", choices=["mop", "vacuum"], default="mop")
    p.add_argument("--top", type=int, default=3, help="how many spots to show")
    p.add_argument("--current", type=_cell, metavar="ROW,COL",
                   help="where your dock is now, to see what it costs you")
    p.add_argument("--html", type=Path, metavar="FILE", help="also write an HTML report")
    p.add_argument("--wash-every-min", type=float, default=15.0)
    p.add_argument("--battery-min", type=float, default=150.0)
    p.add_argument("--side-clearance-m", type=float, default=0.5)
    p.add_argument("--front-clearance-m", type=float, default=1.5)
    p.add_argument("--cord-reach-m", type=float, default=1.5)
    p.add_argument("--stair-keepaway-m", type=float, default=1.0)
    p.add_argument("--allow-sun", action="store_true", help="allow spots next to sunny windows")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        plan = load_plan(args.plan)
    except (OSError, PlanError) as exc:
        print(f"dockspot: {exc}", file=sys.stderr)
        return 2
    rules = Rules(args.side_clearance_m, args.front_clearance_m, args.cord_reach_m,
                  args.stair_keepaway_m, not args.allow_sun)
    overrides = {"battery_min": args.battery_min}
    if args.mode == "mop":
        overrides["wash_every_min"] = args.wash_every_min
    cfg = RobotConfig.for_mode(args.mode, **overrides)
    try:
        ranking = rank_spots(plan, rules, cfg)
        current = assess_current(plan, ranking, args.current) if args.current else None
    except (ValueError, LookupError) as exc:
        print(f"dockspot: {exc}", file=sys.stderr)
        return 2
    print(text_report(plan, ranking, args.top, current))
    if args.html:
        args.html.write_text(
            html_report(plan, ranking, f"DockSpot: {args.plan.stem}", args.top, current),
            encoding="utf-8")
        print(f"\nHTML report: {args.html}")
    return 0 if ranking.spots else 1


if __name__ == "__main__":
    raise SystemExit(main())
