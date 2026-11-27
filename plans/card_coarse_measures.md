# Analysis plan, the hiring expectation card recomputed with coarse measures

Written 2026-11-17 14:50, before any result (as stated in the plan).
File last modified 2026-11-17 15:00:18. The plan and its script were written together and the plan was saved at 14:50:46, two seconds before the analysis ran (14:50:48 to 14:51:01), and at 15:00:18 only the header time was corrected, from 15:10 to 14:50.

**Why.** In the public replication the card's equal-weight blend was no better than shrinking the predecessor halfway toward the league average (0.299 against 0.301), and the draft stated on that basis that the card needs detailed style data. That sentence is so far a conjecture, because the public sample differs from the main sample in three things at once, the coarseness of the measures, the leagues and period, and the number of appointments. Here the seven appointments of the main sample are kept fixed and only the measures are made coarse, to see whether the gain remains, which isolates the coarseness of the measures.

**Data.** Only the existing panel, `data/panel.parquet` and `data/spells.parquet`, and no new data. The appointments are the seven with a qualifying predecessor in `results/hiring_cards.json`.

**Coarse measures, one per family, matching the four of the public replication.**

- Pressing, `team_match_ppda`, sign flipped.
- Conceded to the opponent, `team_match_deep_completions_conceded`, sign flipped.
- Build-up and retention, the opponent's `team_match_ppda` in the same match (the passes the opponent allows the team per defensive action), not flipped.
- Progression and chance creation, `team_match_deep_completions`, not flipped.

Standardization, spell means, means over the first ten matches, the four predictors (keeping the predecessor, importing the coach, the equal-weight blend and the predecessor shrunk halfway) and the 1,854 reassignments of coaches all follow `early_read_and_card_baselines.py`, unchanged.

**Main quantity.** The relative gain G = 1 − blend error ÷ shrinkage error. With the 33 measures G = 1 − 0.121 ÷ 0.157 = 0.23.

**Reading, written in advance.**

- If G with the coarse measures is at most 0.06 (less than a quarter of the full version), the gain has essentially vanished, the sentence that the card needs detailed style data has evidence from the same sample, and the paper keeps it and cites this result.
- If G with the coarse measures is at least 0.17 (three quarters of the full version or more), the coarseness of the measures does not explain the null result of the public sample, the sentence in the paper is changed to "the cause is unclear", and the paper states that the gain on seven appointments may be optimistic.
- In between, it reads as a partial explanation, and the paper writes "depends in part".

**Secondary analysis.** Four-measure sets are formed by drawing one of the 33 measures at random from each family, 2,000 times, and the distribution of G is reported (median and 5 to 95 percent range), to show the effect of keeping only one measure per family independently of the particular four chosen above. The reassignments of coaches under the coarse measures are reported as well (how many are no worse than the real assignment).

**Reporting.** The result is written according to the band it falls in, with no change of measures, thresholds or appointments. The three held-out appointments are computed in the same way, for description only.
