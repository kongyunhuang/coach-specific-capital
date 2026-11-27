# Analysis plan, testing the hiring expectation card as a ranking of candidates

Written 2026-11-18 13:24, before any ranking was computed (as stated in the plan).
File last modified 2026-11-18 13:30:50. The plan and its script were written together and the plan was saved at 13:24:32, 37 seconds before the result (13:25:09), and at 13:30:50 only the header time was corrected, from 13:35 to 13:24.

**Why.** The first rule of Section 5 of the draft is "look for candidates whose previous team went beyond the target", and the limitations section said this rule had not yet been tested on a ranking of real candidates. The card's forecast is (A + P) / 2, so ranking candidates by how close their card lies to a target T is the same as ranking them by how close A lies to 2T − P, which is the first rule itself. In the seven appointments, the style Y that the team actually played over its first ten matches is known. Taking Y as the club's target, the question is whether the card ranks the coach the club actually hired near the top.

**What was already known.** The pooled reassignment test (none of the 1,854 ways of giving the coaches' records to other appointments was more accurate than the real assignment). No ranking of the candidates of any single appointment had been computed.

**Candidate pool, fixed in advance.**

1. Main analysis. All spells of at least 15 matches in the window that had ended before the start date of the appointment, excluding spells at the hiring club and keeping only each coach's most recent spell. The hired coach is represented by his previous spell as used in the paper (the one his card uses).
2. Secondary analysis. Only the seven of the nine movers who make up the seven appointments (one previous team each), that is one in seven.

**Ranking and statistics, fixed in advance.**

- The card of each candidate j is 0.5 × A_j + 0.5 × P, with A_j and P the four family means (33 measures, standardized within league-season, as for the paper's card), and its error is the mean absolute difference from Y over the four families. The smaller the error, the higher the rank.
- For each appointment, the rank and percentile of the hired coach are reported (rank minus one over the number of candidates minus one, 0 meaning first).
- Main test, the mean percentile over the seven appointments. Under the null the rank in each appointment is uniform on 1 to n and independent across appointments, with 100,000 simulations, and the one-sided p is the share of simulated means no larger than the observed one. The number of appointments in which the hired coach ranks in the top 10 percent is reported as well.
- Secondary test, with one in seven, the number of first places and the mean rank, and the share of all 5,040 assignments whose mean rank is no larger than the observed one.

**Reading, written in advance.**

- If the main test gives p below 0.05, it reads as "with the actual style as the target, the card ranks the coach the club hired near the top of the candidates". The paper replaces the sentence in its limitations that this has not been tested with this result, and adds a sentence on the boundary of the pool (only coaches with a record in the window, not the club's actual shortlist).
- If p is not below 0.05, the paper states that the card does not rank the hired coach significantly near the top, keeps the sentence in its limitations and adds this number.
- Whatever the result, it goes into the paper or its appendix, with no change of pool, statistic or appointments in the light of the result.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
