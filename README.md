<h1 align="center">Coach-Specific Capital</h1>

<p align="center"><b>What a head coach takes to the next club, and how fast it arrives</b></p>

<p align="center"><a href="https://coach-capital.pages.dev"><img src="assets/companion.gif" alt="Home page of the interactive companion. For three appointments of 2025/26, the map of expected change in pressing moves the whole way to the coach's last team and then back to the card's halfway point." width="100%"></a></p>
<p align="center"><sub>Home page of the interactive companion. For three appointments of 2025/26, the map of expected change in pressing moves the whole way to the coach's last team, as a profile comparison implies, and then back to the hiring expectation card, halfway between the club's previous style and the coach's last team.</sub></p>

<p align="center">
<a href="https://coach-capital.pages.dev"><img src="https://img.shields.io/badge/interactive%20companion-coach--capital.pages.dev-f5b83d?style=for-the-badge&labelColor=11201c" alt="Interactive companion at coach-capital.pages.dev"></a>
</p>

<p align="center">
<img src="https://img.shields.io/badge/SSAC%202027-full%20paper%2C%20soccer%20track-11201c" alt="SSAC 2027 full paper, soccer track">
<img src="https://img.shields.io/badge/main%20data-StatsBomb%20%C2%B7%20Premier%20League%20%2B%20LaLiga%20%C2%B7%202022%2F23%20to%202024%2F25-11201c" alt="Main data, StatsBomb, Premier League and LaLiga, 2022/23 to 2024/25">
<img src="https://img.shields.io/badge/replications-Understat%20%C2%B7%20StatsBomb%20open%20data-11201c" alt="Replications on Understat and StatsBomb open data">
<img src="https://img.shields.io/badge/companion-English%20%C2%B7%20Espa%C3%B1ol%20%C2%B7%20%E4%B8%AD%E6%96%87-a8741a" alt="Companion in English, Spanish and Chinese">
<img src="https://img.shields.io/badge/numbers%20checked-1%2C104-a8741a" alt="1,104 numbers of the paper checked against the shipped results">
<img src="https://img.shields.io/badge/python-3.10-a8741a" alt="Python 3.10">
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-a8741a" alt="MIT license"></a>
</p>

<p align="center">
<a href="#at-a-glance">At a glance</a> &nbsp;·&nbsp;
<a href="#findings">Findings</a> &nbsp;·&nbsp;
<a href="#interactive-companion">Companion</a> &nbsp;·&nbsp;
<a href="#using-the-card">Using the card</a> &nbsp;·&nbsp;
<a href="#how-the-study-works">Method</a> &nbsp;·&nbsp;
<a href="#whats-here">Repository</a> &nbsp;·&nbsp;
<a href="#data-and-licenses">Data</a>
</p>

<br>

<h3 align="center">Clubs hire coaches partly for how their past teams played.<br>We measure how much of that style comes with a new coach, how soon it shows,<br>and how a club should read his first results.</h3>

<br>

## At a glance

<table>
<tr>
<td align="center" valign="top" width="50%">
<h2>0.31 <sub>vs</sub> 0.39</h2>
standard deviations between one coach's two teams, against the same clubs under another coach<br><br>
<sub>9&nbsp;coaches · 20,000&nbsp;permutations · p&nbsp;=&nbsp;0.001</sub>
</td>
<td align="center" valign="top" width="50%">
<h2>22% <sub>and</sub> 24%</h2>
shorter distance between two teams when they share the coach, and when they share the club<br><br>
<sub>against teams that share neither · the club's part is as large</sub>
</td>
</tr>
<tr>
<td align="center" valign="top" width="50%">
<h2>0.47</h2>
of the way from the club's previous style toward the coach's last team, after ten matches<br><br>
<sub>7&nbsp;appointments · about a third in 317&nbsp;Understat appointments</sub>
</td>
<td align="center" valign="top" width="50%">
<h2>0.291 <sub>vs</sub> 0.368</h2>
forecast error of the hiring expectation card, against copying the coach's last team<br><br>
<sub>196&nbsp;later Understat appointments · shrinking halfway&nbsp;0.312 · p&nbsp;=&nbsp;0.005</sub>
</td>
</tr>
</table>

## Findings

Main data, StatsBomb data for the Premier League and LaLiga, 2022/23 to 2024/25. Distances are in standard
deviations within a league-season.

### 1. Part of a team's style travels with its coach

For the nine coaches who managed two clubs, the two teams differ by 0.31, against 0.39 when one of them is replaced by
the same club under another coach (permutation p = 0.001). They are closest in restricting the opponent (0.61 of
their distance with another coach) and pressing (0.77), while chance creation does not detectably travel. Sharing the
coach shortens the distance by 22 percent and sharing the club by 24 percent. Once squad value is taken out, the
pooled test among the nine coaches is no longer significant (ratio 0.84, p = 0.092), though on the coarse Understat
measures the 95 coaches' two teams stay closer (0.90, p < 0.001).

<p align="center"><img src="figures/fig3_what_travels.png" alt="Figure 3 of the paper. Pressing maps of Iraola's two teams and of the same clubs under other coaches, the distance between each of the nine coaches' two teams, and the ratio by family and measure." width="88%"></p>
<p align="center"><sub>Figure 3 of the paper. Before squad value is taken out, a coach's two teams play more alike than the same clubs under other coaches.</sub></p>

### 2. It shows within the first matches

Over the first ten matches teams moved 0.47 of the way from the club's previous style toward the coach's last team in
seven appointments of the main data, and about a third of the way in the Understat match data (0.32 in 121
appointments of 2014/15 to 2018/19, 0.34 in 196 of 2019/20 to 2025/26), so copying the coach's last team overstates
the change two to three times. After a mid-season change, style shifts in the new coach's first match (0.49,
p = 0.003), while points rise about as much as for teams in the same form that kept their coach (+0.58 against +0.64
per match).

<p align="center"><img src="figures/fig5_style_vs_points.png" alt="Figure 5 of the paper. Goalkeeper passes at Valencia before and after a change, the style shift and the points of the 21 mid-season changes against teams that kept their coach." width="88%"></p>
<p align="center"><sub>Figure 5 of the paper. In the main data, style shifts in the new coach's first match toward that coach's settled style, while most of the rise in points also occurs in teams in the same form that kept their coach.</sub></p>

### 3. A forecast can be written before an appointment and scored after it

The hiring expectation card, with no fitted parameters, puts the expected style of the first ten matches midway
between the club's previous style and the coach's last team. In the 196 later Understat appointments, retrieved after
the method was fixed, the card erred 0.291 against 0.368 for copying and 0.312 for shrinking the club's previous style
halfway toward the league average (p = 0.005), a margin that falls to 0.002 once squad value is taken out. The three
held-out appointments of 2025/26 serve as illustrations.

<p align="center"><img src="figures/fig6_card_accuracy.png" alt="Figure 6 of the paper. The seven appointments family by family, the share of the way by match, the error of the card against other forecasts, and the first matches as percentiles among teams that kept their coach." width="88%"></p>
<p align="center"><sub>Figure 6 of the paper. In seven appointments, on the 33 measures, the coaches' own last teams forecast the first ten matches better than any reassignment of them, and teams moved about halfway toward the coach's last team.</sub></p>

### Replications on public data

Understat match statistics with Transfermarkt coaches (six leagues, 2014/15 to 2018/19) also show style traveling with
the coach, most clearly in pressing. The first-match shift does not recur in the Understat match data (−0.01,
p = 0.59), and the 17 changes of the StatsBomb open data (five leagues, 2015/16) are too few to tell. In both public
datasets the interval of the gain in points includes zero, but with the changes held fixed against the control sets
teams that changed coach gained more (+0.07, p = 0.009, in the Understat match data and +0.18, p = 0.038, in the
StatsBomb open data), so a small gain cannot be ruled out.

## Interactive companion

<a href="https://coach-capital.pages.dev">coach-capital.pages.dev</a> applies the card, the early reading and the
points baseline to any of the 85 tenures of at least 15 matches and 48 clubs in the main data, in English, Spanish and
Chinese. Each view below opens the same page on the site.

<table>
<tr>
<td align="center" valign="top" width="50%">
<a href="https://coach-capital.pages.dev/#/club/432"><img src="assets/site_shortlist.png" alt="Shortlist page for Nottingham Forest, with the expected change for every candidate and the pressing map for one of them" width="100%"></a><br>
<b>Shortlist.</b> Where each candidate would take the club over the first ten matches, here Nottingham Forest.
</td>
<td align="center" valign="top" width="50%">
<a href="https://coach-capital.pages.dev/#/candidate/432/388"><img src="assets/site_card.png" alt="Hiring expectation card for Ange Postecoglou at Nottingham Forest, family by family" width="100%"></a><br>
<b>Expectation card.</b> Ange Postecoglou at Forest, family by family, with the first four matches of 2025/26.
</td>
</tr>
<tr>
<td align="center" valign="top" width="50%">
<a href="https://coach-capital.pages.dev/#/track/432/388"><img src="assets/site_reading.png" alt="Early reading for Nottingham Forest after four matches, 0.75 of the way along the card, 97th percentile" width="100%"></a><br>
<b>Early reading.</b> After four matches Forest were 0.75 of the way along the card, at the 97th percentile of teams that kept their coach.
</td>
<td align="center" valign="top" width="50%">
<a href="https://coach-capital.pages.dev/#/evidence"><img src="assets/site_evidence.png" alt="Evidence page, the share of the way after ten matches in the main data and in the public data" width="100%"></a><br>
<b>Evidence.</b> The key number behind each claim, with the method and its limits.
</td>
</tr>
</table>

## Using the card

1. **Before the appointment.** For each family of measures, take the club's previous style (the signature of the
   predecessor's tenure) and the coach's last team (the signature of the candidate's most recent completed tenure of
   at least 15 matches at another club); the card is their midpoint. In the main data four in five family
   forecasts fell within about 0.15 s.d. of the first ten matches, so smaller differences between candidates say
   little.
2. **In the first weeks.** The early reading projects the team's movement on the card's direction and places it
   among teams that kept their coach over the same number of matches. One such team in ten passes their 90th
   percentile at a single look, so a reading below it is weak evidence that the expected style has not arrived.
3. **When judging results.** Compare points with teams in the same form that kept their coach (Table 3 of the
   paper), not with the run that cost the predecessor his job.

## How the study works

<p align="center"><img src="figures/fig2_design.png" alt="Figure 2 of the paper, the study design from event data to four checks for a club" width="88%"></p>
<p align="center"><sub>Figure 2 of the paper. Study design, from event data to four checks for a club.</sub></p>

A tenure's style signature is the mean of its matches on 33 event measures in four families (restricting the
opponent, pressing, build-up and chance creation), each standardized within its league and season. The study then
runs four checks in the order a club meets them, the coach-specific capital, the hiring expectation card, the early
reading and the points baseline.

## What's here

| Folder | What it holds |
|---|---|
| `code/` | figure scripts, `verify_numbers.py`, the code of both replications, the later analyses of the Understat data (`understat_*.py`, `two_term_forecast.py`, `style_gap_and_points.py`, `coach_term_and_pretrend_understat.py`, `pretrend_later_understat.py`) and the squad-value analyses of the public data (`squad_value_*.py`) |
| `results/` | aggregate results behind every figure and table (JSON, CSV, NPZ null distributions, the Understat panel) |
| `figures/` | the nine figures of the paper, named by their numbers in the paper (fig1 to fig6, figS1 to figS3), with the scripts of the same names in `code/` |
| `supplement/` | the supplement to the paper, with its three figures |
| `plans/` | 31 dated analysis plans, all but two written before their analysis was run (dates in `plans/README.md`) |
| `data/` | not shipped; `data/README.md` describes the licensed tables and where the public data are downloaded |
| `assets/` | the animation and screenshots of the interactive companion shown above |
| `figure_table_map.md` | every figure and table with its script, result files and how to redraw it |

## Rerun

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python code/verify_numbers.py
```

`verify_numbers.py` reads only `results/` and compares 1,104 numbers of the paper and its supplement with the
files, including every cell of Tables 1, 2, 3, B1, C1, S2 and S4 and the rows of Table S3 whose results are shipped.
Figures S2 and S3 redraw from the repository alone; the other figure scripts also need the licensed data (see
`figure_table_map.md`).

The figures were checked with Python 3.10, numpy 1.26.4, pandas 2.2.2, matplotlib 3.9.3, scipy 1.15.3, mplsoccer
1.6.1, pyarrow 22.0.0 and pillow 11.3.0 (`requirements.txt` gives lower bounds only). With these versions and the
Arial font installed, each figure script writes the paper's PNG byte for byte. Text sizes follow the environment
variable `FIG_TEXT_SCALE`, whose default of 1.3 gives the size printed in the paper; `FIG_TEXT_SCALE=1` draws the
figures at the base size.

**Understat with Transfermarkt coaches.** About three minutes after the download.

```
python code/download_public_data.py      # OpenML data set 43655 and the transfermarkt-datasets games table, checksums checked
python code/public_replication.py        # results/public_replication.json, team map and merged panel
```

**StatsBomb open data, 2015/16.** About a minute and a half with eight processes, after the download of 1,823 event
files (about 0.5 GB).

```
python code/download_public_data.py      # needed for the Transfermarkt coaches, if not run above
python code/download_statsbomb_open.py   # match lists and event files into data/public/statsbomb_open_2015_16/
python code/open_event_replication.py    # results/open_event_replication.json and two derived files in data/
```

**Further analyses of the Understat data, 2014/15 to 2018/19.** A few seconds to half a minute each, after
`code/public_replication.py`.

```
python code/understat_early_vs_later.py | tee results/understat_early_vs_later.log
python code/understat_share_of_way.py
python code/two_term_forecast.py
python code/style_gap_and_points.py                  # reads results/understat_share_of_way.json
python code/coach_term_and_pretrend_understat.py     # the Understat part of the coach term and of the move before the appointment
```

**Later Understat seasons, 2019/20 to 2025/26.** The first script reads archived copies of Understat pages from the
Internet Archive into `data/public/understat_archive/`, four seconds between requests. By default it takes the
snapshots the paper used, listed in `results/understat_archive_snapshots.json`; with `--rediscover` it picks them
again by the original rules. Files already in that folder are not replaced unless `--overwrite` is given. The archived
pages, the parsed table, the merged panel and the team-name map stay under `data/` and are not shipped. The analysis
scripts take about half a minute together.

```
python code/understat_archive_fetch.py            # network access to web.archive.org for archives not yet downloaded
python code/understat_out_of_time.py              # results/understat_out_of_time.json, merged panel and team-name map in data/
python code/understat_out_of_time_overlap.py
python code/understat_out_of_time_sensitivity.py
python code/pretrend_later_understat.py           # the move before the appointment in the later appointments
```

**Squad value from Transfermarkt.** The first script downloads the player valuation, appearance and player tables of
transfermarkt-datasets (about 57 MB) into `data/public/transfermarkt_values/`; the second builds the squad value of
every club-season into `data/squad_value_club_season.csv` and its coverage into `results/squad_value_build.json`. The
analyses also read the merged panel of the later seasons, so they run after `code/understat_out_of_time.py`, and take
about half a minute together.

```
python code/squad_value_fetch.py                  # network access to the transfermarkt-datasets file host
python code/squad_value_build.py
python code/squad_value_strength_public.py
MIN_MINUTE_SHARE=0.5 python code/squad_value_strength_public.py   # the check on four club-seasons with incomplete appearance records
python code/squad_value_coachpair_public.py       # the test over the 95 Understat coaches with squad value taken out
```

Run on the files the paper used, both replications and the later analyses of the public data reproduce every number
of their shipped results. The fetch of the later seasons reads by default the archived copies the paper used;
snapshots picked again with `--rediscover` may differ, and the results of the later seasons then need not agree to
the last digit. Two steps of the open-data replication compare it with the licensed main data; they are not in the
shipped code and their aggregate results stay in `results/open_event_replication.json` (`step0_bridge`,
`pooled_two_samples`). The analyses of squad value in the main data and the cards of Table 2 read the licensed data,
so only their results are shipped (`results/squad_value_strength_main.json`,
`results/squad_value_strength_sensitivity.json`, `results/tottenham_candidates.json`). Download times were not
measured, and the run times above were measured on an Apple M4 laptop.

## Data and licenses

The main data are licensed from StatsBomb and are not redistributed here, neither the event files and team-match
statistics themselves nor any table derived from them that carries match or team identifiers. The main analysis code
is not included, because it reads the licensed data. From the main data, `results/` holds aggregate results only,
such as pooled statistics, tenure-level means and null distributions; `results/install_event_curves.csv`, for
example, gives the curves of the 21 changes by change and match relative to the change, labeled by club and coach,
without match or team identifiers. From the
public data, `results/` also holds the merged Understat team-match panel of 2014/15 to 2018/19
(`results/public_replication_panel.csv.gz`) with its team-name map, shipped so that the public-data results can be
rerun. The public datasets are downloaded by the scripts above under their providers' terms (CC0 for
OpenML 43655 and transfermarkt-datasets; StatsBomb open data under the user agreement in its repository, which asks
users to name StatsBomb as the source). The later Understat seasons are read from Internet Archive copies by
`code/understat_archive_fetch.py` and are not redistributed here, neither the archived pages nor the parsed table, the
merged panel or the team-name map; only the list of snapshots read, `results/understat_archive_snapshots.json`, is
shipped, with the league, season, kind of page, archive timestamp and number of team-matches of each. The player
valuations and appearances behind squad value are downloaded from transfermarkt-datasets by
`code/squad_value_fetch.py` and are not redistributed either; `results/squad_value_build.json` keeps only their
coverage. The code is released under the MIT License (`LICENSE`), which covers the code only.

## What this study does not claim

- Not that a team's style belongs to its coach; the club keeps about as large a part.
- Not that the coach-specific capital holds net of team strength; among the nine coaches the pooled test is no longer
  significant once squad value is taken out (ratio 0.84, p = 0.092).
- Not that the first-match shift is general; it is a pooled result of 21 changes in the main data, absent in the
  Understat match data and undecided in the StatsBomb open data.
- Not that changing coach cannot help results; the comparison bounds the gain, and a gain above about 0.2 points per
  match is unlikely in the main data.
- Not that the card is a validated forecasting tool; on 33 measures it rests on seven appointments it was developed
  on and three short held-out appointments, and on four coarse measures it reliably beats shrinking halfway only in
  the later Understat appointments, and by a margin that squad value removes.
- Not that an early arrival of style predicts points, and not that a club chose well.

Authors withheld for review.
