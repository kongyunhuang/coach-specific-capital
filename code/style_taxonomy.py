"""
style_taxonomy.py, the families of the style indicators
============================
Each StatsBomb team-match indicator is assigned to one of four families by phase of play. The assignment was fixed
before any result was examined. OUT and CONCEDED form the off-ball side, POSS and PROG the on-ball side. Two
assignments are contestable (BORDERLINE) and every directional test is repeated without them. Thirty-three of the
indicators listed here enter the analysis (see results/reliability_results.csv for the reliability check).
FAMILY_EN gives the family names of the paper and LABEL_EN the measure names of its Table A1. No script in this
repository reads BORDERLINE or these two display dictionaries; the scripts that import this module use FAMILY,
FAMILY_ORDER and OFF_BALL only.

Input   none
Output  none (imported by the figure scripts, code/open_event_replication.py and code/verify_numbers.py)

Usage
  from style_taxonomy import FAMILY, FAMILY_ORDER, OFF_BALL
  from style_taxonomy import BORDERLINE, FAMILY_EN, LABEL_EN    the contestable assignments and the display names, for reference

Last modified 2026-11-27
"""

FAMILY = {
    "team_match_ppda": "OUT",
    "team_match_pressures": "OUT",
    "team_match_counterpressures": "OUT",
    "team_match_pressure_regains": "OUT",
    "team_match_counterpressure_regains": "OUT",
    "team_match_defensive_action_regains": "OUT",
    "team_match_aggression": "OUT",
    "team_match_aggressive_actions": "OUT",
    "team_match_defensive_distance": "OUT",
    "team_match_fhalf_pressures_ratio": "OUT",
    "team_match_fhalf_counterpressures_ratio": "OUT",
    "team_match_high_press_shots": "OUT",
    "team_match_deep_progressions_conceded": "CONCEDED",
    "team_match_op_passes_conceded": "CONCEDED",
    "team_match_opp_passing_ratio": "CONCEDED",
    "team_match_opp_final_third_pass_ratio": "CONCEDED",
    "team_match_possession": "POSS",
    "team_match_passes": "POSS",
    "team_match_op_passes": "POSS",
    "pass_completion": "POSS",
    "team_match_gk_pass_distance": "POSS",
    "team_match_gk_long_pass_ratio": "POSS",
    "team_match_total_dribbles": "POSS",
    "team_match_possessions": "POSS",
    "team_match_deep_progressions": "PROG",
    "team_match_deep_completions": "PROG",
    "team_match_pace_towards_goal": "PROG",
    "team_match_directness": "PROG",
    "team_match_passes_inside_box": "PROG",
    "team_match_crosses_into_box": "PROG",
    "team_match_box_cross_ratio": "PROG",
    "team_match_counter_attacking_shots": "PROG",
    "team_match_np_shot_distance": "PROG",
    "team_match_np_xg_per_shot": "PROG",
}

BORDERLINE = ['team_match_high_press_shots', 'team_match_possessions']
OFF_BALL = ['CONCEDED', 'OUT']
FAMILY_ORDER = ['OUT', 'CONCEDED', 'POSS', 'PROG']

FAMILY_EN = {
    "OUT": "Pressing",
    "CONCEDED": "Restricting the opponent",
    "POSS": "Build-up",
    "PROG": "Chance creation",
}

LABEL_EN = {
    "team_match_ppda": "PPDA (opponent passes per defensive action)",
    "team_match_pressures": "Pressures",
    "team_match_counterpressures": "Counterpressures",
    "team_match_pressure_regains": "Pressure regains",
    "team_match_counterpressure_regains": "Counterpressure regains",
    "team_match_defensive_action_regains": "Defensive-action regains",
    "team_match_aggression": "Aggression (% opponent receptions pressured)",
    "team_match_aggressive_actions": "Aggressive actions",
    "team_match_defensive_distance": "Defensive distance (line height)",
    "team_match_fhalf_pressures_ratio": "Pressures in final half (share)",
    "team_match_fhalf_counterpressures_ratio": "Counterpressures in final half (share)",
    "team_match_high_press_shots": "High-press shots",
    "team_match_deep_progressions_conceded": "Deep progressions conceded",
    "team_match_op_passes_conceded": "Open-play passes conceded",
    "team_match_opp_passing_ratio": "Opponent passing ratio",
    "team_match_opp_final_third_pass_ratio": "Opponent final-third pass ratio",
    "team_match_possession": "Possession %",
    "team_match_passes": "Passes",
    "team_match_op_passes": "Open-play passes",
    "pass_completion": "Pass completion %",
    "team_match_gk_pass_distance": "GK pass length",
    "team_match_gk_long_pass_ratio": "GK long-pass completion",
    "team_match_total_dribbles": "Dribbles",
    "team_match_possessions": "Possession chains",
    "team_match_deep_progressions": "Deep progressions",
    "team_match_deep_completions": "Deep completions",
    "team_match_pace_towards_goal": "Pace toward goal",
    "team_match_directness": "Directness",
    "team_match_passes_inside_box": "Passes inside box",
    "team_match_crosses_into_box": "Crosses into box",
    "team_match_box_cross_ratio": "Box cross ratio",
    "team_match_counter_attacking_shots": "Counter-attacking shots",
    "team_match_np_shot_distance": "Non-penalty shot distance",
    "team_match_np_xg_per_shot": "Non-penalty xG per shot",
}

def is_off_ball(metric):
    return FAMILY[metric] in OFF_BALL
