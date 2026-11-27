# Analysis plan, how fast the part the coach brings arrives, match by match

Written 2026-11-18 15:31, before the computation (as stated in the plan).
File last modified 2026-11-18 15:31:38. The plan is unchanged since it was saved. The plan and its script were written together, and the analysis was first run right after the saving (result 15:31:41) and rerun at 16:14 to store the distributions of the reassignments.

**Why.** The axis of the first-match shift ends at the new coach's own style at the new club, so it answers "how fast the team becomes its new self" and not "how fast what the coach brings arrives". The latter should be answered by how the share of the way λ of the seven appointments changes with the number of matches, compared with the same curve when other coaches' records are used.

**What was already known.** Over the first ten matches λ = 0.47, and with other coaches' records the 1,854 reassignments average 0.29 with a maximum of 0.43. The early reading along the card's direction (four families, percentile among teams that kept their coach) averages the 71st, 75th and 82nd percentile after three, five and ten matches. λ over the first one, three or five matches had not been computed.

**Estimate, fixed in advance.**

1. The seven appointments, the 33 measures, the standardization, the signatures and the formula for λ as in `halfway_null.py`, changing only y from the mean of the first ten matches to the mean of the first k matches, k = 1, 3, 5 and 10.
2. For each k, λ is computed for the 1,854 reassignments as well, reporting the mean, the maximum and the share at or above the real value.
3. No new threshold of significance. The reading looks only at the shape of the curve.

**Reading, written in advance.**

- If the real λ is already close to its ten-match level at k = 1 or 3, and above the maximum of the reassignments at every k, it reads as "the part the coach brings arrives in the first few matches".
- If the real λ rises gradually with k, it reads as "the part the coach brings arrives gradually", and the paper says so.
- If at some k the real λ is not above the mean of the reassignments, the paper states that over those matches the coach's own direction is not yet visible.
- Whatever the result, it goes into the paper or its appendix.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
