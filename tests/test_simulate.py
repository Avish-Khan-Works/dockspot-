"""AC-3.1 and AC-6.1: the cleaning simulation."""

import pytest

from dockspot import RobotConfig, parse_plan, simulate_run

CORRIDOR = "#P" + "#" * 10 + "\n#" + "." * 10 + "#\n" + "#" * 12  # 10 cells in a row


def test_corridor_exact_times():
    plan = parse_plan(CORRIDOR)
    cfg = RobotConfig(wash_every_min=None)
    run = simulate_run(plan, (1, 1), cfg)
    assert run.coverage == 1.0
    assert run.clean_min == pytest.approx(10 * 3.5 / 60)
    assert run.transit_min == 0
    # Drives 9 cells home at the end: 9 * 0.25 m / 0.3 m/s
    assert run.deadhead_min == pytest.approx(9 * 0.25 / 0.3 / 60)
    assert run.dock_trips == 0
    assert run.farthest_return_m == pytest.approx(9 * 0.25)


def test_mop_mode_returns_to_wash():  # AC-6.1
    plan = parse_plan(CORRIDOR)
    # Wash every 7 s of cleaning: 2 cells per wash
    run = simulate_run(plan, (1, 1), RobotConfig(wash_every_min=7 / 60, wash_min=1))
    assert run.wash_trips == 4
    assert run.dock_service_min == pytest.approx(4)
    assert run.coverage == 1.0


def test_vacuum_mode_has_no_washes(examples_dir):  # AC-6.1
    from dockspot import load_plan
    plan = load_plan(examples_dir / "apartment_2bhk.txt")
    cfg = RobotConfig.for_mode("vacuum")
    run = simulate_run(plan, (30, 27), cfg)
    assert cfg.wash_every_min is None and run.wash_trips == 0


def test_small_battery_triggers_charge_trip():
    plan = parse_plan(CORRIDOR)
    cfg = RobotConfig(wash_every_min=None, battery_min=0.5, reserve_min=0.0, recharge_min=10)
    run = simulate_run(plan, (1, 1), cfg)
    assert run.charge_trips >= 1
    assert run.coverage == 1.0


def test_battery_too_small_is_a_clear_error():
    plan = parse_plan(CORRIDOR)
    cfg = RobotConfig(wash_every_min=None, battery_min=0.05, reserve_min=0.0)
    with pytest.raises(ValueError, match="battery"):
        simulate_run(plan, (1, 1), cfg)


def test_closed_room_lowers_coverage():
    plan = parse_plan(
        "#P#####\n"
        "#..#..#\n"
        "#..#..#\n"
        "#######"
    )
    run = simulate_run(plan, (1, 1))
    assert run.coverage == pytest.approx(0.5)


def test_mode_must_be_known():
    with pytest.raises(ValueError):
        RobotConfig.for_mode("sweep")


def test_dock_must_be_floor():
    with pytest.raises(ValueError):
        simulate_run(parse_plan(CORRIDOR), (0, 0))
