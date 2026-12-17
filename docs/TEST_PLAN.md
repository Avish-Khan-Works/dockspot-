# Test plan and traceability

Run everything with `python -m pytest`. CI runs the same on every push (Python 3.10 to 3.13).

## Approach

| Level | What it checks | Where |
|---|---|---|
| Unit | Parsing, each placement rule, the simulation's arithmetic on a corridor where the answer can be worked out by hand | `test_floorplan.py`, `test_rules.py`, `test_simulate.py` |
| Integration | Ranking on the example homes, the current-spot check, HTML and CLI output | `test_rank.py`, `test_cli_report.py` |
| Product metrics | The PRD goals that a test can hold: rule-following rate, dock-driving reduction, speed | `test_rank.py`, `test_rules.py` |
| Manual | Opening the HTML report in a browser and checking the map against the plan | `docs/example_report.html` |

## Traceability matrix

| Requirement | Tests |
|---|---|
| AC-1.1 symbols | `test_parses_symbols_and_size`, `test_examples_load` |
| AC-1.2 clear errors | `test_clear_errors` (unknown symbol, ragged rows), `test_cli_bad_plan` |
| AC-1.3 no floor / no socket | `test_clear_errors` |
| AC-2.1 wall behind, socket in reach | `test_candidates_have_wall_behind`, `test_spot_below_socket_is_valid`, `test_far_from_socket_rejected` |
| AC-2.2 side and front clearance | `test_side_clearance`, `test_front_clearance` |
| AC-2.3 sunlight and stairs | `test_sunny_window_rejected_unless_allowed`, `test_stairs_keepaway` |
| AC-2.4 every rejection explained | `test_every_rejection_has_a_reason` |
| AC-3.1 simulation parts | `test_corridor_exact_times`, `test_mop_mode_returns_to_wash`, `test_small_battery_triggers_charge_trip` |
| AC-3.2 ranking order, coverage first | `test_coverage_beats_speed`, `test_ranking_is_sorted_and_deterministic` |
| AC-3.3 deterministic | `test_ranking_is_sorted_and_deterministic` |
| AC-4.1 offline HTML | `test_html_is_self_contained` |
| AC-4.2, AC-4.3 map, top spots, reasons | `test_html_shows_top_spots_and_reasons`, `test_cli_writes_report` |
| AC-5.1 current spot rank and minutes | `test_current_valid_spot`, `test_cli_writes_report` |
| AC-5.2 current spot breaks rules | `test_current_rule_breaking_spot` |
| AC-6.1 mop and vacuum modes | `test_mop_mode_returns_to_wash`, `test_vacuum_mode_has_no_washes`, `test_cli_vacuum_mode_and_flags` |
| AC-6.2 adjustable settings | `test_cord_reach_is_adjustable`, `test_cli_vacuum_mode_and_flags`, `test_stairs_keepaway` |
| Goal: 100% rule-following | `test_ranked_spots_all_pass_rules` |
| Goal: 25% less dock driving | `test_best_spot_cuts_dock_driving` |
| Goal: under 10 s for 100 m² | `test_100_m2_home_ranks_fast` |
| Edge cases | `test_battery_too_small_is_a_clear_error`, `test_closed_room_lowers_coverage`, `test_dock_must_be_floor`, `test_current_must_be_floor`, `test_mode_must_be_known`, `test_cli_no_valid_spot` |

## Not covered

- Real robot maps (out of scope for v1).
- How closely the greedy route matches a given brand's planner. The PRD treats results as a comparison between spots on one plan, not as a prediction of a real run time.
