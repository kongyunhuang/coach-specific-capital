# Analysis plan, the size of the coach term once regression toward the league average is taken out, whether the team was already moving toward the coach before the appointment, and the shrinking baseline of the held-out season under the other standardization

Written 2026-11-21 12:48, before any result (as stated in the plan).
File last modified 2026-11-21 12:49:34. The plan is unchanged since it was saved. The script was saved at 12:56:23 and the result was written at 12:56:40.

When this plan was written, none of the numbers of the three analyses below had been computed. The script is `coach_term_and_pretrend.py`, the result is written to `results/coach_term_and_pretrend.json` and the log is `results/coach_term_and_pretrend.log`. The numbers fixed in this plan are reported whatever the result. No existing script or result file is changed.

**Why.** Three points are addressed.

1. Part of the share of the way λ is regression toward the league average. With other coaches' records λ is still 0.29, so "moved about halfway" would be read as all brought by the coach. The difference 0.47 minus 0.29 cannot stand for the coach's part, because that subtraction is not an additive decomposition. The proper approach is to estimate the move toward the coach's last team and the move toward the league average together in one regression.
2. The team may already have been moving toward the new coach's last team before the appointment (the club setting a direction first and then hiring), in which case the move after the appointment cannot be credited to the coach. The same quantity before the appointment needs to be looked at.
3. With the held-out season standardized by the 2024/25 means and standard deviations, the errors of only three forecasts had been computed, the card, keeping and copying, and not that of shrinking halfway, though shrinking halfway is the baseline the card finds hardest to beat.

**What was known before this plan was written.** For the seven appointments of the main data, λ after the first 1, 3, 5 and 10 matches is 0.66, 0.53, 0.45 and 0.47, with reassignment means of about 0.29 to 0.30 and a maximum of 0.43 at ten matches. Net of noise it is 0.46 at ten matches, with a reassignment mean of 0.25 and a maximum of 0.41. For the 121 Understat appointments λ after the first 1, 3, 5 and 10 matches is 0.28, 0.27, 0.31 and 0.32, with reassignment means of 0.14 to 0.18, and net of noise 0.24 against 0.11 at ten matches (`results/understat_share_of_way.json`, computed at 12:35 that day). In the held-out season under the main standardization, the errors of the four forecasts are keeping 0.304, copying 0.262, shrinking 0.294 and the card 0.229. Under the other standardization they are the card 0.312, keeping 0.326 and copying 0.352. No coefficient of any two-term regression had been computed, no λ before any appointment, and no error of shrinking halfway under the other standardization.

## Analysis 1, the two-term regression

- **Sample and quantities.** The main data follow `halfway_by_match.py` (seven appointments, 33 measures, with signatures and the means of the first k matches computed as before). Understat follows `code/understat_share_of_way.py` (121 appointments, four indicators). First λ at k = 10 is recomputed for each and compared with the values in `results/halfway_by_match.json` and `results/understat_share_of_way.json`. If either differs by more than 1e-9, the analysis stops and no result is produced.
- **Regression.** For k = 1, 3, 5 and 10, the cells of all appointments and all measures are pooled, and (y_k − p) = β_coach (a − p) + β_mean (0 − p) + residual is fitted by least squares without an intercept. β_coach is the share of the way toward the coach's last team when the team is allowed to regress toward the league average (0 after standardization) at the same time. β_mean is the share of shrinkage toward the league average.
- **Other coaches' records.** The main data use all 1,854 reassignments, and Understat 10,000 random reassignments (algorithm and random seed as in `understat_share_of_way.py`, generator `numpy.random.default_rng(20261122)`, so that all k use the same reassignments). Both terms are estimated again for each reassignment, reporting the mean, the 2.5th and 97.5th percentiles and the maximum of β_coach, and the share at or above the real β_coach.
- **Intervals.** For the main data, 10,000 resamples of appointments with replacement, and also 10,000 resamples of whole hiring clubs. For Understat, 10,000 resamples of whole coaches. The generator is `numpy.random.default_rng(20261123)`, used first for the main data and then for Understat. The number of resamples with a singular design matrix is reported separately and not counted in the intervals.
- **Net of signature noise (k = 10 only).** The sampling error of p enters the dependent variable and both regressors, and the sampling error of a enters the first regressor. With the sampling variances V_p and V_a of `halfway_noise.py` (the variance of each measure over the matches of the spell divided by the number of matches), ΣV_p + ΣV_a is subtracted from Σ(a − p)² in the normal equations, ΣV_p from the cross term Σ(a − p)(0 − p), ΣV_p from Σ(0 − p)², and ΣV_p from each of the two right-hand terms Σ(a − p)(y − p) and Σ(0 − p)(y − p), and then the two coefficients are solved. This is computed once for the real records and once for every reassignment.
- **Two Understat subsamples.** The 59 mid-season and the 62 season-start appointments each get the same regression and reassignments (reassigning only within the subsample), reporting only k = 3, 5 and 10.

**Reading, written in advance**

- If β_coach at k = 10 is above the 97.5th percentile of the reassignments and its interval excludes 0, it reads as the team, with regression toward the league average taken out, still moving β_coach of the way toward the coach's own last team. The paper then uses this number to show how much of "about halfway" belongs to the coach, reported alongside λ.
- If β_coach is not above the 97.5th percentile of the reassignments, or its interval includes 0, the paper states as it is that the move toward the coach's last team cannot be separated from regression toward the league average, and "moved about halfway" in the paper is changed to wording that does not attribute the move to the coach.
- If the mean of β_coach under reassignment is clearly not 0 (absolute value above 0.05), this is reported, with the statement that the two-term regression has not fully absorbed the mechanical part.
- How fast it arrives. β_coach at each k is read by the same criteria as in `understat_share_of_way.md`.
- If the noise-corrected result and the uncorrected one point in different directions, both are reported and the noise-corrected one prevails.
- β_mean is description only, and the card's weights are not changed on its basis. The equal weights of the card were fixed before the held-out appointments were scored, and the card is not refitted here.

## Analysis 2, before the appointment

- **Quantity.** For each appointment, the predecessor's spell is split into two parts by time, with the last 10 matches as the window before the appointment and the mean of the remaining, earlier matches as p₀. Appointments whose predecessor's spell has fewer than 15 matches (fewer than 5 earlier matches) do not enter this analysis, and the number remaining is reported. λ_pre(m) = Σ(y_pre,m − p₀)(a − p₀) ÷ Σ(a − p₀)², where y_pre,m is the mean of the last m matches of the window before the appointment, for m = 3, 5 and 10. For comparability, λ_post over the first 10 matches after the appointment is recomputed with the same p₀.
- **Reference.** The same reassignments (in the main data all reassignments among the remaining appointments; for Understat 10,000 random reassignments, generator `numpy.random.default_rng(20261124)`), reporting for λ_pre and for λ_post the reassignment mean, the 2.5th and 97.5th percentiles and the share at or above the real value. Also reported are the real λ_post minus λ_pre(10), and its interval from 10,000 resamples of appointments (main data) or of coaches (Understat).
- This is done once for the main data and once for Understat.

**Reading, written in advance**

- If λ_pre is within the central 95% of the reassignments, it reads as no sign before the appointment that the team was already moving toward this coach's last team, and the paper adds a sentence.
- If λ_pre is above the 97.5th percentile of the reassignments, it reads as the team already moving in his direction before the appointment, possibly because the club chose the direction first. The paper states this as it is, describes the move after the appointment as the difference between after and before, and explains this among the limitations.
- If fewer than 5 appointments remain in the main data, only the numbers are reported, without a conclusion, and Understat prevails.
- The window before the appointment contains the worst stretch of results before the predecessor's dismissal, when style may change because of results. This is only stated as a limitation, with no further adjustment.

## Analysis 3, the shrinking baseline of the held-out season under the other standardization

- Following word for word the sensitivity specification `sens_z_prev_season` of `heldout_2025_26.py` (held-out matches standardized with the 2024/25 means and standard deviations), the mean absolute error of shrinking halfway (the predecessor's signature times 0.5) is computed in addition to the three forecasts already there, keeping, copying and the card, and reported by family and overall. Also reported, under this specification, are the numbers of cells (out of 12) in which the card and shrinking halfway each get the direction right. First the errors of the card, keeping and copying under this specification are recomputed, stopping if they differ from `results/heldout_2025_26.json` by more than 1e-9.
- Also counted, from the results of the main specification, is how many of the 12 family forecasts of the held-out season fall within ±0.15 standard deviations of the realized value (the draft says "fewer in the held-out season" without giving the number).

**Reading, written in advance.** If the card's error is below that of shrinking halfway, both numbers are reported. If it is not, they are reported too, the sentence in Appendix E of the draft adds the number for shrinking halfway, and the original three numbers are not removed.

## Limitations, written in advance

- The two regressors of the two-term regression are correlated (both a − p and −p contain −p), so the coefficients will have a larger variance than λ. The main data have only seven appointments, so the intervals will be wide.
- The target of regression toward the league average is 0, and the possibility of regression toward the club's long-run mean is not distinguished.
- The analysis before the appointment shortens the predecessor's baseline, so p₀ is noisier than p.
- Understat has only four coarse indicators.

## Reporting

Where the plan cannot be carried out literally, the most conservative reading is followed, and every departure is listed in the result file.
