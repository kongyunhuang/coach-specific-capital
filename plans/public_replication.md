# Analysis plan, external replication with public data on six leagues

Written 2026-11-12 12:03, before any result (as stated in the plan).
File last modified 2026-11-12 12:04:29. The plan is unchanged since it was saved. The script was written at 12:06 and first run at 12:06 for the team map and at 12:07 for all analyses (results 12:09:57).

When this plan was written, only
the field names, the list of team names and the number of matches of the two data sets had been looked at, and no
number about style, points or tests had been computed. The four analyses below are reported whatever they show. In
the paper this is an external check, kept apart from the main results on 33 dimensions.

## Data

- **Match statistics.** OpenML data set 43655 (a copy of Understat match statistics, licence CC0). Only the five
  complete seasons 2014/15 to 2018/19 are used, for the top divisions of England, Spain, Germany, Italy, France and
  Russia. The 2019/20 season is incomplete in the file and is not used.
- **Head coaches.** The games table of transfermarkt-datasets (licence CC0), for the same six leagues and five
  seasons, with the head coach of the home and away side on each match sheet.

## Team names and merge

- **Mapping rule.** Co-occurrences are counted over matches in the same league, on the same day and on the same side
  (home or away), and each Understat team name is mapped to the Transfermarkt club with the most co-occurrences. The
  string similarity of the two names is a second check. The whole mapping is printed in the log and saved as
  `results/public_replication_team_map.csv`, and every pair is checked by eye. A name with fewer than ten
  co-occurrences, or a Transfermarkt club taken by two Understat names, is flagged in the log and decided by hand.
- **Merge.** Matches of the two sources are joined on league, date, home club and away club, and the head coaches'
  names are attached to each team-match. Matches that cannot be joined are printed one by one and counted, and are
  not filled in.

## Style indicators

Four indicators per team-match, one per family.

1. Pressing. The team's own passes allowed per defensive action (the opponent's passes per defensive action of the
   team), with the sign flipped so that higher means more pressing.
2. Conceded to the opponent. The opponent's deep completions (passes completed within about 20 meters of the team's
   goal), with the sign flipped so that higher means the opponent was allowed less.
3. Build-up and retention. The opponent's passes allowed per defensive action against the team, that is the passes
   the team completes per defensive action of the opponent, not flipped, so that higher means the team keeps the ball
   more under the opponent's pressure.
4. Progression and chance creation. The team's own deep completions, higher meaning more progression.

All four are standardized within league-season, as in the main analysis.

## Spells and coaching changes

- **Spells.** A club's matches are sorted by date and a new spell starts whenever the head coach's name changes. The
  same coach continuing across seasons stays in one spell. This is the rule of the main analysis.
- **In-season changes.** As in the main analysis. The new spell starts after the club's first match of that
  league-season. Spells of three matches or fewer are treated as caretaker spells and do not count as a change. The
  predecessor is the nearest earlier spell that is not a caretaker spell. A change in which predecessor and new
  coach are the same person is a return and is not counted.

## Analysis 1, style travels with the coach

- **Sample.** Coaches with at least 15 matches at each of two different clubs, with spells adjacent in time forming
  a pair, as in the main analysis.
- **Statistic.** The mean absolute difference between the two spell signatures over the four indicators, and each
  indicator alone.
- **Null.** The pair of clubs is kept and one of the two spells is replaced by the spell of another coach of the
  same club (at least 15 matches), 20,000 permutations, random seed 20261115. The p-value is the share of permuted
  values at or below the observed one.
- **Two by two.** Same coach at different clubs (the observed value), consecutive coaches at the same club (each with
  at least 15 matches), and different coaches at different clubs (the mean of the null).
- **Reading.** A p-value below 0.05 for the four indicators together counts as support for "style travels with the
  coach". Results by family are reported whichever is significant. In the main analysis pressing and what is
  conceded are the clearest, and the check is whether they are the clearest here too.

## Analysis 2, results after a coaching change

- **Intention to treat (main version).** The cut is the first match after the predecessor's last, and matches under
  a caretaker count as treated. At least five matches before the cut and ten after are required in the same
  league-season. The outcome is points per match over the ten matches after minus the five before, whoever coaches
  them. Controls are all positions of a league-season with no change at the cut (same head coach at the cut and over
  the five matches before), kept whether or not a change follows. Matching is on points over the five matches before
  the cut, within one point (two if none is available), preferring not to reuse a club-season within a set, with
  1,000 sets and random seed 20261116. Reported are the means of the treated and control groups, the 95 percent
  range of the control, the one-sided p-value, and the two-sided 95 percent interval of the difference from a
  bootstrap over the treated changes (2,000 draws) that redraws the controls in every replicate. Points are computed
  from the scores in the Understat file.
- **Survivor version (sensitivity).** As in the main paper, at least 15 matches under the new coach and ten under
  the predecessor, with controls drawn from cut points inside uninterrupted spells of at least 25 matches (at least
  ten matches before the cut and 15 after), matched in the same way.
- **Reading.** If, in the intention-to-treat version, the rise of the teams that changed coach is not above that of
  the control (the interval of the difference includes zero or lies below it), the external check supports "the
  bounce in results is regression to the mean". If it is clearly higher, the paper reports an extra gain from
  changing coach in these leagues.

## Analysis 3, the hiring expectation card

- **Sample.** A coach with at least 15 matches at club A who then takes over club B and stays at least ten matches
  there. The predecessor is the nearest earlier spell at club B that is not a caretaker spell, with at least ten
  matches.
- **Target.** The mean of the four indicators over his first ten matches at club B.
- **Predictors.** Keeping the predecessor (the predecessor's signature), importing the coach (his signature at club
  A), shrinkage (the predecessor's signature times 0.5, that is halfway to the league average) and the equal-weight
  blend (half of each). The mean absolute error over the four indicators is reported.
- **Reassigned-coach placebo.** The coach's signature in the equal-weight blend is replaced at random by the
  signature of the coach of another appointment (a random permutation each time, never the coach himself), 10,000
  times, random seed 20261117, and the share of placebo errors at or below the real blend is reported.
- **Direction.** In each cell (indicator by appointment), whether the direction of the blend (the sign of the
  coach's signature minus the predecessor's) agrees with the realized one (the sign of the target minus the
  predecessor's), against a mean-reversion rule that predicts a move toward zero.
- **Reading.** If the equal-weight blend beats the shrinkage baseline and fewer than 5 percent of the placebo errors
  are at or below the real error, the external check supports "the accuracy of the card comes from the coach
  himself".

## Analysis 4, how fast the new style arrives (secondary)

- **Sample and estimator.** As in the main analysis, at least ten matches under the predecessor and 15 under the new
  coach, the baseline being the predecessor's mean without his last five matches and the target the new coach's mean
  from his eleventh match onward, projected on the four indicators. The pooled jump is the first match minus the
  mean of the five matches before the change.
- **Placebo.** Random cut points inside uninterrupted spells of at least 25 matches, with as many pseudo-changes per
  draw as there are real changes (all spells, one cut each, if there are fewer spells), 1,000 draws, random seed
  20261118.
- **Reading.** Single-match noise is large with four indicators. If the jump is not significant the paper says only
  that these coarse indicators cannot detect it, and does not treat this as evidence against the main result.

## What is not done

No missing match is filled in and no head coach's name is edited by hand, unless the same person is written in two
ways in the two records and a spell is cut wrongly as a result, in which case each such case is listed in the log.
