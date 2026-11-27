# Analysis plan, four further checks (paired tests against keeping and copying, family shares of the first-match shift, other coaches' card directions, stricter thresholds)

Written 2026-11-18 18:00, before the computation (as stated in the plan).
File last modified 2026-11-18 18:01:25. The plan is unchanged since it was saved. The time in its header is about a minute earlier than the saving at 18:01:25, and the plan and its script were written together, the analysis running right after the saving (result 18:01:28).

**Why.** The existing data can answer four questions about the statistical method.

1. The card's advantage over keeping the predecessor ("nothing changes") and over copying the previous team has no paired test, only its advantage over shrinking halfway.
2. "54 percent from build-up" in the first-match shift may only reflect how the length of the axis is made up. The dimension in which predecessor and successor differ most naturally has the largest share, which does not show that build-up changes fastest.
3. The reference of the second reading rule is teams that did not change coach. Teams that changed coach move even when they do not move along their own coach's direction, independently of the particular coach, so the share that passes the 90th percentile along other directions may be above one in ten.
4. The predecessor threshold has been reported only in the relaxed direction (eight matches), not in a stricter one.

**What was already known.** For the seven appointments the card error is 0.121, against 0.193 for keeping the predecessor, 0.201 for copying and 0.157 for shrinking halfway, and against shrinking the card wins 4 of 7 (one-sided p = 0.094). The first-match shift is made up of build-up 54 percent, chance creation 30 percent, pressing 14 percent and restricting the opponent 2 percent. Along their own card's direction two of the seven appointments pass the 90th percentile after three matches. With a threshold of eight there are nine appointments and the card beats shrinking in 6 of 9 (p = 0.023). None of the four results below had been computed.

**Estimate, fixed in advance.**

1. For the seven appointments, the differences in error of the card against keeping the predecessor and of the card against copying, with the same paired sign-flip test as against shrinking halfway (one-sided, by size of the differences, over the 2^7 sign patterns).
2. The first-match shift split by family, reporting two things for each family, its share of the summed squared axis length over the changes and its share of the numerator of the shift. A ratio of the two above 1 means the family moves faster than the whole. Computed as in the event_terms of `round7_checks.py`, with the numerator net of the mean projection of the predecessor's last five matches.
3. Each of the seven appointments is given the card direction of each of the six other coaches (the direction toward the midpoint of a_j and p_i), with the reading after three, five and ten matches and its percentile in the mid-season reference (2,220 cut points), reporting the share of the 42 directions that pass the 90th percentile next to the share along the appointments' own directions. Computed as in `early_read_extras.py`.
4. With the predecessor threshold at least 12 and at least 15 matches, otherwise as in the card_block of `round16_checks.py`, reporting the number of appointments, λ, and the error of the card against shrinking halfway with the sign-flip p.

**Reading, written in advance.**

- Item 1 goes into Section 4.3 and Table 1 of the draft as it is.
- Item 2. If the share of the shift from build-up is clearly above its share of the axis length, the discussion keeps "build-up is what changes first at the new club". If the two are similar, it is rewritten as "the families move roughly together, and build-up has a large share because predecessor and successor differ most in build-up".
- Item 3 goes into Section 5 of the draft as it is, as the reference for false alarms of teams that changed coach moving along other directions.
- Item 4 goes into Appendix D of the draft as it is, next to the result for eight matches.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
