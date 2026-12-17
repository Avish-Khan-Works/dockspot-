# PRD: DockSpot, a dock placement advisor for robot vacuums

| | |
|---|---|
| Author | Avish Khan |
| Status | v1.0 shipped (this repository) |
| Last updated | 2026-12-17 |

## 1. Problem

Where a robot vacuum's dock sits decides how well the robot works, but owners pick the spot by one rule: "next to a free power socket".

- **Mop-washing docks changed the stakes.** Robots with a mop-washing base return to the dock every 10 to 20 minutes to rinse their pads. A dock in a far corner turns every trip into minutes of driving over floor that is already clean.
- **Placement rules are hidden in manuals.** Makers ask for clear space around the dock (for example, AEG asks for 0.5 m on each side and 1.5 m in front) and warn against direct sunlight. Few owners read this, and a cramped dock shows up as "robot can't find its dock" or failed docking.
- **The cost is invisible.** The app shows the cleaning time, but never how much of it came from a poor dock spot, so owners never learn that moving the dock would help.

**Problem statement:** Owners of robot vacuums, especially mop-washing models, have no way to see which dock spot in their home gives the fastest and most reliable cleaning, so they lose time on every run and run into docking failures that support teams then have to handle.

## 2. Users

| Persona | Need | Today |
|---|---|---|
| **New owner** setting up a robot | "Where should the dock go before I start?" | Puts it near the nearest free socket |
| **Existing owner** with slow or failed runs | "Is my dock spot the problem? What would I gain by moving it?" | Trial and error, forum posts |
| **Product / support team** at a robot maker | Fewer "can't return to dock" tickets, a better setup flow in the app | Generic placement pictures in the manual |

## 3. Goals and success metrics

| Goal | Metric | Target for v1 |
|---|---|---|
| Recommend a spot that saves time | Mop-mode run time of the top spot vs the median valid spot, on the bundled example homes | At least 5% shorter on every example home (**not met**, see section 10) |
| Cut wasted driving to and from the dock | Mop-mode minutes driving to and from the dock, top spot vs median valid spot | At least 25% less on every example home |
| Never recommend a spot that breaks a placement rule | Share of recommended spots that pass every rule | 100% |
| Explain every rejected spot | Rejected spots with a reason a user can read | 100% |
| Show owners what their current spot costs | `--current` gives minutes lost per run vs the best spot | Available for any spot on the plan |
| Fast enough to use in a setup flow | Time to rank a 100 m² home on a laptop | Under 10 seconds |

**North-star metric (if this shipped inside a robot's app):** fewer "robot could not return to dock" events per 1,000 runs. v1 cannot measure this; it is the hypothesis a pilot would test.

**Guardrail:** recommendations must never cut floor coverage. A spot that leaves part of the floor unreachable ranks below every spot that reaches all of it.

## 4. Scope

**In scope (v1)**
- Read a floor plan drawn as a text grid (25 cm per cell) with walls, floor, sockets, sunny windows and stair drops.
- Find every possible dock spot (floor cell with its back against a wall) and check it against placement rules.
- Simulate a full cleaning run from each valid spot, including battery limits and mop-wash returns.
- Rank spots and explain the result, in the terminal and in a self-contained HTML report with a map.
- Compare a user's current spot with the best one.

**Out of scope (v1)**
- Reading LiDAR maps exported from real robots (formats are closed and differ by brand).
- Wi-Fi signal, carpets and door thresholds.
- Multi-floor homes (each floor is ranked on its own).
- A mobile app; v1 is a CLI plus HTML report.

## 5. User stories and acceptance criteria

**US-1: Describe my home.** As an owner, I can describe my floor plan in a simple text file so that the tool understands my home.
- AC-1.1 Supported symbols: `#` wall, `.` floor, `P` power socket (on a wall), `W` sunny window (on a wall), `S` stair drop.
- AC-1.2 An unknown symbol or ragged rows give a clear error with the row and column.
- AC-1.3 A plan with no floor or no socket gives a clear error.

**US-2: Only safe spots.** As an owner, I only see spots that follow the maker's placement rules.
- AC-2.1 The dock's back is against a wall and a socket is within cord reach (default 1.5 m).
- AC-2.2 Clear floor of 0.5 m on each side and 1.5 m in front (defaults from the AEG manual, adjustable).
- AC-2.3 Not next to a sunny window, and at least 1.0 m from a stair drop.
- AC-2.4 Every rejected spot lists each rule it failed.

**US-3: Best spot first.** As an owner, I see the spots ranked by how well cleaning will go.
- AC-3.1 Each spot is simulated with: cleaning time, driving time, battery returns, mop-wash returns.
- AC-3.2 Ranking order: floor coverage first, then total run time, then the farthest return distance.
- AC-3.3 The same plan and settings always give the same ranking.

**US-4: See it on a map.** As an owner, I get a report I can open in any browser.
- AC-4.1 The report is one HTML file with no internet needed.
- AC-4.2 It shows the plan, the top 3 spots with the direction the dock faces, and how far each part of the home is from the best spot.
- AC-4.3 It lists the top spots with their numbers and a count of rejections by reason.

**US-5: Is my current spot costing me?** As an existing owner, I can enter where my dock is now and see minutes lost per run.
- AC-5.1 `--current ROW,COL` reports that spot's rank, run time and the difference from the best spot.
- AC-5.2 If the current spot breaks a rule, the report says which rules.

**US-6: Mop mode vs vacuum only.** As an owner, I can rank for my robot's mode.
- AC-6.1 `--mode mop` (pad wash every 15 min by default) and `--mode vacuum` (battery returns only).
- AC-6.2 Wash interval, battery runtime, clearances and cord reach can all be changed from the command line.

## 6. How it works

1. **Parse** the plan into a grid.
2. **Candidates:** each floor cell next to a wall, once per wall side (the dock faces away from that wall).
3. **Rules:** clearance box, socket reach, sunlight, stairs. Failed rules are kept as reasons.
4. **Simulate** from each valid spot: the robot cleans the nearest uncleaned cell next (a greedy coverage path on a grid), goes home when the battery or the mop-wash timer says so, and comes back to where it stopped.
5. **Rank and report.**

## 7. Assumptions and their sources

| Value | Default | Source |
|---|---|---|
| Side / front clearance | 0.5 m / 1.5 m | AEG support: "Installing the robotic vacuum's charge station" |
| Avoid direct sunlight; keep the front free; open wall | rule | eufy: "Robot vacuum dock placement guide" |
| Cell size | 25 cm | Close to a typical robot's cleaning width |
| Cleaning rate | 3.5 s per cell (about 1.07 m² per minute) | Assumption, in line with common spec sheets |
| Driving speed over cleaned floor | 0.3 m/s | Assumption |
| Mop pad wash | every 15 min, 2 min at the dock | Assumption, adjustable |
| Battery runtime | 150 min | Assumption, adjustable |
| Stair keep-away / cord reach | 1.0 m / 1.5 m | Assumptions, adjustable |

## 8. Risks

| Risk | Mitigation |
|---|---|
| A greedy path is not how a given brand plans its route | Rank is relative between spots on the same plan; the same planner is used for every spot |
| Users draw the plan wrong | Clear parse errors; examples to copy from |
| Rules differ by brand | Every rule distance is a flag |

## 9. Results (v1)

Full table: [RESULTS.md](RESULTS.md).

| Goal | Result |
|---|---|
| Run time at least 5% shorter than the median spot | **Not met.** 1.6% to 1.8% shorter in mop mode, under 1% in vacuum mode |
| At least 25% less driving to and from the dock (mop mode) | **Met.** 27% to 60% less on all three homes |
| 100% of recommended spots pass every rule | **Met.** Checked by test on every ranked spot |
| Every rejection explained | **Met.** 394 rejections across the examples, all with reasons |
| Under 10 seconds for 100 m² | **Met.** About 0.4 s for a 71 m² home; the 100 m² test passes |

## 10. What I learned

My starting hypothesis was that dock placement has a big effect on total cleaning time. The simulation says it doesn't: cleaning the floor takes most of the run, so even the worst rule-following spot is only 4% to 5% slower than the best.

Where placement does matter:

- **Wasted driving.** In mop mode the robot drives home every 15 minutes, and a good spot cuts that driving by roughly a third or more.
- **Reliability.** The farthest point the robot has to find its way home from drops from 18.75 m to 14.25 m in the apartment when the dock moves from the bedroom corner to the living room. Longer trips home mean more chances to lose its position, which is the failure support teams hear about.
- **Placement rules.** 69% of the wall spots (394 of 570) in the examples break at least one maker rule (cramped, no socket in reach, sunny window or stairs). This is likely the bigger source of real docking failures than distance.

So the stronger product bet is a **placement check in the robot's setup flow** (does this spot pass the rules, and how far is the farthest room?) rather than promising shorter cleaning time. That changes the v2 plan below.

## 11. Release plan

- **v1 (this repo):** CLI, HTML report, three example homes, tests, CI.
- **v2 ideas:** a pass/fail "dock spot check" for a setup flow, using the robot's own map; draw the plan in the browser; import a photo of a floor plan; add Wi-Fi and carpet layers; A/B test a "dock placement check" step in a robot's setup flow and measure return-to-dock failures.
