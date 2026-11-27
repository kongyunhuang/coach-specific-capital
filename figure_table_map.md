# Figures and tables of the paper, and the files behind them

Every figure of the paper is in `figures/`, and every figure and table has its aggregate results in `results/`. Each
figure file and its script are named by the figure's number in the paper. `python code/verify_numbers.py` compares
1,104 numbers of the paper and its supplement with these files and needs nothing else.

## Paper numbers and files

| Paper | Figure file | Script | Copy in `supplement/` |
|---|---|---|---|
| Figure 1, cards for the three held-out appointments of 2025/26 | `figures/fig1_heldout_cards.png` | `code/fig1_heldout_cards.py` | |
| Figure 2, study design | `figures/fig2_design.png` | `code/fig2_design.py` | |
| Figure 3, what travels with the coach | `figures/fig3_what_travels.png` | `code/fig3_what_travels.py` | |
| Figure 4, shape from the freeze frames | `figures/fig4_shape.png` | `code/fig4_shape.py` | |
| Figure 5, style and points after a mid-season change | `figures/fig5_style_vs_points.png` | `code/fig5_style_vs_points.py` | |
| Figure 6, share of the way and accuracy of the card | `figures/fig6_card_accuracy.png` | `code/fig6_card_accuracy.py` | |
| Figure S1, the nine coaches | `figures/figS1_nine_coaches.png` | `code/figS1_nine_coaches.py` | `figS1_nine_coaches.png` |
| Figure S2, first-match shift and card error on the shape measures | `figures/figS2_shape_checks.png` | `code/figS2_shape_checks.py` | `figS2_shape_checks.png` |
| Figure S3, robustness checks and the two public datasets | `figures/figS3_checks.png` | `code/figS3_checks.py` | `figS3_checks.png` |

The files in `supplement/` are byte-identical copies of the three `figures/figS*.png` files, placed beside the
supplement text in `supplement/README.md`. Tables are listed further down, and the supplement tables S1 to S4 are
written out in `supplement/README.md`.

## Figures

The figure scripts write the paper's figures. Two of them redraw their figure from this repository
alone. The other seven also read the licensed StatsBomb data (the derived tables of `data/README.md` and, for the
pressing and position maps, the event files), which cannot be shipped; with those files in place every script
returns the paper's figure byte for byte (checked with Python 3.10, numpy 1.26.4, pandas 2.2.2, matplotlib 3.9.3,
scipy 1.15.3, mplsoccer 1.6.1, pyarrow 22.0.0, pillow 11.3.0 and the Arial font, at the default `FIG_TEXT_SCALE` of
1.3). Licensed derived tables go in `data/`, the StatsBomb event and 360 files in the
folder named by `SSAC_EVENTS_DIR` (one subfolder per league-season holding `<match_id>_events.json` and
`<match_id>_360.json`), and the cache of pressure locations in `SSAC_CACHE`. Run
`python code/pressing_surfaces.py compute` once before Figures 1, 3 and S1; it builds the pressure cache and rewrites
`results/pressing_surface_similarity.json`.

| Paper | File | Script | Results read (all in `results/`) | Licensed inputs | Redraw from this repository |
|---|---|---|---|---|---|
| Figure 1, cards for the three held-out appointments of 2025/26 | `figures/fig1_heldout_cards.png` | `code/fig1_heldout_cards.py` | `heldout_2025_26.json`, `early_read_and_card_baselines.json`, `heldout_points.json`, `hiring_cards.json` | panel and spells tables; pressure locations (pressing maps of panels a and b) | no; panel c comes from the results alone |
| Figure 2, study design | `figures/fig2_design.png` | `code/fig2_design.py` | `reliability_results.csv`, `pressing_surface_similarity.json`, `inference_addenda.json`, `portability_rewire_vector.json`, `adoption_index.json`, `install_event_curves.csv`, `hiring_cards.json`, `halfway_ruler.json`, `heldout_2025_26.json`, `gk_pass_distance_by_period.json` | panel, spells and changes tables; the event file of one match for panel a | no |
| Figure 3, what travels with the coach | `figures/fig3_what_travels.png` | `code/fig3_what_travels.py` | `portability_rewire_vector.json`, `portability_rewire_null_main.npz`, `portability_rewire_33dim.csv`, `inference_addenda.json`, `portability_coach_pairs.csv`, `reliability_results.csv`, `pressing_surface_similarity.json` | panel and spells tables; pressure locations from the event files (pressing maps of panels a and b) | no; panel c and the pooled row of b come from the results alone |
| Figure 4, shape from the freeze frames | `figures/fig4_shape.png` | `code/fig4_shape.py` | `shape_360.json`, `shape_360_nulls.npz` | position counts per team-match (`data/shape_360_density.npz`), panel and spells tables; event and 360 files of one match for panel c | no; panel b comes from the results alone |
| Figure 5, style and points after a mid-season change | `figures/fig5_style_vs_points.png` | `code/fig5_style_vs_points.py` | `bounce_vs_style.json`, `bounce_vs_style_null.npz`, `adoption_index.json`, `install_event_curves.csv`, `install_jump_placebo.json`, `install_jump_placebo_null.npz`, `install_curve_diagnostics.json`, `shape_360.json`, `inference_addenda.json`, `gk_pass_distance_by_period.json`, `bounce_vs_style_matched_sets.npz` | panel and changes tables; goalkeeper passes from the event files (panel a); the form-matched control sets are read from `bounce_vs_style_matched_sets.npz`, and only `--recompute` needs the main-pipeline script that built them, which is not shipped | no |
| Figure 6, share of the way and accuracy of the card | `figures/fig6_card_accuracy.png` | `code/fig6_card_accuracy.py` | `halfway_ruler.json`, `halfway_by_match.json`, `halfway_by_match_null.npz`, `hiring_cards.json`, `early_read_and_card_baselines.json`, `heldout_2025_26.json`, `reliability_results.csv` | panel and spells tables, used to recompute and check the stored values before drawing | no |
| Figure S1, the nine coaches | `figures/figS1_nine_coaches.png` | `code/figS1_nine_coaches.py` | `case_profiles.json`, `inference_addenda.json`, `pressing_surface_similarity.json`, `reliability_results.csv` | panel and spells tables; pressure locations (small pitches) | no |
| Figure S2, first-match shift and card error on the shape measures | `figures/figS2_shape_checks.png` | `code/figS2_shape_checks.py` | `shape_360.json`, `shape_360_nulls.npz` | none | yes |
| Figure S3, robustness checks and the two public datasets | `figures/figS3_checks.png` | `code/figS3_checks.py` | `sensitivity_install.csv`, `sensitivity_install.json`, `adoption_index.json`, `install_jump_placebo.json`, `install_jump_placebo_null.npz`, `install_event_curves.csv`, `inference_addenda.json`, `public_replication.json`, `open_event_replication.json`, `card_coarse_ablation.json`, `figS3_checks_cache.npz` | none with the shipped cache; without it, panel c is recomputed from the open-data files that `code/open_event_replication.py` writes, and panel d reads its two arrays from the shipped cache | yes, with `--cache results/figS3_checks_cache.npz` |

```
python code/figS2_shape_checks.py --out figures/redrawn
python code/figS3_checks.py --out figures/redrawn --cache results/figS3_checks_cache.npz
```

Each script takes `--out <folder>` (default `figures/`) and writes the PNG, a PDF and a caption. The written
captions carry the paper's figure numbers but may differ in wording from the captions printed in the paper, which are
authoritative. `figures/_assets/statsbomb_logo.png` is the StatsBomb logo drawn in Figure S3.

## Tables

| Paper | Results (all in `results/`) | Notes |
|---|---|---|
| Table 1, the findings at a glance | main data `portability_rewire_vector.json`, `inference_addenda.json`, `halfway_by_match.json`, `coach_term_and_pretrend.json`, `bounce_vs_style.json`, `checks_goalkeeper_threshold_pooled.json`, `early_read_and_card_baselines.json`, `checks_signflip_shares_thresholds.json`, `heldout_card_units.json`, `early_read_extras.json`; earlier Understat appointments `public_replication.json`, `understat_share_of_way.json`, `coach_term_and_pretrend_understat.json`; later Understat appointments `understat_out_of_time.json`; note `understat_out_of_time_sensitivity.json`, `squad_value_strength_public.json`, `open_event_replication.json` | every cell checked by `code/verify_numbers.py` |
| Table 2, cards for Tottenham's vacancy in the summer of 2025 | `tottenham_candidates.json` (computed from the licensed data, so only the results are shipped) | every cell checked; the family changes of the observed column are computed from the family means |
| Table 3, points by form | `board_baseline.json` (`baseline_table`) | every cell checked |
| Table A1, the 33 style measures | `reliability_results.csv`, `code/style_taxonomy.py` | measure list and families |
| Table B1, four ways of choosing the control | `bounce_vs_style.json` (`results`), `bounce_vs_style_null.npz` | every cell checked |
| Table C1, forecast error by family | `hiring_cards.json`, `early_read_and_card_baselines.json` (`card_baselines`), `heldout_2025_26.json` (`primary/summary`), `shape_360.json` (`verification_33/card`, direction counts) | every cell checked |
| Table S1, terms and symbols | none | |
| Table S2, the 12 shape measures | `shape_360.json` (`reliability`, `portability`) | every cell checked |
| Table S3, robustness checks | by finding, the files listed under Numbers in the text and Public data below, among them `repeat_clubs.json`, `team_strength.json`, `checks_coarse_summer_points_shares.json`, `checks_goalkeeper_threshold_pooled.json`, `checks_signflip_shares_thresholds.json`, `gk_sign_sensitivity.json`, `gk_build_up_correlations.json`, `coach_term_and_pretrend.json`, `coach_term_and_pretrend_understat.json`, `pretrend_later_understat.json`, `two_term_forecast.json`, `understat_out_of_time*.json` and the four `squad_value_*.json` files | the rows whose results are shipped are checked |
| Table S4, share of the way and coach term by matches played | `halfway_by_match.json`, `coach_term_and_pretrend.json`, `understat_share_of_way.json`, `coach_term_and_pretrend_understat.json`, `understat_out_of_time.json` | every cell checked |

## Numbers in the text

| Topic | Results |
|---|---|
| Sample sizes, tenures, reliability of the measures | `methods_support_stats.json`, `reliability_results.csv` |
| The test of whether style travels with the coach, without one coach, on the 76 non-outcome statistics, net of noise, with other thresholds and measure sets | `portability_loo.json`, `portability_allfields.json`, `portability_allfields_dims.csv`, `portability_noise_corrected.json`, `sensitivity_portability.csv`, `portability_results.csv`, `coach_level_checks.json` |
| First-match shift adjusted for opponent and venue | `firstmatch_opponent_venue.json` |
| Window combinations of the shift | `sensitivity_install.csv`, `sensitivity_install.json` |
| Weights of the card fitted by least squares, leave one out and on the held-out season | `hiring_cards.json` (`robustness`), `heldout_2025_26.json` (`primary/summary/mae/fitted`), `prediction_portability.json` |
| Card against shrinking by appointment | `card_vs_shrink.json` |
| Shift net of drift, early style against later points | `text_numbers_drift_auc_distance.json` |
| Leaving out each club and resampling clubs | `repeat_clubs.json` |
| Standing of a coach's two clubs, and the results with points, non-penalty xG difference or possession taken out | `team_strength.json` |
| Signs of the two goalkeeper measures, and the correlations of goalkeeper pass length with the other build-up measures across the 144 tenures (Table S3, goalkeeper pass length reversed) | `gk_sign_sensitivity.json`, `gk_build_up_correlations.json` |
| Coach term, the move before the appointment and the held-out season under 2024/25 standardization, main data | `coach_term_and_pretrend.json` |
| Squad value taken out in the main data, and its other specifications | `squad_value_strength_main.json`, `squad_value_strength_sensitivity.json` (computed from the licensed data, so only the results are shipped) |

## Public data

| Analysis | Code | Results | Feeds |
|---|---|---|---|
| Understat match statistics with Transfermarkt coaches, six leagues, 2014/15 to 2018/19 | `code/download_public_data.py`, `code/public_replication.py` | `public_replication.json`, `public_replication_team_map.csv`, `public_replication_panel.csv.gz` | Sections 3.1, 4.1 and 4.2, Table 1, Appendix B, Figure S3b |
| StatsBomb open data, five leagues, 2015/16 | `code/download_public_data.py`, `code/download_statsbomb_open.py`, `code/event_indicators.py`, `code/open_event_replication.py` | `open_event_replication.json`, with the measure sets fixed by `event_indicator_calibration.csv` | Sections 3.1 and 4.2, note to Table 1, Appendix B, Figure S3c |
| Early style and later points, Understat 2014/15 to 2018/19 | `code/understat_early_vs_later.py` | `understat_early_vs_later.json` | Section 4.2, Table S3, supplement section S4 |
| Share of the way by match and by timing of the appointment, earlier Understat appointments | `code/understat_share_of_way.py` | `understat_share_of_way.json` | Sections 4.3 and 4.4, Table 1, Table S4 |
| Style gap and points over the first ten matches, Understat | `code/style_gap_and_points.py` | `style_gap_and_points.json` | Table S3 |
| Fitted forecast on the earlier Understat appointments | `code/two_term_forecast.py` | `two_term_forecast.json` | Sections 3.5 and 4.3, Table S3 |
| Coach term and the move before the appointment, earlier Understat appointments | `code/coach_term_and_pretrend_understat.py` | `coach_term_and_pretrend_understat.json` (the main-data part is in `coach_term_and_pretrend.json`) | Sections 4.3 and 4.4, Table 1, Tables S3 and S4 |
| Later appointments, Understat 2019/20 to 2025/26 from Internet Archive copies | `code/understat_archive_fetch.py`, `code/understat_out_of_time.py` | `understat_out_of_time.json`, with the snapshots read in `understat_archive_snapshots.json` | Abstract, Sections 1, 3.1, 3.6, 4.3, 4.4 and 7, Table 1, Appendix B, Tables S3 and S4 |
| Later appointments without the 44 that began in the leagues and seasons of the main data | `code/understat_out_of_time_overlap.py` | `understat_out_of_time_overlap.json` | Section 3.1, Appendix B, Table S3 |
| Margin over shrinking, standardization and exclusion rule for the later appointments | `code/understat_out_of_time_sensitivity.py` | `understat_out_of_time_sensitivity.json` | Section 4.3, note to Table 1, Table S3 |
| Move before the appointment in the later appointments | `code/pretrend_later_understat.py` | `pretrend_later_understat.json` | Section 4.4, Appendix A, Table S3 |
| Squad value of every club-season from Transfermarkt valuations | `code/squad_value_fetch.py`, `code/squad_value_build.py` | `squad_value_build.json` (coverage of the valuations) | Section 3.1, Appendix A |
| Squad value taken out in the Understat appointments, and shorter new tenures | `code/squad_value_strength_public.py` | `squad_value_strength_public.json`, `squad_value_strength_public_minutes_check.json` | Sections 4.3 and 6, note to Table 1, Appendix A, Table S3 |
| Squad value taken out in the test over the 95 Understat coaches | `code/squad_value_coachpair_public.py` | `squad_value_coachpair_public.json` | Sections 4.1 and 6, Table S3 |

The commands and run times are in the README. The pooled gain in points over the three datasets combines the two
replications with the main data and is stored in `checks_goalkeeper_threshold_pooled.json`.

Some result files name the script that wrote them (`generated_by`). Scripts named there that are not in `code/`
belong to the main analysis, which is not released because it reads the licensed data.
