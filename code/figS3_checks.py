"""
figS3_checks.py, Figure S3 of the paper, whether the three main results hold under other choices and other data, plus its caption file
============================
Four panels, 180 mm wide. Panel a takes the first row, with row names at the start of each row (first column) and the axis
across the last two columns; the four blocks of b form two rows of two, each half the width; c takes the first two of the
three columns of the last row and d the third.
a, the first-match shift does not depend on the window. The first row is the main first-match shift (large dot) against
  1,000 placebo sets at random cut points in tenures without a change (gray layered hill), the second row the shifts of the
  36 window combinations, and the third the pooled shift after leaving out each of the 21 changes in turn, with the changes
  left out for the lowest and highest values named. A thin line down from the large dot carries the main value through the
  three rows, which share one horizontal axis. Row names sit at the row starts, and the last two are followed by the range
  of their row in smaller gray type.
b, replication on the Understat match data from six leagues. The result file stores only summaries, not the per-draw arrays of the
  permutations and controls, so the four blocks show only dots, ticks and intervals, no hills. The upper row holds the two
  results that show a difference. Left, the style distance between the same coach's two teams against the mean after
  permuting coaches within clubs; right, the points change after a coach change against form-matched teams that kept their
  coach (the gray flat block standing on the row line is the central 95% of the 1,000 control sets, and the thin line is the
  bootstrap 95% interval of the difference, measured from the control mean). The lower row holds the two that show none.
  Left, the first-match shift of 140 changes against placebo sets (the flat block is the central 95% of 1,000 placebo sets),
  with a short ink tick at the ceiling measurable with four coarse measures; right, the card's error against three other
  methods, which cannot be told apart from shrinking by half.
c, replication on open event data, five leagues, 2015/16. Left, the pooled first-match shift of 17 changes against 1,000
  placebo sets, with the dot inside the hill; right, the points change against 1,000 form-matched control sets. A row of
  small dots below gives the 17 single changes, naming the two with the lowest and highest first-match shifts.
d, the card needs fine-grained measures. The hill is the relative gain over 2,000 draws keeping one random measure per
  family, the large dot the gain with all 33 measures, and below it a row of two named small dots, the darker for 33
  measures (with a thin line down from the large dot, drawn as in a) and the lighter for the gain with four coarse measures.
  The hill is a sampling distribution, drawn in light steps of ink, as in panel b of Figure 6.
The script writes the caption from the result files as plain English text in one paragraph. Drawing comes from
figstyle_p; the script adds hills with other colors (fp.mountain with gray or ink layers), collision avoidance for a row of
small dots (as in fig5_style_vs_points.py), names led upwards (fp.callout), a gray note after the panel titles, flat blocks
for intervals stored only by their two ends, and a text row placing a note next to a number. It writes no result file.

The placebo of a is read from results/install_jump_placebo_null.npz and the window combinations from
results/sensitivity_install.csv; the leave-one-out values are recomputed from results/install_event_curves.csv with the
pooling of the main analysis (numerators and denominators summed, weights from the weight column), and their minimum and
maximum are checked against results/inference_addenda.json. Panel b reads only the summaries in results/public_replication.json.
The two arrays of c were not stored, so the script imports code/open_event_replication.py and recomputes them with its
zscore, analysis1 and analysis2 and its fixed seeds on the stored indicator panel (calling the functions only, not its
main, and writing nothing), recording each set's value by temporarily wrapping its pooled function, then asserts agreement
with the means and p values in results/open_event_replication.json. The 2,000 draws of d were not stored either, so the
script reads the source of code/card_coarse_ablation.py, removes its two log statements, executes it up to the end of the
sampling with its fixed seed 20261117 and asserts agreement with the median, percentiles and shares in
results/card_coarse_ablation.json. card_coarse_ablation.py is a main-pipeline script that is not in this repository, and it
needs the licensed data; when it is absent, the two arrays of d are read from the shipped results/figS3_checks_cache.npz
instead and checked against results/card_coarse_ablation.json in the same way. With --cache <file.npz> the recomputed arrays
are saved on the first run and read on later runs, which skips both open_event_replication.py and card_coarse_ablation.py.
The cache holds c_placebo (1,000 placebo first-match shifts), c_paired_jump and c_paired_gain (first-match shift and points
change of the 1,000 form-matched sets), c_check (summaries returned by analysis1 and analysis2), d_draws (the 2,000
one-per-family gains) and d_g (the gains with 33 and with four coarse measures). With the shipped cache file the figure is
drawn from shipped files alone (the result files below, code/public_replication.py read as text and
figures/_assets/statsbomb_logo.png); without a cache file, panel c needs the open-data indicator panel written by
code/open_event_replication.py.
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the ranges after the row names of a move to a line under the names when they do not fit, the two groups of text at the
lower left of b move left together when they would touch the leader of the ceiling, two names on the same line under a row
of small dots that would collide each hang right under their own dot, the two name lines under the dots are spaced with the
text, and the data note after the title of d moves to a line under the title when it does not fit, moving the content of c
and d down with it. At FIG_TEXT_SCALE=1 none of this is triggered.

Input   shipped in results/
          sensitivity_install.csv, sensitivity_install.json, adoption_index.json
          install_jump_placebo.json, install_jump_placebo_null.npz, install_event_curves.csv, inference_addenda.json
          public_replication.json, open_event_replication.json, card_coarse_ablation.json
          figS3_checks_cache.npz (the recomputed arrays of c and d, read with --cache, and the arrays of d without
          card_coarse_ablation.py)
        derived from the public StatsBomb open data, needed only without a saved --cache file
          data/event_indicators_open_2015_16.parquet, data/open_2015_16_spells.csv (written by open_event_replication.py)
        not shipped, main pipeline, used only without a saved --cache file and only when present
          code/card_coarse_ablation.py and what it reads, results/reliability_results.csv, results/hiring_cards.json,
          results/early_read_and_card_baselines.json and the licensed data/panel.parquet and data/spells.parquet
        code and assets
          figstyle_p.py (style), open_event_replication.py (panel c without a cache), public_replication.py (read as
          text to confirm the 1,000 matched sets), figures/_assets/statsbomb_logo.png (the StatsBomb logo that the open
          data terms ask for)
Output  figures/figS3_checks.png (300 dpi), figures/figS3_checks.pdf, figures/figS3_checks_caption.txt

Usage
  python code/figS3_checks.py --cache results/figS3_checks_cache.npz           draw from the shipped cache
  python code/figS3_checks.py                                                  recompute c from the open data (and d when card_coarse_ablation.py is present)
  python code/figS3_checks.py --out <dir> --cache <file.npz>                   writes the PNG, PDF and caption to <dir> and the recomputed arrays to <file.npz>
  FIG_TEXT_SCALE=1 python code/figS3_checks.py --cache results/figS3_checks_cache.npz   draw at the base text size

Last modified 2026-11-27
"""
import contextlib, io, json, re, sys
sys.dont_write_bytecode = True                                       # do not add files to code/__pycache__
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp
from matplotlib.patches import Rectangle
import matplotlib.pyplot as plt

DATA, RES = ROOT / "data", ROOT / "results"
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = Path(arg("--out", ROOT / "figures")); CACHE = arg("--cache")
p_hi = lambda null, obs: (int((np.asarray(null) >= obs).sum()) + 1) / (len(null) + 1)

# ====================================================================
# 1. Loading
# ====================================================================
# a, window combinations, leave one out, placebo
sens = pd.read_csv(RES / "sensitivity_install.csv"); sens_j = json.load(open(RES / "sensitivity_install.json"))
fin = json.load(open(RES / "adoption_index.json")); plc = json.load(open(RES / "install_jump_placebo.json"))
null_a = np.load(RES / "install_jump_placebo_null.npz")["null_jump"].astype(float)
ev = pd.read_csv(RES / "install_event_curves.csv"); S = ev.pivot(index="event", columns="k", values="s"); wgt = ev.groupby("event").weight.first().loc[S.index]
step = S[1] - S[[k for k in S.columns if k < 0]].mean(axis=1)        # each change's own first-match shift, the new coach's first match minus the mean of the five matches before the change
jump = float(fin["jump"])
loo = pd.Series({e: float(((step * wgt).sum() - step[e] * wgt[e]) / (wgt.sum() - wgt[e])) for e in S.index})      # pooled shift after leaving out one change, numerators and denominators summed separately
rig = json.load(open(RES / "inference_addenda.json"))["loo_unweighted"]
main_row = sens[(sens.PRE == fin["params"]["PRE"]) & (sens.MINBASE == fin["params"]["MINBASE"]) & (sens.NEWMIN == fin["params"]["NEWMIN"]) & (sens.TARG == fin["params"]["TARG"])]

# b, Understat match data, summaries only
pub = json.load(open(RES / "public_replication.json")); port, itt, card_pub, inst = pub["portability"], pub["results_after_change"]["itt"], pub["hiring_card"], pub["installation"]

# c, open event data, the two arrays recomputed with the functions and seeds of the original script
oj = json.load(open(RES / "open_event_replication.json")); o1, o2 = oj["analysis1"]["main_strict"], oj["analysis2"]["main"]
def open_arrays():
    """Import open_event_replication and recompute the main specification on the stored indicator panel with its analysis1 and analysis2 (calling the functions only, not running main, writing no file).
    Both functions return only summaries, so the per-set values are recorded by temporarily wrapping the module's pooled; the placebo makes one call per set, and the matched controls make one call per set from which the cut points drawn for that set are read.
    Returns the placebo first-match shifts, the first-match shifts and points changes of the matched controls, and the functions' own return values"""
    with contextlib.redirect_stdout(io.StringIO()):
        import open_event_replication as OE
        full = pd.read_parquet(DATA / "event_indicators_open_2015_16.parquet"); sp = pd.read_csv(DATA / "open_2015_16_spells.csv")
        metrics = oj["indicator_sets"]["main"]; changes = pd.DataFrame(oj["in_season_changes"]["all"])
        placebo, paired, orig = [], [], OE.pooled
        def spy(terms, PRE=5):
            out = orig(terms, PRE); f1, f2 = sys._getframe(1), sys._getframe(2)
            if f1.f_code.co_name == "placebo": placebo.append(out[2])
            elif f2.f_code.co_name == "analysis2" and "picks" in f2.f_locals: paired.append((out[2], float(np.mean([q["d_ppg_5_10"] for q in f2.f_locals["picks"]]))))
            return out
        OE.pooled = spy
        try:
            dfz = OE.zscore(full, metrics)
            r1, _ = OE.analysis1(dfz, sp, changes, metrics, OE.STRICT, OE.SEEDS["placebo_main_strict"], "main strict")
            r2 = OE.analysis2(dfz, sp, r1["events"], metrics, OE.SEEDS["paired_main"], "main")
        finally: OE.pooled = orig
    paired = np.array(paired)
    return dict(placebo=np.array(placebo), paired_jump=paired[:, 0], paired_gain=paired[:, 1],
                check=np.array([r1["jump"], r1["placebo"]["null_mean"], r1["placebo"]["p_greater"], r1["placebo"]["seed"], r1["n_events"],
                                r2["outcomes"]["d_ppg_5_10"]["treated"], r2["outcomes"]["d_ppg_5_10"]["control_mean"], r2["outcomes"]["d_ppg_5_10"]["p_treated_greater"], r2["seed"], r2["n_rep"]]))
# d, the 2,000 draws keeping one random measure per family, recomputed with the algorithm and seed of the original script
cj = json.load(open(RES / "card_coarse_ablation.json")); opf = cj["one_per_family"]
def coarse_draws():
    """Read the source of card_coarse_ablation.py and execute it only up to the end of the sampling (before the json is written), replacing the two statements that open and write the log and leaving everything else untouched. Returns the relative gains of the 2,000 draws and the gains it computes for the full and the coarse versions"""
    path = ROOT / "code" / "card_coarse_ablation.py"; src = path.read_text(encoding="utf-8"); head = src[:src.index("out = dict(")]
    a, b = 'LOG = open(RES / "card_coarse_ablation.log", "w")', 'print(s, flush=True); LOG.write(s + "\\n")'
    assert head.count(a) == 1 and head.count(b) == 1 and "default_rng(20261117)" in head
    head = head.replace(a, "LOG = None").replace(b, "pass")
    assert not re.search(r"json\.dump|savez|to_csv|to_parquet|open\([^)]*[\"']w|\.write\(", head), "the part to be executed must contain no statement that writes files"
    ns = {"__file__": str(path), "__name__": "card_coarse_ablation_readonly"}
    with contextlib.redirect_stdout(io.StringIO()): exec(compile(head, str(path), "exec"), ns)
    return dict(draws=np.asarray(ns["Gs"], float), g=np.array([ns["full"]["G"], ns["coarse"]["G"]]))
if CACHE and Path(CACHE).exists(): R = dict(np.load(CACHE)); print("recomputed arrays read from cache", CACHE)
else:
    print("recomputing the open-data control sets with the seeds fixed in open_event_replication.py", flush=True); R = {"c_" + k: v for k, v in open_arrays().items()}
    if (ROOT / "code" / "card_coarse_ablation.py").exists():
        print("recomputing the 2,000 one-per-family draws with the seed fixed in card_coarse_ablation.py", flush=True); R.update({"d_" + k: v for k, v in coarse_draws().items()})
    else:                                                            # the main-pipeline script is not shipped, so the two arrays of d come from the shipped cache and are checked below like recomputed ones
        st = np.load(RES / "figS3_checks_cache.npz"); R.update(d_draws=st["d_draws"], d_g=st["d_g"]); print("one-per-family draws read from", RES / "figS3_checks_cache.npz")
    if CACHE: np.savez(CACHE, **R)
null_c, gain_c, draws = R["c_placebo"], R["c_paired_gain"], R["d_draws"]
E1 = pd.DataFrame(o1["events"]); E2 = pd.DataFrame(o2["treated_events"])
key = lambda d: d.club + " / " + d.new_coach
jump_each_c = pd.Series(E1.event_jump.values, index=key(E1)); gain_each_c = pd.Series(E2.d_ppg_5_10.values, index=key(E2)).loc[jump_each_c.index]

# ====================================================================
# 2. Check against the result files (every number on the figure is recomputed here; stop on any mismatch)
# ====================================================================
# a
assert len(sens) == sens_j["n_combos"] == 36 and len(main_row) == 1
assert abs(sens.jump.min() - sens_j["rng"][0]) < 1e-12 and abs(sens.jump.max() - sens_j["rng"][1]) < 1e-12
assert abs(float(main_row.jump.iloc[0]) - jump) < 1e-9 and abs(sens.jump.min() - jump) < 1e-9 and abs(sens_j["primary"]["jump"] - jump) < 1e-12      # the main specification is the smallest of the 36
assert len(S) == fin["n_events"] == plc["n_pseudo_per_draw"] == 21 and abs(float((step * wgt).sum() / wgt.sum()) - jump) < 1e-9
assert len(null_a) == plc["n_draws"] == 1000 and abs(null_a.mean() - plc["null_mean"]) < 1e-12 and abs(p_hi(null_a, jump) - plc["p_greater"]) < 1e-12
assert abs(loo.min() - rig["loo_min"]) < 1e-9 and abs(loo.max() - rig["loo_max"]) < 1e-9 and loo.idxmin() == rig["loo_min_drop"] and loo.idxmax() == rig["loo_max_drop"]
n_out_a = int((np.r_[sens.jump.values, loo.values] > np.quantile(null_a, 0.975)).sum()); assert n_out_a == len(sens) + len(loo)      # all 57 values lie outside the central 95% of the placebo
# b
assert abs(itt["diff"] - (itt["treated"] - itt["control_mean"])) < 1e-12 and itt["control_ci95"][0] < itt["control_mean"] < itt["control_ci95"][1] < itt["treated"]
assert itt["diff_ci95"][0] < 0 < itt["diff"] < itt["diff_ci95"][1] and port["obs_l1"] < port["null_l1"] and card_pub["placebo"]["n"] == 10000
mae = card_pub["mae"]; assert mae["equal_blend"] < mae["shrink_half"] < mae["keep"] < mae["import_coach"]
ip = inst["placebo"]; assert ip["n"] == 1000 and ip["ci95"][0] < inst["jump"] < ip["mean"] < ip["ci95"][1] < inst["ceiling"] and abs(inst["ratio_to_ceiling"] - inst["jump"] / inst["ceiling"]) < 1e-12
# c
ck = R["c_check"]
assert len(null_c) == o1["placebo"]["n_draws"] == 1000 and int(ck[3]) == o1["placebo"]["seed"] == oj["seeds"]["placebo_main_strict"] and int(ck[4]) == o1["n_events"] == 17
assert abs(ck[0] - o1["jump"]) < 1e-12 and abs(ck[1] - o1["placebo"]["null_mean"]) < 1e-12 and abs(ck[2] - o1["placebo"]["p_greater"]) < 1e-12, "the recomputed placebo differs from the stored one"
assert abs(null_c.mean() - o1["placebo"]["null_mean"]) < 1e-12 and abs(p_hi(null_c, o1["jump"]) - o1["placebo"]["p_greater"]) < 1e-12
assert abs(np.percentile(null_c, 2.5) - o1["placebo"]["null_ci95"][0]) < 1e-12 and abs(null_c.max() - o1["placebo"]["null_max"]) < 1e-12
g2 = o2["outcomes"]["d_ppg_5_10"]
assert len(gain_c) == o2["n_rep"] == int(ck[9]) == 1000 and int(ck[8]) == o2["seed"] == oj["seeds"]["paired_main"] and o2["n_treated"] == 17
assert abs(ck[5] - g2["treated"]) < 1e-12 and abs(ck[6] - g2["control_mean"]) < 1e-12 and abs(ck[7] - g2["p_treated_greater"]) < 1e-12, "the recomputed matched controls differ from the stored ones"
assert abs(gain_c.mean() - g2["control_mean"]) < 1e-12 and abs(p_hi(gain_c, g2["treated"]) - g2["p_treated_greater"]) < 1e-12
assert abs(R["c_paired_jump"].mean() - o2["style_jump"]["control_mean"]) < 1e-12 and abs(p_hi(R["c_paired_jump"], o1["jump"]) - o2["style_jump"]["p_treated_greater"]) < 1e-12
assert abs(float((E1.weight * E1.event_jump).sum()) - o1["jump"]) < 1e-9 and abs(gain_each_c.mean() - g2["treated"]) < 1e-12 and set(key(E1)) == set(key(E2))
# d
g_full, g_coarse = cj["full_33"]["G"], cj["coarse_4"]["G"]
assert len(draws) == opf["n_draws"] == 2000 and abs(R["d_g"][0] - g_full) < 1e-12 and abs(R["d_g"][1] - g_coarse) < 1e-12
assert abs(np.median(draws) - opf["G_median"]) < 1e-12 and abs(np.percentile(draws, 5) - opf["G_p05"]) < 1e-12 and abs(np.percentile(draws, 95) - opf["G_p95"]) < 1e-12, "the recomputed draws differ from the stored ones"
assert abs(np.mean(draws > 0) - opf["share_positive"]) < 1e-12 and abs(np.mean(draws >= g_full) - opf["share_at_least_full"]) < 1e-12
assert abs(g_full - (1 - cj["full_33"]["equal_blend"] / cj["full_33"]["shrink_half"])) < 1e-12 and cj["n_appointments"] == 7
assert fp.fmt(float(draws.mean()), 2) == fp.fmt(opf["G_median"], 2)   # the peak label is the mean, equal to the stored median at two decimals
print("numbers on the figure, recomputed against the result files")
print(f"  a  main shift {jump:.4f}  36 window combinations {sens.jump.min():.4f} to {sens.jump.max():.4f}  json {sens_j['rng'][0]:.4f} to {sens_j['rng'][1]:.4f}  MATCH (read)")
print(f"  a  leave one out {loo.min():.4f} ({loo.idxmin()}) to {loo.max():.4f} ({loo.idxmax()})  inference_addenda {rig['loo_min']:.4f} to {rig['loo_max']:.4f}  MATCH (recomputed from the 21 event curves)")
print(f"  a  placebo mean {null_a.mean():.4f}  json {plc['null_mean']:.4f}  p {p_hi(null_a, jump):.5f}  json {plc['p_greater']:.5f}  MATCH (read)")
print(f"  b  style distance {port['obs_l1']:.4f} against {port['null_l1']:.4f}  p {port['p_l1']:.5f}  (json only, no arrays stored)")
print(f"  b  points {itt['treated']:+.4f} against {itt['control_mean']:+.4f}  control 95% {itt['control_ci95'][0]:+.3f} to {itt['control_ci95'][1]:+.3f}  p {itt['p_treated_greater']:.4f}  difference 95% {itt['diff_ci95'][0]:+.3f} to {itt['diff_ci95'][1]:+.3f}  (json only)")
print(f"  b  first-match shift {inst['jump']:+.4f} ({inst['n_events']} changes) against placebo mean {ip['mean']:+.4f}  95% {ip['ci95'][0]:+.3f} to {ip['ci95'][1]:+.3f}  p {ip['p_greater']:.4f}  ceiling {inst['ceiling']:.4f}  (json only)")
print(f"  b  forecast error {mae['equal_blend']:.4f}  shrink {mae['shrink_half']:.4f}  keep {mae['keep']:.4f}  copy {mae['import_coach']:.4f}  (json only)")
print(f"  c  shift {o1['jump']:.4f}  placebo mean {null_c.mean():.4f}  json {o1['placebo']['null_mean']:.4f}  p {p_hi(null_c, o1['jump']):.5f}  json {o1['placebo']['p_greater']:.5f}  MATCH (recomputed)")
print(f"  c  points {g2['treated']:+.4f}  control mean {gain_c.mean():+.4f}  json {g2['control_mean']:+.4f}  p {p_hi(gain_c, g2['treated']):.5f}  json {g2['p_treated_greater']:.5f}  MATCH (recomputed)")
print(f"  d  gain 33 measures {g_full:.4f}  four coarse {g_coarse:.4f}  draws median {np.median(draws):.4f}  json {opf['G_median']:.4f}  5% {np.percentile(draws, 5):.4f}  95% {np.percentile(draws, 95):.4f}  mean {draws.mean():.4f}  MATCH (recomputed)")

# ====================================================================
# 3. Drawing helpers added for this figure (colors, line widths and font sizes come only from figstyle_p)
# ====================================================================
KEPT = ([fp.tint(fp.GREY, a) for a in (0.12, 0.27, 0.46)], fp.GREY)                      # hills of teams that kept their coach, three layers and outline, as in Figure 5
DRAWN = ([fp.tint(fp.INK, a) for a in (0.10, 0.21, 0.36)], fp.tint(fp.INK, 0.62))        # hills of sampling distributions, light steps of ink, as in panel b of Figure 6
def axis(x0, x1, v0, v1):
    f = lambda v: x0 + (np.asarray(v, float) - v0) / (v1 - v0) * (x1 - x0); f.span = (x0, x1); return f      # span holds the two ends of the axis in mm, used to keep a name inside them when it does not fit
LS = 2.7 * fp.fs.TEXT_SCALE                                          # line spacing of the two lines of names under a row of small dots, growing with the text (2.7 at the base text size)
CAP = fp.FS_NOTE * 0.716 / 72 * 25.4                                 # height of the small gray notes (Arial capitals and ascenders are about 0.716 of the font size), used to end a vertical leader above the text
LH_SUB = fp.FS_NOTE * 1.2 / 72 * 25.4                                # line spacing when a note moves to a line under its panel title
def hill(cv, xmap, values, y, k, look):
    """Hill in other colors. Drawn exactly with fp.mountain, only the layer colors and outline are switched to the set in look for the call and switched back afterwards"""
    keep = fp.BAND_FILL, fp.MOUNT_EDGE; fp.BAND_FILL, fp.MOUNT_EDGE = look
    try: fp.mountain(cv, xmap, values, y, k)
    finally: fp.BAND_FILL, fp.MOUNT_EDGE = keep
def swarm(xs, y, r=1.18, steps=(0.0, -1.2, 1.2, -2.4, 2.4, -3.6, 3.6, -4.8, 4.8)):
    """Collision avoidance for a row of small dots, as in fig5_style_vs_points.py. Places the points from left to right and moves a point up or down when it hits one already placed. Returns the (x, y) of every point"""
    placed = {}
    for i in np.argsort(xs, kind="stable"):
        for off in steps:
            if all((xs[i] - px) ** 2 + (y + off - py) ** 2 >= r ** 2 for px, py in placed.values()): break
        else: raise AssertionError("the small dots do not fit; add layers or widen the axis")
        placed[i] = (float(xs[i]), y + off)
    return [placed[i] for i in range(len(xs))]
def dots_row(cv, xmap, y, values, names=None, y_label=None, soft=(), tight=False):
    """A row of small dots. names gives, for each value to be named, its text, side and line number, with the first name line at y_label; a named dot is swapped to the bottom of its stack so that its leader line does not cross other dots.
    Values in soft use the coach color one step lighter. Returns the y of the lowest dot"""
    pos = swarm(np.asarray(xmap(values.to_numpy()), float), y); idx = list(values.index)
    for name in (names or {}):
        i = idx.index(name); j = max((q for q in range(len(pos)) if abs(pos[q][0] - pos[i][0]) < 0.6), key=lambda q: pos[q][1]); pos[i], pos[j] = pos[j], pos[i]
    for k, q in zip(idx, pos): fp.dot(cv, *q, color=fp.COACH_SOFT if k in soft else fp.COACH, size=3.3, z=7)
    y_low = max(p[1] for p in pos); assert y_label is None or tight or y_low + 4.6 <= y_label + 0.01, (y_low, y_label)      # with tight the names sit outside the dots and the caller makes sure they do not collide
    nm = names or {}; span = {}                                      # left and right ends of each name, placed as fp.callout places them
    for name, (label, side, row) in nm.items():
        x, w = pos[idx.index(name)][0], w_of(fp.note, label); span[name] = (x + 1.4, x + 1.4 + w) if side > 0 else (x - 1.4 - w, x - 1.4)
    clash = {a for a in nm for c_ in nm if a != c_ and nm[a][2] == nm[c_][2] and span[a][0] < span[c_][1] + 1.0 and span[c_][0] < span[a][1] + 1.0}
    x0b, x1b = getattr(xmap, "span", (ML, W - ML))
    for name, (label, side, row) in nm.items():
        x, y = pos[idx.index(name)]; y_lab = y_label + LS * row
        if name not in clash: fp.callout(cv, x, y, y_lab, label, side=side); continue
        w = w_of(fp.note, label); xl = min(max(x - w / 2, x0b), x1b - w)      # with enlarged text two names on the same line collide, so each hangs right under its dot, kept inside the two ends of the axis, with a vertical leader down to the top of the text (not triggered at the base text size)
        fp.line(cv, [x, x], [y + 0.9, y_lab - CAP - 0.5], color=fp.GREY, lw=fp.LW_HAIR, z=5)
        fp.halo(fp.note(cv, xl, y_lab, label, color=fp.INK))
    return y_low
def titled(cv, x, y, letter, title, source):
    """Panel letter and title, followed by a gray note saying which data the panel uses"""
    t = fp.panel_label(cv, x, y, letter, title)
    if letter in SUB: fp.note(cv, x + fp.LETTER_DX, y + LH_SUB, source)      # with enlarged text the title line has no room for the note, which goes on a line under the title, left-aligned with it (not triggered at the base text size)
    else: fp.note(cv, x + fp.LETTER_DX + fp.text_w(t) + 2.0, y, source)
def beside(cv, x, y, label, value, side):
    """A row above a mark, a gray note next to a number, with the number next to the mark. With side -1 the right edge of the group is at x (note on the left), with 1 the left edge is at x (note on the right). Returns the x of the outer end of the group"""
    n = fp.num(cv, x, y, value, ha="right" if side < 0 else "left"); x2 = x + side * (fp.text_w(n) + 1.5)
    t = fp.note(cv, x2, y, label, ha="right" if side < 0 else "left"); return x2 + side * fp.text_w(t)
def flat(cv, lo, hi, y, h=2.2):
    """The central 95% stored only by its two ends, with no per-set values, drawn as a flat block standing on the row line. Fill and outline as the outermost layer of the hills of teams that kept their coach, with no edge along the baseline"""
    cv.add_patch(Rectangle((lo, y - h), hi - lo, h, fc=KEPT[0][0], ec="none", zorder=2))
    cv.plot([lo, lo, hi, hi], [y, y - h, y - h, y], color=KEPT[1], lw=0.35, solid_joinstyle="miter", zorder=3)
SHORT = {"Hellas Verona": "Verona", "Celta Vigo": "Celta"}
tag_of = lambda name: f"{name.split(' / ')[1].split()[-1]}, {SHORT.get(name.split(' / ')[0], name.split(' / ')[0])}"      # names are only abbreviated, the coach's surname plus the club
f2 = lambda v: fp.fmt(float(v), 2); s2 = lambda v: fp.fmt(float(v), 2, plus=True)

# ====================================================================
# 4. Layout in mm. Three equal columns with fp.PANEL_GAP between them; each strip starts at the left edge of its column and the panel letter aligns with it
# ====================================================================
fp.setup()
W, ML = 180.0, fp.MARGIN
CW = (W - 2 * ML - 2 * fp.PANEL_GAP) / 3; CX = [ML + i * (CW + fp.PANEL_GAP) for i in range(3)]      # column width, left edges of the three columns
HM = 7.0                                                             # peak height of the hills, the same throughout the figure
LAB = 1.2 + 4.6                                                      # from the row line of the small dots in c and d to the name line (the dots move up or down by at most 1.2)
XR = [x + CW for x in CX]                                            # right edges of the three columns
HW = (W - 2 * ML - fp.PANEL_GAP) / 2; HX = [ML, ML + HW + fp.PANEL_GAP]      # the four blocks of b in two rows of two, half width and the left edges of the two columns
A0, A1 = -0.40, 0.80; xa = axis(CX[1], XR[2], A0, A1)                # horizontal axis of a across the last two columns, row names in the first
reach = lambda v: (lambda ys: (-min(ys), max(ys)))([q[1] for q in swarm(np.asarray(xa(np.sort(v)), float), 0.0)])      # how far a row of small dots spreads up and down, set by how dense the data are
(UP2, DN2), (UP3, DN3) = reach(sens.jump.values), reach(loo.values)
YA = 6.8; YA0 = YA + fp.TITLE_GAP - 0.8                              # title baseline and content top of a
R1 = YA0 + 1.7 + 3.7 + 1.7 + HM; R2 = R1 + 3.6 + UP2; R3 = R2 + DN2 + 2.4 + UP3      # the three rows of a; above the first row are two lines for a note and a number, and the lower two rows are spaced by the heights of their dot stacks
YAXA = R3 + max(DN3 + 4.0, 4.6 + 4.6)                                # axis of a. The names sit outside the lowest and highest dots, where there are no other dots, so right under the row line
YHB = YAXA + 9.7 + 0.8 + fp.PANEL_GAP + 2.2; YB0 = YHB + fp.TITLE_GAP - 0.8      # title baseline and content top of b
YR1 = YB0 + 6.6; YX1 = YR1 + 5.0                                     # row line and axis of the first row of b, with one text line above the row line
YR2 = YX1 + 9.7 + 0.8 + 3.4 + 10.0; YX2 = YR2 + 5.0                  # row line and axis of the second row of b, with two text lines above the row line
def title_fits(x, right, title, source):
    """Whether the right end of the gray note stays inside right when the panel letter, title and note share one line. Measured on a scratch canvas that is closed afterwards"""
    f_, c_ = fp.fig_mm(W, 20); t_ = fp.panel_label(c_, x, 10, "x", title); s_ = fp.note(c_, 0, 10, source)
    ok = x + fp.LETTER_DX + fp.text_w(t_) + 2.0 + fp.text_w(s_) <= right + 0.3; plt.close(f_); return ok
SUB = set() if title_fits(CX[2], XR[2], "Coarser measures", "main sample") else {"d"}      # with enlarged text the title line of d has no room for the note on the data, which moves to a line under the title (empty at the base text size)
D_DROP = max(0.0, LH_SUB + fp.FS_NOTE * 0.21 / 72 * 25.4 + 1.0 - (fp.TITLE_GAP - 0.8 + 2.8 - fp.FS_NAME * 0.716 / 72 * 25.4)) if SUB else 0.0      # the descenders of the note stay at least 1 mm above the cap tops of the row names below, and the content of c and d moves down by that much
YHC = YX2 + 9.7 + 0.8 + fp.PANEL_GAP + 2.2; YC0 = YHC + fp.TITLE_GAP - 0.8 + D_DROP; YRC = YC0 + 8.9 + HM                     # title baseline of c and d, content top, hill baseline
YSC = YRC + 10.5; YAXC = YSC + LAB + 2.7 + 4.6                       # the row of small dots in c and d, the axis (with two name lines above it)
H = YAXC + 12.4
fig, cv = fp.fig_mm(W, H)
rowline = lambda x0, x1, y: fp.line(cv, [x0, x1], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1)
def w_of(f, s, **kw):
    """Width in mm of a text at the font size of f (fp.name, fp.note and the like). The text is placed, measured and removed again, leaving nothing on the figure"""
    t_ = f(cv, 0, 0, s, **kw); w_ = fp.text_w(t_); t_.remove(); return w_
def bbox_mm(t):
    """Bounding box in mm on the canvas of a text that has already been placed, returned as (left, right, top, bottom)"""
    bb = t.get_window_extent(fig.canvas.get_renderer()).transformed(cv.transData.inverted())
    return min(bb.x0, bb.x1), max(bb.x0, bb.x1), min(bb.y0, bb.y1), max(bb.y0, bb.y1)

# -------------------- a, other windows and one change left out. Row names at the row starts followed by the range, axis across the last two columns --------------------
titled(cv, ML, YA, "a", "Analyst's choices", "main sample")
assert A0 < null_a.min() and max(sens.jump.max(), null_a.max()) < A1
span = lambda v: f"{s2(np.min(v))} to {s2(np.max(v))}"                 # minimum to maximum of a row, after the row name in smaller gray type
ROWS = ((R1, "Main analysis", None), (R2, f"{len(sens)} window choices", span(sens.jump)), (R3, "One change left out", span(loo)))
below = {s for _, s, rng in ROWS if rng and ML + w_of(fp.name, s) + 1.8 + w_of(fp.small, rng) > XR[0] + 0.01}      # rows whose range does not fit after the row name with enlarged text get the range on a line under the name (empty at the base text size)
for y, s, rng in ((y, s, None if s in below else rng) for y, s, rng in ROWS):
    t = fp.name(cv, ML, y + 1.0, s); rowline(CX[1], XR[2], y)
    if rng: r = fp.small(cv, ML + fp.text_w(t) + 1.8, y + 1.0, rng, gid="stat"); assert ML + fp.text_w(t) + 1.8 + fp.text_w(r) <= XR[0] + 0.01, s
for y, s, rng in ROWS:
    if s in below: r = fp.small(cv, ML, y + 1.0 + fp.FS_TICK * 1.25 / 72 * 25.4, rng, gid="stat"); assert ML + fp.text_w(r) <= XR[0] + 0.01, s
xo, xm = float(xa(jump)), float(xa(null_a.mean()))
hill(cv, xa, null_a, R1, HM / fp.peak(null_a), KEPT); fp.line(cv, [xm] * 2, [R1, R1 + 1.9], color=fp.GREY, lw=fp.LW_MARK, z=5)
fp.line(cv, [xo] * 2, [R1, R3 + DN3 + 1.0], color=fp.COACH, lw=fp.LW_FINE, z=1)              # the main value carried down through the two rows below
fp.reading(cv, xo, xm, R1, color=fp.COACH, size=6.2)
fp.note(cv, xm, YA0 + 1.7, "coach kept", ha="center"); fp.num(cv, xm, R1 - HM - 1.7, s2(null_a.mean()), ha="center")
fp.note(cv, xo + 2.6, R1 - 1.4 - 3.7, "coach changed"); fp.num(cv, xo + 2.6, R1 - 1.4, s2(jump))
dots_row(cv, xa, R2, sens.jump.sort_values())
srt = np.sort(loo.values); assert float(xa(srt[1]) - xa(srt[0])) > 1.5 and float(xa(srt[-1]) - xa(srt[-2])) > 1.5      # the lowest and highest dots stand alone, so their names touch no other dot
dots_row(cv, xa, R3, loo.sort_values(), {loo.idxmin(): (tag_of(loo.idxmin()), -1, 0), loo.idxmax(): (tag_of(loo.idxmax()), 1, 0)}, R3 + 4.6, tight=True)
fp.ruler(cv, xa, A0, A1, YAXA, (-0.2, 0.0, 0.2, 0.4, 0.6), "Shift toward the new coach's style", minor=(-0.4, 0.8), nd=1)

# -------------------- b, Understat match data, the four blocks have only dots, ticks and intervals. Upper row the two results that show a difference, lower row the two that do not --------------------
titled(cv, ML, YHB, "b", "Understat match data", "six leagues, 2014/15 to 2018/19")
L1 = 4.6                                                             # from the row line to the baseline of the first text line above it; the second line is 3.4 higher
for x in HX: rowline(x, x + HW, YR1); rowline(x, x + HW, YR2)
# upper left, style distance
B0, B1 = 0.18, 0.50; xb = axis(HX[0], HX[0] + HW, B0, B1); xo, xm = float(xb(port["obs_l1"])), float(xb(port["null_l1"]))
fp.ref_marks(cv, [], [], xm, YR1); fp.reading(cv, xo, xm, YR1, color=fp.COACH, size=6.2)
beside(cv, xo + 1.0, YR1 - L1, "same coach", f2(port["obs_l1"]), -1); beside(cv, xm - 1.0, YR1 - L1, "another coach", f2(port["null_l1"]), 1)
fp.ruler(cv, xb, B0, B1, YX1, (0.2, 0.3, 0.4), "Style distance (s.d.)", minor=(0.25, 0.35, 0.45, 0.5), nd=1)
# upper right, points change
P0, P1 = 0.15, 0.90; xp = axis(HX[1], HX[1] + HW, P0, P1); xo, xm = float(xp(itt["treated"])), float(xp(itt["control_mean"]))
lo, hi = (float(v) for v in xp(itt["control_ci95"])); wl, wh = (float(xp(itt["control_mean"] + v)) for v in itt["diff_ci95"])
flat(cv, lo, hi, YR1); fp.line(cv, [xm] * 2, [YR1 - 2.9, YR1 + 2.9], color=fp.GREY, lw=fp.LW_KEY, z=5)
fp.line(cv, [wl, wh], [YR1] * 2, color=fp.COACH, lw=fp.LW_FINE, z=5.5)                        # bootstrap 95% interval of the difference, measured from the control mean
fp.reading(cv, xo, xm, YR1, color=fp.COACH, size=6.2)
beside(cv, xm + 1.0, YR1 - L1, "coach kept", s2(itt["control_mean"]), -1); beside(cv, xo - 1.0, YR1 - L1, "coach changed", s2(itt["treated"]), 1)
fp.ruler(cv, xp, P0, P1, YX1, (0.2, 0.4, 0.6, 0.8), "Change in points per match", minor=(0.3, 0.5, 0.7), nd=1)
# lower left, first-match shift, no difference found. Only the mean and the two ends of the central 95% of the placebo were stored; the short tick is the ceiling measurable with four coarse measures
I0, I1 = -0.40, 0.50; xi = axis(HX[0], HX[0] + HW, I0, I1); xo, xm, xc = float(xi(inst["jump"])), float(xi(ip["mean"])), float(xi(inst["ceiling"]))
flat(cv, *(float(v) for v in xi(ip["ci95"])), YR2); fp.line(cv, [xm] * 2, [YR2 - 2.9, YR2 + 2.9], color=fp.GREY, lw=fp.LW_KEY, z=5)
fp.reading(cv, xo, xm, YR2, color=fp.COACH, size=6.2)
dx = max(0.0, xm + 0.8 + w_of(fp.num, s2(ip["mean"])) + 1.5 + w_of(fp.note, "coach kept") + 1.8 - xc)      # with enlarged text the right group of text would touch the leader of the ceiling, so both groups move left until they clear it by 1.8 mm (0 at the base text size)
beside(cv, xo - 0.2 - dx, YR2 - L1, "coach changed", s2(inst["jump"]), -1); xe = beside(cv, xm + 0.8 - dx, YR2 - L1, "coach kept", s2(ip["mean"]), 1)
fp.line(cv, [xc, xc], [YR2 - 2.9, YR2 - 0.3], color=fp.INK, lw=fp.LW_MARK, z=6); assert xe + 1.5 < xc
fp.line(cv, [xc, xc, xc - 0.8], [YR2 - 3.3, YR2 - L1 - 3.4 - 0.85, YR2 - L1 - 3.4 - 0.85], color=fp.GREY, lw=fp.LW_HAIR, z=5)      # leader line drawn like fp.callout, leading upward
beside(cv, xc - 1.4, YR2 - L1 - 3.4, "ceiling", f2(inst["ceiling"]), -1)
fp.ruler(cv, xi, I0, I1, YX2, (-0.2, 0.0, 0.2, 0.4), "Shift toward the new coach's style", minor=(-0.4,), nd=1)
# lower right, error of the expectation card, which cannot be told apart from shrinking by half
F0, F1 = 0.25, 0.45; xf = axis(HX[1], HX[1] + HW, F0, F1); xo = float(xf(mae["equal_blend"]))
for v, s, row, side in ((mae["shrink_half"], "shrink by half", 1, 1), (mae["keep"], "keep predecessor", 0, 1), (mae["import_coach"], "copy last team", 0, 1)):
    x = float(xf(v)); fp.line(cv, [x, x], [YR2 - 2.9, YR2 - 0.3], color=fp.INK, lw=fp.LW_MARK, z=6)
    t = fp.callout(cv, x, YR2 - 2.9 - 0.9 - 0.4, YR2 - L1 - 3.4 * row, s, side=side)          # led upwards, the elbow line runs from the top of the tick to the middle of the name
    assert t.get_position()[0] + fp.text_w(t) <= HX[1] + HW + 0.5, s
fp.dot(cv, xo, YR2, size=6.2); beside(cv, xo - 1.6, YR2 - L1, "forecast", f2(mae["equal_blend"]), -1)
fp.ruler(cv, xf, F0, F1, YX2, (0.30, 0.35, 0.40), "Forecast error (s.d.)", minor=(0.25, 0.45), nd=2)

# -------------------- c and d, dots against hills --------------------
def hill_row(i, xmap, name, null, obs, look, edge, at_right=False):
    """One strip in column i. The hill's name is at the upper left and its mean above the peak, the segment from the dot to the mean is the reading, and the observed value is written under the dot (to its right with at_right, as in a). Returns the x of the dot"""
    xm, xo = float(xmap(null.mean())), float(xmap(obs))
    fp.name(cv, CX[i], YC0 + 2.8, name); rowline(CX[i], XR[i], YRC); hill(cv, xmap, null, YRC, HM / fp.peak(null), look)
    fp.line(cv, [xm] * 2, [YRC, YRC + 1.9], color=edge, lw=fp.LW_MARK, z=5); fp.reading(cv, xo, xm, YRC, color=fp.COACH, size=6.2)
    fp.num(cv, xm, YRC - HM - 1.7, s2(null.mean()), ha="center")
    if at_right: fp.num(cv, xo + 2.6, YRC - 1.4, s2(obs))
    else: fp.num(cv, xo, YRC + 5.4, s2(obs), ha="center")
    return xo
def zero(xmap):
    x0 = float(xmap(0.0)); fp.line(cv, [x0, x0], [YSC - 2.4, YSC + 2.4], color=fp.GREY, lw=fp.LW_HAIR, z=1)      # a thin line at zero in the row of small dots
titled(cv, ML, YHC, "c", "Open event data", "five leagues, 2015/16")
LOGO = plt.imread(str(ROOT / "figures" / "_assets" / "statsbomb_logo.png")); LW_LOGO = 21.0; LH_LOGO = LW_LOGO * LOGO.shape[0] / LOGO.shape[1]
cv.imshow(LOGO, extent=(XR[1] - LW_LOGO, XR[1], YHC + 0.4, YHC + 0.4 - LH_LOGO), aspect="auto", interpolation="lanczos", zorder=5)   # the StatsBomb open data agreement 1.4 asks for its logo to credit the data source
cv.set_xlim(0, W); cv.set_ylim(H, 0)
lo_c, hi_c = jump_each_c.idxmin(), jump_each_c.idxmax()             # the two changes with the lowest and highest first-match shifts, named in both strips
J0, J1 = -1.1, 2.1; xj = axis(CX[0], XR[0], J0, J1); assert J0 < jump_each_c.min() and jump_each_c.max() < J1
hill_row(0, xj, "Kept coach, any form", null_c, o1["jump"], KEPT, fp.GREY); zero(xj)
dots_row(cv, xj, YSC, jump_each_c.sort_values(), {lo_c: (tag_of(lo_c), 1, 0), hi_c: (tag_of(hi_c), -1, 0)}, YSC + LAB)
fp.ruler(cv, xj, J0, J1, YAXC, (-1, 0, 1, 2), "Shift toward the new coach's style", minor=(-0.5, 0.5, 1.5), nd=0)
G0, G1 = -0.75, 1.85; xg = axis(CX[1], XR[1], G0, G1); assert G0 < gain_each_c.min() and gain_each_c.max() < G1
hill_row(1, xg, "Kept coach, equally poor form", gain_c, g2["treated"], KEPT, fp.GREY); zero(xg)
dots_row(cv, xg, YSC, gain_each_c.sort_values(), {lo_c: (tag_of(lo_c), -1, 0), hi_c: (tag_of(hi_c), 1, 0)}, YSC + LAB)
fp.ruler(cv, xg, G0, G1, YAXC, (-0.5, 0.0, 0.5, 1.0, 1.5), "Change in points per match", nd=1)

titled(cv, CX[2], YHC, "d", "Coarser measures", "main sample")
D0, D1 = -0.40, 0.60; xd = axis(CX[2], XR[2], D0, D1); assert D0 < draws.min() and draws.max() < D1 and fin["n_dims"] == 33
xo = hill_row(2, xd, "One measure per family", draws, g_full, DRAWN, DRAWN[1], at_right=True); zero(xd)
fp.line(cv, [xo] * 2, [YRC, YSC], color=fp.COACH, lw=fp.LW_FINE, z=1)                         # the 33-measure value carried down to the row below, drawn as in a
dots_row(cv, xd, YSC, pd.Series({"full": g_full, "coarse": g_coarse}), {"full": (f"{fin['n_dims']} measures", 1, 0), "coarse": ("four coarse measures", 1, 1)}, YSC + LAB, soft=("coarse",))
fp.ruler(cv, xd, D0, D1, YAXC, (-0.2, 0.0, 0.2, 0.4), "Gain over shrink by half", nd=1)

drawn = [t.get_text() for t in cv.texts if t.get_gid() == "stat"]
print("numbers as drawn  " + "  ".join(drawn))
print("font sizes used  " + str(sorted({round(t.get_fontsize(), 1) for t in cv.texts if t.get_text().strip()})))
for v in (s2(jump), s2(null_a.mean()), span(sens.jump), span(loo), f2(port["obs_l1"]), f2(port["null_l1"]), s2(itt["treated"]), s2(itt["control_mean"]), f2(mae["equal_blend"]),
          s2(inst["jump"]), s2(ip["mean"]), f2(inst["ceiling"]),
          s2(o1["jump"]), s2(null_c.mean()), s2(g2["treated"]), s2(gain_c.mean()), s2(g_full), s2(draws.mean())): assert v in drawn, v
assert not any(t.get_fontweight() == "bold" for t in cv.texts if t.get_gid() == "stat")      # replicated and not replicated numbers use the same font weight
fp.save(fig, OUT / "figS3_checks")
print(f"figure size {W:.0f} by {H:.1f} mm")

# ====================================================================
# 5. Caption (all numbers come from the results read and checked above)
# ====================================================================
def pval(p): return "P < 0.001" if p < 0.001 else f"P = {p:.3f}"
b3, b2, b1 = (int(round(v * 100)) for v in fp.BANDS[::-1]); n_set = f"{len(null_a):,}"; n_draw = f"{len(draws):,}"
pub_src = (ROOT / "code" / "public_replication.py").read_text(encoding="utf-8")
assert len(null_a) == len(null_c) == len(gain_c) == 1000 and 'sets = [matched_set([itt_t[i] for i in rng.permutation(len(itt_t))], "pre5", ck, cp, cd, cch) for _ in range(1000)]' in pub_src      # the number of matched control sets for the public data is not in the json; the original script confirms it is 1,000
f3 = lambda v: fp.fmt(float(v), 3)
assert ip["n"] == len(null_a)                                        # the public-data placebo also has 1,000 sets
CAPTION = [
 f"<b>Figure S3.</b> The first-match shift holds under other windows and the coach's imprint on style recurs in public data, but neither public nor open event data reproduced the shift and the forecast's edge needs fine-grained measures.",
 f"(a) First-match shift of {len(S)} changes (large dot) against {n_set} placebo sets from unchanged tenures (hill; shading, central {b3}%, {b2}%, {b1}%; white line, mean; one-sided {pval(plc['p_greater'])}); small dots, {len(sens)} window combinations and {len(loo)} leave-one-out estimates.",
 f"(b) Six leagues, 2014/15 to 2018/19 (blocks, central {b1}% of {n_set} control sets); style distance between a coach's two teams ({port['n_coaches']} coaches, {port['n_pairs']} pairs) against permuted coaches ({pval(port['p_l1'])}).",
 f"Points change after {itt['n_treated']} changes against matched teams (one-sided {pval(itt['p_treated_greater'])}; line, bootstrap {b1}% interval of the difference, {s2(itt['diff_ci95'][0])} to {s2(itt['diff_ci95'][1])}).",
 f"First-match shift of {inst['n_events']} changes against placebo sets (one-sided {pval(ip['p_greater'])}; tick, ceiling {f2(inst['ceiling'])}).",
 f"Forecast error over {card_pub['n_appointments']} appointments, {f3(mae['equal_blend'])}, against {f3(mae['shrink_half'])} for the predecessor shrunk halfway.",
 f"(c) StatsBomb open data, five leagues, 2015/16, {o1['n_events']} changes; shift against placebo (one-sided {pval(o1['placebo']['p_greater'])}), points change against matched controls ({pval(g2['p_treated_greater'])}), {n_set} sets each; dots, single changes.",
 f"(d) Forecast gain over shrinkage (1 − error ratio), seven appointments, {f2(g_full)} with {fin['n_dims']} measures, {f2(g_coarse)} with four coarse ones; hill, {n_draw} draws of one measure per family (median {f2(opf['G_median'])}; 5% to 95%, {f2(opf['G_p05'])} to {f2(opf['G_p95'])}).",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); assert 150 <= n_words <= 220, (n_words, [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION])
cap = OUT / "figS3_checks_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
