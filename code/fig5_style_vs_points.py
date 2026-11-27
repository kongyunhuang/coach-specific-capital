"""
fig5_style_vs_points.py, Figure 5 of the paper, style shifts after a coach change while points recover no more than in comparable teams
============================
Composite figure with five panels, 180 mm wide, plus its caption file.
a, a banner of three large pitches showing goalkeeper passes for one named change, in the predecessor's tenure without its
  last five matches (the index baseline), the new coach's first five matches and the new coach's matches from match 11 on
  (the index target). Goalkeeper passes are shown because goalkeeper pass distance is the measure that contributes most to
  the first-match step (decomposition in results/inference_addenda.json). The change is chosen by rule, the one of the 21
  changes with the largest difference in mean goalkeeper pass length between the predecessor baseline and match 11 on;
  only the two ends count, not where the first five matches fall. Each pitch shows the same number of randomly drawn
  passes (fixed seed) as a thin line from start to end with a small dot at the end, incomplete passes in a light step of
  the same hue, claret for the predecessor and navy for the new coach. Under each pitch is the mean length of all
  goalkeeper passes in that period (yd), and the two brackets carry the differences between neighboring pitches. The team
  always attacks left to right (StatsBomb convention). The mean lengths of all 21 changes in the three periods are also
  written to results/gk_pass_distance_by_period.json, with a comparison to the panel measure.
b, style match by match. Dots and lines are the pooled values of the teams that changed coach, with a heavier level line
  over each part (the mean of its matches); form-matched teams that kept their coach are gray layered bands (central 50%,
  80% and 95%) with a white mean line. The vertical segment from the new coach's first-match dot to the level before the
  change is the reading. Every group is centered on its own five matches before the change. The thin gray line over the
  new coach's part is the first-match ceiling that match-to-match noise allows (results/install_curve_diagnostics.json,
  0.487); c draws the same number as a thin gray vertical segment in each row.
c, the new coach's first-match shift against two distributions from teams that kept their coach (arbitrary cut points and
  form-matched), drawn as layered hills of equal area, with a row of small dots below for the 21 single changes and leader
  lines naming the two changes at the extremes of the first-match shift.
d, points per match, match by match, drawn like b; above the axis each match has a small column of dots, one per team,
  from dark to light for win, draw and loss.
e, change in points (the new coach's first ten matches minus the predecessor's last five) against the form-matched
  teams, drawn like c.
The script writes the caption from the result files as plain English text in one paragraph. Drawing comes from
figstyle_p; the script adds gray hills (fp.mountain with gray layers, since teams that kept their coach are gray
throughout), layered bands along the match index, a vertical axis, small result columns with one dot per team, pass lines
on the pitches and collision avoidance for a row of small dots. It only reads result files and data, except for the
goalkeeper pass table, which is written on the first run; a later run leaves it alone when the content is the same and
stops when it differs.

The 1,000 control sets at arbitrary cut points are read from results/install_jump_placebo_null.npz. The 1,000
form-matched control sets are read from results/bounce_vs_style_matched_sets.npz, which holds, for each set, the
first-match shift (jumps, and jumps_again recomputed from the drawn cut points), the points change (gain) and the style and
points curves over the 15 matches (style, pts), together with the matching rule (caliper_pre5_pts, points over the previous
five matches within 1 point). The file was written by this script with --recompute, which reads the source of
bounce_vs_style.py, executes only the definitions and data loading before its main loop (no file writing), reruns its run
function with its fixed seed and records the cut points drawn for every set. bounce_vs_style.py is a main-pipeline script
that is not in this repository and needs the licensed data. Every run asserts that the sets reproduce the summaries in
results/bounce_vs_style.json and results/bounce_vs_style_null.npz; with --recompute the recomputed sets must also equal the
stored file (or are written to it when it is missing). Panel a always needs data/panel.parquet, data/change_events.csv and
the event files (or the goalkeeper pass cache that the first run leaves under pressing_surfaces.CACHE).
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the "mean pass length" note of a is broken into two lines when it would leave the canvas, the first-match number of b
moves toward the vertical segment when it would touch the gray band, the vertical axis names move left of the widest tick
numbers, the tag beside a dot in c moves left of the number under it when it does not fit, two names on the same line under
a row of small dots each hang right under their own dot, the ceiling label of c hangs right of the top of its line when it
would touch the number above the hill, and centered axis names stay inside the right page margin. At FIG_TEXT_SCALE=1 none
of this is triggered.

Input   shipped in results/
          bounce_vs_style.json, bounce_vs_style_null.npz (match curves and points of the changes, matched-control summaries)
          bounce_vs_style_matched_sets.npz (the 1,000 form-matched control sets and the matching rule)
          adoption_index.json (stored first-match shift)
          install_event_curves.csv (adoption index of the 21 changes match by match)
          install_jump_placebo.json, install_jump_placebo_null.npz (controls at arbitrary cut points)
          install_curve_diagnostics.json (first-match ceiling), shape_360.json (the same ceiling recomputed, used as a check)
          inference_addenda.json (decomposition of the first-match step by measure)
        licensed, not shipped
          data/panel.parquet, data/change_events.csv (the two tenures and the match order of each change; the panel
          goalkeeper pass distance used as a check)
          StatsBomb event files <SSAC_EVENTS_DIR>/<league season folder>/<match_id>_events.json (read only, located through
          pressing_surfaces.DATOS; the goalkeeper passes read from them are cached under pressing_surfaces.CACHE as
          gk_passes_<matches>_<checksum>.parquet)
        not shipped, main pipeline, only with --recompute
          code/bounce_vs_style.py, partly executed for the form-matched controls; it reads data/panel.parquet,
          data/spells.parquet, data/change_events_final.csv, results/reliability_results.csv, results/adoption_index_FINAL.json
          and the match information files in the folder named by SSAC_DATOS (file and variable names of the main pipeline)
        code
          figstyle_p.py (style), pressing_surfaces.py (locations of the event files and the cache)
Output  figures/fig5_style_vs_points.png (300 dpi), figures/fig5_style_vs_points.pdf, figures/fig5_style_vs_points_caption.txt
        results/gk_pass_distance_by_period.json (mean goalkeeper pass length of the 21 changes in three periods)
        results/bounce_vs_style_matched_sets.npz (only with --recompute when the file is missing)

Usage
  python code/fig5_style_vs_points.py
  python code/fig5_style_vs_points.py --out <dir>        writes the PNG, PDF and caption to another directory
  python code/fig5_style_vs_points.py --recompute        recompute the form-matched control sets with bounce_vs_style.py (not shipped)
  FIG_TEXT_SCALE=1 python code/fig5_style_vs_points.py   draw at the base text size

Last modified 2026-11-27
"""
import contextlib, io, json, re, sys
sys.dont_write_bytecode = True                                       # do not add files to code/__pycache__
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp
import pressing_surfaces as PF
from matplotlib.patches import Polygon

DATA, RES = ROOT / "data", ROOT / "results"
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = Path(arg("--out", ROOT / "figures")); RECOMPUTE = "--recompute" in sys.argv
MATCHED = RES / "bounce_vs_style_matched_sets.npz"                  # the 1,000 form-matched control sets, written with --recompute

# ====================================================================
# 1. Loading
# ====================================================================
b = json.load(open(RES / "bounce_vs_style.json")); r = b["results"]["matched_pre5_points"]; tc = b["treated_curves"]
fin = json.load(open(RES / "adoption_index.json")); plc = json.load(open(RES / "install_jump_placebo.json"))
CEIL = float(json.load(open(RES / "install_curve_diagnostics.json"))["ceiling"]["ceiling_jump"])                 # first-match ceiling that match-to-match noise allows
assert CEIL == json.load(open(RES / "shape_360.json"))["supplement"]["first_match_ceiling"]["events_33"]["ceiling"] and abs(CEIL - 0.487) < 5e-4, CEIL
null_any = np.load(RES / "install_jump_placebo_null.npz")["null_jump"].astype(float)          # the 1,000 sets at arbitrary cut points
K = np.array(tc["k"]); pre, post = K < 0, K > 0; assert pre.sum() == 5 and post.sum() == 10
ev = pd.read_csv(RES / "install_event_curves.csv")
S = ev.pivot(index="event", columns="k", values="s")[list(K)]; wgt = ev.groupby("event").weight.first().loc[S.index]
Sc = S.sub(S.loc[:, list(K[pre])].mean(axis=1), axis=0)             # each change minus the mean of its own five matches before the change
step_each = Sc[1]                                                    # first-match shift of each change
sty = np.array(tc["style"]); sty_c = sty - sty[pre].mean()           # pooled values, also minus the mean of the five matches before the change
jump = float(b["observed_jump"])
P_each = np.array([e["pts_curve"] for e in b["treated_events"]]); pts = np.array(tc["pts"])
gain_each = pd.Series({f"{e['club']} / {e['new_coach']}": e["d_ppg_5_10"] for e in b["treated_events"]}).loc[S.index]
gain = r["outcomes"]["d_ppg_5_10"]

def matched_sets():
    """The 1,000 form-matched control sets. Reads the source of bounce_vs_style.py and executes only the part before its main loop (definitions and data loading, no statement that writes files),
    recomputes the main specification with its own run and its fixed seed, and records the 21 pseudo-change points drawn for every set. Returns per set the first-match shift, points change, style curve and points curve"""
    path = ROOT / "code" / "bounce_vs_style.py"; src = path.read_text(encoding="utf-8"); head = src[:src.index("results, nulls = {}, {}")]
    assert not re.search(r"json\.dump|savez|to_csv|to_parquet|open\([^)]*[\"']w", head), "the part to be executed must contain no statement that writes files"
    seed = int(re.search(r'\("matched_pre5_points", "pre5_pts", (\d+)\)', src).group(1))
    ns = {"__file__": str(path), "__name__": "bounce_vs_style_readonly"}; picked = []
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(head, str(path), "exec"), ns)
        cut = ns["cut_event"]
        def spy(sid, c):
            ce = cut(sid, c); picked.append(ce); return ce
        ns["cut_event"] = spy; res, jumps = ns["run"]("pre5_pts", seed)
    n = len(ns["treated"]); assert len(picked) == n * res["n_rep"] and all(p is not None for p in picked)
    sets = [picked[i * n:(i + 1) * n] for i in range(res["n_rep"])]
    out = dict(jumps=np.asarray(jumps, float), jumps_again=np.array([ns["pooled_jump"]([p["terms"] for p in s]) for s in sets]),
               gain=np.array([np.mean([p["d_ppg_5_10"] for p in s]) for s in sets]),
               style=np.array([ns["pooled_curve"]([p["terms"] for p in s]) for s in sets]), pts=np.array([np.mean([p["pts_curve"] for p in s], axis=0) for s in sets]))
    assert np.abs(out["jumps"] - out["jumps_again"]).max() < 1e-12
    return out
def caliper_in_source():
    """The matching rule of the main specification as written in bounce_vs_style.py, points over the previous five matches within this many points"""
    m = re.search(r'cal0 = \{"pre5_pts": (\d+),', (ROOT / "code" / "bounce_vs_style.py").read_text(encoding="utf-8")); assert m, "matching rule not found in bounce_vs_style.py"
    return int(m.group(1))
if RECOMPUTE or not MATCHED.exists():
    print("recomputing the 1,000 matched control sets with the seed fixed in bounce_vs_style.py", flush=True); M = matched_sets(); M["caliper_pre5_pts"] = np.array(caliper_in_source())
    if MATCHED.exists():
        old = dict(np.load(MATCHED)); assert set(old) == set(M) and all(np.shape(old[k]) == np.shape(M[k]) and np.abs(np.asarray(old[k], float) - np.asarray(M[k], float)).max() < 1e-12 for k in M), "the recomputed sets differ from the stored file"
        print("recomputed sets equal", MATCHED)
    else: np.savez(MATCHED, **M); print("saved", MATCHED)
else: M = dict(np.load(MATCHED)); print("matched control sets read from", MATCHED)
null_m, gain_m = M["jumps"], M["gain"]
style_m = M["style"] - M["style"][:, pre].mean(axis=1, keepdims=True); pts_m = M["pts"]      # each control set minus the mean of its own five matches before the change

# Top banner, how the goalkeeper distributes. Goalkeeper pass distance contributes most to the first-match step (decomposition in results/inference_addenda.json), so that measure is drawn
order = step_each.sort_values(); EV_LO, EV_HI = order.index[0], order.index[-1]          # the two extremes of the first-match shift, named in the dot rows
pan = pd.read_parquet(DATA / "panel.parquet"); changes = pd.read_csv(DATA / "change_events.csv")
seq = pan.sort_values(["team_id", "match_date", "match_id"])          # match order within spells, sorted as for the adoption index
PERIODS = ("base", "first", "late")                                  # predecessor's spell without its last five matches (the index baseline), the new coach's first five matches, the new coach's matches from match 11 on (the index target)
def periods_of(ev_name):
    club, coach = ev_name.split(" / "); row = changes[(changes.club == club) & (changes.new_coach == coach)]; assert len(row) == 1; row = row.iloc[0]
    gp, gn = seq[seq.spell_id == row.pred_spell], seq[seq.spell_id == row.new_spell]; team = int(gn.team_id.iloc[0])
    mp, mn = gp.match_id.tolist(), gn.match_id.tolist(); assert int(gp.team_id.iloc[0]) == team and len(mp) >= 10 and len(mn) >= 11
    return dict(event=ev_name, club=club, coach=coach, pred=row.pred_coach, team=team, base=mp[:-5], first=mn[:5], late=mn[10:])
EVENTS = [periods_of(name) for name in S.index]
def gk_passes(events):
    """All passes by the team's goalkeeper in these matches, read directly from the event files (read only) and cached under pressing_surfaces.CACHE. StatsBomb event conventions,
    events with type.name Pass and position.name Goalkeeper, including goal kicks and free kicks; location and pass.end_location are in yards,
    the pitch is 120 by 80 with the origin at the top left and y pointing down, and every team is recorded attacking left to right; pass.length is in yards; a pass without pass.outcome is complete"""
    need = {}
    for e in events:
        for m in e["base"] + e["first"] + e["late"]: need.setdefault(m, set()).add(e["team"])
    f = PF.CACHE / f"gk_passes_{len(need)}_{sum(need) % 1000003}.parquet"
    if f.exists(): return pd.read_parquet(f)
    rx = re.compile(r"^(\d+)_events\.json$"); idx = {int(rx.match(q.name).group(1)): q for q in PF.DATOS.glob("*/*_events.json") if rx.match(q.name)}
    rows = []; print(f"reading goalkeeper passes from {len(need)} event files", flush=True)
    for i, (m, teams) in enumerate(sorted(need.items())):
        for ev_ in json.load(open(idx[m])):
            if ev_["type"]["name"] == "Pass" and ev_.get("position", {}).get("name") == "Goalkeeper" and ev_["team"]["id"] in teams:
                q = ev_["pass"]; rows.append((m, ev_["team"]["id"], ev_["location"][0], ev_["location"][1], q["end_location"][0], q["end_location"][1], q["length"], "outcome" not in q))
        if (i + 1) % 300 == 0 or i + 1 == len(need): print(f"  {i + 1}/{len(need)}", flush=True)
    G = pd.DataFrame(rows, columns=["match_id", "team_id", "x", "y", "ex", "ey", "length", "complete"])
    PF.CACHE.mkdir(parents=True, exist_ok=True); G.to_parquet(f); return G
GK = gk_passes(EVENTS); panel_gk = pan.set_index(["match_id", "team_id"]).team_match_gk_pass_distance
assert GK.x.median() < 20 and abs(np.hypot(GK.ex - GK.x, GK.ey - GK.y) - GK.length).max() < 0.01      # goalkeepers play out from the left, and the length equals the distance from start to end point
for e in EVENTS:
    for k in PERIODS:
        g = GK[(GK.team_id == e["team"]) & GK.match_id.isin(e[k])]
        e[k + "_passes"] = g; e[k + "_mean"] = float(g.length.mean())                         # mean length of all goalkeeper passes in this period, yd
        e[k + "_match_mean"] = float(g.groupby("match_id").length.mean().mean()); e[k + "_panel"] = float(np.mean([panel_gk[(m, e["team"])] for m in e[k]]))
    e["closer_to_late"] = bool(abs(e["first_mean"] - e["late_mean"]) < abs(e["first_mean"] - e["base_mean"]))
    e["closer_to_late_panel"] = bool(abs(e["first_panel"] - e["late_panel"]) < abs(e["first_panel"] - e["base_panel"]))
    e["end_gap"] = e["late_mean"] - e["base_mean"]; e["end_gap_panel"] = e["late_panel"] - e["base_panel"]
K_CLOSER = sum(e["closer_to_late"] for e in EVENTS); K_CLOSER_PANEL = sum(e["closer_to_late_panel"] for e in EVENTS)
SHOW = max(EVENTS, key=lambda e: abs(e["end_gap"]))                   # which change to draw, judged on the two ends only, the largest difference between the predecessor baseline and match 11 on; where the first five matches fall plays no part in the choice
SHOW_PANEL = max(EVENTS, key=lambda e: abs(e["end_gap_panel"]))
N_DRAW = min(150, *(len(SHOW[k + "_passes"]) for k in PERIODS))       # the three pitches show the same number of passes
DRAWN = {k: SHOW[k + "_passes"].sample(n=N_DRAW, random_state=20261117 + i) for i, k in enumerate(PERIODS)}      # random sample with a fixed seed
GK_JSON = RES / "gk_pass_distance_by_period.json"
GK_TEXT = json.dumps(dict(note="Mean goalkeeper pass length (yd) in three periods of each of the 21 mid-season coach changes; computed from the event data by code/fig5_style_vs_points.py for the banner of Figure 5 and the choice of the change it shows",
               definition=dict(passes="own-team StatsBomb events with type Pass and position Goalkeeper, including goal kicks and free kicks", base="the predecessor's spell without its last five matches", first="the new coach's first five matches", late="the new coach's matches from match 11 on",
                               mean_yd="mean length of all goalkeeper passes in the period", mean_of_match_means_yd="mean of each match first, then averaged over matches", panel_mean_yd="mean over matches of team_match_gk_pass_distance in the panel",
                               closer_to_late="mean_yd of the first five matches is closer to late than to base"),
               n_changes=len(EVENTS), n_first_five_closer_to_late=K_CLOSER, n_first_five_closer_to_late_panel=K_CLOSER_PANEL,
               max_abs_diff_match_means_vs_panel_yd=max(abs(e[k + "_match_mean"] - e[k + "_panel"]) for e in EVENTS for k in PERIODS),
               max_abs_diff_pooled_vs_panel_yd=max(abs(e[k + "_mean"] - e[k + "_panel"]) for e in EVENTS for k in PERIODS),
               drawn=dict(rule="the change with the largest difference in mean_yd between base and late, ignoring first", event=SHOW["event"], same_rule_on_panel_values=SHOW_PANEL["event"], passes_drawn_per_map=N_DRAW),
               changes=[dict(event=e["event"], previous_coach=e["pred"], first_match_shift=float(step_each[e["event"]]), end_gap_yd=e["end_gap"], closer_to_late=e["closer_to_late"], closer_to_late_panel=e["closer_to_late_panel"],
                             **{k: dict(matches=len(e[k]), passes=int(len(e[k + "_passes"])), mean_yd=e[k + "_mean"], mean_of_match_means_yd=e[k + "_match_mean"], panel_mean_yd=e[k + "_panel"]) for k in PERIODS})
                        for e in sorted(EVENTS, key=lambda e: -abs(e["end_gap"]))]), indent=2, ensure_ascii=False)
if not GK_JSON.exists(): GK_JSON.write_text(GK_TEXT, encoding="utf-8")         # written on the first run only
assert GK_JSON.read_text(encoding="utf-8") == GK_TEXT, "the goalkeeper pass table differs from the stored one; stop and check instead of overwriting the result file"      # an existing table with the same content is not rewritten

# ====================================================================
# 2. Check against the result files (every number on the figure is recomputed here)
# ====================================================================
p_hi = lambda null, obs: (int((null >= obs).sum()) + 1) / (len(null) + 1)
assert len(S) == b["n_treated"] == fin["n_events"] == plc["n_pseudo_per_draw"] == 21 and set(S.index) == set(gain_each.index)
assert abs(jump - fin["jump"]) < 1e-12 and abs(jump - plc["observed_jump"]) < 1e-12 and abs(sty_c[post][0] - jump) < 1e-9
pooled_csv = (S.mul(wgt, axis=0)).sum(axis=0).to_numpy() / wgt.sum(); assert np.abs(pooled_csv - sty).max() < 1e-9      # the event curves pooled with their weights give the stored pooled curve
assert abs(float((step_each * wgt).sum() / wgt.sum()) - jump) < 1e-9
n_up, n_not = int((step_each > 0).sum()), int((step_each <= 0).sum()); assert (n_up, n_not) == (13, 8)
assert len(null_any) == plc["n_draws"] == 1000 and abs(null_any.mean() - plc["null_mean"]) < 1e-12 and abs(p_hi(null_any, jump) - plc["p_greater"]) < 1e-12
stored = np.load(RES / "bounce_vs_style_null.npz")["matched_pre5_points"]
assert len(null_m) == r["n_rep"] == 1000 and np.abs(null_m - stored).max() < 1e-12, "the matched control sets differ from the stored first-match shifts"
assert abs(null_m.mean() - r["jump_null"]["mean"]) < 1e-12 and abs(p_hi(null_m, jump) - r["jump_null"]["p_greater"]) < 1e-12
assert abs(gain_m.mean() - gain["control_mean"]) < 1e-12 and abs(p_hi(gain_m, gain["treated"]) - gain["p_treated_greater"]) < 1e-12
assert abs(gain_each.mean() - gain["treated"]) < 1e-12 and abs((pts[post].mean() - pts[pre].mean()) - gain["treated"]) < 1e-9
assert np.abs(P_each.mean(axis=0) - pts).max() < 1e-12 and set(np.unique(P_each)) == {0.0, 1.0, 3.0}
for key, arr in (("control_style_centred", style_m), ("control_pts", pts_m)):
    c = r["curves"][key]; assert np.abs(arr.mean(axis=0) - c["mean"]).max() < 1e-9 and np.abs(np.percentile(arr, 2.5, axis=0) - c["lo"]).max() < 1e-9 and np.abs(np.percentile(arr, 97.5, axis=0) - c["hi"]).max() < 1e-9
assert abs(style_m[:, post][:, 0].mean() - r["jump_null"]["mean"]) < 1e-9
assert r["caliper_widened"] == 0 and r["match_var"] == "pre5_pts"
print("numbers on the figure, recomputed against the result files")
print(f"  b  first-match shift {jump:.4f}  adoption index {fin['jump']:.4f}  pooled from the 21 event curves {float((step_each * wgt).sum() / wgt.sum()):.4f}  MATCH")
print(f"  c  random points   null mean {null_any.mean():.4f}  json {plc['null_mean']:.4f}  p {p_hi(null_any, jump):.5f}  json {plc['p_greater']:.5f}  MATCH (read)")
print(f"  c  matched form    null mean {null_m.mean():.4f}  json {r['jump_null']['mean']:.4f}  p {p_hi(null_m, jump):.5f}  json {r['jump_null']['p_greater']:.5f}  MATCH (from the per-set values, identical to the stored array)")
print(f"  c  changes that shifted toward the new coach {n_up}, did not {n_not}  MATCH")
print(f"  e  points change   changed {gain_each.mean():+.4f}  json {gain['treated']:+.4f}  kept {gain_m.mean():+.4f}  json {gain['control_mean']:+.4f}  p {p_hi(gain_m, gain['treated']):.5f}  json {gain['p_treated_greater']:.5f}  MATCH (from the per-set values)")
print(f"  b, d  control bands  mean and 2.5 to 97.5 percentiles of the per-set curves equal the stored curves  MATCH")

top_dim = json.load(open(RES / "inference_addenda.json"))["family_decomposition"]["top_dims"][0]
assert top_dim[0] == "team_match_gk_pass_distance"                   # the largest contributor to the first-match step is goalkeeper pass distance
d_mm = max(abs(e[k + "_match_mean"] - e[k + "_panel"]) for e in EVENTS for k in PERIODS); assert d_mm < 0.5      # the per-match means agree with the panel measure
print(f"  a  goalkeeper pass length  event stream against panel, largest gap of match means {d_mm:.2f} yd, of pooled means {max(abs(e[k + '_mean'] - e[k + '_panel']) for e in EVENTS for k in PERIODS):.2f} yd  MATCH")
print(f"  a  first five closer to match 11 onwards than to the previous coach  {K_CLOSER} of {len(EVENTS)} (pooled passes), {K_CLOSER_PANEL} of {len(EVENTS)} (panel match means)")
for e in sorted(EVENTS, key=lambda e: -abs(e["end_gap"])):
    print(f"       {e['event']:<42s} base {e['base_mean']:5.1f}  first five {e['first_mean']:5.1f}  match 11 on {e['late_mean']:5.1f}  end gap {e['end_gap']:+5.1f}  closer to {'match 11 on' if e['closer_to_late'] else 'previous'}{'   drawn' if e is SHOW else ''}")
print(f"  a  drawn {SHOW['event']}  ({N_DRAW} passes per map of {[len(SHOW[k + '_passes']) for k in PERIODS]})  the same rule on panel values gives {SHOW_PANEL['event']}  table identical to {GK_JSON}")

# ====================================================================
# 3. Drawing helpers added for this figure (colors, line widths and font sizes come only from figstyle_p)
# ====================================================================
KEPT_FILL = [fp.tint(fp.GREY, a) for a in (0.12, 0.27, 0.46)]        # the three layers for teams that kept their coach, matching fp.BANDS, the outermost lightest
KEPT_EDGE = fp.GREY
PRE_RAMP, POST_RAMP = [fp.tint(fp.CLUB, a) for a in (1.0, 0.50, 0.20)], [fp.tint(fp.COACH, a) for a in (1.0, 0.50, 0.20)]      # win, draw, loss, one hue from dark to light

def mountain_kept(cv, xmap, values, y, k):
    """Gray hill. Drawn exactly with fp.mountain, only the layer colors are switched to light steps of gray for the call and switched back afterwards"""
    keep = fp.BAND_FILL, fp.MOUNT_EDGE; fp.BAND_FILL, fp.MOUNT_EDGE = KEPT_FILL, KEPT_EDGE
    try: fp.mountain(cv, xmap, values, y, k)
    finally: fp.BAND_FILL, fp.MOUNT_EDGE = keep
def band(cv, xs, sets, ymap):
    """Layered band along the match index, in the same visual language as the hills. Rows of sets are control sets and columns are matches; the three layers are the central 95%, 80% and 50% of each match and the white line is the mean"""
    for pc, col in zip(fp.BANDS, KEPT_FILL):
        lo, hi = np.quantile(sets, [(1 - pc) / 2, (1 + pc) / 2], axis=0)
        cv.add_patch(Polygon(np.c_[np.r_[xs, xs[::-1]], np.r_[ymap(lo), ymap(hi)[::-1]]], closed=True, lw=0, fc=col, zorder=1))
    fp.line(cv, xs, ymap(sets.mean(axis=0)), color="white", lw=fp.LW_MARK, z=1.2, cap="round")
def yaxis(cv, x, ymap, v0, v1, major, title, x_title, minor=(), nd=0):
    """Vertical axis, drawn like fp.ruler. Ticks point left, numbers are right-aligned, and the axis name runs vertically at x_title"""
    fp.line(cv, [x, x], [float(ymap(v0)), float(ymap(v1))], color=fp.INK, lw=fp.LW_FINE, z=3)
    for v in minor: fp.line(cv, [x - 0.6, x], [float(ymap(v))] * 2, color=fp.INK, lw=fp.LW_FINE, z=3)
    labs = []
    for v in major: fp.line(cv, [x - 1.0, x], [float(ymap(v))] * 2, color=fp.INK, lw=fp.LW_FINE, z=3); labs.append(fp.small(cv, x - 1.9, float(ymap(v)) + 0.85, fp.fmt(v, nd), ha="right"))
    return cv.text(x_title, (float(ymap(v0)) + float(ymap(v1))) / 2, title, fontsize=fp.FS_AXIS, color=fp.INK, rotation=90, ha="left", va="center", gid="direct_label"), labs
def result_block(cv, x, y, points, ramp, per=3, pitch=0.84, size=1.9):
    """One small dot per team in a match, per dots to a row, stacked top down into a small column centered on (x, y); wins first, then draws, then losses, in the three steps of ramp from dark to light"""
    order = np.sort(np.asarray(points))[::-1]; rows = int(np.ceil(len(order) / per))
    for i, v in enumerate(order):
        j, c = divmod(i, per); col = ramp[{3.0: 0, 1.0: 1, 0.0: 2}[float(v)]]
        cv.plot(x + (c - (per - 1) / 2) * pitch, y + (j - (rows - 1) / 2) * pitch, ls="none", color=col, marker="o", ms=size, mfc=col, mec="none", zorder=3)
def swarm(xs, y, r=1.18, steps=(0.0, -1.2, 1.2, -2.4, 2.4)):
    """Collision avoidance for a row of small dots. Places the points from left to right and moves a point up or down when it hits one already placed. Returns the (x, y) of every point"""
    placed = {}
    for i in np.argsort(xs):
        for off in steps:
            if all((xs[i] - px) ** 2 + (y + off - py) ** 2 >= r ** 2 for px, py in placed.values()): break
        placed[i] = (float(xs[i]), y + off)
    return [placed[i] for i in range(len(xs))]

# ====================================================================
# 4. Layout in mm. Vertical guides, page margin ML, left-column vertical axis AX, right column XL and XC (panel letter, content left edge)
# ====================================================================
fp.setup()
W, ML = 180.0, fp.MARGIN
AX = ML + 11.0; PAD_L, PAD_R, D, GUT = 3.5, 2.5, 6.0, 12.0          # vertical axis, padding from the axis to the first match and from the last match to the right edge, step between matches, gap between the matches before and after the change
XA = AX + PAD_L; XB = XA + 4 * D + GUT; SX1 = XB + 9 * D + PAD_R     # first of the predecessor's last five matches, the new coach's first match, right edge of the left column
XL = SX1 + fp.PANEL_GAP; XC = XL + fp.LETTER_DX; CX1 = W - ML        # right column
YA = 6.8                                                             # panel title baseline of a
PW = 48.0; G_P = ((W - 2 * ML) - 3 * PW) / 2; YD = PW / 120; PH = 80 * YD      # pitch width, gap between neighboring pitches, mm per yard, pitch height
YN = YA + 7.6; PY = YN + 2.0; YB = PY + PH + 3.3                     # baseline of the text above the pitches, pitch top, horizontal line of the brackets
YH1 = YB + 4.3 + 0.8 + fp.PANEL_GAP + 2.2; YC0 = YH1 + fp.TITLE_GAP - 0.8      # panel title baseline and content top of b and c
YAX1 = YC0 + 54.5; B_TOP, B_BOT = YC0 + 6.0, YAX1 - 1.6              # axis row shared by b and c, plotting area of b
YH2 = YAX1 + 9.7 + 0.8 + fp.PANEL_GAP + 2.2; YC1 = YH2 + fp.TITLE_GAP - 0.8    # panel title baseline and content top of d and e
YAX2 = YC1 + 38.5; Y_RES = YAX2 - 4.6; D_TOP, D_BOT = YC1 + 1.0, Y_RES - 5.6   # axis row shared by d and e, the row of small result columns, plotting area of d
H = YAX2 + 12.4
fig, cv = fp.fig_mm(W, H)
X = lambda k: np.where(np.asarray(k, float) < 0, XA + (np.asarray(k, float) + 5) * D, XB + (np.asarray(k, float) - 1) * D)
VB0, VB1 = -0.5, 0.85; yb_ = lambda v: B_TOP + (VB1 - np.asarray(v, float)) / (VB1 - VB0) * (B_BOT - B_TOP)
VD0, VD1 = 0.0, 2.2; yd_ = lambda v: D_TOP + (VD1 - np.asarray(v, float)) / (VD1 - VD0) * (D_BOT - D_TOP)
OVER = 1.6                                                           # how far the level lines extend beyond the first and last matches
LH_NOTE = fp.FS_NOTE * 1.2 / 72 * 25.4                               # line spacing in mm when a gray note is broken into two lines, growing with the text
LS = 2.7 * fp.fs.TEXT_SCALE                                          # line spacing of the two name lines under a row of dots, growing with the text (2.7 at the base text size)
CAP = fp.FS_NOTE * 0.716 / 72 * 25.4                                 # height of the gray notes (Arial capitals and ascenders are about 0.716 of the font size), used to end a vertical leader above the text
def bbox_mm(t):
    """Bounding box in mm on the canvas of a text that has already been placed, returned as (left, right, top, bottom)"""
    bb = t.get_window_extent(fig.canvas.get_renderer()).transformed(cv.transData.inverted())
    return min(bb.x0, bb.x1), max(bb.x0, bb.x1), min(bb.y0, bb.y1), max(bb.y0, bb.y1)
def note_w(s):
    """Width in mm of a gray note. The text is placed, measured and removed again, leaving nothing on the figure"""
    t = fp.note(cv, 0, 0, s); w = fp.text_w(t); t.remove(); return w
def keep_in(t, right=None):
    """When a centered axis name is wider than its ruler, keep its right end inside the right page margin (the overhang moves left as a whole; not triggered at the base text size)"""
    right = W - ML + 0.3 if right is None else right; x0, x1, _, _ = bbox_mm(t)
    if x1 > right: t.set_x(t.get_position()[0] - (x1 - right))
    return t
assert style_m.min() > VB0 - 1 and np.quantile(style_m, 0.975, axis=0).max() < VB1 and np.quantile(style_m, 0.025, axis=0).min() > VB0 and VB0 < sty_c.min() and sty_c.max() < VB1

def match_ruler(y, title=None):
    """Horizontal axis in two parts, the predecessor's last five matches and the new coach's first ten, broken at the gap between them"""
    e = OVER / D                                                     # axis ends align with the ends of the level lines
    t = fp.ruler(cv, lambda v: XA + (np.asarray(v, float) + 5) * D, -5 - e, -1 + e, y, [-5, -4, -3, -2, -1], "", nd=0); t.remove()
    t = fp.ruler(cv, lambda v: XB + (np.asarray(v, float) - 1) * D, 1 - e, 10 + e, y, list(range(1, 11)), title or "", nd=0)
    if title: t.set_x((float(X(-5)) + float(X(10))) / 2)
    else: t.remove()
def course(sets, treated, ymap, blocks=None, y_res=None):
    """One match-by-match panel. Layered bands for teams that kept their coach, level lines and the pooled dot line for teams that changed; when blocks is given, the small columns of team results are drawn at y_res"""
    for sel, ramp, col in ((pre, PRE_RAMP, fp.CLUB), (post, POST_RAMP, fp.COACH)):
        xs = X(K[sel]); band(cv, xs, sets[:, sel], ymap)
        if blocks is not None:
            for x, col_pts in zip(xs, blocks[:, sel].T): result_block(cv, float(x), y_res, col_pts, ramp)
        y_lvl = float(ymap(treated[sel].mean()))
        fp.line(cv, [xs[0] - OVER, xs[-1] + OVER], [y_lvl, y_lvl], color=col, lw=fp.LW_KEY, z=5)
        fp.line(cv, xs, ymap(treated[sel]), color=col, lw=fp.LW_MARK, z=6, solid_joinstyle="round"); fp.dot(cv, xs, ymap(treated[sel]), color=col, size=3.6, z=7)

# -------------------- a, goalkeeper passes of one named change (banner) --------------------
fp.panel_label(cv, ML, YA, "a", f"{SHOW['club']}, goalkeeper passes")
PXS = [ML + i * (PW + G_P) for i in range(3)]
heads = ((SHOW["pred"], False, "before the last five"), (SHOW["coach"], True, "first five matches"), (SHOW["coach"], True, "match 11 onwards"))
for x, k, (who, bold, when), col in zip(PXS, PERIODS, heads, (fp.CLUB, fp.COACH, fp.COACH)):
    ax = fp.pitch(fig, x, PY, YD); d = DRAWN[k]
    for done, c in ((False, fp.tint(col, 0.38)), (True, col)):      # incomplete passes first, in a light step of the same hue; complete ones on top with semi-transparent lines, so dense areas darken naturally
        q = d[d.complete == done]
        ax.plot(np.c_[q.x, q.ex].T, np.c_[q.y, q.ey].T, color=c, lw=fp.LW_HAIR, alpha=0.55 if done else 1.0, solid_capstyle="round", zorder=4 + done)
        ax.plot(q.ex, q.ey, ls="none", color=c, marker="o", ms=1.9, mfc=c, mec="none", zorder=6 + done)
    t = fp.name(cv, x, YN, who, bold=bold); fp.note(cv, x + fp.text_w(t) + 1.6, YN, when)
    t = fp.num(cv, x + PW / 2, YB + 4.3, f"{fp.fmt(SHOW[k + '_mean'], 1)} yd", ha="center")   # mean length for this pitch, written directly below it
    if k == PERIODS[0]: fp.note(cv, x + PW / 2 - fp.text_w(t) / 2 - 2.0, YB + 4.3, "mean pass length", ha="right")
tl = next(t_ for t_ in cv.texts if t_.get_text() == "mean pass length")
if bbox_mm(tl)[0] < ML - 2.0:                                        # with enlarged text the line would leave the canvas on the left, so it is broken into two lines, mean on the upper one and the rest on the baseline of the number (not triggered at the base text size)
    tl.set_text("pass length"); fp.note(cv, tl.get_position()[0], YB + 4.3 - LH_NOTE, "mean", ha="right")
for i, (col, lw) in enumerate(((fp.CLUB, fp.LW_MARK), (fp.COACH, fp.LW_RULE))):
    xa, xz = PXS[i] + PW / 2 + 2.0, PXS[i + 1] + PW / 2 - 2.0; fp.bracket(cv, xa, xz, YB, col, lw)
    fp.num(cv, (xa + xz) / 2, YB + 4.3, f"{fp.fmt(SHOW[PERIODS[i + 1] + '_mean'] - SHOW[PERIODS[i] + '_mean'], 1, plus=True)} yd", ha="center")      # difference in mean length between neighboring pitches
cv.annotate("", xy=(W - ML, YA - 0.75), xytext=(W - ML - 5.0, YA - 0.75), arrowprops=dict(arrowstyle="-|>", color=fp.GREY, lw=fp.LW_FINE, mutation_scale=4.5, shrinkA=0, shrinkB=0))
fp.note(cv, W - ML - 6.6, YA, "attack", ha="right")                  # attack direction, at the right end of the title line

# -------------------- b, style match by match --------------------
fp.panel_label(cv, ML, YH1, "b", "Style of play")
course(style_m, sty_c, yb_)
y0, y1 = float(yb_(0.0)), float(yb_(jump)); x1 = float(X(1))
fp.line(cv, [float(X(-1)) + OVER, x1], [y0, y0], color=fp.CLUB, lw=fp.LW_HAIR, z=4)          # the level before the change extended to the new coach's first match
fp.line(cv, [x1, x1], [y0, y1], color=fp.COACH, lw=fp.LW_KEY, z=7.5, cap="round"); fp.dot(cv, x1, y1, size=5.6, z=8)
t = fp.num(cv, x1 - 2.3, (y0 + y1) / 2 + 1.0, fp.fmt(jump, 2, plus=True), ha="right", bold=True)
if x1 - 2.3 - fp.text_w(t) < float(X(-1)) + 1.2: t.set_x(min(x1 - 1.5, float(X(-1)) + 1.2 + fp.text_w(t)))     # with enlarged text the number would touch the gray band before the change, so it moves closer to the vertical segment (not triggered at the base text size)
yc_ = float(yb_(CEIL)); fp.line(cv, [x1 - OVER, float(X(10)) + OVER], [yc_, yc_], color=fp.GREY, lw=fp.LW_FINE, z=4.5)      # ceiling, the same number as the vertical segments in c
fp.halo(fp.note(cv, x1 + 2.6, yc_ - 0.9, "ceiling"))
fp.name(cv, float(X(-5)) - OVER, YC0 + 2.8, "Previous coach"); fp.name(cv, x1 - OVER, YC0 + 2.8, "New coach")
fp.note(cv, x1 - OVER, float(yb_(np.quantile(style_m[:, post][:, 0], 0.025))) + 3.4, "coach kept")
YT = [yaxis(cv, AX, yb_, VB0, VB1, (-0.5, 0.0, 0.5), "Shift toward the new coach's style", ML, minor=(-0.25, 0.25, 0.75), nd=1)]
match_ruler(YAX1, "Match relative to the coach change")

# -------------------- d, points per match, match by match --------------------
fp.panel_label(cv, ML, YH2, "d", "Points")
course(pts_m, pts, yd_, blocks=P_each, y_res=Y_RES)
YT.append(yaxis(cv, AX, yd_, VD0, VD1, (0, 1, 2), "Points per match", ML, minor=(0.5, 1.5)))
shift = 0.0                                                          # with enlarged text the vertical axis names are longer than the axes and would cover the widest tick numbers, so both move left until clear (not triggered at the base text size)
for tt, labs in YT:
    tx0, tx1, ty0, ty1 = bbox_mm(tt)
    for lab in labs:
        lx0, _, ly0, ly1 = bbox_mm(lab)
        if ly0 < ty1 and ty0 < ly1: shift = max(shift, tx1 - (lx0 - 0.4))
if shift > 0:
    for tt, _ in YT: tt.set_x(tt.get_position()[0] - shift)
match_ruler(YAX2, "Match relative to the coach change")

# -------------------- c and e, observed values against the distributions of teams that kept their coach --------------------
C0, C1 = -1.1, 1.45; xc = lambda v: XC + (np.asarray(v, float) - C0) / (C1 - C0) * (CX1 - XC)
E0, E1 = -0.35, 1.60; xe = lambda v: XC + (np.asarray(v, float) - E0) / (E1 - E0) * (CX1 - XC)
HM = 6.6; kc = HM / max(fp.peak(null_any), fp.peak(null_m)); ke = kc * (E1 - E0) / (C1 - C0)      # the three hills have equal areas; the tallest, in c, is HM mm
RB = 15.5                                                            # from the top of a row to the hill baseline
CLUB_SHORT = {"Celta Vigo": "Celta"}
tag_of = lambda name: f"{name.split(' / ')[1].split()[-1]}, {CLUB_SHORT.get(name.split(' / ')[0], name.split(' / ')[0])}"      # names on the dot rows, abbreviated only
MEAN_T = []                                                          # the mean written above the hill of each row, in drawing order; the ceiling label of c keeps clear of it

def hill_row(xmap, yt, label, null, obs, k, bold=False, tag=None, write_obs=True):
    yb = yt + RB; xm, xo = float(xmap(null.mean())), float(xmap(obs))
    fp.name(cv, XC, yt + 2.8, label); fp.line(cv, [XC, CX1], [yb, yb], color=fp.LGREY, lw=fp.LW_HAIR, z=1); mountain_kept(cv, xmap, null, yb, k)
    fp.line(cv, [xm] * 2, [yb, yb + 1.9], color=fp.GREY, lw=fp.LW_MARK, z=5); fp.reading(cv, xo, xm, yb, color=fp.COACH, size=6.2)
    MEAN_T.append(fp.num(cv, xm, yb - fp.peak(null) * k - 1.7, fp.fmt(float(null.mean()), 2, plus=True), ha="center", bold=bold))
    tt = fp.note(cv, xo + 2.6, yb - 1.4, tag) if tag else None       # right next to the dot, above the row line
    to = fp.num(cv, xo, yb + 5.4, fp.fmt(obs, 2, plus=True), ha="center", bold=bold) if write_obs else None      # an observed value already written on the row above is not repeated
    if tt is not None and to is not None and bbox_mm(tt)[1] > CX1 + 0.3:      # with enlarged text it does not fit right of the dot, so it moves left of the number under the dot, on the same baseline (not triggered at the base text size)
        tt.set_ha("right"); tt.set_position((xo - fp.text_w(to) / 2 - 1.5, yb + 5.4))
    return yb
def each_row(xmap, ys, values, plan):
    """Values of the 21 single changes as a row of small dots; plan gives the line and side for the changes whose names are written. A named dot is swapped to the bottom of its stack so that its leader line does not cross other dots"""
    x0 = float(xmap(0.0)); fp.line(cv, [x0, x0], [ys - 2.4, ys + 2.4], color=fp.GREY, lw=fp.LW_HAIR, z=1)
    pos = swarm(np.asarray(xmap(values.to_numpy()), float), ys); idx = list(values.index); y_low = max(p[1] for p in pos)
    for name in plan:
        i = idx.index(name); j = max((q for q in range(len(pos)) if abs(pos[q][0] - pos[i][0]) < 0.6), key=lambda q: pos[q][1]); pos[i], pos[j] = pos[j], pos[i]
    for q in pos: fp.dot(cv, *q, size=3.3, z=7)
    span = {}                                                        # left and right ends of each name, placed as fp.callout places them
    for name, (row_i, side) in plan.items():
        x, w = pos[idx.index(name)][0], note_w(tag_of(name)); span[name] = (x + 1.4, x + 1.4 + w) if side > 0 else (x - 1.4 - w, x - 1.4)
    clash = {a for a in plan for c_ in plan if a != c_ and plan[a][0] == plan[c_][0] and span[a][0] < span[c_][1] + 1.0 and span[c_][0] < span[a][1] + 1.0}
    for name, (row_i, side) in plan.items():
        x, y = pos[idx.index(name)]; y_lab = y_low + 4.6 + LS * row_i
        if name not in clash: fp.callout(cv, x, y, y_lab, tag_of(name), side=side); continue
        w = note_w(tag_of(name)); xl = min(max(x - w / 2, XC), CX1 - w)      # with enlarged text two names on the same line collide, so each hangs right under its dot, kept inside the two ends of the axis, with a vertical leader down to the top of the text (not triggered at the base text size)
        fp.line(cv, [x, x], [y + 0.9, y_lab - CAP - 0.5], color=fp.GREY, lw=fp.LW_HAIR, z=5)
        fp.halo(fp.note(cv, xl, y_lab, tag_of(name), color=fp.INK))

fp.panel_label(cv, XL, YH1, "c", "The first match")
hill_row(xc, YC0, "Kept coach, any form", null_any, jump, kc, tag="coach changed")
yb2 = hill_row(xc, YC0 + 24.0, "Kept coach, equally poor form", null_m, jump, kc, write_obs=False)
each_row(xc, yb2 + 5.6, step_each, {EV_LO: (0, 1), EV_HI: (0, -1)})
xce = float(xc(CEIL))
for yb_row in (YC0 + RB, yb2): fp.line(cv, [xce, xce], [yb_row - HM - 0.6, yb_row + 1.2], color=fp.GREY, lw=fp.LW_FINE, z=4)      # ceiling, one segment per row, drawn as in the shape figure (Figure 4)
t = fp.note(cv, xce, YC0 + RB - HM - 1.6, "ceiling", ha="center"); a0, a1, a2, a3 = bbox_mm(MEAN_T[0]); b0, _, b2, b3 = bbox_mm(t)
if b0 < a1 + 1.0 and b2 < a3 and a2 < b3:                           # with enlarged text the label would touch the number above the hill (not triggered at the base text size). Moved only to the right it would share that number's baseline less than 1.5 mm away and read as one string,
    t.set_ha("left"); t.set_position((xce + 0.9, YC0 + RB - HM - 0.6 + CAP))      # so it hangs right of the top of the vertical line instead, its cap top level with the line's top end, below the baseline of that number
    g_, d_ = fp.density(null_any); b0, b1, b2, b3 = bbox_mm(t); on = (xc(g_) >= b0 - 0.5) & (xc(g_) <= b1 + 0.5)
    assert b0 - a1 >= 4.0 and b2 > a3 and YC0 + RB - (float(d_[on].max()) * kc if on.any() else 0.0) > b3 + 0.5 and b1 < CX1, (b0 - a1, b2 - a3)      # at least 4 mm from that number and below its baseline, clear of the hill and inside the right edge
keep_in(fp.ruler(cv, xc, C0, C1, YAX1, (-1.0, 0.0, 1.0), "Shift toward the new coach's style", minor=(-0.5, 0.5), nd=0))

fp.panel_label(cv, XL, YH2, "e", "The first ten matches")
yb3 = hill_row(xe, YC1, "Kept coach, equally poor form", gain_m, gain["treated"], ke, bold=True)
plan_e = {a: (i, -1) for i, a in enumerate(sorted((EV_HI, EV_LO), key=lambda a: gain_each[a]))}      # both names on the left, the leftmost one on the upper line
each_row(xe, yb3 + 11.5, gain_each, plan_e)
keep_in(fp.ruler(cv, xe, E0, E1, YAX2, (0.0, 0.5, 1.0, 1.5), "Change in points per match", nd=1))

drawn = [t.get_text() for t in cv.texts if t.get_gid() == "stat"]
print("numbers as drawn  " + "  ".join(drawn))
print("font sizes used  " + str(sorted({round(t.get_fontsize(), 1) for t in cv.texts if t.get_text().strip()})))
for v in (jump, float(null_any.mean()), float(null_m.mean()), gain["treated"], gain["control_mean"]): assert fp.fmt(v, 2, plus=True) in drawn, v
for v in [f"{fp.fmt(SHOW[k + '_mean'], 1)} yd" for k in PERIODS] + [f"{fp.fmt(SHOW[b_ + '_mean'] - SHOW[a_ + '_mean'], 1, plus=True)} yd" for a_, b_ in zip(PERIODS, PERIODS[1:])]: assert v in drawn, v
fp.save(fig, OUT / "fig5_style_vs_points")

# ====================================================================
# 5. Caption (all numbers come from the results read and checked above)
# ====================================================================
def pval(p): return "P < 0.001" if p < 0.001 else f"P = {p:.3f}" if p < 0.01 else f"P = {p:.2f}"
f2 = lambda v: fp.fmt(float(v), 2, plus=True)
b3, b2, b1 = (int(round(v * 100)) for v in fp.BANDS[::-1]); n_ev = len(S); n_set = f"{len(null_m):,}"; n_ps = plc["n_pseudo_per_draw"]; cal = int(M["caliper_pre5_pts"])
assert len(null_any) == len(null_m) and cal == 1                     # the matching rule, points over the previous five matches within 1 point
p_any, p_m, p_g = pval(p_hi(null_any, jump)), pval(p_hi(null_m, jump)), pval(p_hi(gain_m, gain["treated"]))
TARG1 = fin["params"]["TARG"] + 1; assert TARG1 == 11                 # the index target starts at the new coach's match 11
CAPTION = [
 f"<b>Figure 5.</b> After a mid-season coach change, style shifts in the new coach's first match, but points recover no more than in equally struggling teams that kept their coach.",
 f"(a) Goalkeeper passes, whose length contributes most to the first-match shift, at {SHOW['club']}, the change of {n_ev} with the largest difference in mean length between the previous coach and the new coach from match 11.",
 f"Lines, {N_DRAW} random passes per map (pale, incomplete; claret, previous coach; blue, new coach); numbers, mean length and differences; in {K_CLOSER} of {n_ev} changes the first five matches lay nearer the later value.",
 f"(b) Pooled style of the {n_ev} changes (0, the previous coach's last five; 1, the whole distance to the new coach's style from match {TARG1}); heavy lines, means; bar, first-match shift ({f2(jump)}); gray line, the ceiling that match-to-match noise allows ({fp.fmt(CEIL, 2)}).",
 f"Gray bands, central {b3}%, {b2}% and {b1}% of {n_set} control sets of {n_ps} pseudo-changes in tenures without a change, matched within {cal} point over the previous five matches.",
 f"For the controls the new coach's style is the same coach's play from match {TARG1} after the pseudo-change, so the bands drift upwards.",
 f"(c) First-match shift against sets at random points (mean {f2(null_any.mean())}, one-sided {p_any}) and matched sets ({f2(null_m.mean())}, {p_m}); hills shaded as the bands; small dots, single changes, {n_up} toward the new coach, {n_not} not.",
 f"(d) Points per match, as in (b); stacked dots, each team's result (dark, win; mid, draw; pale, loss).",
 f"(e) Points per match, first ten matches minus last five, {f2(gain['treated'])} after a change, {f2(gain['control_mean'])} in the matched sets ({p_g}).",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); assert 150 <= n_words <= 270, (n_words, [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION])
cap = OUT / "fig5_style_vs_points_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
