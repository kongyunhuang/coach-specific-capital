"""
fig3_what_travels.py, Figure 3 of the paper, what travels with the coach
============================
Composite figure with three panels, full page width of 180 mm and 190 mm high at the base text size, plus its caption.
  a  A banner of four pressing surfaces for the clearest case (Iraola). The middle two are his two teams, the outer two
     the same clubs under another coach; three brackets below give the correlation of adjacent surfaces (same club,
     same coach, same club).
  b  Main panel, the nine coaches one by one. Each row starts with two small pitches, the real pressing surfaces of the
     coach's two teams (icons only, sixty per cent opacity). In the row the dark blue dot is the style distance between
     his two teams, the claret long tick the mean after swapping in another coach, and the dark blue segment between
     them is the reading; claret short ticks are the single swap values (the first club's coach swapped above the row
     line, the second club's below). Two direct labels above the first row replace a legend. The bottom row pools the
     nine, with the 20,000 within-club permutations drawn as a layered shaded hill (central 50% darkest, then 80% and
     95%, only the outline beyond) and a thin white line at the permutation mean.
  c  One band per style family, three rows of b high. Hills drawn as in the pooled row of b and on one scale, so their
     areas are equal; the large dot is the observed family ratio, small dots below are the single measures (33), dark
     when below the 5% point of their own permutation distribution; each family names the two measures that travel most
     and the one that travels least.
All styling comes from figstyle_p; this script fetches the numbers, checks them, lays out the figure and writes the
caption. It writes no results file and changes no existing file.
The measure names in panel c follow Table A1 of the paper (GK long-pass completion, GK pass length, Pace toward goal,
Defensive-action regains).
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the seasons of a move to a line under the coach names when they would reach the next pitch, the name and club lines of
b move apart and the row lines start right of the text, the two direct labels of b keep clear of each other, the family
names of c break before their last word when they would touch the ratio, the measure names of c use up to three fallback
placements (on a free line left of the dot, broken into two lines right of the dot, or broken into two lines left of it),
the bands of c and the rows of b grow to fit, the axis name of c is right-aligned when it is longer than the ruler, and the
figure grows in height accordingly. At FIG_TEXT_SCALE=1 none of this is triggered.

Input   shipped in results/
          portability_rewire_vector.json, portability_rewire_null_main.npz (pooled observation, 20,000 permutations)
          portability_rewire_33dim.csv, inference_addenda.json (33 measures and four families)
          reliability_results.csv, portability_coach_pairs.csv (the 33 measures, club pairs of the nine coaches)
          pressing_surface_similarity.json (surface tenures of the nine and the three correlations of a; its tenure
          labels are joined to the spells table through pressing_surfaces.tenure_labels)
        licensed, not shipped
          data/panel.parquet, data/spells.parquet (per-coach distances and swap values of b, surfaces of a and b)
          StatsBomb event files under SSAC_EVENTS_DIR, or the pressure cache under SSAC_CACHE, read through
          pressing_surfaces.load_pressures (surfaces of a and icons of b)
        code/figstyle_p.py (style), code/style_taxonomy.py (families), code/pressing_surfaces.py (surfaces, tenure labels)
Output  figures/fig3_what_travels.png (300 dpi), figures/fig3_what_travels.pdf, figures/fig3_what_travels_caption.txt

Usage
  python -u code/fig3_what_travels.py
  python -u code/fig3_what_travels.py --out <folder>      writes the PNG, PDF and caption to another folder
  FIG_TEXT_SCALE=1 python -u code/fig3_what_travels.py    draw at the base text size

Last modified 2026-11-27
"""
import json, sys
sys.dont_write_bytecode = True                                       # keep code/__pycache__ free of new files
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp
import pressing_surfaces as PF
from style_taxonomy import FAMILY, OFF_BALL

DATA, RES = ROOT / "data", ROOT / "results"
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = Path(arg("--out", ROOT / "figures"))

# ====================================================================
# 1. Data (per-coach swap values computed as in the nine-coach analysis, display names only shortened, no number changed)
# ====================================================================
CLUB_SHORT = {"AFC Bournemouth": "Bournemouth", "West Ham United": "West Ham", "Wolverhampton Wanderers": "Wolves", "Rayo Vallecano": "Rayo"}
COACH_SHORT = {"Diego Martínez Penas": "Diego Martínez"}
FAM_EN = {"CONCEDED": "Restricting the opponent", "OUT": "Pressing", "POSS": "Build-up", "PROG": "Chance creation"}
SHORT = {"team_match_ppda": "PPDA", "team_match_pressures": "Pressures", "team_match_counterpressures": "Counterpressures",
         "team_match_pressure_regains": "Pressure regains", "team_match_counterpressure_regains": "Counterpressure regains",
         "team_match_defensive_action_regains": "Defensive-action regains", "team_match_aggression": "Aggression",
         "team_match_aggressive_actions": "Aggressive actions", "team_match_defensive_distance": "Defensive distance",
         "team_match_fhalf_pressures_ratio": "Pressures in final half", "team_match_fhalf_counterpressures_ratio": "Counterpressures in final half",
         "team_match_high_press_shots": "High-press shots", "team_match_deep_progressions_conceded": "Deep progressions conceded",
         "team_match_op_passes_conceded": "Open-play passes conceded", "team_match_opp_passing_ratio": "Opponent passing ratio",
         "team_match_possession": "Possession", "team_match_passes": "Passes", "team_match_op_passes": "Open-play passes",
         "pass_completion": "Pass completion", "team_match_gk_pass_distance": "GK pass length", "team_match_gk_long_pass_ratio": "GK long-pass completion",
         "team_match_total_dribbles": "Dribbles", "team_match_possessions": "Possession chains", "team_match_deep_progressions": "Deep progressions",
         "team_match_deep_completions": "Deep completions", "team_match_pace_towards_goal": "Pace toward goal", "team_match_directness": "Directness",
         "team_match_passes_inside_box": "Passes inside box", "team_match_crosses_into_box": "Crosses into box", "team_match_box_cross_ratio": "Box cross ratio",
         "team_match_counter_attacking_shots": "Counter-attacking shots", "team_match_np_shot_distance": "Shot distance", "team_match_np_xg_per_shot": "xG per shot"}

rel = pd.read_csv(RES / "reliability_results.csv"); M = rel[rel.r_SB > 0.4].metric.tolist()
panel = pd.read_parquet(DATA / "panel.parquet"); spells = pd.read_parquet(DATA / "spells.parquet")
pan0 = panel.copy()                                                  # the panel as loaded, for the surfaces
panel["pass_completion"] = panel["team_match_successful_passes"] / panel["team_match_passes"]
df = panel.dropna(subset=["spell_id"]).copy()
for c in M:
    g = df.groupby("league_season")[c]; df["z_" + c] = (df[c] - g.transform("mean")) / g.transform("std")
sv = df.groupby("spell_id")[["z_" + c for c in M]].mean(); big = spells[spells.n_matches >= 15].sort_values("first_date")
rows = []
for cid, g in big.groupby("coach_id"):
    g = g.sort_values("first_date").reset_index(drop=True)
    for i in range(len(g) - 1):
        a, b = g.iloc[i], g.iloc[i + 1]
        if a.club_id == b.club_id: continue
        A, B = sv.loc[a.spell_id].to_numpy(), sv.loc[b.spell_id].to_numpy(); alts, which = [], []       # which records at which of the two clubs the coach was swapped
        for k, (club, keep) in enumerate([(a.club_id, B), (b.club_id, A)]):
            for sid in big[(big.club_id == club) & (big.coach_id != cid)].spell_id: alts.append(float(np.abs(sv.loc[sid].to_numpy() - keep).mean())); which.append(k)
        rows.append(dict(raw=a.coach_name, club_a=a.club_name, club_b=b.club_name, spell_a=a.spell_id, spell_b=b.spell_id,
                         coach=COACH_SHORT.get(a.coach_name, a.coach_name), clubs=", ".join(CLUB_SHORT.get(n, n) for n in (a.club_name, b.club_name)),
                         obs=float(np.abs(A - B).mean()), alts=alts, which=which, swap=float(np.mean(alts))))
rows.sort(key=lambda r: r["obs"] - r["swap"])                        # the coach whose style travels most at the top

rig = json.load(open(RES / "inference_addenda.json")); vec = json.load(open(RES / "portability_rewire_vector.json"))["variants"]["main_z33_ge15"]
dim = pd.read_csv(RES / "portability_rewire_33dim.csv"); dim = dim[dim.analysis == "main_z33_ge15"].copy(); dim["family"] = dim.metric.map(FAMILY)
npz = np.load(RES / "portability_rewire_null_main.npz")
perm_l1, perm_dim, npz_metrics = npz["perm_l1"].astype(float), npz["perm_dim"].astype(float), list(npz["metrics"])
null_dim = perm_dim.mean(0)
famres = rig["offball_permutation"]["families"]
fams = []
for k, v in sorted(famres.items(), key=lambda kv: kv[1]["ratio"]):
    j = np.array([FAMILY[m] == k for m in npz_metrics])
    T = (perm_dim[:, j] / null_dim[j]).mean(1)                      # the ratio of this family in each permutation
    sub = dim[dim.family == k].sort_values("ratio_vs_null")
    fams.append(dict(key=k, name=FAM_EN[k], ratio=v["ratio"], p=v["p_one_sided"], n=v["n_dims"], null=T, off=k in OFF_BALL, clear=v["p_one_sided"] < 0.05,
                     items=[dict(metric=m, label=SHORT[m], ratio=float(r), p=float(p)) for m, r, p in zip(sub.metric, sub.ratio_vs_null, sub.p_rewire)]))

surf_json = json.load(open(RES / "pressing_surface_similarity.json")); movers = {m["coach"]: m for m in surf_json["movers"]}
LBL = PF.tenure_labels(spells); SID = {v: k for k, v in LBL.items()}      # tenure labels of the results file and their spell_id
case = movers[surf_json["summary"]["largest_gap"]]                   # the coach with the largest surface gap, Iraola
P, _ = PF.load_pressures(pan0); raw_dev, _, _, _ = PF.build_surfaces(pan0, P)
DEV = {sid: PF.smooth(z) for sid, z in raw_dev.items()}

# ====================================================================
# 2. Checks against the result files (every number on the figure is recomputed here)
# ====================================================================
ranks = {r["coach"]: r for r in rig["coach_ranks"]}
assert len(rows) == vec["n_pairs"] == 9 and set(ranks) == {r["raw"] for r in rows}
for r in rows:
    assert abs(r["obs"] - ranks[r["raw"]]["obs"]) < 1e-9 and len(r["alts"]) == ranks[r["raw"]]["n_alts"], r["raw"]
    assert (LBL[r["spell_a"]], LBL[r["spell_b"]]) == (movers[r["raw"]]["old_spell"], movers[r["raw"]]["new_spell"]), r["raw"]      # the icons use the same spells as the distances
pairs = pd.read_csv(RES / "portability_coach_pairs.csv"); pairs = pairs[pairs["sample"] == "ge15"].set_index("coach")
for r in rows: assert (pairs.loc[r["raw"], "clubA"], pairs.loc[r["raw"], "clubB"]) == (r["club_a"], r["club_b"]), r["raw"]
assert abs(np.mean([r["obs"] for r in rows]) - vec["obs_l1"]) < 1e-9 and abs(float(npz["obs_l1"]) - vec["obs_l1"]) < 1e-12
assert abs(perm_l1.mean() - vec["null_l1"]) < 1e-9 and len(perm_l1) == vec["n_perm"] == 20000
n_low = int((perm_l1 <= vec["obs_l1"]).sum()); assert abs((1 + n_low) / (1 + len(perm_l1)) - vec["p_l1"]) < 1e-12
assert npz_metrics == dim.set_index("metric").loc[npz_metrics].index.tolist() and np.abs(null_dim - dim.set_index("metric").loc[npz_metrics].null_mean.values).max() < 1e-6
for f in fams:
    obs_ratio = float(np.mean([it["ratio"] for it in f["items"]])); p_fam = (1 + int((f["null"] <= obs_ratio).sum())) / (1 + len(f["null"]))
    assert abs(obs_ratio - f["ratio"]) < 1e-6 and len(f["items"]) == f["n"] and abs(p_fam - f["p"]) < 1e-9, f["key"]
assert sum(f["n"] for f in fams) == 33 == vec["n_dims"]
for k in ("old_spell", "new_spell"): assert SID[case[k]] in DEV
assert abs(PF.corr(DEV[SID[case["old_spell"]]], DEV[SID[case["new_spell"]]]) - case["r_same_coach"]) < 1e-6
assert abs(PF.corr(DEV[SID[case["drawn_old_other"]["spell"]]], DEV[SID[case["old_spell"]]]) - case["drawn_old_other"]["r"]) < 1e-6
assert abs(PF.corr(DEV[SID[case["drawn_new_other"]["spell"]]], DEV[SID[case["new_spell"]]]) - case["drawn_new_other"]["r"]) < 1e-6
print("numbers on the figure, recomputed against the result files")
print(f"  a  r same coach {case['r_same_coach']:.4f}  same club (old) {case['drawn_old_other']['r']:.4f}  same club (new) {case['drawn_new_other']['r']:.4f}  MATCH")
for r in rows: print(f"  b  {r['coach']:<22s} obs {r['obs']:.3f}  swap mean {r['swap']:.3f}  swaps {np.round(sorted(r['alts']), 3).tolist()}")
print(f"  b  pooled obs {vec['obs_l1']:.4f}  permutation mean {vec['null_l1']:.4f}  permutations at or below obs {n_low} of {len(perm_l1)}  p {vec['p_l1']:.5f}  MATCH")
for f in fams: print(f"  c  {f['name']:<26s} ratio {f['ratio']:.4f}  n {f['n']}  p {f['p']:.5f}  dark dots {sum(it['p'] < 0.05 for it in f['items'])}  MATCH")

# ====================================================================
# 3. All styling comes from figstyle_p (font sizes, line widths, spacing, semantic colors, hills, reading segments, icons, rulers and so on); this script defines no drawing of its own
# ====================================================================
# ====================================================================
# 4. Layout in millimeters. Left edges use only three sets of vertical guides, page margin ML, name column XN, left end of the ruler SX0 (in c, XL and XL plus fp.LETTER_DX)
# ====================================================================
fp.setup()
W, H = 180.0, 190.0; ML = fp.MARGIN
TS = fp.fs.TEXT_SCALE                                                # text size multiplier; every adjustment below that is multiplied by (TS - 1) is 0 at the base text size, where the output is unchanged
_mf, _mc = fp.fig_mm(W, 20.0)                                        # scratch canvas for measuring text widths before the layout is fixed, never saved
def tw(s, size, bold=False):
    """Width in mm of a text at a given font size"""
    t_ = _mc.text(0, 0, s, fontsize=size, fontweight="bold" if bold else "normal"); w_ = fp.text_w(t_); t_.remove(); return w_

# -------------------- a, banner of four surfaces --------------------
YA = 6.8                                                             # panel title baseline of a
PW = 36.0; YD = PW / 120; PH = 80 * YD; G_IN, G_MID = 7.5, 11.0
PX = [ML, ML + PW + G_IN, ML + 2 * PW + G_IN + G_MID, ML + 3 * PW + 2 * G_IN + G_MID]
cells = [dict(spell=SID[case["drawn_old_other"]["spell"]], coach=case["drawn_old_other"]["coach"], seasons=case["drawn_old_other"]["seasons"], mover=False),
         dict(spell=SID[case["old_spell"]], coach=case["coach"], seasons=case["old_seasons"], mover=True),
         dict(spell=SID[case["new_spell"]], coach=case["coach"], seasons=case["new_seasons"], mover=True),
         dict(spell=SID[case["drawn_new_other"]["spell"]], coach=case["drawn_new_other"]["coach"], seasons=case["drawn_new_other"]["seasons"], mover=False)]
STACK = any(x + tw(d["coach"], fp.FS_NAME, d["mover"]) + 1.6 + tw(d["seasons"], fp.FS_NOTE) > xn - 3.0 for x, xn, d in zip(PX, PX[1:] + [W - ML + 3.0], cells))
ND, NU = (3.6, 1.2) if STACK else (0.0, 0.0)                         # with enlarged text a coach name and its seasons reach into the next pitch's name, so the seasons move to a line under the name (down by ND) and the club names move up by NU (both 0 at the base text size, not triggered)
PY = YA + fp.TITLE_GAP + 9.15 + (ND - NU)                              # top of the pitches, leaving two lines above for club and coach names, the top of the club names fp.TITLE_GAP below the title baseline

# -------------------- the horizontal layout of c and the placing of the measure names are fixed first, because the band heights and the figure height depend on them (drawn further down) --------------------
SX0, SX1, V0, V1 = 63.5, 116.0, 0.12, 0.70; sx = lambda v: SX0 + (np.asarray(v) - V0) / (V1 - V0) * (SX1 - SX0)      # axis of b; the left edge of c follows SX1
XL = SX1 + fp.PANEL_GAP; XC = XL + fp.LETTER_DX                                      # left edge of c (panel letter and vertical group names), left edge of family names and ruler
CX0, CX1, R0, R1 = XC, W - ML, 0.44, 1.60; cx_ = lambda v: CX0 + (np.asarray(v) - R0) / (R1 - R0) * (CX1 - CX0)
LA, LB, YN = 1.7 * (TS - 1), 2.0 * (TS - 1), 2.7 * (TS - 1)          # with enlarged text the first name line moves down by LA, the line spacing grows by LB (2.7 mm by default) and the family names move down by YN (all 0 at the base text size)
def plan_labels(f):
    """How the three named measures of a family are placed. Returns [(measure, line, side, text lines)] and the number of lines used.
    The left group steps down line by line from right to left; the right measure goes to the right of its dot when it fits, otherwise it is right-aligned on the first line that
    neither collides with the names on the left nor has its leader cross the names on the lines above. At the base text size the result is the original placement; the last three fallbacks
    are used only with enlarged text"""
    lo1, lo2, hi = f["items"][0], f["items"][1], f["items"][-1]; X = lambda it: float(cx_(it["ratio"]))
    left = [lo2, lo1] if X(hi) - X(lo2) > 6 else [hi, lo2, lo1]
    plan = [(it, r, 1, [it["label"]]) for r, it in enumerate(left)]
    if hi in left: return plan, 3
    hx, w = X(hi), tw(hi["label"], fp.FS_NOTE)
    if hx + 1.4 + w <= CX1: return plan + [(hi, 0, 1, [hi["label"]])], 3
    ends = [X(it) + 1.4 + tw(it["label"], fp.FS_NOTE) for it in left] + [CX0]
    free = [j for j in range(3) if all(e < hx - 1.0 for e in ends[:j])]      # a leader going straight down to line j does not cross the names on the lines above
    j = next((j for j in free if hx - 1.4 - w > ends[j] + 1.5), None)
    if j is not None: return plan + [(hi, j, -1, [hi["label"]])], 3
    if len(left) in free: return plan + [(hi, len(left), -1, [hi["label"]])], 3      # fallback one, on the line left free by the left group, reaching past the left end of the ruler, with the vertical rule by the group name moving left (see below)
    a, b = hi["label"].rsplit(" ", 1)
    if hx + 1.4 + max(tw(a, fp.FS_NOTE), tw(b, fp.FS_NOTE)) <= CX1:
        return [(it, r + 2, 1, [it["label"]]) for r, it in enumerate(left)] + [(hi, 0, 1, [a, b])], 2 + len(left)      # fallback two, broken into two lines on the first and second line right of the dot, with the left group moved down two lines
    # fallback three, when even two lines do not fit right of the dot (Defensive-action regains), the name is broken into two lines right-aligned on the first and second line left of the dot,
    # with the left group moved down two lines as in fallback two; the leaders of the left group pass straight through these two lines, and the broken name stays as a block more than 1 mm
    # right of the rightmost leader. The break is at a space or after a hyphen, choosing the break whose wider line is narrowest
    lab = hi["label"]; wmax = lambda ab: max(tw(ab[0], fp.FS_NOTE), tw(ab[1], fp.FS_NOTE))
    a, b = min(((lab[:i].rstrip(), lab[i:]) for i in range(1, len(lab)) if lab[i - 1] in " -" and lab[i] != " "), key=wmax)
    assert hx - 1.4 - wmax((a, b)) >= max([CX0] + [X(it) + 1.0 for it in left]), lab
    return [(it, r + 2, 1, [it["label"]]) for r, it in enumerate(left)] + [(hi, 0, -1, [a, b])], 2 + len(left)
PLAN = [plan_labels(f) for f in fams]
_desc, _cap = 0.21 * fp.FS_NOTE * 0.3528, 0.716 * fp.FS_NAME * 0.3528                # descender depth of the notes and cap height of the family names (mm, Arial proportions)
NEED = [15.0 + 4.1 + LA + (n - 1) * (2.7 + LB) + _desc + 2.0 + _cap - 2.8 - YN for _, n in PLAN]      # height each band needs, leaving 2 mm from the descenders of its last name line to the cap top of the next family name
NEED[-1] = 15.0 + 4.1 + LA + (PLAN[-1][1] - 1) * (2.7 + LB) + _desc + 2.0 - 1.6      # the last band is measured to the axis row, leaving 2 mm
if all(n == 3 for _, n in PLAN) and max(NEED) <= 3 * fp.ROW: DY, HBS = fp.ROW, [3 * fp.ROW] * 4      # row spacing of b, each band of c three times this (the path taken at the base text size, as before)
else: DY = sum(NEED) / 12; HBS = NEED                                # with enlarged text each band gets the height it needs and the row spacing of b is spread evenly to match, b and c still sharing the top edge and the axis row
H = H + (ND - NU) + 12 * (DY - fp.ROW)                               # the figure grows by the two adjustments above (still 190 at the base text size)
fig, cv = fp.fig_mm(W, H)
fp.panel_label(cv, ML, YA, "a", "Where a team presses")
for x, d in zip(PX, cells):
    fp.surface(fp.pitch(fig, x, PY, YD), DEV[d["spell"]])
    t = fp.name(cv, x, PY - 2.0 - ND, d["coach"], bold=d["mover"]); ts_ = fp.note(cv, x if STACK else x + fp.text_w(t) + 1.6, PY - 2.0, d["seasons"])
    if STACK: assert max(fp.text_w(t), fp.text_w(ts_)) < PW, d["coach"]      # neither line is wider than the pitch
for x0, club in [(PX[0], case["old_club"]), (PX[2], case["new_club"])]: fp.small(cv, x0, PY - 7.4 - ND, club, color=fp.INK)
YB = PY + PH + 3.3                                                   # horizontal line of the brackets
for i, (lab, v, col, lw) in enumerate([("same club", case["drawn_old_other"]["r"], fp.CLUB, fp.LW_MARK), ("same coach", case["r_same_coach"], fp.COACH, fp.LW_RULE),
                                       ("same club", case["drawn_new_other"]["r"], fp.CLUB, fp.LW_MARK)]):
    xa, xb = PX[i] + PW / 2 + 2.0, PX[i + 1] + PW / 2 - 2.0; fp.bracket(cv, xa, xb, YB, col, lw); fp.labelled_r(cv, (xa + xb) / 2, YB + 4.3, lab, v)
fp.colorbar(cv, W - ML, YA, "fewer", "more", "pressures")
t = fp.note(cv, PX[0], YB + 4.3, "attack"); xa = PX[0] + fp.text_w(t) + 1.6
cv.annotate("", xy=(xa + 5.6, YB + 3.55), xytext=(xa, YB + 3.55), arrowprops=dict(arrowstyle="-|>", color=fp.GREY, lw=fp.LW_FINE, mutation_scale=4.5, shrinkA=0, shrinkB=0))

# -------------------- b, nine coaches (main panel) --------------------
YH = YB + 4.3 + 0.8 + fp.PANEL_GAP + 2.2                                # panel title baseline of b and c, fp.PANEL_GAP below the last text line of a
YC0 = YH + fp.TITLE_GAP - 0.8; YAX = YC0 + 12 * DY + 1.6                      # top of the content, ruler row shared by b and c; b is nine rows plus a pooled block three rows high, c is four bands three rows high
IW = 11.1; IH = IW * 80 / 120; IX = [ML, ML + IW + 1.3]; XN = IX[1] + IW + 3.2       # icons (sixty per cent opacity), name column
Y1 = YC0 + DY / 2; YSEP = YC0 + 9 * DY + 0.9; YP = YC0 + 12 * DY - 6.2 # row line of the first row, thin line above the pooled block, baseline of the pooled row
assert abs(YAX + 12.4 - H) < 0.6, (YAX, H)
fp.panel_label(cv, ML, YH, "b", "Nine coaches")
for i, r in enumerate(rows):
    y = Y1 + i * DY
    for x, sid in zip(IX, (r["spell_a"], r["spell_b"])): fp.icon(cv, x, y - IH / 2, DEV[sid], IW)
    tn = fp.name(cv, XN, y - 0.7 - 0.7 * (TS - 1), r["coach"]); tc = fp.small(cv, XN, y + 2.75 + 0.6 * (TS - 1), r["clubs"])      # with enlarged text the name and club lines each move a little outward (unchanged at the base text size)
    xo, xm = float(sx(r["obs"])), float(sx(r["swap"]))
    xs0 = max(SX0, XN + max(fp.text_w(tn), fp.text_w(tc)) + 1.5)       # with enlarged text the name or the clubs reach the left end of the axis, so the row line starts 1.5 mm right of the text (SX0 at the base text size)
    assert xs0 < min(xo, *[float(v) for v in sx(r["alts"])]) - 2.0, r["coach"]      # the shortened row line still starts left of every mark in the row
    fp.line(cv, [xs0, SX1], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1)                                   # row line
    fp.ref_marks(cv, [float(v) for v in sx(r["alts"])], r["which"], xm, y); fp.reading(cv, xo, xm, y)
    if i == 0:                                                       # two direct labels instead of a legend
        ta = fp.note(cv, xo, y - 3.9, "same coach", ha="center"); tb = fp.note(cv, xm, y - 3.9, "another coach", ha="center")
        gap = (xm - fp.text_w(tb) / 2) - (xo + fp.text_w(ta) / 2)
        if gap < 1.8: ta.set_x(xo - (1.8 - gap) / 2); tb.set_x(xm + (1.8 - gap) / 2)      # with enlarged text the two labels touch, so each moves out by half to at least 1.8 mm apart (not triggered at the base text size)
fp.line(cv, [ML, SX1], [YSEP] * 2, color=fp.LGREY, lw=fp.LW_HAIR)
# pooled row, the distribution of the 20,000 permutations as a layered shaded hill, drawn as in c
HP = 9.0; fp.line(cv, [SX0, SX1], [YP] * 2, color=fp.LGREY, lw=fp.LW_HAIR, z=1); fp.mountain(cv, sx, perm_l1, YP, HP / fp.peak(perm_l1))
xo, xm = float(sx(vec["obs_l1"])), float(sx(vec["null_l1"]))
fp.line(cv, [xm] * 2, [YP, YP + 1.9], color=fp.CLUB, lw=fp.LW_MARK, z=5); fp.reading(cv, xo, xm, YP, size=6.2)
fp.num(cv, xo - 2.4, YP - 1.6, vec["obs_l1"], ha="right", bold=True); fp.num(cv, xm, YP - HP - 1.7, vec["null_l1"], ha="center", bold=True)
fp.name(cv, XN, YP + 1.0, "All nine")
fp.ruler(cv, sx, V0, V1, YAX, (0.2, 0.4, 0.6), "Style distance (s.d.)")

# -------------------- c, four families --------------------
BT = [YC0 + sum(HBS[:k]) for k in range(5)]                          # top edge of each band; at the base text size each band is 3 DY high
fp.panel_label(cv, XL, YH, "c", "Four parts of the game")
x1 = float(cx_(1.0)); kf = 5.6 / max(fp.peak(f["null"]) for f in fams)    # the four hills share one scale and have equal areas, the highest is 5.6 mm
bar_x = XL + 3.4                                                     # position of the vertical rule by the group names, moving left with enlarged text when a right-aligned name reaches past the left end of the ruler (see below)
for k, f in enumerate(fams):
    yt = BT[k]; yb = yt + 11.2; ys = yb + 3.8; yls = [ys + b_ + LA + i * LB for i, b_ in enumerate((4.1, 6.8, 9.5, 12.2))]       # top of the band, baseline of the family, row of single-measure dots, the name lines
    tn = fp.name(cv, XC, yt + 2.8 + YN, f["name"]); tr = fp.num(cv, CX1, yt + 2.8 + YN, f["ratio"], ha="right")
    if XC + fp.text_w(tn) + 2.0 > CX1 - fp.text_w(tr):              # with enlarged text the family name touches the ratio at the right end, so the name breaks into two lines at its last space (not triggered at the base text size)
        first, rest = f["name"].rsplit(" ", 1); tn.set_text(first); t2 = fp.name(cv, XC, yt + 2.8 + YN + 2.85 * TS, rest)
        g_, d_ = fp.density(f["null"]); inside = (cx_(g_) >= XC - 0.5) & (cx_(g_) <= XC + fp.text_w(t2) + 0.5)
        assert yb - float(d_[inside].max()) * kf > yt + 2.8 + YN + 2.85 * TS + 0.21 * fp.FS_NAME * 0.3528 + 0.5, f["name"]      # the descenders of the second line stay at least 0.5 mm above the top of the hill
    fp.line(cv, [CX0, CX1], [yb, yb], color=fp.LGREY, lw=fp.LW_HAIR, z=1); fp.mountain(cv, cx_, f["null"], yb, kf)
    fp.line(cv, [x1] * 2, [yb, ys + 2.1], color=fp.CLUB, lw=fp.LW_FINE, z=1)                              # thin line at the permutation mean below the hill, extended to the row of single-measure dots
    fp.reading(cv, float(cx_(f["ratio"])), x1, yb, color=fp.COACH if f["clear"] else fp.COACH_SOFT, size=6.2)
    placed = []                                                      # single-measure dots, a simple beeswarm to avoid overlap
    for it in f["items"]:
        x = float(cx_(it["ratio"]))
        for off in (0.0, -1.2, 1.2):
            if all((x - px) ** 2 + (ys + off - py) ** 2 >= 1.18 ** 2 for px, py in placed): break
        placed.append((x, ys + off)); it["xy"] = (x, ys + off)
        fp.dot(cv, x, ys + off, color=fp.COACH if it["p"] < 0.05 else fp.COACH_SOFT, size=3.3, z=7)
    # names only for the extreme measures, the two that travel most with the coach and the one that travels least; the left group steps down line by line from right to left, the right one goes on the right side when it fits
    for it, r, side, lines in PLAN[k][0]:
        t = fp.callout(cv, *it["xy"], yls[r], lines[0], side=side)
        for m, s_ in enumerate(lines[1:], 1): fp.halo(fp.note(cv, t.get_position()[0], yls[r + m], s_, color=fp.INK, ha=t.get_ha()))      # a second line is aligned with the first (left-aligned when the text is on the right, right-aligned when it is on the left)
        if side < 0 and t.get_position()[0] - fp.text_w(t) < CX0: bar_x = min(bar_x, t.get_position()[0] - fp.text_w(t) - 1.0)      # for a name reaching past the left end of the ruler, the vertical rule moves to 1 mm left of it
    assert yls[PLAN[k][1] - 1] + _desc <= (BT[4] if k == 3 else BT[k + 1] + 2.8 + YN - _cap - 1.5) + 1e-6, f["name"]      # the descenders of the last name line stay at least 1.5 mm above the cap top of the next family name, and the last family at least 1.6 mm above the axis row
assert bar_x > XL + 3.4 - 2.0, bar_x                                   # the vertical rule moves left by at most 2 mm
# grouping of families, thin lines along the left edge with vertical group names
for lab, ks in (("without the ball", [k for k, f in enumerate(fams) if f["off"]]), ("with the ball", [k for k, f in enumerate(fams) if not f["off"]])):
    ya, yb_ = BT[min(ks)] + 1.0, BT[max(ks) + 1] - 2.2
    fp.line(cv, [bar_x] * 2, [ya, yb_], color=fp.GREY, lw=fp.LW_MARK)
    cv.text(XL - (XL + 3.4 - bar_x), (ya + yb_) / 2, lab, fontsize=fp.FS_NOTE, color=fp.GREY, rotation=90, ha="left", va="center", gid="direct_label")      # the group name moves with the vertical rule
t = fp.ruler(cv, cx_, R0, R1, YAX, (0.5, 1.0, 1.5), "Same coach relative to another coach", minor=(0.75, 1.25))
if t.get_position()[0] + fp.text_w(t) / 2 > W - ML + 0.3: t.set_ha("right"); t.set_x(W - ML)      # with enlarged text the axis name is longer than the ruler and would leave the canvas if centered, so it is right-aligned to the right page margin (not triggered at the base text size)

import matplotlib.pyplot as plt; plt.close(_mf)                     # the scratch canvas for text widths is closed once used
print("numbers as drawn  " + "  ".join(t.get_text() for t in cv.texts if t.get_gid() == "stat" and t.get_text() != fp.R_LEAD))
print("font sizes used  " + str(sorted({round(t.get_fontsize(), 1) for t in cv.texts if t.get_text().strip()})))
fp.save(fig, OUT / "fig3_what_travels")

# ====================================================================
# 5. Caption (every number comes from the results read above)
# ====================================================================
import re
def pval(p): return "P < 0.001" if p < 0.001 else f"P = {p:.3f}"
f2 = lambda v: fp.fmt(v, 2)
n_alt = sorted({len(r["alts"]) for r in rows}); assert (n_alt[0], n_alt[-1]) == (2, 4)
gaps = sorted(surf_json["movers"], key=lambda m: m["gap"]); assert gaps[-1]["coach"] == case["coach"] and gaps[-1]["gap"] > 5 * gaps[-2]["gap"] > 0   # only this case has a clear gap
fam_txt = [f"{f2(f['ratio'])} ({pval(f['p'])})" for f in fams]; fam_en = ", ".join(fam_txt[:-1]) + " and " + fam_txt[-1]
b3, b2, b1 = (int(round(v * 100)) for v in fp.BANDS[::-1]); yd = int(PF.PER_SQ ** 0.5); nmin = 15; nperm = f"{len(perm_l1):,}"
assert [f["key"] for f in fams] == ["CONCEDED", "OUT", "POSS", "PROG"] and sum(f["off"] for f in fams[:2]) == 2
n_fam = [f["n"] for f in fams]; fam_n_en = ", ".join(str(n) for n in n_fam[:-1]) + f" and {n_fam[-1]}"
CAPTION = [
 f"<b>Figure 3.</b> A coach's two teams play more alike than the same clubs under other coaches, most clearly without the ball.",
 f"(a) Pressing maps for {case['coach']}, the clearest of nine cases and the only one whose two maps are clearly more alike than maps from the same club.",
 f"Color, pressures per match per {yd} yd square against the league average ({fp.fmt(-fp.VMAX, 1)} red to {fp.fmt(fp.VMAX, 1, plus=True)} blue); r, correlation between adjacent maps.",
 f"(b) Nine coaches who led two clubs for at least {nmin} matches each.",
 f"Dots, distance between a coach's two teams (mean absolute difference across {vec['n_dims']} standardized style measures, s.d.).",
 f"Short ticks, the same distance with one club under another coach (above the line, first club; below, second); long ticks, their mean.",
 f"Small pitches identify each coach's two teams and are not meant to look alike.",
 f"Bottom row, mean of the nine ({f2(vec['obs_l1'])}) against {nperm} within-club permutations of coaches (shading, central {b3}%, {b2}% and {b1}%; white line, mean {f2(vec['null_l1'])}; one-sided {pval(vec['p_l1'])}).",
 f"(c) Observed over permuted distance for four families ({fam_n_en} measures), {fam_en}.",
 f"Small dots, single measures, dark when P < 0.05.",
 f"Blue and red in (a) show pressing volume; elsewhere dark blue marks the coach, claret the club.",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); assert 150 <= n_words <= 220, (n_words, [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION])
cap = OUT / "fig3_what_travels_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
