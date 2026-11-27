# Analysis plan, how many matches it takes to tell whether the new style has arrived, and two stronger baselines for the card

Written 2026-11-12 11:44, before any result (as stated in the plan).
File last modified 2026-11-12 11:44:59. The plan is unchanged since it was saved; the analysis was first run at 11:46.

When this plan was written, no number of the three analyses below had been computed. Results are reported in the paper whatever they are.

## Analysis 1, an early reading rule (main analysis)

**Question.** After a club changes coach, how many matches does it take to separate "the style is already different
from the predecessor's" from "normal fluctuation after a poor run ends", and at what false-alarm rate.

**Information that may not be used.** The new coach's eventual signature from his eleventh match onward, and
anything known only after match k. The statistic uses only the predecessor's baseline and the new coach's first k
matches.

**Treated group.** Of the 54 in-season changes (caretaker spells of three matches or fewer and returns of the same
coach already removed), those with at least ten matches under the predecessor and at least ten under the new coach,
expected to be 29. The new coach is not required to last 15 matches, so survival selection is lighter than in the
installation study. The 21 changes in which the new coach lasted 15 matches are reported as a sensitivity check.

**Statistic.** The predecessor's baseline b is the mean of his spell without its last five matches, as in the
installation study. With the mean of the new coach's first k matches, k from 1 to 10, the departure D_k is the root
mean square over the 33 dimensions of the difference between that mean and b, in within-league-season standard
deviations.

**Control.** The candidate cut points of the installation study, inside the 63 uninterrupted spells of at least 25
matches (at least ten matches before the cut and 15 after), 2,220 in total. For each treated change, 200 candidates
are drawn with replacement among those whose points over the five matches before the cut are within one point of the
change (two points if none is available), with the baseline defined by the same rule. Random seed 20261112.

**Quantities reported.**

1. For each k, the area under the curve, that is the probability that the D_k of a treated change exceeds the D_k of
   its matched controls, averaged over changes, with a 95 percent interval from a bootstrap over changes (2,000
   draws).
2. For each k, the threshold at the 90th percentile of the matched controls' D_k (a false-alarm rate of 10 percent),
   and the share of treated changes above it (the detection rate).
3. The main reading is the smallest k at which the area under the curve reaches 0.80. If it is not reached by k = 10
   the paper says that the two cannot be separated within ten matches.

**Secondary analysis, with the expected direction written in advance.** D_k and the area under the curve are
recomputed with the 15 off-ball dimensions only and with the 18 on-ball dimensions only. From the portability
result, the off-ball side is expected to separate earlier. The opposite result is reported as well.

## Analysis 2, the early reading along the card's direction (descriptive)

**Sample.** The seven appointments of the study window with a qualifying predecessor (new coach with at least ten
matches), and the three held-out appointments of 2025/26.

**Statistic.** On the four families, the difference between the card's equal-weight forecast f and the
predecessor's profile p is the direction the card gives. With the family means of the new coach's first k matches,
the reading is S_k = (mean_k − p)·(f − p) / ‖f − p‖². S_k = 0 means the team is still at the predecessor's position
and S_k = 1 means it has reached the forecast.

**Control.** The same direction vector f − p is applied to all 2,220 candidate cut points, with p replaced by the
spell mean before the cut, which gives the distribution of how far teams that kept their coach drift along that
direction.

**Quantities reported.** For each appointment, S_k at k = 3, 5 and 10 (the available matches for the held-out
appointments) and its percentile in the control distribution. Description only, with no pooled test, since there
are ten appointments.

## Analysis 3, two stronger baselines for the card

The equal-weight blend is more accurate than either of its sources, but this could come only from averaging two
noisy forecasts. The two baselines below test whether the coach's previous signature adds information.

1. **Shrinkage baseline.** The predecessor's profile shrunk halfway toward the league average, 0.5 p. It averages as
   the blend does, without using the coach.
2. **Reassigned-coach placebo.** The equal-weight blend with the coach's previous signature replaced by that of
   another mover, 0.5 a_j + 0.5 p with j not the coach himself. For the seven appointments of the study window, every
   reassignment in which no appointment keeps its own coach is computed, and the paper reports where the error of
   the real blend lies in that distribution (one-sided p, the share of reassignments with an error at or below the
   real one). For the three held-out appointments there are only two such reassignments, which are described.

The target is that of the cards in the study window, the family means of the first ten matches, with signs set so
that higher means more pressing or more possession. The data are read from `results/hiring_cards.json` and
`results/heldout_2025_26.json` without recomputing the cards.

## Reading, written in advance

- Analysis 1. If the area under the curve reaches 0.80 within the first matches, the paper states a rule with its
  false-alarm rate, "after k matches a departure above the threshold means the new style has arrived". If it takes
  eight to ten matches, the paper states that number. If it is not reached within ten, the paper states that single
  teams cannot be separated within ten matches and weakens its sentences about early checks.
- Analysis 3. If the equal-weight blend clearly beats both the shrinkage baseline and the reassigned-coach placebo,
  the coach's own previous signature carries information. If it beats only the shrinkage baseline, the gain comes
  mainly from new coaches moving teams in a common direction, and the paper changes its wording. If it beats
  neither, the forecasting gain of the card is downgraded and only the reading of direction is kept.
