"""Terminal and HTML reports."""

from __future__ import annotations

import html
from datetime import date

from .floorplan import FLOOR, SOCKET, STAIR, WINDOW, FloorPlan
from .rank import CurrentSpot, Ranking
from .simulate import bfs

ARROW = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}  # (dx, dy) for facing


def _pct_vs(value: float, base: float) -> float:
    return (base - value) / base * 100 if base else 0.0


def text_report(plan: FloorPlan, ranking: Ranking, top: int = 3,
                current: CurrentSpot | None = None) -> str:
    cfg = ranking.config
    mode = "mop (pad wash every %g min)" % cfg.wash_every_min if cfg.wash_every_min else "vacuum only"
    lines = [
        f"DockSpot: {plan.area_m2():.1f} m² of floor, mode: {mode}",
        f"{len(ranking.spots)} spots pass every placement rule, {len(ranking.rejected)} were rejected.",
        "",
    ]
    if not ranking.spots:
        lines.append("No spot passes every rule. Rejections by reason:")
        for reason, n in ranking.rejection_counts().most_common():
            lines.append(f"  {n:4d}  {reason}")
        return "\n".join(lines)

    med = ranking.median_total_min
    lines.append("Best spots:")
    for i, s in enumerate(ranking.spots[:top], 1):
        r = s.run
        lines.append(
            f"  {i}. {s.candidate.label():<28} {r.total_min:6.1f} min run, "
            f"{r.dock_trips} dock trip{'' if r.dock_trips == 1 else 's'}, {r.deadhead_min:5.1f} min driving to and from the dock, "
            f"{r.coverage*100:.0f}% coverage"
        )
    best = ranking.best.run
    lines += [
        "",
        f"The best spot is {_pct_vs(best.total_min, med):.1f}% faster than the median spot "
        f"and {_pct_vs(best.total_min, ranking.worst.run.total_min):.1f}% faster than the worst.",
        "",
        "Rejected spots by reason:",
    ]
    for reason, n in ranking.rejection_counts().most_common():
        lines.append(f"  {n:4d}  {reason}")

    if current is not None:
        cr = current.cell
        lines += ["", f"Your current spot (row {cr[0]}, col {cr[1]}):"]
        if current.rank:
            lines.append(f"  Ranked {current.rank} of {current.total_valid}.")
        else:
            lines.append("  Breaks these rules: " + "; ".join(current.reasons) + ".")
        lines.append(
            f"  {current.run.total_min:.1f} min per run, "
            f"{current.minutes_lost:+.1f} min vs the best spot."
        )
    return "\n".join(lines)


def html_report(plan: FloorPlan, ranking: Ranking, title: str = "DockSpot report",
                top: int = 3, current: CurrentSpot | None = None) -> str:
    px = 16
    w, h = plan.width * px, plan.height * px
    best = ranking.spots[0] if ranking.spots else None
    dist = bfs(plan, best.candidate.cell) if best else {}
    far = max(dist.values()) if dist else 1

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
             f'width="{w}" height="{h}" role="img" aria-label="Floor plan with dock spots">']
    for r, row in enumerate(plan.rows):
        for c, ch in enumerate(row):
            x, y = c * px, r * px
            if ch == FLOOR:
                if (r, c) in dist:
                    t = dist[(r, c)] / far
                    light = 92 - 40 * t
                    fill = f"hsl(200,70%,{light:.0f}%)"
                else:
                    fill = "#bbb"
            elif ch == STAIR:
                fill = "#e05a47"
            elif ch == WINDOW:
                fill = "#f2c94c"
            elif ch == SOCKET:
                fill = "#2d2d2d"
            else:
                fill = "#555"
            parts.append(f'<rect x="{x}" y="{y}" width="{px}" height="{px}" fill="{fill}"/>')
            if ch == SOCKET:
                parts.append(f'<circle cx="{x+px/2}" cy="{y+px/2}" r="4" fill="#7ee081"/>')

    def marker(cand, label, colour):
        r, c = cand.cell
        cx, cy = c * px + px / 2, r * px + px / 2
        dx, dy = ARROW[cand.facing]
        return (f'<line x1="{cx}" y1="{cy}" x2="{cx+dx*px*1.6}" y2="{cy+dy*px*1.6}" '
                f'stroke="{colour}" stroke-width="3"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{px*0.6}" fill="{colour}" stroke="#fff" stroke-width="2"/>'
                f'<text x="{cx}" y="{cy+4}" font-size="11" font-weight="700" fill="#fff" '
                f'text-anchor="middle" font-family="sans-serif">{label}</text>')

    for i, s in reversed(list(enumerate(ranking.spots[:top], 1))):
        parts.append(marker(s.candidate, str(i), "#0b6e4f" if i == 1 else "#3a7d5d"))
    if current is not None:
        from .rules import Candidate
        parts.append(marker(Candidate(current.cell, "N"), "Y", "#b23a48").replace(
            '<line', '<line visibility="hidden"'))
    parts.append("</svg>")
    svg = "".join(parts)

    rows = []
    for i, s in enumerate(ranking.spots[:max(top, 5)], 1):
        r = s.run
        rows.append(
            f"<tr><td>{i}</td><td>{html.escape(s.candidate.label())}</td>"
            f"<td>{r.total_min:.1f}</td><td>{r.dock_trips}</td>"
            f"<td>{r.deadhead_min:.1f}</td><td>{r.coverage*100:.0f}%</td>"
            f"<td>{r.farthest_return_m:.1f} m</td></tr>")
    rej = "".join(f"<li>{n} × {html.escape(reason)}</li>"
                  for reason, n in ranking.rejection_counts().most_common())
    cfg = ranking.config
    mode = (f"Mop mode, pad wash every {cfg.wash_every_min:g} min"
            if cfg.wash_every_min else "Vacuum only")
    summary = ""
    if best:
        med = ranking.median_total_min
        summary = (f"<p class=lead>Put the dock at <b>{html.escape(best.candidate.label())}</b>. "
                   f"A full run takes about <b>{best.run.total_min:.0f} min</b>, "
                   f"{_pct_vs(best.run.total_min, med):.1f}% faster than the median valid spot "
                   f"and {_pct_vs(best.run.total_min, ranking.worst.run.total_min):.1f}% faster "
                   f"than the worst.</p>")
    else:
        summary = "<p class=lead>No spot passes every placement rule. See the reasons below.</p>"
    cur_html = ""
    if current is not None:
        status = (f"ranked {current.rank} of {current.total_valid}" if current.rank
                  else "breaks these rules: " + html.escape("; ".join(current.reasons)))
        cur_html = (f"<h2>Your current spot (Y)</h2><p>Row {current.cell[0]}, col {current.cell[1]}: "
                    f"{status}. {current.run.total_min:.1f} min per run, "
                    f"<b>{current.minutes_lost:+.1f} min</b> vs the best spot.</p>")

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:24px;color:#1d1d1f;max-width:1000px}}
h1{{margin:0 0 4px}} .muted{{color:#666}} .lead{{font-size:1.1em}}
table{{border-collapse:collapse;margin:12px 0}} td,th{{padding:6px 10px;border-bottom:1px solid #ddd;text-align:left}}
.map{{overflow:auto;border:1px solid #ddd;padding:8px;background:#fff}}
.key span{{display:inline-block;width:12px;height:12px;margin:0 4px 0 12px;vertical-align:middle}}
</style></head><body>
<h1>{html.escape(title)}</h1>
<p class=muted>{plan.area_m2():.1f} m² of floor · {mode} · {len(ranking.spots)} valid spots · generated {date.today().isoformat()}</p>
{summary}
<div class=map>{svg}</div>
<p class="key muted"><span style="background:hsl(200,70%,92%)"></span>near the best dock
<span style="background:hsl(200,70%,52%)"></span>far from it
<span style="background:#555"></span>wall <span style="background:#f2c94c"></span>sunny window
<span style="background:#7ee081;border-radius:6px"></span>socket <span style="background:#e05a47"></span>stair drop
· numbers are the top spots, the line shows which way the dock faces</p>
{cur_html}
<h2>Top spots</h2>
<table><tr><th>#</th><th>Spot</th><th>Run (min)</th><th>Dock trips</th><th>To/from dock (min)</th><th>Coverage</th><th>Farthest return</th></tr>
{''.join(rows)}</table>
<h2>Why other spots were rejected</h2><ul>{rej or '<li>None</li>'}</ul>
<p class=muted>Rules: {ranking.rules.side_clearance_m:g} m clear on each side and {ranking.rules.front_clearance_m:g} m in front,
socket within {ranking.rules.cord_reach_m:g} m, away from sunny windows, {ranking.rules.stair_keepaway_m:g} m from stair drops.</p>
</body></html>
"""
