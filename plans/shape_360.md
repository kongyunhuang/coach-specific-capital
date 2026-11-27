# Analysis plan, team shape and space from the 360 freeze frames, whether they travel with the coach, change in the first match and are forecast by the card

Written 2026-11-18, before any measure was computed from the 360 data (as stated in the plan, which gives no time).
File last modified 2026-11-18 12:13:14. The plan is unchanged since it was saved. The code for the measures was written at 12:17 and first run at 12:18.

**Why.** The paper's 33 measures all come from event aggregates, and the limitations section of the draft said that event data cannot see the defensive shape or pressing triggers while tracking data can. Every match of the licensed data comes with StatsBomb 360 freeze frames (2,280 matches, files `<match_id>_360.json` in the data folder), each recording the positions of the players visible in the frame and a few ready-made spatial fields (`num_defenders_on_goal_side_of_actor`, `distance_to_nearest_defender`, `line_breaking_pass`, `ball_receipt_in_space`). No earlier analysis had read the positional and spatial fields of these files. Measuring shape with them measures what the draft itself said it could not.

**What was already known.** Only the 360 file of one 2024/25 match had been opened to see its structure. No measure had been computed.

**Coordinates.** Positions in a freeze frame use the coordinates of the corresponding event, with the side performing the event attacking from left to right on a pitch of 120 by 80 yards, and `teammate` is relative to the actor. Before implementation this is checked on one match, for example the defending goalkeeper should be near x = 120 in the frames of the opponent's shots.

**Measures, per team and match, fixed in advance and not added or removed in the light of results.**

Shape without the ball. Frames of the opponent's on-ball events (passes, carries, receptions), looking at the team's visible outfield players (those with `teammate` false in the frame). A frame counts only if at least four defending outfield players are visible.

1. Line height, the median x of the team's visible outfield players, turned to the team's own direction of attack (x taken as 120 minus the value in the frame).
2. Depth of the block, the interquartile range of x of the visible outfield players.
3. Width of the block, the interquartile range of y of the visible outfield players.
4. Defenders on the goal side, the mean of `num_defenders_on_goal_side_of_actor` for the opponent's ball carrier.
5. Tightness, the mean of `distance_to_nearest_defender` for the opponent's ball carrier, sign flipped (larger means tighter).
6. Share of passes breaking the lines, the share of the opponent's passes with `line_breaking_pass` true, sign flipped.
7. Opponent receptions in space, the share of the opponent's receptions with `ball_receipt_in_space` true, sign flipped.

Shape with the ball. Frames of the team's own on-ball events, looking at the team's visible outfield players. A frame counts only if at least four of the team's outfield players are visible.

8. Height with the ball, the median x of the team's visible outfield players.
9. Width with the ball, the interquartile range of y of the team's visible outfield players.
10. Share breaking the lines, the share of the team's passes with `line_breaking_pass` true.
11. Receptions in space, the share of the team's receptions with `ball_receipt_in_space` true.
12. Space at reception, the mean of `distance_to_nearest_defender` for the team's receiver.

Each measure is standardized within league-season with the directions written above, so that larger means defending higher, tighter and harder to break through, or with the ball higher, wider and better at breaking through. Reliability follows the rule of the main analysis (split-half reliability over spells of at least ten matches, above 0.4 after the Spearman-Brown correction), and measures that fail are listed in the result file and dropped.

**Analyses, all following the existing methods and code of the main analysis, unchanged.**

1. Travel with the coach. The nine movers and 20,000 within-club permutations, reporting for each of the two shape families the ratio of observed to permuted distance with its one-sided p, and the vector test over the 12 measures together.
2. Change in the first match. The 21 changes during a season, with the first-match change, the placebo and the form-matched control computed on the 12 shape measures alone (the estimators of `adoption_index_final.py` and `bounce_vs_style.py`), and the first-match change over the 33 and the 12 measures together reported as well.
3. The card. The seven appointments, with the errors of the equal-weight blend on the two shape families against keeping the predecessor, copying the coach and shrinking halfway, and the 1,854 reassignments of coaches.

**Reading, written in advance.**

- If the ratio for shape without the ball is below 1 with p below 0.05, it reads as "the defensive shape travels with the coach", and Section 4.1 of the draft includes it with a figure. If the ratio is not below 1 or p is not below 0.05, the paper states that shape shows no stronger imprint of the coach than the event measures.
- If the first-match change of the shape measures has p below 0.05 against the placebo, it reads as "shape also changes in the first match". Otherwise this is stated as it is.
- If the card's error on the shape families is below that of the three other forecasts and fewer than 5 percent of the reassignments do better, the card holds for shape as well. Otherwise this is stated as it is.
- Whatever the results, they go into the paper or its appendix, with no change of measures, thresholds or sample in the light of the results.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure from the plan is listed in the result file.
