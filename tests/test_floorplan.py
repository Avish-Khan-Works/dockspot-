"""US-1: describe my home."""

import pytest

from dockspot import PlanError, load_plan, parse_plan

GOOD = """
; a comment line
#####P#
#.....#
#.....#
#######
"""


def test_parses_symbols_and_size():  # AC-1.1
    plan = parse_plan(GOOD)
    assert (plan.height, plan.width) == (4, 7)
    assert plan.at((0, 5)) == "P"
    assert len(plan.floor_cells()) == 10
    assert plan.area_m2() == pytest.approx(10 * 0.0625)


def test_outside_plan_behaves_like_wall():
    plan = parse_plan(GOOD)
    assert plan.is_wall((-1, 0)) and plan.is_wall((0, 99))


@pytest.mark.parametrize("text, words", [
    ("#P#\n#x#\n###", ["'x'", "row 1", "column 1"]),     # AC-1.2 unknown symbol
    ("#P##\n#.#\n###", ["Row 1", "same width"]),          # AC-1.2 ragged rows
    ("#P#\n###", ["no floor"]),                           # AC-1.3
    ("###\n#.#\n###", ["no power socket"]),               # AC-1.3
    ("\n\n", ["empty"]),
])
def test_clear_errors(text, words):
    with pytest.raises(PlanError) as err:
        parse_plan(text)
    for w in words:
        assert w in str(err.value)


def test_examples_load(examples_dir):
    files = sorted(examples_dir.glob("*.txt"))
    assert len(files) == 3
    for f in files:
        assert load_plan(f).area_m2() > 20
