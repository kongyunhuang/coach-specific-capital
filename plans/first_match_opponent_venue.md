# Analysis plan, whether the first-match shift remains after adjustment for opponent and venue

Written 2026-11-18 13:27, before the computation (as stated in the plan).
File last modified 2026-11-18 13:30:50. The plan was saved at 13:27:26, before the analysis ran from 13:29 to 13:30:17, and at 13:30:50 only the header time was corrected, from 13:45 to 13:27.

**Why.** The limitations section of the draft said that the first-match analysis was not adjusted for the opponent and the venue of the first match, which pooling over 21 changes offsets only in part. If a new coach's first match happens to be against a weak side or at home, the style measures lean toward possession and a high line and could be read as a change of style. The portability test of the main analysis already has an opponent-adjusted version (the rz_ columns of `portability_rewire_v2.py`, residuals of a regression on the opponent's leave-one-out mean), while the first-match analysis does not.

**What was already known.** Portability holds after adjustment for the opponent (p no higher than 0.0015). The first-match shift is 0.490, with placebo p = 0.003 and form-matched p = 0.007. No first-match number had been computed on adjusted measures.

**Adjustment, fixed in advance.**

1. Each measure is first standardized within league-season, as in the main analysis.
2. For each measure, a least-squares regression within league-season on two terms, the opponent's leave-one-out mean of the same measure as produced against it in its other matches of that league-season (as in `portability_rewire_v2.py`, that is the mean on this measure of the other teams the opponent faced), and whether the team is at home. The residual is the adjusted value. The regression is fitted once over all team-matches, and the coefficients are shared by all league-seasons.
3. The 33 adjusted measures replace the original 33, and the first-match shift, the ceiling, the placebo (1,000 times) and the form-matched control (1,000 times) all follow the first_match function and seeds of `shape_360_analysis.py`, which already reproduces the main analysis, changing only the input columns.

**Reading, written in advance.**

- If the adjusted shift has p below 0.05 against the placebo and p below 0.05 against the form-matched control, it reads as "the first-match change remains after adjustment for opponent and venue". The paper deletes that sentence from its limitations and adds a sentence in Section 4.2 of the draft reporting the adjusted shift and the two p values.
- If only one of the two is passed, or neither, this is stated as it is, and the sentence in the limitations stays, with the numbers added.
- No change of adjustment, measures or sample in the light of the result.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
