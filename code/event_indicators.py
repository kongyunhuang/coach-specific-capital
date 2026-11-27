"""
event_indicators.py, recompute each team's style measures in a match from a StatsBomb event file
============================
For one event file it returns one row per team with the 33 style measures of the main analysis, plus a few raw
counts such as deep_completions_conceded. Every value comes from the events alone; no aggregate statistic is read
and no regression correction is applied. The functions read any StatsBomb event file in the open-data layout
(<match_id>.json or <match_id>.json.gz); the folder and the file pattern are parameters. The replication script
code/open_event_replication.py imports run() and calls it on the open data.

Input   a folder of event files, by default data/public/statsbomb_open_2015_16/events/<match_id>.json.gz
Output  data/event_indicators_open_raw.parquet (one row per team and match, keys match_id and team_id), and a .log
        file next to it

Usage
  python code/event_indicators.py run
  python code/event_indicators.py run --root <folder> --glob "*.json.gz" --out <parquet>
  options  --workers <n> (parallel processes, default the number of CPUs up to 8), --limit <n> (only the first n
           matches, for testing; 0, the default, runs all)

Last modified 2026-11-27
"""
# ---------------------------------------------------------------------------------------------
# Sources of the definitions
#   Each measure reimplements the StatsBomb team-match statistic of the same name. StatsBomb's written definitions
#   of these statistics come with the licensed data and are not reproduced here.
#   [EVT]  StatsBomb Open Data Events specification, public,
#          https://github.com/statsbomb/open-data/blob/master/doc/Open%20Data%20Events%20v4.0.0.pdf
#          (event types, coordinates, the counterpress, possession and cross attributes).
#   [RAD]  https://blogarchive.statsbomb.com/articles/soccer/understanding-statsbomb-radars/
#          (public descriptions of pressure regains and deep progressions).
# Where the definitions leave a step open, the rule below was settled by checking the events against the supplied
# values on the licensed matches; such steps are marked "inferred" in the comments.
#   (a) Pitch conversion for distances and zones. Event coordinates (120 by 80, cells of 0.1) are moved to the
#       cell center by subtracting 0.05 and mapped piecewise linearly onto a 105 by 68 pitch that keeps the penalty
#       box 18 deep and 44 wide. For the 16 teams with a single non-penalty shot in a match, the shot distance
#       converted this way equals the supplied value to four decimals.
#   (b) "Distance to goal" is measured to the nearest point of the goal mouth (the segment between the posts), not
#       to the center of the goal.
#   (c) Which events each count uses (which events are defensive actions, whether offside passes are dropped and so
#       on) is noted next to each measure.
# ---------------------------------------------------------------------------------------------
import argparse
import bisect
import gzip
import math
import os
import time
from collections import defaultdict
from glob import glob
from multiprocessing import Pool
from pathlib import Path

try:
    import orjson
    def _loads(b): return orjson.loads(b)
except Exception:                                   # fall back to the standard library without orjson
    import json
    def _loads(b): return json.loads(b)

ROOT = Path(__file__).resolve().parents[1]

# The 33 style measures of the main analysis (those with r_SB above 0.4 in results/reliability_results.csv), plus one
# extra raw count
TARGETS = [
    "team_match_gk_pass_distance", "pass_completion", "team_match_op_passes", "team_match_passes",
    "team_match_possession", "team_match_passes_inside_box", "team_match_deep_progressions",
    "team_match_deep_completions", "team_match_fhalf_pressures_ratio", "team_match_aggression",
    "team_match_aggressive_actions", "team_match_pressures", "team_match_op_passes_conceded",
    "team_match_total_dribbles", "team_match_possessions", "team_match_defensive_distance",
    "team_match_gk_long_pass_ratio", "team_match_np_shot_distance", "team_match_box_cross_ratio",
    "team_match_deep_progressions_conceded", "team_match_opp_passing_ratio", "team_match_counterpressures",
    "team_match_ppda", "team_match_crosses_into_box", "team_match_defensive_action_regains",
    "team_match_high_press_shots", "team_match_pace_towards_goal", "team_match_np_xg_per_shot",
    "team_match_fhalf_counterpressures_ratio", "team_match_pressure_regains",
    "team_match_counter_attacking_shots", "team_match_directness", "team_match_counterpressure_regains",
]
EXTRA = ["team_match_deep_completions_conceded"]
# Measures that depend on the possession segmentation or on the counterpress flag of the event stream. They agree
# least with the supplied values (column chain_dependent of results/event_indicator_calibration.csv).
CHAIN_DEPENDENT = {
    "team_match_possessions", "team_match_counterpressures", "team_match_fhalf_counterpressures_ratio",
    "team_match_pressure_regains", "team_match_counterpressure_regains",
    "team_match_defensive_action_regains", "team_match_high_press_shots",
    "team_match_counter_attacking_shots", "team_match_pace_towards_goal", "team_match_directness",
}
SET_PIECE_PASS = {"Corner", "Free Kick", "Throw-in", "Kick Off", "Goal Kick"}

# ------------------------------- pitch conversion (inferred, a and b) -------------------------------
_XK, _XV = (0.0, 18.0, 60.0, 102.0, 120.0), (0.0, 18.0, 52.5, 87.0, 105.0)
_YK, _YV = (0.0, 18.0, 62.0, 80.0), (0.0, 12.0, 56.0, 68.0)
PITCH_L, PITCH_W, GOAL_HALF = 105.0, 68.0, 4.0
CELL = 0.05


def _interp(v, ks, vs):
    if v <= ks[0]:
        return vs[0]
    for i in range(1, len(ks)):
        if v <= ks[i]:
            return vs[i - 1] + (v - ks[i - 1]) * (vs[i] - vs[i - 1]) / (ks[i] - ks[i - 1])
    return vs[-1]


def pitch_xy(loc):
    """Event coordinates converted to the 105 by 68 pitch used for the supplied statistics."""
    return _interp(loc[0] - CELL, _XK, _XV), _interp(loc[1] - CELL, _YK, _YV)


def dist_to_goal(loc):
    """Distance to the nearest point of the opponent's goal mouth, in converted units."""
    X, Y = pitch_xy(loc)
    return math.hypot(PITCH_L - X, max(abs(Y - PITCH_W / 2) - GOAL_HALF, 0.0))


def in_box(loc):
    """The opponent's penalty box, x from 102 to 120 and y from 18 to 62 ([EVT], appendix 2)."""
    return loc[0] >= 102 and 18 <= loc[1] <= 62


# ------------------------------- reading and preprocessing -------------------------------
def load_events(path):
    """Read one event file, .json or .json.gz, and return the list of events."""
    path = str(path)
    with (gzip.open(path, "rb") if path.endswith(".gz") else open(path, "rb")) as f:
        return _loads(f.read())


def match_id_from_path(path):
    """The leading digits of the file name are the match_id; both <id>_events.json and <id>.json.gz are accepted."""
    stem = os.path.basename(str(path)).split(".")[0]
    return int(stem.split("_")[0])


def _clock(ts):
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _nm(e, key, sub="name"):
    v = e.get(key)
    return v.get(sub) if isinstance(v, dict) else None


def _ball_out(e):
    """The ball goes out after this event, by the event's own out flag or by an outcome name ending in Out."""
    if e.get("out"):
        return True
    for k in ("pass", "interception", "duel", "goalkeeper"):
        o = e.get(k, {}).get("outcome", {}).get("name", "")
        if o.endswith("Out"):
            return True
    return False


class Match:
    """Events and possessions of one match after preprocessing. Time T is the period times 10000 plus the seconds
    into the period."""

    def __init__(self, events):
        ev = [e for e in events if e.get("period", 1) <= 4 and "team" in e]     # without penalty shoot-outs
        ev.sort(key=lambda e: e["index"])
        for e in ev:
            e["T"] = e["period"] * 10000 + _clock(e["timestamp"])
            e["ty"] = e["type"]["name"]
            e["tm"] = e["team"]["id"]
        self.ev = ev
        self.by_id = {e["id"]: e for e in ev}
        self.teams = sorted({e["tm"] for e in ev})
        self.poss = {}
        order = []
        for e in ev:
            p = self.poss.get(e["possession"])
            if p is None:
                p = self.poss[e["possession"]] = {
                    "team": e["possession_team"]["id"], "first": e, "t_last": e["T"],
                    "period": e["period"], "pattern": e["play_pattern"]["name"], "out_t": -1.0, "events": []}
                order.append(e["possession"])
            p["events"].append(e)
            p["t_last"] = max(p["t_last"], e["T"])
            if _ball_out(e):
                p["out_t"] = max(p["out_t"], e["T"])
        self.next_poss = {a: b for a, b in zip(order, order[1:])}
        self.prev_poss = {b: a for a, b in zip(order, order[1:])}
        self.n_possessions = max(order) if order else 0

    def regained_after(self, e, team, window=5.0):
        """
        Whether the team wins the ball back after defensive action e (inferred). The regain statistics count
        regains within five seconds, and how a regain is decided is not specified. The rule adopted after checking
        260 cases in which a player pressed only once in a match (so that his player-level value is the label of
        that one event) is that the possession containing e ends within 5 seconds after e ends, the next
        possession belongs to the team, and the ball does not go out between e and the end of that possession.
        It agrees in 255 of the 260 cases.
        """
        p = self.poss[e["possession"]]
        nxt = self.poss.get(self.next_poss.get(e["possession"]))
        if nxt is None or nxt["team"] != team or nxt["period"] != e["period"]:
            return False
        if p["t_last"] - (e["T"] + (e.get("duration") or 0.0)) > window:
            return False
        return p["out_t"] < e["T"]


def _is_tackle(e):
    return e["ty"] == "Duel" and _nm(e.get("duel", {}), "type") == "Tackle"


def _is_interception(e):
    """An Interception event, or a pass of type Interception (the ball won and passed on in one touch)."""
    return e["ty"] == "Interception" or (e["ty"] == "Pass" and _nm(e["pass"], "type") == "Interception")


def _carry_failed(m, e):
    """The carry ends in a loss of the ball, the same player being dispossessed, miscontrolling, losing a dribble or
    committing a foul right after it (inferred, from player-level deep progressions)."""
    pid = e.get("player", {}).get("id")
    for rid in e.get("related_events", ()):
        g = m.by_id.get(rid)
        if g is None or g.get("player", {}).get("id") != pid or g["T"] < e["T"]:
            continue
        if g["ty"] in ("Dispossessed", "Miscontrol", "Foul Committed"):
            return True
        if g["ty"] == "Dribble" and _nm(g["dribble"], "outcome") == "Incomplete":
            return True
    return False


# ------------------------------- measures of one team -------------------------------
def _team_raw(m, tid):
    """Quantities computed from the team's own events. Keys with a leading underscore are intermediate values used
    for the opponent-side measures and the ratios."""
    opp = [t for t in m.teams if t != tid][0]
    mine = [e for e in m.ev if e["tm"] == tid]
    r = {}

    # ---- Passes. Attempted passes; the supplied values leave out offside passes (outcome Pass Offside)
    P_all = [e for e in mine if e["ty"] == "Pass"]
    P = [e for e in P_all if _nm(e["pass"], "outcome") != "Pass Offside"]
    PC = [e for e in P if "outcome" not in e["pass"]]                 # completed passes carry no outcome field
    r["team_match_passes"] = len(P)
    r["team_match_successful_passes"] = len(PC)
    # Open-play passes, without corners, free kicks, throw-ins, kick-offs and goal kicks
    r["team_match_op_passes"] = sum(_nm(e["pass"], "type") not in SET_PIECE_PASS for e in P)
    r["pass_completion"] = len(PC) / len(P) if P else float("nan")

    # ---- Penalty box. Completed passes that start and end inside the opponent's box
    r["team_match_passes_inside_box"] = sum(in_box(e["location"]) and in_box(e["pass"]["end_location"]) for e in PC)
    # Box cross ratio, crosses divided by the attempted passes, completed or not, that start outside the box and end
    # inside it; the cross flag is described in [EVT]
    into_box = [e for e in P if in_box(e["pass"]["end_location"]) and not in_box(e["location"])]
    crosses = sum(bool(e["pass"].get("cross")) for e in into_box)
    r["team_match_crosses_into_box"] = crosses                        # number of crosses into the box
    r["team_match_box_cross_ratio"] = crosses / len(into_box) if into_box else float("nan")

    # ---- Progression. Deep progressions, passes, dribbles and carries into the opponent's final third ([RAD]), with
    # the final third taken on the converted pitch (X at least 70). Only completed passes count, and carries that
    # end in a loss of the ball are dropped (inferred)
    def into_f3(a, b):
        return pitch_xy(a)[0] < 70.0 <= pitch_xy(b)[0]
    dp = sum(into_f3(e["location"], e["pass"]["end_location"]) for e in PC)
    dp += sum(into_f3(e["location"], e["carry"]["end_location"]) and not _carry_failed(m, e)
              for e in mine if e["ty"] == "Carry")
    r["team_match_deep_progressions"] = dp
    # Deep completions, completed passes that start at most 20 converted units from the goal mouth, wherever they
    # end (inferred; identical match by match in the licensed sample)
    r["team_match_deep_completions"] = sum(dist_to_goal(e["location"]) <= 20.0 for e in PC)

    # ---- Pressing. Pressures is the number of Pressure events; fhalf is the opponent's half (x above 60)
    PR = [e for e in mine if e["ty"] == "Pressure"]
    CP = [e for e in PR if e.get("counterpress")]      # [EVT] counterpress, a pressure within 5 seconds of losing the ball, flagged on the event
    r["team_match_pressures"] = len(PR)
    r["team_match_fhalf_pressures_ratio"] = sum(e["location"][0] > 60 for e in PR) / len(PR) if PR else float("nan")
    r["team_match_counterpressures"] = len(CP)
    r["team_match_fhalf_counterpressures_ratio"] = (
        sum(e["location"][0] > 60 for e in CP) / len(CP) if CP else float("nan"))
    # The three regain counts use Match.regained_after (a regain within 5 seconds)
    r["team_match_pressure_regains"] = sum(m.regained_after(e, tid) for e in PR)
    r["team_match_counterpressure_regains"] = sum(m.regained_after(e, tid) for e in CP)
    # Which events count as defensive actions for defensive_action_regains is not listed. All defensive events are
    # taken here, pressures, tackles, interceptions, dribbled past, blocks, clearances and goalkeeper actions
    # (inferred; of the sets tried this one correlates best with the supplied values, but the share of identical
    # matches stays low, so the rule is not matched)
    DA_REG = [e for e in mine if e["ty"] in ("Pressure", "Dribbled Past", "Block", "Clearance", "Goal Keeper")
              or _is_tackle(e) or _is_interception(e)]
    r["team_match_defensive_action_regains"] = sum(m.regained_after(e, tid) for e in DA_REG)

    # ---- Defensive position. Defensive actions for ppda and defensive distance are tackles (Duel of type Tackle),
    # interceptions, fouls and dribbled past (a failed tackle); dribbled past was found to be included in the
    # supplied values
    DEF = [e for e in mine if "location" in e and (
        _is_tackle(e) or _is_interception(e) or e["ty"] in ("Foul Committed", "Dribbled Past"))]
    xs = [pitch_xy(e["location"])[0] for e in DEF]
    # Defensive distance, the mean converted length coordinate of these actions, measured from the team's own goal
    r["team_match_defensive_distance"] = sum(xs) / len(xs) if xs else float("nan")
    r["_ppda_def"] = sum(x >= 0.4 * PITCH_L for x in xs)              # beyond 40% of the pitch from the own goal
    r["_ppda_passes_own60"] = sum(pitch_xy(e["location"])[0] <= 0.6 * PITCH_L for e in PC)

    # ---- Aggressive actions. The team's pressures, tackles, fouls and dribbled-past events that fall within 2 seconds
    # after a ball receipt of the opponent (all of the opponent's Ball Receipt events)
    opp_receipts = sorted(e["T"] for e in m.ev if e["tm"] == opp and e["ty"] == "Ball Receipt*")
    aa = 0
    for e in mine:
        if e["ty"] in ("Pressure", "Foul Committed", "Dribbled Past") or _is_tackle(e):
            j = bisect.bisect_left(opp_receipts, e["T"] - 2.0)
            aa += j < len(opp_receipts) and opp_receipts[j] <= e["T"]
    r["team_match_aggressive_actions"] = aa

    # ---- Dribbles. The number of Dribble events
    r["team_match_total_dribbles"] = sum(e["ty"] == "Dribble" for e in mine)

    # ---- Goalkeeper. gk_pass_distance, the mean pass.length (yards) of the goalkeeper's passes. gk_long_pass_ratio,
    # the completion rate of his passes of at least 35 yards (about 32 m), not their share of his passes; no
    # threshold is given and 35 yards reproduces the supplied values
    GK = [e for e in P_all if _nm(e, "position") == "Goalkeeper"]
    r["team_match_gk_pass_distance"] = sum(e["pass"]["length"] for e in GK) / len(GK) if GK else float("nan")
    GK_long = [e for e in GK if e["pass"]["length"] >= 35.0]
    r["team_match_gk_long_pass_ratio"] = (
        sum("outcome" not in e["pass"] for e in GK_long) / len(GK_long) if GK_long else float("nan"))

    # ---- Shots. np_shot_distance, the mean distance to goal of non-penalty shots; np_xg_per_shot, their mean xG.
    # xG is the event's own shot.statsbomb_xg (StatsBomb's model value, also in the open data)
    SH = [e for e in mine if e["ty"] == "Shot"]
    NP = [e for e in SH if _nm(e["shot"], "type") != "Penalty"]
    r["team_match_np_shot_distance"] = sum(dist_to_goal(e["location"]) for e in NP) / len(NP) if NP else float("nan")
    xg = [e["shot"].get("statsbomb_xg") for e in NP if e["shot"].get("statsbomb_xg") is not None]
    r["team_match_np_xg_per_shot"] = sum(xg) / len(xg) if xg else float("nan")

    # ---- Possessions that end in a shot
    ca = hp = 0
    prog_sum = net_sum = 0.0
    paces = []
    high_press = [e for e in mine if e["ty"] in ("Pressure", "Block") or _is_tackle(e) or _is_interception(e)]
    by_poss = defaultdict(list)
    for e in high_press:
        by_poss[e["possession"]].append(e["T"] + (e.get("duration") or 0.0))
    for s in SH:
        p = m.poss[s["possession"]]
        t_start = p["first"]["T"]
        first_any = next((e for e in p["events"] if "location" in e), s)
        first = next((e for e in p["events"] if e["tm"] == tid and "location" in e and e["ty"] != "Pressure"), s)
        # Counter-attacking shots. A shot counts when it comes at most 15 whole seconds after the start of its
        # possession, the possession starts in open play (Regular Play or From Counter) and its first event with a
        # location has x below 60 (inferred)
        secs_poss = (s["minute"] * 60 + s["second"]) - (p["first"]["minute"] * 60 + p["first"]["second"])
        if secs_poss <= 15 and first_any["location"][0] < 60 and p["pattern"] in ("Regular Play", "From Counter"):
            ca += 1
        # High press shots. A shot counts when the team had a pressure, block, tackle or interception in the
        # previous possession and this possession starts within 5 seconds after that action ends. Also requiring
        # the action to lie in the opponent's half leaves the mean at about half of the supplied value, so that
        # condition is not applied (inferred, not fully matched)
        if any(0.0 <= t_start - t <= 5.0 for t in by_poss.get(m.prev_poss.get(s["possession"]), ())):
            hp += 1
        # Directness and pace toward goal for possessions that end in a shot. The rule found on matches with a
        # single shot (inferred) is that progress toward goal is the difference between the distances to goal of
        # the start and of the shot; directness is the sum of progress over the sum of straight-line distances from
        # start to shot, and pace is the mean over possessions of progress divided by whole seconds. Only open-play
        # shots count. How set-piece shots are recognized is not specified; it is approximated here by the shot's
        # play_pattern and a time window (within 19 seconds of a corner, 7 of a free kick, 5 of a throw-in; the three
        # windows were scanned against the supplied counts shots_from_corners and the two similar fields, so they
        # are approximate)
        if _nm(s["shot"], "type") != "Open Play" or first is s:
            continue
        since = s["T"] - t_start
        pat = s["play_pattern"]["name"]
        if ((pat == "From Corner" and since <= 19.0) or (pat == "From Free Kick" and since <= 7.0)
                or (pat == "From Throw In" and since <= 5.0)):
            continue
        secs = (s["minute"] * 60 + s["second"]) - (first["minute"] * 60 + first["second"])
        a, b = pitch_xy(first["location"]), pitch_xy(s["location"])
        net = math.hypot(b[0] - a[0], b[1] - a[1])
        if secs <= 0 or net <= 0:
            continue
        prog = dist_to_goal(first["location"]) - dist_to_goal(s["location"])
        prog_sum += prog
        net_sum += net
        paces.append(prog / secs)
    r["team_match_counter_attacking_shots"] = ca
    r["team_match_high_press_shots"] = hp
    r["team_match_directness"] = prog_sum / net_sum if net_sum > 0 else float("nan")
    r["team_match_pace_towards_goal"] = sum(paces) / len(paces) if paces else float("nan")
    return r


def compute_match(events, match_id=None):
    """The event list of one match in, one dictionary of measures per team out."""
    m = Match(events)
    if len(m.teams) != 2:
        raise ValueError(f"match {match_id} does not have two teams")
    raw = {t: _team_raw(m, t) for t in m.teams}
    rows = []
    for t in m.teams:
        o = [x for x in m.teams if x != t][0]
        a, b = raw[t], raw[o]
        r = {"match_id": match_id, "team_id": t, "opposition_id": o}
        r.update({k: v for k, v in a.items() if not k.startswith("_")})
        tot = a["team_match_passes"] + b["team_match_passes"]
        # Possession. The supplied value always equals the team's share of the passes of both teams
        r["team_match_possession"] = a["team_match_passes"] / tot if tot else float("nan")
        # Possessions. The supplied value is the number of possessions in the whole match, the same for both teams
        r["team_match_possessions"] = m.n_possessions
        # Quantities conceded to the opponent are the opponent's own values
        r["team_match_op_passes_conceded"] = b["team_match_op_passes"]
        r["team_match_deep_progressions_conceded"] = b["team_match_deep_progressions"]
        r["team_match_deep_completions_conceded"] = b["team_match_deep_completions"]
        r["team_match_opp_passing_ratio"] = b["pass_completion"]      # the opponent's pass completion
        # ppda, the opponent's passes in its own 60% of the pitch divided by the team's defensive actions in the
        # same zone (beyond 40% of the pitch from its own goal). In practice only completed opponent passes count
        r["team_match_ppda"] = b["_ppda_passes_own60"] / a["_ppda_def"] if a["_ppda_def"] else float("nan")
        # Aggression, the share of opponent receipts pressed within 2 seconds. The supplied value always equals the
        # aggressive actions divided by the opponent's passes
        r["team_match_aggression"] = (
            a["team_match_aggressive_actions"] / b["team_match_passes"] if b["team_match_passes"] else float("nan"))
        rows.append(r)
    return rows


def compute_file(path, match_id=None):
    """Read one event file and recompute its measures. Without match_id it is taken from the file name."""
    mid = match_id if match_id is not None else match_id_from_path(path)
    return compute_match(load_events(path), mid)


# ------------------------------- full run -------------------------------
def _job(path):
    try:
        return compute_file(path), None
    except Exception as ex:                                            # one failed match does not stop the run
        return [], f"{path}  {type(ex).__name__} {ex}"


def run(files, out_path, workers=8, log=print):
    import pandas as pd
    t0 = time.time()
    rows, errors, done = [], [], 0
    log(f"Recomputing {len(files)} matches with {workers} processes")
    with Pool(workers) as pool:
        for res, err in pool.imap_unordered(_job, files, chunksize=4):
            rows += res
            done += 1
            if err:
                errors.append(err)
            if done % 100 == 0 or done == len(files):
                el = time.time() - t0
                log(f"done {done}/{len(files)} matches, {el:.0f} s elapsed, about {el / done * (len(files) - done):.0f} s to go")
    df = pd.DataFrame(rows).sort_values(["match_id", "team_id"]).reset_index(drop=True)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_path, index=False)
    log(f"Saved {out_path}, {len(df)} rows, {df.match_id.nunique()} matches, {len(errors)} failed, {time.time() - t0:.0f} s in total")
    for e in errors:
        log("failed  " + e)
    return df


def main():
    ap = argparse.ArgumentParser(description="Recompute the team-match style measures from StatsBomb event files")
    ap.add_argument("step", choices=["run"])
    ap.add_argument("--root", default=str(ROOT / "data/public/statsbomb_open_2015_16/events"), help="folder of event files")
    ap.add_argument("--glob", default="*.json.gz", help="file name pattern inside the folder")
    ap.add_argument("--out", default=str(ROOT / "data/event_indicators_open_raw.parquet"))
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1))
    ap.add_argument("--limit", type=int, default=0, help="run only the first matches, for testing")
    a = ap.parse_args()
    log_path = Path(a.out).with_suffix(".log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(log_path, "a")

    def log(s):
        line = time.strftime("%H:%M:%S ") + str(s)
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()

    files = sorted(glob(os.path.join(a.root, a.glob)))
    if a.limit:
        files = files[:a.limit]
    run(files, a.out, a.workers, log)


if __name__ == "__main__":
    main()
