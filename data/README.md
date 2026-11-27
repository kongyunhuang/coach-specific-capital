# Data

Everything under `data/` except this file is ignored by git, so nothing downloaded or generated here is shipped.

## Licensed data (not shipped)

Nothing from StatsBomb's licensed data is redistributed in this repository, nor is any table derived from it that
carries match or team identifiers; `results/` keeps only aggregate results of the main data. The main analysis runs on
the derived tables below, which are built from licensed StatsBomb data, so they are **not shipped**. They can be made
available on reasonable request for verification, subject to the data license.

| File | One row per | Rows | Content |
|---|---|---|---|
| `panel.parquet` | team-match | 4,560 | match and team identifiers, season, the head coach on the day, and every StatsBomb team-statistics field for that match (184 columns); 33 of them are the style dimensions |
| `spells.parquet` | coach-club tenure | 144 | club, coach, first and last match date, number of matches, seasons covered, tenure identifier (`spell_id`) |
| `change_events.csv` | in-season coaching change | 54 | club, season, new coach and predecessor with their tenure identifiers and match counts; the analyses of the first-match shift and of points keep the 21 changes whose predecessor's and new coach's tenures are both long enough |
| `minutes_panel.csv` | player-team-match | 69,922 | minutes played, from the position clocks in the line-ups |
| `team_match_index.csv` | team-match | 4,560 | coach identifiers per match, used to align the minutes panel with the spell table |
| `event_indicators_licensed.parquet` | team-match | 4,560 | the style measures recomputed from the licensed event files with `code/event_indicators.py` (38 columns), used only to calibrate the recomputed measures and for the bridge step of the open-data replication |
| `shape_360_density.npz` | team-match | 4,560 | counts of the team's visible outfield players in 24 by 16 cells of the pitch in the 360 freeze frames without the ball (frames with at least four visible defending outfield players), with match and team identifiers, read by Figure 4 |

The held-out test also reads the team statistics of the 146 matches of 2025/26 available when the data were
extracted (15 August to 5 October 2025), under the same license.

The pressing and position maps of Figures 1, 3, 4 and S1 also read the licensed event and 360 files, one subfolder per league-season in the folder named by the environment variable `SSAC_EVENTS_DIR`, and a cache of pressure locations (`pressures_all.parquet` and `attack_direction.parquet` in the folder named by `SSAC_CACHE`, by default `data/cache`) that `python code/pressing_surfaces.py compute` builds from those files.

Two steps of the StatsBomb Open Data replication run on licensed data and are therefore not part of the shipped code.
The calibration compares the measures recomputed from the licensed event files with the supplied statistics; its
result, one row per measure with correlations, mean ratios and counts, is shipped as
`results/event_indicator_calibration.csv` and fixes the measure sets of the replication. The bridge step reruns the
first-match shift of the main data on the recomputed measures, and a secondary estimate pools both datasets; their
aggregate results are kept in `results/open_event_replication.json` under `step0_bridge` and `pooled_two_samples`.

The analysis of squad value in the main data joins StatsBomb teams to Transfermarkt clubs through a mapping table that
carries the licensed team identifiers, so that table is not shipped either; its aggregate results are in
`results/squad_value_strength_main.json` and `results/squad_value_strength_sensitivity.json`.

## Public data (downloaded, not shipped)

Two replications, the later analyses of the Understat data and the squad-value analyses of the public data run on
openly available data. The download scripts put the files into `data/public/`; the license column repeats what each
provider states.

| File under `data/public/` | Source | License | Fetched by | Used for |
|---|---|---|---|---|
| `openml_43655/football_xg_match_stats.arff` (about 1 MB) | OpenML data set 43655, <https://www.openml.org/d/43655>, a copy of Understat match statistics for six leagues, 2014/15 to 2019/20 | CC0 | `code/download_public_data.py` | Understat replication; passes allowed per defensive action, deep completions and scores, by match and side |
| `transfermarkt_games/games.csv.gz` (about 5 MB) | transfermarkt-datasets, <https://github.com/dcaribou/transfermarkt-datasets> | CC0 | `code/download_public_data.py` | both replications; the head coach of each side on every match sheet |
| `transfermarkt_values/player_valuations.csv.gz` (about 7 MB) and `transfermarkt_values/appearances.csv.gz` (about 45 MB), with `players.csv.gz` (about 4 MB, downloaded but not read) | transfermarkt-datasets, <https://github.com/dcaribou/transfermarkt-datasets>, the player valuation and appearance tables from the same file host as the games table | CC0 | `code/squad_value_fetch.py`, which records size, MD5 and row count in `transfermarkt_values/manifest.json` | squad value; each player's last valuation before the season's first match and his league minutes for the club |
| `understat_archive/raw/`, `team_match.csv`, `manifest.json`, `fetch.log` | Understat league pages and its getLeagueData interface as archived by the Internet Archive, <https://web.archive.org>, six leagues, 2019/20 to 2025/26, and the 2018/19 Premier League for a field check | The source website states no license. The data are read from Internet Archive copies and are not redistributed in this repository. | `code/understat_archive_fetch.py`, which takes the snapshots listed in `results/understat_archive_snapshots.json` | the later appointments |
| `statsbomb_open_2015_16/matches/<competition_id>_27.json` and `events/<match_id>.json.gz` (1,823 event files, about 0.5 GB compressed) | StatsBomb Open Data, <https://github.com/statsbomb/open-data>, the Premier League, LaLiga, Serie A, Ligue 1 and the Bundesliga in 2015/16 (Bundesliga match list from commit b878744 of 18 August 2023) | free use under the StatsBomb user agreement published in that repository, which asks that work based on the data name StatsBomb as the source | `code/download_statsbomb_open.py` | StatsBomb Open Data replication; match lists, head coaches and the event streams from which the style measures are recomputed |

`code/download_public_data.py` checks the two CC0 files against the checksums of the copies the paper was computed
from. The games table is maintained upstream, so a different checksum there is reported as a warning.
`code/download_statsbomb_open.py` skips files that are already present, so an interrupted download can be restarted.
`code/squad_value_fetch.py` does not download a table that is already present. The copies the paper was computed from
were downloaded on 2026-11-21 and have MD5 087cb1d21a2469ff4a597b6ca86cced4 (player valuations, 656,301 rows) and
2b39bcd2f5116aa020cdf69cbb8fe3d6 (appearances, 1,894,350 rows); these tables are maintained upstream, so a later
download may differ.

Shipped from the public data are only the merged Understat team-match panel (20,658 rows, seasons 2014/15 to
2018/19) as `results/public_replication_panel.csv.gz`, with the team-name mapping in
`results/public_replication_team_map.csv`. The files derived from StatsBomb Open Data are generated locally and not
shipped. Nothing derived from the Internet Archive copies or from the player valuations is shipped either; the later
analyses keep only aggregate results, such as `results/understat_out_of_time.json`,
`results/squad_value_strength_public.json` and `results/squad_value_build.json`.

| Generated file | Written by | Content |
|---|---|---|
| `data/event_indicators_open_2015_16.parquet` | `code/open_event_replication.py` | one row per team-match of the open data (3,646 rows), the recomputed measures with date, head coach, coach source, tenure identifier and points |
| `data/open_2015_16_spells.csv` | `code/open_event_replication.py` | the 163 coach-club tenures of 2015/16 |
| `data/event_indicators_open_raw.parquet` | `code/event_indicators.py run` (only when run on its own) | the recomputed measures without the panel columns |
| `data/public/statsbomb_open_2015_16/download.log` | `code/download_statsbomb_open.py` | the download log |
| `data/understat_out_of_time_panel.csv.gz` | `code/understat_out_of_time.py` | one row per team-match of 2014/15 to 2025/26, the Understat panel of the replication with the later seasons appended (measures, head coach, tenure identifier and points) |
| `data/understat_out_of_time_team_map.csv` | `code/understat_out_of_time.py` | the Understat team names of 2019/20 to 2025/26 matched to Transfermarkt clubs, with co-occurrence counts |
| `data/squad_value_club_season.csv` | `code/squad_value_build.py` | one row per club and league-season of the six leagues, 2014/15 to 2025/26 (1,362 rows), with players fielded and valued, league minutes, coverage, the minutes-weighted and unweighted mean valuation and the standardized squad value |
