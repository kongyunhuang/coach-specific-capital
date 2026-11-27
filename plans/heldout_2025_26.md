# Analysis plan, held-out test on new appointments of 2025/26

Written 2026-11-10 10:47, before any held-out result (as stated in the plan).
File last modified 2026-11-10 10:55:30. The plan was saved at 10:45:41, a minute before the run started (10:46:42); during the run and before its result (10:49:52), only the header time was changed, from 10:55 to 10:47, a time after the start of the run; and the note at the end, headed 10:56, was added at 10:55:30, after the results.

**Why.** The hiring expectation card had so far been computed only on the seven appointments of 2022/23 to 2024/25,
and its weights and its scores came from the same appointments. The data folder also holds the opening weeks of the
2025/26 season (extracted on 2025-10-08, 70 Premier League and 80 LaLiga matches listed, with the head-coach field),
which no analysis had read. It is a ready-made held-out set.

**What is frozen.** Everything below is taken from the files of 2026-09-06 and is not changed in the light of the
held-out results.

- The 33 dimensions, those with a Spearman-Brown reliability above 0.4 in `results/reliability_results.csv`.
- The four families and the six sign-flipped dimensions.
- The family weights from `results/prediction_portability.json` (main specification, predecessor as the reference),
  0.528 for pressing and defensive line, 0.598 for conceded to the opponent, 0.403 for build-up and retention and
  0.493 for progression and chance creation.
- The inclusion rule. The new head coach has a spell of at least 15 matches at another club inside the 2022/23 to
  2024/25 window, and the predecessor at the hiring club has a spell of at least 10 matches inside the window.

**Units of the test.** Selected mechanically from the held-out data by the rule above, without picking. On 2026-11-10
only the head-coach field was read, and the rule selected three appointments, Thomas Frank (Brentford to Tottenham,
predecessor Postecoglou), Ange Postecoglou (Tottenham to Nottingham Forest, predecessor Nuno) and Nuno Espírito Santo
(Nottingham Forest to West Ham, predecessor Potter). If a complete season becomes available the rule stays the same
and every appointment it selects is scored.

**Target.** The mean of the four families over the new coach's first ten matches at the new club (the available
matches when there are fewer than ten), standardized within league-season, with the signs of the paper (higher means
more pressing or more possession).

**Main specification.**

1. Cards are written from 2022/23 to 2024/25 data only. The coach's previous signature is the mean of his spell at
   his previous club. The predecessor's signature is the mean of the predecessor's spell at the hiring club up to
   May 2025.
2. The held-out season is standardized with the mean and standard deviation of all matches of that league available
   in the held-out season.
3. Four predictors are compared, keeping the predecessor, importing the coach, the equal-weight blend (the primary
   predictor, with nothing estimated) and the blend with the frozen family weights.
4. Two kinds of numbers are reported. Direction, where the blend predicts a move from the predecessor toward the
   coach's previous signature, scored cell by cell (appointment by family) against a mean-reversion rule that
   predicts a move toward the league average. Error, the mean absolute error by family of the four predictors.

**Sensitivity checks, also fixed in advance.**

- Standardizing with the mean and standard deviation of the 2024/25 season.
- Extending the predecessor's signature with his matches of the held-out season before he was replaced (the card as
  it would be written on the day of the appointment).
- Looking only at the appointment with the most matches.

**Reporting.** Everything is reported whatever the result. The matches available are few (seven, four and two), so
the results are reported as interim. With a complete season the same script is rerun and the first ten matches are
the reference. No appointment, dimension or weight is added or removed in the light of the results.

**Note added on 2026-11-10 at 10:56, after the results, clarifying the background without changing any rule.** The
statement above that no analysis had read the held-out data means that its match statistics had never entered the
panel or any result (the panel holds six league-seasons and ends on 2025-05-25). The head-coach field of the match
information file had been read before.
