# Analysis plan, two additions to the early reading

Written 2026-11-18 16:44, before the computation (as stated in the plan).
File last modified 2026-11-18 16:44:51. The plan is unchanged since it was saved. The plan and its script were written together, and the analysis was run right after the saving (result 16:45:36).

**Why.** Two points are addressed. First, "above the 90th percentile, only one in ten teams that kept their coach is a false alarm" holds for a single reading, while the reading rule in Table 2 of the draft has the club read the team at matches 3, 5 and 10, and several looks give more false alarms. Second, Tottenham was a summer appointment, and its 57th percentile after seven matches uses the mid-season reference. It had not been checked against the across-summer reference, as the five summer appointments of the study window had been.

**What was already known.** The mid-season reference has 2,220 cut points, and the seven appointments average the 71st, 75th and 82nd percentile after three, five and ten matches. The summer reference has 52 cut points (37 spells), the readings of the study window did not fall below the 90th percentile under the summer reference, and Arrasate passed it under the summer reference. Tottenham after seven matches is at the 57th percentile of the mid-season reference. The false-alarm rate of several readings had not been computed, nor Tottenham's percentile under the summer reference.

**Estimate, fixed in advance.**

1. False-alarm rate of several readings. For the card direction of each of the seven appointments, on the 2,220 mid-season cut points, the readings after three, five and ten matches and their percentiles within the same reference, counting the share of cut points with at least one percentile strictly above 0.90. This share is averaged over the seven directions and reported with its minimum and maximum. The share for a single reading (ten matches) is reported for comparison.
2. Tottenham under the summer reference. With the predecessor, the coach's previous team and the first seven matches of the held-out card of 2025/26 (`results/heldout_2025_26.json`), with direction and reading as in `early_read_and_card_baselines.py`, against the summer cut points that have at least seven matches of the new season, reporting the percentile. The 57 percent is also reproduced on seven matches with the mid-season reference.
3. Measures, standardization, cut points and directions all follow the second part of `round7_checks.py`, with no change to existing scripts.

**Reading, written in advance.**

- The false-alarm rate goes into Section 5 and Table 2 of the draft as it is, for example "reading once at matches 3, 5 and 10, about X of the teams that kept their coach cross the line at least once".
- If Tottenham stays below the 90th percentile under the summer reference, the paper writes "below the line under both references". If it crosses it, the sentences about Tottenham are rewritten accordingly.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
