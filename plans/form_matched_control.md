# Analysis plan, teams in equally poor form that kept their coach

Written 2026-11-10 11:25, before any result (as stated in the plan).
File last modified 2026-11-10 11:22:46, when it was saved, and unchanged since; the analysis was first run about a minute later, at 11:23:38, and the 11:25 in its header falls after the first result (11:24:20).

**Why.** Coaches are mostly replaced after a poor run. During such a run a team's style may drift away from its
usual level and return afterwards whoever is in charge, and the adoption index could read that return as the arrival
of a new style. The original placebo cuts uninterrupted spells at random matches and is not matched on form, so it
cannot answer this. The same control answers a second question, how much of the recovery in results after a change
is regression.

**Treated group.** The 21 in-season coaching changes of the installation study, with the same inclusion thresholds
and the same estimator (five matches before the change, a baseline of at least five further matches, at least 15
matches under the new coach, target from the eleventh match).

**Control pool.** The 63 uninterrupted spells of at least 25 matches, with the same candidate cut points as the
original placebo (at least ten matches before the cut and at least 15 after).

**Matching variable.** League points over the five matches before the cut (0 to 15), computed from the official
scores in the match information files.

**Matching rule.** In each repetition, one candidate cut point is drawn at random for each real change, among those
whose points over the previous five matches are within one point of the change, preferring not to use the same spell
twice within a repetition. If none is available the same spell may be reused, and if still none the tolerance is
widened to two points, with the number of such cases recorded. There are 1,000 repetitions with a fixed random seed.

**Quantities reported.**

1. Style. The pooled jump of the matched pseudo-changes with the same estimator, giving a null distribution matched
   on form, with its mean, its 95 percent range and the one-sided p-value of the observed jump of 0.490.
2. Results. Points per match and non-penalty expected-goal difference per match, each as the mean of the ten matches
   after minus the mean of the five before, and also with the five matches after. For the treated group the mean
   over changes, for the control the mean and 95 percent range over the 1,000 repetitions, and the one-sided p-value
   that the treated group exceeds the control.
3. Quality of the match. Mean points over the previous five matches in the treated and control groups, and the
   number of widened tolerances.

**Sensitivity.** Matching on the non-penalty expected-goal difference over the previous five matches (by deciles of
the treated distribution), and using ten matches before the cut.

**Reading, written in advance.** If the jump in style is still significantly above the form-matched null,
regression cannot explain it. If the recovery in results equals that of the control group, the bounce after a change
is mainly regression. If the treated group is clearly higher, the paper reports a real extra improvement after a
change. Either result goes into the paper.
