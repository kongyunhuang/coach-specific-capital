# Analysis plan, a points baseline for boards, and whether an early arrival of the new style predicts later results

Written 2026-11-12 11:53, before any result (as stated in the plan).
File last modified 2026-11-12 11:53:35. The plan is unchanged since it was saved; the analysis was run at 11:54 (result 11:54:49).

When this plan was written, no number of the four analyses below had been computed. Results are reported in the paper whatever they are.

**Why.** The form-matched control of the installation study selects on survival in two places. The treated group
keeps only changes in which the new coach lasted at least 15 matches, and a control cut point requires the same
coach to stay at least 15 more matches, so it compares survivors with survivors. The question a board asks is what
happens over the next ten matches if it does not act, which includes the cases in which the team does not recover
and changes coach after all. The intention-to-treat version below removes both selections.

## Analysis 1, intention-to-treat comparison of results (main analysis)

**Treated group.** The 54 in-season changes. The cut is the first match after the predecessor's last match, and
matches under a caretaker count as treated. At least five matches before the cut and at least ten after it are
required within the same league-season. The outcome is the team's points per match over the ten matches after the
cut minus the five before, whoever coached those ten. The five matches after are also reported.

**Control pool.** Every match position within a league-season at which the match and the five before it were under
the same coach (no change at the cut), with five matches before and ten after inside the same league-season. A
position is kept even if the team changes coach within the following ten matches, which is what intention to treat
means here.

**Matching.** On points over the five matches before the cut, within one point (two if none is available, with the
number of such cases recorded), preferring not to use the same club-season twice within a set. There are 1,000 sets,
random seed 20261113.

**Quantities reported.** Mean change in points per match in the treated and control groups, the 95 percent range of
the control, the one-sided p-value that the treated group exceeds the control, and the share of control positions
followed by a change of coach within ten matches.

## Analysis 2, a points baseline table (descriptive)

From the control pool of Analysis 1, by band of points over the previous five matches (0 to 2, 3 to 4, 5 to 6, 7 to
9, 10 or more), the mean points per match over the following ten matches with its 10th and 90th percentiles, and the
number of positions in each band. Where a band holds at least three changes, the mean of the treated group is
reported next to it. The table gives a board a reference for how many points to expect over the next ten matches
with or without a change.

## Analysis 3, the most a change of coach can buy

From the main result of the installation study (matched on points over the previous five matches, ten matches after
minus five before), the rise of the treated group minus the 2.5th percentile of the control distribution, as the
largest extra rise compatible with the control, converted to points over ten matches. The same is computed for the
intention-to-treat version of Analysis 1.

## Analysis 4, whether an early arrival of the style predicts later results (exploratory)

**Sample.** The 21 changes of the installation study.

**Variables.** Early arrival is the mean adoption index over the new coach's first five matches (by change, on the
same axis as the installation study). This axis uses the new coach's signature from his eleventh match onward, so
the analysis is retrospective and not a reading available during the season. Results are the points per match in
the new coach's 11th to 20th matches minus the predecessor's last five, for changes in which the new coach lasted at
least 20 matches. His first to tenth matches are also reported.

**Test.** Spearman correlation with a two-sided p-value from 10,000 permutations. The sample is small, so the result
is read as a direction only, and a correlation that is not significant is reported as no visible relation in this
sample.

## Reading, written in advance

- Analysis 1. If the rise of the teams that changed coach still equals that of the control in the
  intention-to-treat version, the paper says the conclusion holds without survival selection. If it is clearly
  higher, the paper reports that survival selection had hidden an extra gain from changing coach and rewrites the
  corresponding sentences.
- Analysis 2 is descriptive, with no test.
- Analysis 4 is reported whatever its sign and does not change the main conclusion.
