# Analysis plan, whether the further the new coach's last team played from the club's previous style, the fewer points in the first ten matches

Written 2026-11-21 13:01, before any result (as stated in the plan).
File last modified 2026-11-21 13:02:23. The plan is unchanged since it was saved. The script was saved at 13:05:45 and the result was written at 13:05:55.

When this plan was written, none of the numbers below had been computed. The script is `code/style_gap_and_points.py`, the result is written to `results/style_gap_and_points.json` and the log is `results/style_gap_and_points.log`. The numbers fixed in this plan are reported whatever the result. No existing script or result file is changed.

**Why.** The question is why a club should care, since the analyses so far show that style follows the coach and that the team moves halfway toward his last team, but give no number tied to results. The existing test on results asks whether an early arrival of style foretells later points, and it is zero in both datasets. Here a different question, closer to the choice of a coach, is asked. For the coach a club hires, the further his last team's style is from the club's previous style (the larger the change asked for), are the points over the first ten matches lower?

**What was known before this plan was written.** The numbers already in `results/public_replication.json`, `results/understat_share_of_way.json`, `results/coach_term_and_pretrend.json` and `results/understat_early_vs_later.json`, that is 121 appointments, a share of the way of 0.32, a coach term of 0.22, a difference of −0.01 to +0.16 between the recovery in points after a change and that of matched teams, and ρ = 0.02 between an early arrival of style and later points. The relationship between style gap and points had not been computed for any appointment, and the distribution of the gap had not been looked at.

## Data and sample

- **Input.** `results/public_replication_panel.csv.gz`. Spells and appointments are built as in `code/understat_share_of_way.py`, word for word (121 appointments, four indicators standardized within league-season). First it is checked that the number of appointments is 121 and that λ at k = 10 differs from `results/understat_share_of_way.json` by no more than 1e-9. Otherwise the analysis stops.
- The seven appointments of the main data are too few, and this test is not done on them.

## Variables

- **Style gap, gap.** The mean absolute difference over the four indicators between the signature a of the coach's last team and the predecessor's signature p (the distance of Equation 3 of the paper, applied between a and p).
- **Points in the first ten matches.** Points per match over the first 10 matches of the new coach's spell (every appointment requires the new coach to complete at least 10 matches).
- **Expected points.** Cut points of teams whose coach stayed are taken as in the control of `code/understat_early_vs_later.py`, with the condition changed to the coach having managed at least 10 matches before the cut point and managing at least 10 more from it. The expectation for each appointment is the mean "points per match over the next 10 matches" of all control cut points whose total points over the 5 matches before the cut differ by at most 1 point from the total points of the predecessor's last 5 matches in this appointment. If fewer than 30 cut points qualify, the tolerance is widened to 2 points and the number of widenings is recorded.
- **Excess points, excess.** Points per match over the first ten matches minus expected points.
- **For description.** pre5, points per match over the predecessor's last 5 matches; and the total number of matches in the new coach's spell (the data window ends in 2018/19 and spells may be cut off, so this is description only).

## Estimate, fixed in advance

Random numbers come from one generator, `numpy.random.default_rng(20261125)`, used in the order below. There are 10,000 permutations, and the two-sided p is the number of permutations whose absolute correlation is at or above the absolute observed correlation, plus 1, divided by 10,001. Intervals take the 2.5th and 97.5th percentiles over 10,000 resamples of whole coaches with replacement.

1. **Main test.** Spearman ρ between gap and excess over the 121 appointments, with the two-sided p from permuting excess, and the resampling interval.
2. **Version without the expectation.** Spearman ρ and p between gap and points per match over the first ten matches minus pre5, for comparison only.
3. **Slope (description).** The least-squares slope of excess on gap with its interval from resampling coaches, converted into how many points over ten matches change for each 0.1 standard deviation more of gap.
4. **Two subsamples.** ρ and p of the main test separately for the 59 mid-season and the 62 season-start appointments.
5. **Minimum detectable correlation.** With two-sided α = 0.05 and power 0.8, r_mde = tanh(2.802 × √(1.06 ÷ (n − 3))).
6. **Description of confounding.** Spearman ρ between gap and pre5 (whether appointments with a large gap happen at clubs already in worse form); the mean, median and quartiles of gap.
7. **Length of spell (description).** Only appointments whose new spell started before the end of the 2017/18 season (with at least one full season still observable), reporting the point-biserial correlation between gap and whether the new coach completed 20 matches, with its permutation p.

## Reading, written in advance

- **Main test ρ < 0 and p < 0.05.** It reads as, in the public data, the larger the change of style asked for, the fewer points over the first ten matches relative to teams in the same form that kept their coach. This is a correlation and not causation, since clubs willing to hire coaches whose style is far from theirs may differ in themselves. The paper may present it as a pointer for choosing a coach, worded at the level of is associated with, and give the slope.
- **Main test p ≥ 0.05.** It reads as no sign, in these appointments and with these coarse indicators, that appointments with a large style gap take fewer points over the first ten matches. The interval of ρ and the minimum detectable correlation are reported, to make clear how large a relationship can be ruled out. It is not written as "changing style has no cost".
- **ρ > 0 and p < 0.05.** Reported as it is, read as appointments with a large gap taking more points over the first ten matches. Possible explanations are speculation only.
- The subsamples and the version without the expectation are discussed separately only when their direction is opposite to the main test. The length of spell is description only and does not go into the abstract.
- Whatever the result, it goes into the paper (a sentence or two) or into the appendix.

## Limitations, written in advance

- A gap measured on four coarse indicators is noisy, which pulls the correlation toward 0.
- Every appointment requires the new coach to complete at least 10 matches, so coaches dismissed earlier after a very bad start are excluded, which weakens a negative correlation.
- The control for expected points is matched only on the previous 5 matches, and for season-start appointments those 5 matches lie in the previous season.
- Clubs do not choose whom to hire at random.

## Reporting

Where the plan cannot be carried out literally, the most conservative reading is followed, and every departure is listed in the result file.
