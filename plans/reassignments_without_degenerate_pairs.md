# Analysis plan, the reassignment null without degenerate pairs

Written 2026-11-18 16:54, before the computation (as stated in the plan).
File last modified 2026-11-18 16:54:29. The plan is unchanged since it was saved. The plan and its script were written together, and the analysis was run right after the saving (result 16:54:40).

**Why.** The seven appointments form a chain, and some "other coach's record" is exactly the predecessor's signature of another appointment (for example, O'Neil's predecessor at Wolves is Lopetegui's Wolves, and Lopetegui's own previous team is Wolves). When a reassignment gives this record to that appointment, a′ − p is zero and the card reduces to keeping the predecessor. A count made before this plan found 768 of the 1,854 reassignments that contain at least one such pair, and 974 when cases in which the same coach changed clubs are added.

**What was already known.** Over the first ten matches λ is 0.47 for the coaches' own records, and 0.29 on average and 0.43 at most over the 1,854 reassignments. The card error is 0.121 for the own records, and 0.194 on average and 0.128 at least over the reassignments, none of which is better than the own records. These numbers had not been computed without the degenerate pairs.

**Estimate, fixed in advance.**

1. Definition of a degenerate pair. When appointment i is given the record of coach j, the pair is degenerate if j's previous spell is the same spell as the spell of i's predecessor, or if j is the same coach as i's predecessor.
2. Reassignments that contain any degenerate pair are dropped. On the remaining ones, the mean, the maximum and the share at or above the own records of λ (first three and first ten matches, 33 measures, computed as in `halfway_by_match.py`) are recomputed, together with the mean, the minimum and the number no worse than the own records of the card error (four families, computed as in `figP_card_accuracy.py`).
3. Numbers only, with no new threshold.

**Reading, written in advance.**

- If the own records still rank first (λ above all remaining reassignments and error below all of them), the paper adds a sentence that the conclusion is unchanged without degenerate pairs, with the number of remaining reassignments and their mean.
- If they no longer rank first, the statements "ranks first" and "none is more accurate" in the draft and its Table 1 are rewritten accordingly.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
