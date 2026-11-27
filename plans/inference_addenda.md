# Analysis plan, additions to the inference

Written 2026-11-12 11:58, before any result (as stated in the plan).
File last modified 2026-11-12 11:59:05. The plan is unchanged since it was saved; the analysis was first run at 12:00. At 12:20 the script was extended to also write a summary of stored distances by type of pair, which this plan does not cover.

These analyses test no new hypothesis. They report the uncertainty and robustness of existing results more fully, and they go into the paper or
its appendix whatever they show.

1. **Two-sided intervals for treated minus control.** A bootstrap over the 21 changes of the installation study
   (2,000 draws, changes resampled with replacement), redrawing in each replicate a set of controls matched on points
   over the previous five matches by the rule of `form_matched_control.md`, and recording treated minus control for
   the jump in style, for points per match (ten after minus five before) and for non-penalty expected-goal
   difference per match. The 2.5th and 97.5th percentiles of the difference are reported. The upper end of the
   interval for points is the largest effect of a change that the data cannot exclude. The same is done for the
   difference in points of the intention-to-treat version (the 46 changes of `board_baseline.md`).
2. **The jump relative to its ceiling.** A bootstrap over the 21 changes (2,000 draws), recomputing in each
   replicate the pooled jump (first match, mean of matches 1 to 5, mean of matches 1 to 10, each minus the mean of
   the five matches before the change) and the ceiling 1 − (E_b + E_t)/D, with the three ratios and their 95 percent
   intervals. The 95 percent interval of the slope over matches 1 to 10 is also reported.
3. **Leave-one-out range and unweighted mean of the pooled jump.** The pooled jump recomputed without each change
   in turn, with its minimum and maximum, and the simple mean of the jumps of single changes with a bootstrap
   interval.
4. **The first-match jump by family.** The numerator of the pooled jump split into the four families, with the share
   of each, to see whether the jump is concentrated in the volume counts of pressing.
5. **Off the ball against on the ball, with a permutation that keeps the correlation among dimensions.** On the
   20,000 stored club-restricted permutations, the statistic is the mean ratio of observed to null difference over
   the 15 off-ball dimensions minus the mean over the 18 on-ball dimensions, with the one-sided p-value of the
   observed value in the permutation distribution, and the ratio and permutation p-value of each family. Also, how
   many of the six dimensions that survive the Benjamini-Hochberg correction are off the ball, and the correlation
   across spells between possession share and open-play passes conceded.
6. **Coach-by-coach ranks.** For each of the nine movers, the rank of the difference between his own two signatures
   among all alternatives with the same pair of clubs and another coach.

**Reading.** For item 1, if the upper end of the interval for points is large (for example above 0.2 points per
match), the paper states the largest effect the data cannot exclude and no longer writes that there is no bounce.
Item 2 decides the wording about the first match, and if the interval of the ratio lies clearly below 1 the paper
does not write that the shift is complete in the first match. For item 5, if the permutation test is not
significant, "mostly off the ball" in the abstract and conclusion becomes "most clearly pressing and what the
opponent is allowed".
