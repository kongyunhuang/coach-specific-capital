# Analysis plan, whether in the public data an early arrival of style foretells later points

Written 2026-11-21 03:35, before any result (as stated in the plan).
File last modified 2026-11-21 03:35:56. The plan is unchanged since it was saved. The script was saved at 03:37:13, the log was started at 03:37:17 and the result was written at 03:37:23.

When this plan was written, none of the numbers below had been computed. The script is `code/understat_early_vs_later.py`, the result is written to `results/understat_early_vs_later.json` and the log is `results/understat_early_vs_later.log`. The numbers fixed in this plan are reported whatever the result.

**Why.** The question is "so what", that is whether a new coach's style arriving early foretells later points. In the main sample this test (`board_baseline.md`, analysis four) has only 18 new coaches who managed at least 20 matches, with Spearman ρ = 0.16 and permutation p = 0.54, too few to tell. The public-data replication (`public_replication.md`) has six leagues over five seasons and 140 in-season changes with a predecessor of at least 10 matches and a new coach of at least 15, a much larger sample, but only four coarse indicators. This plan carries the definitions of analysis four of the main sample over to the public data, and adds a control of teams in the same form that kept their coach.

**What was known before this plan was written.** Only the numbers already in `results/public_replication.json`, that is 261 in-season changes, 140 with a predecessor of at least 10 matches and a new coach of at least 15, a pooled first-match shift of −0.010 (placebo p = 0.59), the mean position over matches 1 to 5 minus that before the change of 0.129, and the field names of the panel. The position over the first five matches had not been computed for any change. It had not been counted how many new coaches completed 20 matches, the points over matches 11 to 20 of these changes had not been computed, and neither had the change in points of teams that kept their coach on the same basis.

## Data and sample

- **Input.** `results/public_replication_panel.csv.gz`, the panel of each team in each match written by `public_replication.py` (six leagues, 2014/15 to 2018/19, Understat match statistics joined to Transfermarkt head coaches), with the spell number, the match order, the four indicators standardized within league-season (pressing, conceded to the opponent, retention, progression) and the points computed from the Understat scores. The raw data are not merged again and the panel is not changed.
- **Spells and changes.** As in `public_replication.py`, word for word. A spell is a club's run of matches sorted by date, broken whenever the head coach's name changes and not broken across seasons. An in-season change is a new spell that starts after the club's first match of that league-season. Spells of three matches or fewer are treated as caretaker spells, the predecessor is the nearest earlier spell that is not a caretaker spell, and a predecessor who is the same person as the new coach does not count.
- **Reproduction check.** First the number of changes with a predecessor of at least 10 matches and a new coach of at least 15, and the pooled first-match shift, are recomputed as in analysis four of `public_replication.py` and compared with `installation.n_events` (140) and `installation.jump` in `results/public_replication.json`. If the number differs or the shift differs by more than 1e-9, the analysis stops and no result is produced.
- **All events.** The events among the 140 above whose position axis is valid (see below).
- **Main test sample.** The events among all events in which the new coach managed at least 20 matches in that spell.

## Variables

- **Position axis.** As in analysis four of `board_baseline.py` and of `public_replication.py`. The baseline b is the four-indicator mean of the predecessor's spell without its last 5 matches, the target t is the four-indicator mean of all matches of the new coach's spell from the 11th onward, and u = t − b. The position of the new coach's k-th match is s_k = (N_k − b)·u ÷ |u|², where 0 means still in the predecessor's style and 1 means at the new coach's settled style. Events where |u|² is not positive are invalid.
- **Early arrival.** early5, the mean of s_k over the new coach's first 5 matches.
- **Form before the change.** pre5, points per match over the last 5 matches of the predecessor's spell.
- **Main outcome.** y, points per match over matches 11 to 20 of the new coach's spell minus pre5.
- **Further outcome.** y110, points per match over matches 1 to 10 of the new coach's spell minus pre5 (the further outcome reported in analysis four of the main sample).
- Matches 11 to 20 of the new coach may fall in the next season. As in the main sample, this is not treated separately.

## Estimate, fixed in advance

All random numbers come from one generator, `numpy.random.default_rng(20261121)`, used in the order below. Every permutation test uses 10,000 permutations, and the two-sided p is the number of permutations whose absolute correlation is at or above the absolute observed correlation, plus 1, divided by 10,001. Every interval is the 2.5th and 97.5th percentile of Spearman ρ over 2,000 resamples of the events with replacement.

**Part 1, main test.** Spearman ρ between early5 and y in the main test sample, with the two-sided p from permuting y, and the resampling interval.

**Part 2, control of teams in the same form that kept their coach.**

1. Control cut points. In spells of the same coach of at least 30 matches, a cut point c where this coach has already managed at least 10 matches before c and manages at least 20 more from c on. That is, he stays at the cut point and then completes at least 20 more matches. This mirrors the condition on the treated group, a predecessor of at least 10 matches and a new coach of at least 20. The change of each cut point on the same basis is points per match over matches 11 to 20 counted from the cut point, minus points per match over the 5 matches before the cut point. The six leagues are pooled into one control pool.
2. The expected change of each coaching change is the mean change on the same basis over all control cut points whose total points over the 5 matches before the cut differ by at most 1 point from the total points of the predecessor's last 5 matches in that change. If fewer than 30 cut points qualify, the tolerance is widened to 2 points and the number of widenings is recorded. A mean is taken rather than a random draw, so the result is deterministic.
3. The excess is y minus the expected change. In the main test sample, Spearman ρ between early5 and the excess, with the two-sided permutation p and the resampling interval, computed as in the main test.
4. Descriptive quantities. Spearman ρ between early5 and pre5 (whether early arrival is related to form before the change); the mean excess; the number of control cut points and of the spells they lie in; and the mean control change on the same basis by bands of total points over the previous 5 matches.

**Part 3, matches 1 to 10.** Over all events, Spearman ρ between early5 and y110 with the two-sided permutation p, description only.

**Part 4, quantifying the noise (description).**

1. Split-half reliability of the early position. Over all events, the Spearman correlation r between the mean of s_k over the new coach's matches 1, 3 and 5 and the mean over matches 2 and 4, converted to a five-match reliability by the Spearman-Brown formula 2r ÷ (1 + r). The two halves have different numbers of matches, so this is only an approximation.
2. Minimum detectable correlation. With two-sided α = 0.05 and power 0.8, using the Fisher z transform with the variance correction for Spearman of 1.06, r_mde = tanh(2.802 × √(1.06 ÷ (n − 3))), where n is the size of the main test sample.
3. Sensitivity. The half of the main test sample with |u|² at or above the sample median, that is the half in which the new coach's settled style lies furthest from the predecessor's and the position is least affected by single-match noise, with the main test and the control test redone (ρ and permutation p, without intervals).

**Part 5, list by event.** For every change of the main test sample, the club, the new coach, the predecessor, the league-season, early5, |u|², pre5, points per match over matches 11 to 20, y, the expected change and the excess, all written into the result file.

## Reading, written in advance

- **Main test and control test both p < 0.05 with ρ > 0.** It reads as, in the public data, the closer the first five matches are to the new coach's settled style, the larger the improvement in points over matches 11 to 20 relative to the predecessor's final stretch, and not because of differing form before the change. This is still a correlation and not causation, since the coach's quality or the fit of the squad may drive both the speed of arrival and points. The paper may write that an early arrival of style is a leading signal, worded at the level of suggests.
- **Main test p < 0.05 and control test p ≥ 0.05.** It reads as the relationship coming mainly from form before the change, that is teams in worse form recovering more afterwards, and it is not written as early arrival foretelling points.
- **Control test p < 0.05 and main test p ≥ 0.05.** Both numbers are stated as they are, read as visible only once the recovery of teams in the same form that kept their coach is subtracted, which is weaker evidence than the first case.
- **Both p ≥ 0.05.** It reads as no relationship between an early arrival of style and later points being visible in this sample and with these coarse indicators. The interval of ρ and the minimum detectable correlation are reported alongside, to make clear how large a relationship can and cannot be ruled out. It is not written as "early arrival is of no use".
- **ρ < 0 and p < 0.05.** It reads as early arrival being associated with worse later points, and it is reported as it is. Possible explanations (changing too abruptly, with the squad not keeping up, or the settled style itself being affected by results over matches 11 to 20) are speculation only, and the main conclusion is not rewritten on that basis.
- Whether the direction agrees with ρ = 0.16 in the main sample is reported as it is. The two samples have different indicators and are not pooled.
- Matches 1 to 10 and the sensitivity analysis do not change the reading on their own, and are stated as they are only when their direction is opposite to the main test.

## Limitations, written in advance

- The four coarse indicators have large single-match noise. The position s_k is a ratio, and the closer the new coach's settled style is to the predecessor's (the smaller |u|), the more the noise is amplified. Analysis four of the public replication has already shown that these indicators cannot detect the first-match shift (placebo p = 0.59). early5 is likewise noisy, and the correlation is pulled toward 0. Not significant does not mean no relationship, and the split-half reliability and the minimum detectable correlation are there to show this.
- The target t uses the new coach's matches from the 11th onward, which overlaps the results window of matches 11 to 20, so this is an analysis after the fact and not a reading available during the season, as in analysis four of the main sample.
- Only events in which the new coach completed at least 20 matches are used, so there is survivor selection. The control is taken under the mirrored condition, which offsets part of it but cannot remove it entirely.
- Matches under a caretaker (at most 3) lie between the predecessor's last 5 matches and the new coach's first match and enter no window. There is no such gap at the control cut points.
- The control pool is pooled across six leagues, and the expected change is not taken separately by league.

## Reporting

Where the plan cannot be carried out literally, the most conservative reading is followed, and every departure is listed in the result file. No existing script or result file is changed.
