"""US-4 and the command line."""

import re

from dockspot import load_plan, rank_spots
from dockspot.cli import main
from dockspot.report import html_report


def test_html_is_self_contained(examples_dir):  # AC-4.1
    plan = load_plan(examples_dir / "studio.txt")
    page = html_report(plan, rank_spots(plan))
    assert page.startswith("<!doctype html>")
    assert "<svg" in page
    assert not re.search(r"""(src|href)=["']?https?:""", page)
    assert "<script" not in page


def test_html_shows_top_spots_and_reasons(examples_dir):  # AC-4.2, AC-4.3
    plan = load_plan(examples_dir / "open_plan_with_stairs.txt")
    ranking = rank_spots(plan)
    page = html_report(plan, ranking, top=3)
    for n in ("1", "2", "3"):
        assert f">{n}</text>" in page
    assert "too close to a stair drop" in page
    assert ranking.best.candidate.label() in page


def test_cli_writes_report(examples_dir, tmp_path, capsys):
    out = tmp_path / "r.html"
    code = main([str(examples_dir / "apartment_2bhk.txt"), "--html", str(out),
                 "--current", "20,1"])
    text = capsys.readouterr().out
    assert code == 0
    assert out.exists() and "<svg" in out.read_text()
    assert "Best spots:" in text and "Your current spot" in text


def test_cli_vacuum_mode_and_flags(examples_dir, capsys):  # AC-6.1, AC-6.2
    code = main([str(examples_dir / "studio.txt"), "--mode", "vacuum",
                 "--front-clearance-m", "1.0", "--top", "1"])
    text = capsys.readouterr().out
    assert code == 0 and "vacuum only" in text and " 2. " not in text


def test_cli_bad_plan(tmp_path, capsys):
    bad = tmp_path / "bad.txt"
    bad.write_text("#x#\n")
    assert main([str(bad)]) == 2
    assert "Unknown symbol" in capsys.readouterr().err


def test_cli_no_valid_spot(examples_dir, capsys):
    code = main([str(examples_dir / "studio.txt"), "--front-clearance-m", "20"])
    assert code == 1
    assert "No spot passes every rule" in capsys.readouterr().out
