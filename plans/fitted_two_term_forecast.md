# Analysis plan, an out-of-sample test of the two-term forecast in the public data, and whether a forecast that includes the coach's last team is more accurate than one that does not

Written 2026-11-21 14:26, before any result (as stated in the plan).
File last modified 2026-11-21 14:25:10, when it was saved, and unchanged since; the 14:26 in its header is the minute of the run, whose script was saved at 14:26:03 and whose result was written at 14:26:05.

When this plan was written, none of the numbers below had been computed. The script is `code/two_term_forecast.py`, the result is written to `results/two_term_forecast.json` and the log is `results/two_term_forecast.log`. The numbers fixed in this plan are reported whatever the result. No existing script or result file is changed.

**Why.** The hiring expectation card puts the new team at the midpoint between the predecessor and the coach's last team, that is it sets the coach's weight at 0.5 and the weight of regression toward the league average at 0. On the seven appointments of the main data it wins four of the seven against both shrinking halfway and keeping the club's previous style (p = 0.094), and on the 121 appointments of the public data it is nearly the same as shrinking halfway (0.299 against 0.301). The two-term regression of the same day (`coach_term_before_appointment_heldout_shrinking.md`) estimates within the full sample a coach term of 0.22 and a regression term of 0.17, with the coach term about 0 under reassignment. So the midpoint card drawing level with shrinking may only mean that its weights are set wrongly, not that the coach's last team carries no information. This plan tests the latter question directly. The two weights are estimated on other leagues and then used to forecast the league that took no part in the estimation, to see whether a forecast that includes the coach's last team is more accurate than one that does not. This analysis was added after the main results, and it is to be described as such in the paper.

**What was known before this plan was written.** The card errors of `results/public_replication.json` (midpoint 0.299, shrinking halfway 0.301, keeping 0.312, copying 0.389, and none of 10,000 reassigned-coach placebos at or below the real value); the full-sample coefficients of the two-term regression in `results/coach_term_and_pretrend.json` (after ten matches a coach term of 0.22 with an interval of 0.12 to 0.31 and a regression term of 0.17, with the coach term averaging about 0 under reassignment and none reaching it); and the λ of `results/understat_share_of_way.json`. All of these are within-sample quantities. No forecast error on any held-out fold had been computed, nor the fitted forecast with the regression term only.

## Data and sample

- **Input.** `results/public_replication_panel.csv.gz`. The appointments are rebuilt as in `code/understat_share_of_way.py`, word for word (which in turn follows analysis three of `public_replication.py` word for word), giving 121 appointments on four coarse indicators standardized within league-season. a is the signature of the coach's last spell, p that of the predecessor's spell, and y the mean over the first ten matches of the new spell.
- **Reproduction check.** First the number of appointments and the error of the midpoint card are recomputed, and they must equal 121 and `hiring_card.mae.equal_blend` (within 1e-9). Otherwise the analysis stops.
- **League.** The part of the appointment's league-season code before the underscore, six in all.

## Forecasts, fixed in advance

Each cell is one indicator of one appointment.

1. Keeping, ŷ = p.
2. Shrinking halfway, ŷ = p ÷ 2 (fixed, not estimated).
3. Midpoint card, ŷ = (a + p) ÷ 2 (fixed, not estimated).
4. Regression term only, ŷ = p + g (0 − p), with g estimated by least squares over all cells of the training folds.
5. Two terms, ŷ = p + b_c (a − p) + b_m (0 − p), with b_c and b_m estimated together by least squares over all cells of the training folds (normal equations as in analysis one of `coach_term_and_pretrend.py`, without the noise correction).

## Cross-validation and error

- **Main specification, leave one league out.** Six folds. In each, the coefficients of forecasts 4 and 5 are estimated on the appointments of the other five leagues and used to forecast the appointments of the held-out league.
- **Second specification, leave one coach out.** All appointments of each hired coach are held out together, and the coefficients are estimated on the remaining appointments.
- **Error.** The mean absolute error over the four indicators of each appointment, averaged over the 121 appointments (the same basis as the card error of the public data). All five forecasts are reported.

## Tests, fixed in advance

All random numbers come from one generator, `numpy.random.default_rng(20261123)`, used in the order below.

1. **Main test.** Two terms against regression term only, leaving one league out. A paired sign-flip test on the differences in error by appointment (regression term only minus two terms), with 10,000 draws, one-sided, in the direction of two terms being more accurate. Also 10,000 resamples of whole coaches with replacement, giving a 95% interval of the mean difference.
2. **Secondary tests, done the same way.** Two terms against shrinking halfway, two terms against the midpoint card, two terms against keeping, and regression term only against shrinking halfway; and item 1 again when leaving one coach out.
3. **Reassigned-coach placebo.** The a of the appointments are reassigned at random 2,000 times, with no appointment allowed the record of its own coach (algorithm as in `understat_share_of_way.py`). For each reassignment the coefficients are estimated again and the forecasts made when leaving one league out, recording the error of the two-term forecast. Reported are the mean, the 2.5th percentile and the minimum of the reassigned errors, and the share at or below the real error.
4. **Coefficients by fold.** The range of b_c, b_m and g over the six folds, and the full-sample estimates.
5. **Carried over to the main data (descriptive, not a basis for any claim).** The b_c, b_m and g estimated on the full sample of 121 appointments are applied unchanged to the four families of the seven appointments of `results/hiring_cards.json` and of the three held-out appointments of `results/heldout_2025_26.json` (a, p and the realized values all taken from these two result files, with no licensed data read). Reported are the mean absolute errors of two terms, regression term only, the midpoint card, shrinking halfway, keeping and copying. On the seven appointments, paired sign-flip tests of two terms against shrinking halfway and of two terms against the midpoint card are also done (all 128 sign patterns, one-sided). The measure sets differ (four coarse indicators against family means of 33 measures), so this step looks only at direction.

## Reading, written in advance

- If the one-sided p of the main test is below 0.05 and the interval from resampling coaches excludes 0, it reads as "in leagues that took no part in the estimation, knowing the coach's last team forecasts better than not knowing it". This may go into the paper and the abstract, stating that it was added after the main results and uses four coarse indicators.
- If only one of the two conditions holds, it reads as consistent in direction but unclear, and it goes only into the results section and the appendix, leaving the qualifications on the card in the abstract and the conclusion unchanged.
- If neither holds, the paper states as it is that out of sample a forecast including the coach's last team is not seen to be more accurate. This goes into the appendix, leaving the qualifications on the card in the abstract and the conclusion unchanged.
- In every case the midpoint card (fixed weights, written before the appointment) remains the card of this paper, and its results against shrinking halfway and keeping are reported as before and not rewritten because of this analysis. The two-term forecast is fitted, and it is not called a card written before the appointment.
- If more than 5% of the reassigned errors in the reassigned-coach placebo are at or below the real error, this is reported as it is, and the readings above are lowered by one level.
- The results of step 5 on the seven and the three appointments are description only, and they are not used to support any claim that the two-term forecast is more accurate.
