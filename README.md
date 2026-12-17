# DockSpot

**Where should the robot vacuum's dock go?** DockSpot reads a floor plan, throws out every spot that breaks the maker's placement rules, simulates a full cleaning run from each spot that's left, and tells you the best one and why.

![tests](https://github.com/Avish-Khan-Works/dockspot-/actions/workflows/tests.yml/badge.svg)

![Example map: the best three spots in a two-bedroom apartment, and the owner's current spot Y](docs/example_map.png)

*Two-bedroom apartment. Darker blue is farther from the best spot. Y is where the owner plugged the dock in, under the bedroom socket. It is ranked 75 of 77: every mop run takes 3 minutes longer, it drives to and from the dock twice as much, and the farthest point it has to find its way home from is 18.75 m away instead of 14.25 m.*

## Why this exists

I work on robot vacuum products, and dock placement keeps coming up: owners put the dock next to the nearest free socket, then run into slow runs and "can't find the dock" failures. Mop-washing docks make it worse, because the robot drives home every 10 to 20 minutes to rinse its pads.

Makers do publish rules (for example, AEG asks for 0.5 m of clear space on each side of the dock and 1.5 m in front, and eufy warns against direct sunlight), but they sit in manuals, and nothing tells an owner what their current spot costs them.

DockSpot is the product I'd want in a robot's setup flow. The full product thinking is in the [PRD](docs/PRD.md).

## What I found

My hypothesis was that a better dock spot would make cleaning noticeably faster. **It doesn't, much:** the best spot is only 1.6% to 1.8% faster than the median spot in mop mode, because cleaning the floor itself takes most of the run.

What a good spot does change:

- **27% to 60% less driving to and from the dock** in mop mode.
- **A shorter longest trip home**, which matters for reliability.
- **69% of wall spots break at least one placement rule**, which is the more likely cause of real docking failures.

So the product bet I'd make is a pass/fail placement check in the setup flow, not a promise of faster cleaning. Details: [results](docs/RESULTS.md) and [what I learned](docs/PRD.md#10-what-i-learned).

## Try it

Needs Python 3.10 or newer. No other dependencies.

```bash
git clone https://github.com/Avish-Khan-Works/dockspot-.git
cd dockspot-
python -m dockspot examples/apartment_2bhk.txt --current 1,3 --html report.html
```

```
DockSpot: 70.9 m² of floor, mode: mop (pad wash every 15 min)
77 spots pass every placement rule, 195 were rejected.

Best spots:
  1. row 30, col 27, facing N       78.1 min run, 4 dock trips,   3.0 min driving to and from the dock, 100% coverage
  2. row 30, col 5, facing N        78.5 min run, 4 dock trips,   3.4 min driving to and from the dock, 100% coverage
  3. row 30, col 6, facing N        78.5 min run, 4 dock trips,   3.5 min driving to and from the dock, 100% coverage

The best spot is 1.6% faster than the median spot and 3.9% faster than the worst.

Rejected spots by reason:
   131  no power socket within cord reach
    88  not enough clear space around the dock
    31  next to a sunny window

Your current spot (row 1, col 3):
  Ranked 75 of 77.
  81.1 min per run, +3.0 min vs the best spot.
```

Open `report.html` in any browser for the map. A ready-made one is in [docs/example_report.html](docs/example_report.html).

### Draw your own home

One character per 25 cm square. Lines starting with `;` are comments.

| Symbol | Meaning |
|---|---|
| `#` | wall |
| `.` | floor |
| `P` | power socket (on a wall) |
| `W` | sunny window (on a wall) |
| `S` | stair drop |

See [examples/](examples/) for three homes to copy from.

### Options

| Flag | Default | What it does |
|---|---|---|
| `--mode mop` / `vacuum` | `mop` | Mop mode returns to wash pads; vacuum mode only returns to charge |
| `--current ROW,COL` | | Compare your current spot with the best |
| `--html FILE` | | Write the map report |
| `--top N` | 3 | Spots to list |
| `--wash-every-min` | 15 | Pad wash interval in mop mode |
| `--battery-min` | 150 | Battery runtime |
| `--side-clearance-m` / `--front-clearance-m` | 0.5 / 1.5 | Clear space the dock needs |
| `--cord-reach-m` | 1.5 | How far the socket can be |
| `--stair-keepaway-m` | 1.0 | Distance from stair drops |
| `--allow-sun` | off | Allow spots next to sunny windows |

## How it works

1. **Candidates:** every floor square with a wall behind it, once per wall side. The dock faces away from the wall.
2. **Rules:** clear space on the sides and in front, socket within cord reach, not next to a sunny window, away from stair drops. Every failed rule is kept as a reason.
3. **Simulation:** from each valid spot, the robot cleans the nearest uncleaned square next, drives home when the battery or the pad-wash timer says so, and drives back to where it stopped.
4. **Ranking:** full floor coverage first, then total run time, then the farthest trip home.

Every spot uses the same route planner, so the ranking is a fair comparison between spots, not a prediction of a specific brand's run time. Assumptions and their sources are in [PRD section 7](docs/PRD.md#7-assumptions-and-their-sources).

## Project docs

| Document | What's in it |
|---|---|
| [PRD](docs/PRD.md) | Problem, users, goals and metrics, scope, user stories with acceptance criteria, risks, results, learnings |
| [Test plan](docs/TEST_PLAN.md) | Test approach and a traceability matrix from every acceptance criterion to its tests |
| [Results](docs/RESULTS.md) | Run time and dock driving for each example home in both modes |

## Tests

```bash
pip install pytest
python -m pytest
```

41 tests cover every acceptance criterion in the PRD, plus the product goals a test can hold (every recommended spot follows the rules, at least 25% less dock driving, under 10 seconds for a 100 m² home).

## Repository layout

```
dockspot/      floorplan.py  rules.py  simulate.py  rank.py  report.py  cli.py
tests/         one file per area, mapped to the PRD in docs/TEST_PLAN.md
examples/      three homes
docs/          PRD, test plan, results, example report
scripts/       evaluate.py (makes RESULTS.md), svg_to_png.py (makes the README map)
```

## Sources

- AEG support, [Installing the robotic vacuum's charge station](https://support.aeg.co.uk/support-articles/article/installing-the-robotic-vacuums-charge-station): 0.5 m clear on the sides and 1.5 m in front.
- eufy, [Robot vacuum dock placement guide](https://www.eufy.com/au/blogs/robovac/robot-vacuum-dock-placement-guide): open wall, front kept free, away from direct sunlight.

## License

MIT
