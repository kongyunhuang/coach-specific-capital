# Analysis plan, the share of the way λ in the public data and how it changes with matches played

Written 2026-11-21 12:31, before any result (as stated in the plan).
File last modified 2026-11-21 12:32:05. The plan is unchanged since it was saved. The script was saved at 12:35:11 and the result was written at 12:35:17.

When this plan was written, none of the numbers below had been computed. The script is `code/understat_share_of_way.py`, the result is written to `results/understat_share_of_way.json` and the log is `results/understat_share_of_way.log`. The numbers fixed in this plan are reported whatever the result. No existing script or result file is changed.

**Why.** The draft's statements that "the team moved about half of the way toward the coach's last team" and that "after three matches it is about the same as after ten" rest only on the seven appointments of the main data, five of them in the summer, so for how fast the part the coach brings arrives after a mid-season change the draft says that it "remains open". The public-data replication (`public_replication.md`, analysis three) has 121 appointments over six leagues and five seasons, for which only the card's mean absolute error and the reassigned-coach placebo were computed. The share of the way λ was not computed, and nothing was split by number of matches or between mid-season and season-start appointments. This plan carries the λ of the main analysis (`share_of_way_by_match.md`, `halfway_noise_correction.md`) over unchanged to these 121 appointments.

**What was known before this plan was written.** Only the numbers already in `results/public_replication.json`. There are 121 appointments and 90 coaches. The card error is 0.299, keeping the club's previous style 0.312, copying 0.389 and shrinking halfway 0.301. The reassigned-coach placebo over 10,000 draws averages 0.338 with a minimum of 0.29997, none at or below the real value. The direction is right in 300 cells against 308 for mean reversion (484 cells in all), and the card beats shrinking halfway in 51% of appointments taken one by one. The draft had stated that of the 121, 59 were made during a season and 62 at the start of one. No λ of any kind had been computed, nor any quantity over the first 1, 3 or 5 matches.

## Data and sample

- **Input.** `results/public_replication_panel.csv.gz` (the panel of each team in each match written by `public_replication.py`, with the four indicators standardized within league-season, press, conceded, retention and progression). The raw data are not merged again and the panel is not changed.
- **Appointments.** As in analysis three of `public_replication.py`, word for word. A coach who, after the end of a spell of at least 15 matches at another club, takes over a new club and manages it for at least 10 matches. The predecessor is the most recent spell at the new club before him that is not a caretaker spell, and it must have at least 10 matches and not be his own. a is the signature of the coach's last qualifying spell and p the signature of the predecessor's spell, a signature being the mean of the four indicators over all matches of the spell.
- **Reproduction check.** First the number of appointments and the card error are recomputed as in analysis three, and they must equal 121 and `hiring_card.mae.equal_blend` (within 1e-9). Otherwise the analysis stops and no result is produced.
- **Mid-season and season start.** An appointment whose new spell starts with the club's first match of that league-season is a season-start appointment, and otherwise a mid-season one. The counts of the two are compared with the 59 and 62 of the draft. If they differ, this script's counts are reported as they are and the difference is listed separately in the result file, without stopping.

## Estimate, fixed in advance

All random numbers come from one generator, `numpy.random.default_rng(20261122)`, used in the order below.

1. **λ by number of matches.** For k = 1, 3, 5 and 10, y_k is the mean of the four indicators over the first k matches of the new spell, and λ_k = Σ (y_k − p)(a − p) ÷ Σ (a − p)², with the sums over the four indicators and all appointments. This is Equation 7 of the paper, unchanged.
2. **Other coaches' records.** The a of the appointments are reassigned at random 10,000 times, with no appointment allowed the record of its own coach (the algorithm of the placebo in analysis three), and λ is computed for all four k in each reassignment. Reported are the mean, the 2.5th and 97.5th percentiles and the maximum of λ over the reassignments, and the share at or above the real λ.
3. **Intervals.** 10,000 resamples of whole coaches with replacement (all appointments of a coach enter or leave together), recomputing the real λ_k each time, and reporting the 2.5th and 97.5th percentiles. The same interval from resampling appointments is reported for comparison.
4. **Two subsamples.** Steps 1 to 3 are redone separately for the mid-season and for the season-start appointments, with reassignment only within the subsample.
5. **Net of signature noise (k = 10 only).** By the formula of Appendix A of the paper, λ_c = (Σ (y − p)(a − p) − Σ V_p) ÷ (Σ (a − p)² − Σ V_p − Σ V_a), where V is the sampling variance of the signature on each indicator (the variance over the matches of the spell divided by the number of matches). It is computed once for the real records and once for each of the 10,000 reassignments, and reported as in step 2. This is done for the full sample and for both subsamples.
6. **Descriptive quantities.** For each appointment, the coach, club, predecessor, league-season, whether it was made during a season, |a − p|² and the numerators for the four k, written into the result file.

## Reading, written in advance

- The level of λ is not compared directly with the main data. There are only four coarse indicators here, with large single-match noise, and the noise of p enters both the numerator and the denominator, so λ is mechanically positive under reassignment. Only the difference between the real records and other coaches' records is compared.
- **Ten matches.** If the real λ_10 is above the 97.5th percentile of the reassignments, it reads as the coach's own record saying more than other coaches' records, in the public data too, about where the team goes, and the paper may describe it as a replication. Whether the interval from resampling coaches excludes the reassignment mean is reported separately as it is. If λ_10 is not above, the paper states as it is that the coarse indicators of the public data cannot show it.
- **How fast.** Find the first k at which the real λ_k is above the 97.5th percentile of the reassignments, and the first k at which the interval from resampling coaches excludes the reassignment mean. If |λ_3 − λ_10| is at most 0.10 and both are above the 97.5th percentile of the reassignments, it reads as "about the same after three matches as after ten" holding in the public data too. If λ rises with k and only the larger k separate, it reads as arriving gradually. If it is high first and lower later, this is stated as it is.
- **Mid-season.** The mid-season subsample is read on its own by the two items above. If it separates, the paper states from which match the part the coach brings is visible after a mid-season change. If not, the paper states that with this sample and these coarse indicators it is still not visible mid-season, keeping the sentence "remains open" and adding this result.
- If the noise-corrected result and the uncorrected one point in different directions, both are reported and the conclusion follows the noise-corrected one.
- Whatever the result, it goes into the paper or its appendix, with only the single most important number in the public-data column of Table 1.

## Limitations, written in advance

- Four coarse indicators, one per family, cannot show differences within a family.
- The appointments require the new coach to complete at least 10 matches, and those who did not are excluded.
- The same coach can have several appointments, and the same club can appear several times. Resampling coaches deals only with the former.
- Spells before 2014/15 are not in the data, so the coach's "last team" can only be one within the window.

## Reporting

Where the plan cannot be carried out literally, the most conservative reading is followed, and every departure is listed in the result file.
