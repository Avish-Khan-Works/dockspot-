"""US-2: only safe spots."""

from dockspot import Rules, find_candidates, load_plan, parse_plan, rank_spots
from dockspot.rules import R_CLEARANCE, R_SOCKET, R_STAIRS, R_SUN, check

# 3 m x 3 m room (12 x 12 floor cells inside walls), socket on the top wall.
ROOM = "\n".join(
    ["######P#######"] + ["#" + "." * 12 + "#"] * 12 + ["##############"]
)


def room(edit=None):
    rows = [list(r) for r in ROOM.splitlines()]
    for (r, c), ch in (edit or {}).items():
        rows[r][c] = ch
    return parse_plan("\n".join("".join(r) for r in rows))


def test_spot_below_socket_is_valid():  # AC-2.1, AC-2.2
    cand = check(room(), (1, 6), "N", Rules())
    assert cand.valid and cand.facing == "S"


def test_candidates_have_wall_behind():  # AC-2.1
    plan = room()
    for cand in find_candidates(plan):
        dr, dc = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}[cand.back]
        assert plan.is_wall((cand.cell[0] + dr, cand.cell[1] + dc))


def test_far_from_socket_rejected():  # AC-2.1
    assert R_SOCKET in check(room(), (12, 6), "S", Rules()).reasons


def test_cord_reach_is_adjustable():  # AC-6.2
    assert R_SOCKET not in check(room(), (1, 12), "N", Rules(cord_reach_m=2.0)).reasons
    assert R_SOCKET in check(room(), (1, 12), "N", Rules(cord_reach_m=1.0)).reasons


def test_side_clearance():  # AC-2.2: 0.5 m = 2 cells each side
    assert R_CLEARANCE in check(room(), (1, 2), "N", Rules()).reasons   # 1 cell to the wall
    assert R_CLEARANCE not in check(room(), (1, 3), "N", Rules()).reasons


def test_front_clearance():  # AC-2.2: 1.5 m = 6 cells in front
    blocked = room({(7, 6): "#"})   # obstacle 6 cells in front
    assert R_CLEARANCE in check(blocked, (1, 6), "N", Rules()).reasons
    free = room({(8, 6): "#"})      # 7 cells in front is fine
    assert R_CLEARANCE not in check(free, (1, 6), "N", Rules()).reasons


def test_sunny_window_rejected_unless_allowed():  # AC-2.3
    plan = room({(0, 7): "W"})
    assert R_SUN in check(plan, (1, 6), "N", Rules()).reasons
    assert R_SUN not in check(plan, (1, 6), "N", Rules(avoid_sun=False)).reasons


def test_stairs_keepaway():  # AC-2.3
    plan = room({(4, 6): "S"})  # 3 cells = 0.75 m from (1, 6)
    assert R_STAIRS in check(plan, (1, 6), "N", Rules()).reasons
    assert R_STAIRS not in check(plan, (1, 6), "N", Rules(stair_keepaway_m=0.5)).reasons


def test_every_rejection_has_a_reason(examples_dir):  # AC-2.4
    for f in examples_dir.glob("*.txt"):
        ranking = rank_spots(load_plan(f))
        assert ranking.rejected
        assert all(c.reasons for c in ranking.rejected)


def test_ranked_spots_all_pass_rules(examples_dir):  # goal: 100% rule-following
    for f in examples_dir.glob("*.txt"):
        plan = load_plan(f)
        ranking = rank_spots(plan)
        for s in ranking.spots:
            assert check(plan, s.candidate.cell, s.candidate.back, ranking.rules).valid
