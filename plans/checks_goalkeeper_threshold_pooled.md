# Analysis plan, four further checks (goalkeeper measures, a predecessor threshold of eight matches, same-club reassignments, pooled points)

Written 2026-11-18 17:22, before the computation (as stated in the plan).
File last modified 2026-11-18 17:21:56. The plan is unchanged since it was saved; the analysis was first run at 17:23.

**Why.** The existing data can answer four questions.

1. Whether the first-match shift is only the goalkeeper switching to long passes. The largest single contribution is the goalkeeper's pass length, so "the new style arrives in the first match" may really mean "goal kicks go long from the first match".
2. The seven appointments of the card were selected by the rule that the predecessor managed at least ten matches, which excludes Diego Martínez (Las Palmas), whose predecessor managed nine, and Sánchez Flores (Sevilla), whose predecessor managed eight. Whether the conclusion holds with a threshold of eight.
3. After degenerate pairs are removed from the reassignment null, near-degenerate pairs from the same club remain (for example giving Moyes's record at West Ham to Potter's West Ham). Whether the own records still rank first when these are removed too.
4. What the gain in points is when the three samples are combined.

**What was already known.** The first-match shift is 0.49, with ceiling 0.487, placebo p = 0.003 and form-matched p = 0.007. Of the first-match shift, build-up carries 54 percent, and the goalkeeper's pass length is the largest single measure. For the seven appointments λ is 0.47 (first ten matches) and 0.53 (first three), and the card error is 0.121 against 0.157 for shrinking halfway. Without the 974 degenerate reassignments, 880 remain and the own records still rank first. The differences in points are −0.06 (−0.33 to +0.21) in the main sample, +0.07 (−0.01 to +0.16) in the public data and +0.18 (−0.12 to +0.48) in the open data. None of the four results below had been computed.

**Estimate, fixed in advance.**

1. Dropping the two measures goalkeeper pass length and goalkeeper long-pass share, the first-match shift, the ceiling, the ratio of shift to ceiling and the placebo and form-matched p values are recomputed on the other 31 measures with the first_match function of `round7_checks.py`.
2. With the predecessor threshold at eight matches and the selection otherwise as in `halfway_by_match.py`, on the resulting appointments (expected to be nine), λ over the first three and ten matches is compared with all reassignments (mean, maximum and share at or above the own records). The card error on the four families (family means as the mean of the standardized measures of each family in each match, computed as in `early_read_extras.py`) is compared with keeping, copying and shrinking halfway, with a paired sign-flip test of the card against shrinking halfway.
3. To the definition of a degenerate pair in `derangement_exclusion.py` one more condition is added, that j's previous spell and the spell of i's predecessor belong to the same club. Reported are the number of remaining reassignments, the maximum λ and the minimum card error among them, and whether the own records still rank first.
4. For the differences in points of the three samples, the standard error is backed out from each sample's 95 percent interval that also resamples the changes, by the normal approximation, and the samples are pooled with inverse-variance weights, reporting the pooled estimate and its 95 percent interval. Description only.

**Reading, written in advance.**

- Item 1. If the ratio of shift to ceiling is still at least 0.8 and both p values are below 0.05, the paper writes "it remains without the two goalkeeper measures". Otherwise the paper states that the first-match step comes mainly from the goalkeeper's distribution.
- Item 2. If λ is still above all reassignments and the card error is still the smallest, the paper writes "the conclusion is unchanged with a threshold of eight matches". Otherwise this is stated as it is.
- Item 3 is read in the same way as item 2.
- Item 4 goes into Section 4.2 and Section 5 of the draft as it is, replacing the statement that none of the three samples can be told from zero.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
