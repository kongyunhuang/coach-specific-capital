"""
fig4_shape.py, Figure 4 of the paper, team shape read from the 360 freeze frames travels with the coach
============================
Three panels on a full page width of 180 mm, plus its caption, drawn with the same figstyle_p conventions
as Figure 3 (font ladder, dark blue coach, claret club and permutation distribution, layered hills, reading segments,
brackets, rulers). The first-match and card checks of the shape measures are in Figure S2.
  a  The case with the largest gap among the nine (Sanchez Flores), four out-of-possession position density maps in a
     row, Getafe under other coaches, him at Getafe, him at Sevilla, Sevilla under other coaches, with three brackets for
     the correlations of adjacent maps. The maps are recomputed from data/shape_360_density.npz. The figure normalizes
     each match to shares first (share_per_match, which removes the effect of time without the ball); counts per match
     are a sensitivity check reported only in the caption. Under both definitions the correlations of all nine coaches
     are checked against the results file before drawing, and the largest gap is Sanchez Flores under both.
  b  The two shape families, drawn as in Figure 3c. Hills are the 20,000 within-club permutations of the family ratio,
     the large dot is the observed ratio, small dots are the single measures (dark when P < 0.05); only the lowest group
     and the highest measure are named.
  c  One real freeze frame (a Getafe defensive frame of 2022/23 chosen by a fixed rule), visible area light gray,
     visible Getafe players filled dark blue, opponents open gray, the ball carrier ringed. A vertical line runs through
     the ball carrier, the count behind it is the number of defenders goal side, and a thin line joins the nearest
     defender. Coordinates are rotated so that Getafe attacks left to right, as in a.

Frame rule (c)  Within the tenure of Sanchez Flores at Getafe (2022/23, 31 matches), take the frames in which the opponent
                passes, all ten Getafe outfield players and the goalkeeper are visible, and the ball carrier stands
                between 65 and 85 yards in the opponent's attacking direction (inside the Getafe half, at least 5 yards
                past halfway, short of the box line). Five per-frame quantities (block height, depth, width, defenders
                goal side, distance to the nearest defender) are standardized against the medians of all
                out-of-possession frames of the tenure and the nearest frame is chosen, ties broken by the earliest match,
                period, minute and second. Windows of 62 to 80 or 66 to 90 yards select the same frame.
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the note under the color bar moves down with the text, a measure name in b that would reach the next dot is broken
into two lines around its dot, a white block is laid under any name that the claret reference line runs through, the bands
of b move down where a two-line name block needs room, and the canvas grows by that height in whole pixels while the
panels above keep their positions. At FIG_TEXT_SCALE=1 none of this is triggered.

Input   shipped in results/
          shape_360.json, shape_360_nulls.npz (families, single measures, position correlations of the nine coaches
          under both definitions)
        licensed, not shipped
          data/shape_360_density.npz, data/panel.parquet, data/spells.parquet (the four maps of a)
          StatsBomb event and 360 files <SSAC_EVENTS_DIR>/11_235_2022_23/<match_id>_events.json and <match_id>_360.json
          (the frame of c; folder set with the environment variable SSAC_EVENTS_DIR, default data/statsbomb)
        code/figstyle_p.py (style)
Output  figures/fig4_shape.png (300 dpi), figures/fig4_shape.pdf, figures/fig4_shape_caption.txt

Usage
  python -u code/fig4_shape.py
  python -u code/fig4_shape.py --out <folder>      writes the PNG, PDF and caption to another folder
  FIG_TEXT_SCALE=1 python -u code/fig4_shape.py    draw at the base text size

Last modified 2026-11-27
"""
import json, os, re, sys
sys.dont_write_bytecode = True                                       # keep code/__pycache__ free of new files
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp
from scipy.ndimage import gaussian_filter
from matplotlib.patches import Rectangle

DATA, RES = ROOT / "data", ROOT / "results"
DATOS = Path(os.environ.get("SSAC_EVENTS_DIR") or ROOT / "data" / "statsbomb")
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = Path(arg("--out", ROOT / "figures"))

# ====================================================================
# 1. Data
# ====================================================================
J = json.load(open(RES / "shape_360.json")); Z = np.load(RES / "shape_360_nulls.npz")
SHORT = {"shp_def_line_height": "Block height", "shp_def_depth": "Block depth", "shp_def_width": "Block width", "shp_def_goal_side": "Defenders goal-side",
         "shp_def_tightness": "Tightness", "shp_def_not_broken": "Passes not line-breaking", "shp_def_no_space_receipt": "Receptions not in space",
         "shp_att_height": "Height in possession", "shp_att_width": "Width in possession", "shp_att_line_breaking": "Line-breaking passes",
         "shp_att_space_receipt": "Receptions in space", "shp_att_receipt_distance": "Space at reception"}
FAM_EN = {"OFF": "Without the ball", "ON": "With the ball"}

# b, the two families and 12 measures
mets, fam12 = [str(m) for m in Z["metrics12"]], [str(f) for f in Z["family12"]]
perm, obs = Z["perm_dim12"].astype(float), Z["obs_dim12"].astype(float); nperm = len(perm); null_mean = perm.mean(0)
items = {f: [] for f in ("OFF", "ON")}
for i, (m, f) in enumerate(zip(mets, fam12)):
    items[f].append(dict(metric=m, label=SHORT[m], ratio=float(obs[i] / null_mean[i]), p=float((1 + (perm[:, i] <= obs[i]).sum()) / (1 + nperm))))
fams = []
for f, key in (("OFF", "off"), ("ON", "on")):
    null, o = Z[f"{key}_family_ratio_null"].astype(float), float(Z[f"{key}_family_ratio_obs"]); J_f = J["portability"]["families"][f]
    fams.append(dict(key=f, name=FAM_EN[f], null=null, ratio=o, p=float((1 + (null <= o).sum()) / (1 + len(null))), n=J_f["n_dims"],
                     items=sorted(items[f], key=lambda d: d["ratio"])))

# a, the four position density maps of the coach with the largest gap among the nine (defined as for the density maps of the shape analysis)
panel = pd.read_parquet(DATA / "panel.parquet"); spells = pd.read_parquet(DATA / "spells.parquet")
dz = np.load(DATA / "shape_360_density.npz"); COUNT = dz["counts"].astype(float); TOT = COUNT.sum(axis=(1, 2), keepdims=True); assert TOT.min() > 0
SHARE_PCT = COUNT / TOT * 100                                         # each match first normalized to shares (per cent, multiplying by 100 does not change a correlation), removing differences in time without the ball; the main figure uses this
didx = {(int(m), int(t)): i for i, (m, t) in enumerate(zip(dz["match_id"], dz["team_id"]))}
pk = panel[["match_id", "team_id", "league_season", "spell_id", "coach_id"]].copy(); pk["di"] = [didx[(int(m), int(t))] for m, t in zip(pk.match_id, pk.team_id)]
CELL = float(dz["x_edges"][1] - dz["x_edges"][0]); SIG = 5.0 / CELL
def surf_of(cnt):
    """Given the cell values of each team-match, returns surf(rows), which gives the mean over those matches minus the match-weighted league season average, smoothed with a Gaussian of s.d. 5 yd (reflecting boundaries), together with the number of matches"""
    league = {ls: cnt[g.di.to_numpy()].mean(axis=0) for ls, g in pk.groupby("league_season")}
    def surf(rows):
        n = len(rows); s = cnt[rows.di.to_numpy()].sum(axis=0) / n; base = sum(league[ls] * c for ls, c in rows.league_season.value_counts().items()) / n
        return gaussian_filter(s - base, SIG, mode="reflect"), n
    return surf
corr2 = lambda a, b: float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
SEASON = {"235": "2022/23", "281": "2023/24", "317": "2024/25"}
def season_label(seasons):
    s = sorted({SEASON[x.split("_")[1]] for x in seasons}); return s[0] if len(s) == 1 else f"{s[0]} to {s[-1]}"
big = spells[spells.n_matches >= 15].sort_values("first_date")
DM = J["supplement"]["density_maps"]; dm_rows = {k: {r["coach"]: r for r in DM[k]["rows"]} for k in ("share_per_match", "per_match")}
def build_pairs(surf):
  pairs = {}
  for cid, g in big.groupby("coach_id"):
      g = g.sort_values("first_date").reset_index(drop=True)
      for i in range(len(g) - 1):
          a, b = g.iloc[i], g.iloc[i + 1]
          if a.club_id == b.club_id: continue
          mA, nA = surf(pk[pk.spell_id == a.spell_id]); mB, nB = surf(pk[pk.spell_id == b.spell_id])
          oA_rows, oB_rows = pk[(pk.team_id == a.club_id) & (pk.coach_id != cid)], pk[(pk.team_id == b.club_id) & (pk.coach_id != cid)]
          oA, noA = surf(oA_rows); oB, noB = surf(oB_rows)
          pairs[a.coach_name.strip()] = dict(coach=a.coach_name.strip(), club_a=a.club_name, club_b=b.club_name, maps=(oA, mA, mB, oB), n=(noA, nA, nB, noB),
                                             r=(corr2(mA, oA), corr2(mA, mB), corr2(mB, oB)), seasons=(season_label(a.seasons.split(",")), season_label(b.seasons.split(","))),
                                             others=(sorted(set(spells[(spells.club_id == a.club_id) & (spells.coach_id != cid)].coach_name)),
                                                     sorted(set(spells[(spells.club_id == b.club_id) & (spells.coach_id != cid)].coach_name))),
                                             others_seasons=(season_label(sorted(set(",".join(spells[(spells.club_id == a.club_id) & (spells.coach_id != cid)].seasons).split(",")))),
                                                             season_label(sorted(set(",".join(spells[(spells.club_id == b.club_id) & (spells.coach_id != cid)].seasons).split(","))))),
                                             spell_a=a.spell_id, team_a=int(a.club_id))
  return pairs
pairs, pairs_count = build_pairs(surf_of(SHARE_PCT)), build_pairs(surf_of(COUNT))          # the main figure uses shares; counts per match are a sensitivity check, caption only
case = pairs[DM["share_per_match"]["largest_gap"]]; count_r = dict(zip(("club_a", "coach", "club_b"), pairs_count[case["coach"]]["r"]))

# c, one frame, selection rule in the file header
def iqr(a): return float(np.subtract(*np.percentile(a, [75, 25])))
def read(p): return json.load(open(p))
g = panel[panel.spell_id == case["spell_a"]]; TEAM = case["team_a"]; season_dir = "11_235_2022_23"
assert set(g.league_season) == {"11_235"}, g.league_season.unique()
frames = []
for mid in sorted(g.match_id.astype(int)):
    ev = read(DATOS / season_dir / f"{mid}_events.json"); fr = read(DATOS / season_dir / f"{mid}_360.json"); E = {e["id"]: e for e in ev}
    for f in fr:
        e = E.get(f["event_uuid"])
        if e is None or e["type"]["name"] not in ("Pass", "Carry", "Ball Receipt*") or e["team"]["id"] == TEAM: continue
        ff = f.get("freeze_frame") or []; act = [q for q in ff if q.get("actor")]
        dfd = np.array([q["location"][:2] for q in ff if not q.get("teammate") and not q.get("keeper")], float).reshape(-1, 2)
        if len(dfd) < 4 or not act: continue
        frames.append(dict(mid=mid, period=e["period"], minute=e["minute"], second=e["second"], typ=e["type"]["name"], opp=e["team"]["name"], n_def=len(dfd),
                           gk=any(q.get("keeper") and not q.get("teammate") for q in ff), ax=act[0]["location"][0], h=120 - float(np.median(dfd[:, 0])),
                           dep=iqr(dfd[:, 0]), wid=iqr(dfd[:, 1]), ng=f["num_defenders_on_goal_side_of_actor"], dnd=f["distance_to_nearest_defender"], frame=f))
FR = pd.DataFrame(frames); Q = ["h", "dep", "wid", "ng", "dnd"]; med, sd = FR[Q].median(), FR[Q].std()
C = FR[(FR.typ == "Pass") & (FR.n_def == 10) & FR.gk & FR.ax.between(65, 85)].copy()
C["dist"] = np.sqrt((((C[Q] - med) / sd) ** 2).sum(axis=1)); C = C.sort_values(["dist", "mid", "period", "minute", "second"])
SEL = C.iloc[0]; F0 = SEL.frame; ff = F0["freeze_frame"]
rot = lambda xy: np.array([120.0 - np.asarray(xy, float)[..., 0], 80.0 - np.asarray(xy, float)[..., 1]]).T      # rotate so that the defending side (Getafe) attacks left to right
actor = rot(np.array([q["location"][:2] for q in ff if q.get("actor")], float))[0]
own = rot(np.array([q["location"][:2] for q in ff if not q.get("teammate")], float).reshape(-1, 2))            # Getafe, goalkeeper included
opp = rot(np.array([q["location"][:2] for q in ff if q.get("teammate") and not q.get("actor")], float).reshape(-1, 2))
vis = rot(np.array(F0["visible_area"], float).reshape(-1, 2))
goal_side = int((own[:, 0] < actor[0]).sum()); d_all = np.hypot(*(own - actor).T); nearest = own[int(np.argmin(d_all))]

# ====================================================================
# 2. Checks against the result files (every number on the figure and in the caption is recomputed here)
# ====================================================================
per = J["portability"]["per_metric"]
for f in fams:
    J_f = J["portability"]["families"][f["key"]]
    assert abs(f["ratio"] - J_f["ratio"]) < 1e-9 and abs(f["p"] - J_f["p_one_sided"]) < 1e-12 and len(f["items"]) == J_f["n_dims"], f["key"]
    assert abs(f["ratio"] - np.mean([it["ratio"] for it in f["items"]])) < 1e-6, f["key"]
    for it in f["items"]: assert abs(it["ratio"] - per[it["metric"]]["ratio"]) < 1e-6 and abs(it["p"] - per[it["metric"]]["p"]) < 1e-9, it["metric"]
assert [len(f["items"]) for f in fams] == [7, 5] and nperm == len(fams[0]["null"]) == len(fams[1]["null"]) == int(Z["n_perm"]) == 20000
assert set(SHORT) == set(mets)
for key, prs in (("share_per_match", pairs), ("per_match", pairs_count)):      # under both definitions, the three correlations and the match counts of all nine agree with the results file to the last digit
    for nm, pr in prs.items():
        row = dm_rows[key][nm]; assert np.allclose(pr["r"], (row["r_same_club_old"], row["r_same_coach"], row["r_same_club_new"]), atol=1e-8), (key, nm)
        assert pr["n"] == (row["n_others_old"], row["n_coach_old"], row["n_coach_new"], row["n_others_new"]), (key, nm)
assert len(pairs) == len(pairs_count) == 9 and case["coach"] == "Quique Sánchez Flores" and (case["club_a"], case["club_b"]) == ("Getafe", "Sevilla")
assert DM["share_per_match"]["largest_gap"] == DM["per_match"]["largest_gap"] == case["coach"]            # under both definitions the largest gap belongs to the same coach
assert [round(v, 2) for v in case["r"]] == [0.08, 0.80, -0.21], case["r"]                                  # the three numbers on the figure, left to right
assert [round(count_r[k], 2) for k in ("coach", "club_a", "club_b")] == [0.91, 0.01, -0.66], count_r       # counts-per-match sensitivity, for the caption
assert SEL.ng == goal_side and abs(SEL.dnd - float(d_all.min())) < 1e-6        # the goal-side count and the nearest distance are the geometry of the frame, so what is drawn agrees with the data fields
print("numbers on the figure, recomputed against the result files")
print(f"  a  {case['coach']}, each match normalized to shares  r same club (Getafe) {case['r'][0]:.4f}  same coach {case['r'][1]:.4f}  same club (Sevilla) {case['r'][2]:.4f}  matches {case['n']}  MATCH")
print(f"  a  caption only, counts per match  same coach {count_r['coach']:.4f}  same club (Getafe) {count_r['club_a']:.4f}  same club (Sevilla) {count_r['club_b']:.4f}  MATCH")
for f in fams:
    print(f"  b  {f['name']:<17s} ratio {f['ratio']:.4f}  p {f['p']:.5f}  n {f['n']}  MATCH")
    for it in f["items"]: print(f"       {it['label']:<26s} {it['ratio']:.3f}  p {it['p']:.5f}")
print(f"  c  frame {SEL.mid} {SEL.opp} period {SEL.period} {SEL.minute}:{SEL.second:02d}  ball carrier x {SEL.ax:.1f}  goal side {goal_side}  nearest {SEL.dnd:.2f} yd  distance to medians {SEL.dist:.2f} of {len(C)} candidates  MATCH")

# ====================================================================
# 3. Layout in millimeters. Only two sets of vertical guides, left column ML (b, d) and right column XR (c, e), panel titles all shifted right by LETTER_DX
# ====================================================================
fp.setup()
W, H = 180.0, 122.0; ML = fp.MARGIN; XR = 112.0; XL_END = XR - fp.PANEL_GAP           # left edge of the right column, right edge of the left column
fig, cv = fp.fig_mm(W, H)
# room made for enlarged text (FIG_TEXT_SCALE); none of it is triggered at the base text size, where the layout is pixel for pixel the original
PT, CAP, DESC = 25.4 / 72, 0.716, 0.21                               # points to mm, cap height and descender of Arial (in units of the font size)
SC = fp.FS_NOTE / 6.5                                                # size of the gray notes relative to the base size, 1 by default; the line spacing and the offset that centers text on a dot grow with it
DL = 2.7 * SC                                                        # line spacing of the two-line name blocks
SHIFT = 0.0                                                          # height by which b moves down for the enlarged text, added to the figure height at the end
def next_title(prev_baseline): return prev_baseline + 0.8 + fp.PANEL_GAP + 2.2      # from the baseline of the last text line to the baseline of the next panel title

# -------------------- a, banner of four position density maps (same layout as Figure 3a) --------------------
YA = 6.8; PW = 34.0; YD = PW / 120; PH = 80 * YD; G_MID = 12.0; G_IN = (W - 2 * ML - 4 * PW - G_MID) / 2     # the four maps fill the page width
PX = [ML, ML + PW + G_IN, ML + 2 * PW + G_IN + G_MID, ML + 3 * PW + 2 * G_IN + G_MID]
PY = YA + fp.TITLE_GAP + 9.15
fp.panel_label(cv, ML, YA, "a", "Where a team defends")
VA = float(np.ceil(np.percentile(np.abs(np.concatenate([m.ravel() for m in case["maps"]])), 99.5) * 20) / 20)   # symmetric color scale shared by the four maps, percentage points, rounded up to 0.05
labels = [(case["others"][0][0] if len(case["others"][0]) == 1 else "Other coaches", None, False),
          ("Sánchez Flores", case["seasons"][0], True), ("Sánchez Flores", case["seasons"][1], True),
          (case["others"][1][0] if len(case["others"][1]) == 1 else "Other coaches", None, False)]
for x, z, (nm, ssn, bold) in zip(PX, case["maps"], labels):
    fp.surface(fp.pitch(fig, x, PY, YD), z, vmax=VA, step=VA / 4)
    t = fp.name(cv, x, PY - 2.0, nm, bold=bold)
    if ssn: fp.note(cv, x + fp.text_w(t) + 1.6, PY - 2.0, ssn)
for x0, club in [(PX[0], case["club_a"]), (PX[2], case["club_b"])]: fp.small(cv, x0, PY - 7.4, club, color=fp.INK)
YB = PY + PH + 3.3
for i, (lab, v, col, lw) in enumerate([("same club", case["r"][0], fp.CLUB, fp.LW_MARK), ("same coach", case["r"][1], fp.COACH, fp.LW_RULE), ("same club", case["r"][2], fp.CLUB, fp.LW_MARK)]):
    xa, xb = PX[i] + PW / 2 + 2.0, PX[i + 1] + PW / 2 - 2.0; fp.bracket(cv, xa, xb, YB, col, lw); fp.labelled_r(cv, (xa + xb) / 2, YB + 4.3, lab, v)
fp.colorbar(cv, W - ML, YA, "fewer", "more", "share of players seen")
if fp.FS_NOTE > 6.5:                                                 # with enlarged text the note under the color bar moves down with the text height, keeping its original distance from the words at the two ends (not triggered at the base text size)
    tm = cv.texts[-1]; assert tm.get_text() == "share of players seen"; tm.set_y(tm.get_position()[1] + CAP * (fp.FS_NOTE - 6.5) * PT)
t = fp.note(cv, PX[0], YB + 4.3, "attack"); xa = PX[0] + fp.text_w(t) + 1.6
cv.annotate("", xy=(xa + 5.6, YB + 3.55), xytext=(xa, YB + 3.55), arrowprops=dict(arrowstyle="-|>", color=fp.GREY, lw=fp.LW_FINE, mutation_scale=4.5, shrinkA=0, shrinkB=0))

# -------------------- b, the two shape families (main evidence, left column) --------------------
YH = next_title(YB + 4.3); YC = YH + fp.TITLE_GAP - 0.8                       # baseline of the second tier of panel titles, top of the content
BX0, BX1, R0, R1 = ML, XL_END, 0.44, 1.60; bx = lambda v: BX0 + (np.asarray(v) - R0) / (R1 - R0) * (BX1 - BX0)
HB = (25.0, 16.0)                                                            # heights of the two bands, the upper one has to hold four names
fp.panel_label(cv, ML, YH, "b", "Team shape")
x1 = float(bx(1.0)); kf = 6.0 / max(fp.peak(f["null"]) for f in fams)    # the two hills share one scale and have equal areas, the higher is 6 mm
def swarm(xs, y0, step=1.2):
    """Beeswarm placement of the single-measure dots, returns (x, y) for each dot"""
    placed = []
    for x in xs:
        for off in (0.0, -step, step, -2 * step, 2 * step):
            if all((x - px) ** 2 + (y0 + off - py) ** 2 >= (step - 0.02) ** 2 for px, py in placed): break
        placed.append((x, y0 + off))
    return placed
yt = YC; LOW = []                                                    # LOW records the bottom edge of names of the last family that were broken into two lines
for k, f in enumerate(fams):
    yb = yt + 10.6; ys = yb + (4.6 if k == 0 else 3.8)                       # baseline of the family, row of single-measure dots
    fp.name(cv, BX0, yt + 2.8, f["name"]); fp.num(cv, BX1, yt + 2.8, f["ratio"], ha="right")
    fp.line(cv, [BX0, BX1], [yb, yb], color=fp.LGREY, lw=fp.LW_HAIR, z=1); fp.mountain(cv, bx, f["null"], yb, kf)
    fp.line(cv, [x1] * 2, [yb, ys + 2.6], color=fp.CLUB, lw=fp.LW_FINE, z=1)
    fp.reading(cv, float(bx(f["ratio"])), x1, yb, color=fp.COACH if f["p"] < 0.05 else fp.COACH_SOFT, size=6.2)
    for it, (x, y) in zip(f["items"], swarm([float(bx(it["ratio"])) for it in f["items"]], ys)):
        it["xy"] = (x, y); fp.dot(cv, x, y, color=fp.COACH if it["p"] < 0.05 else fp.COACH_SOFT, size=3.3, z=7)
    def clear_ref(t):
        """When the claret reference line (x1, from yb to ys + 2.6) runs through a name, a white block is laid under the name. Where the line falls in the space between
        two words the white halo does not cover it. The block is 0.3 mm wider than the text on each side and reaches 0.6 mm above the cap top (the line stops above the
        text, leaving about the gap between the lower end of the vertical line and the names in Figure 3c), and its lower edge covers the lower end of the line, so no
        piece of it shows below the name either"""
        bb = t.get_window_extent(fig.canvas.get_renderer()).transformed(cv.transData.inverted())
        l_, r_, u_, d_ = min(bb.x0, bb.x1), max(bb.x0, bb.x1), min(bb.y0, bb.y1), max(bb.y0, bb.y1)
        if l_ - 0.4 < x1 < r_ + 0.4 and u_ < ys + 2.6 and d_ > yb:
            cv.add_patch(Rectangle((l_ - 0.3, u_ - 0.6), r_ - l_ + 0.6, max(d_, ys + 2.6 + 0.1) - (u_ - 0.6), fc="white", ec="none", zorder=1.5))      # above the vertical line (z 1), below the text (z 3) and the dots
    def inline(it, f_items):
        """The measure name right next to its dot. With enlarged text a name that would reach the next dot to the right on the same row is broken between words into two
        lines placed above and below the dot (not triggered at the base text size). When the claret reference line runs through a name, clear_ref lays a white block under
        it. Returns the bottom edge of the second line for a broken name, None otherwise"""
        x, y = it["xy"]; t = fp.halo(fp.note(cv, x + 1.3, y + 0.85 * SC, it["label"], color=fp.INK))
        nxt = [px for px, py in (o["xy"] for o in f_items) if px > x + 0.01 and abs(py - y) < 0.6]
        if not nxt or x + 1.3 + fp.text_w(t) <= min(nxt) - 1.6 or " " not in it["label"]:
            clear_ref(t); return None
        def w_(s): t.set_text(s); return fp.text_w(t)
        ws = it["label"].split(" "); a, b = min(((" ".join(ws[:i]), " ".join(ws[i:])) for i in range(1, len(ws))), key=lambda ab: max(w_(ab[0]), w_(ab[1])))
        b1 = y - (DL - CAP * fp.FS_NOTE * PT) / 2; t.set_text(a); t.set_y(b1); t2 = fp.halo(fp.note(cv, x + 1.3, b1 + DL, b, color=fp.INK))
        assert x + 1.3 + max(fp.text_w(t), fp.text_w(t2)) <= min(nxt) - 1.6, it["label"]
        clear_ref(t); clear_ref(t2)
        return b1 + DL + DESC * fp.FS_NOTE * PT
    lo, hi = f["items"][0], f["items"][-1]
    grp = [it for it in f["items"] if it["ratio"] - lo["ratio"] < 0.02]
    if len(grp) > 1:                                                         # the lowest measures nearly coincide, so their names form one block joined by a single leader line
        gx = min(it["xy"][0] for it in grp); gy = max(it["xy"][1] for it in grp); yl = gy + 4.0
        fp.line(cv, [gx, gx, gx + 0.8], [gy + 0.9, yl - 0.85, yl - 0.85], color=fp.GREY, lw=fp.LW_HAIR, z=5)
        names = [it["label"] for it in grp]; half = (len(names) + 1) // 2
        fp.halo(fp.note(cv, gx + 1.4, yl, ", ".join(names[:half]) + ",", color=fp.INK)); fp.halo(fp.note(cv, gx + 1.4, yl + DL, ", ".join(names[half:]), color=fp.INK))
    else:
        LOW.append(inline(lo, f["items"]))
    LOW.append(inline(hi, f["items"]))
    y_next = yt + HB[k]
    if len(grp) > 1 and k + 1 < len(fams):                               # at least 2.4 mm from the baseline of the second line of a name block to the cap top of the next family name, otherwise the next band moves down as a whole (not triggered at the base text size)
        y_next = max(y_next, yl + DL + 2.4 + CAP * fp.FS_NAME * PT - 2.8); SHIFT += y_next - (yt + HB[k])
    yt = y_next
    if k + 1 < len(fams): LOW = []
YAX_B = max([yt + 1.6] + [v + 1.0 for v in LOW if v is not None])       # broken names of the last family stay at least 1 mm above the axis (not triggered at the base text size)
SHIFT += YAX_B - (yt + 1.6)
fp.ruler(cv, bx, R0, R1, YAX_B, (0.5, 1.0, 1.5), "Same coach relative to another coach", minor=(0.75, 1.25))

# -------------------- c, one frame (right column) --------------------
CPW = W - ML - XR; CYD = CPW / 120; CPH = 80 * CYD; CY = YC + 1.0
fp.panel_label(cv, XR, YH, "c", "One frame")
axf = fp.pitch(fig, XR, CY, CYD, lw=0.35)
axf.fill(vis[:, 0], vis[:, 1], color=fp.tint(fp.INK, 0.07), lw=0, zorder=1)
axf.plot([actor[0]] * 2, [0, 80], color=fp.GREY, lw=fp.LW_MARK, ls=(0, (2.2, 1.6)), zorder=2, dash_capstyle="butt")   # dashed line through the ball carrier (to tell it from the pitch lines), Getafe's goal side to its left
axf.plot(opp[:, 0], opp[:, 1], ls="none", color=fp.GREY, marker="o", ms=4.0, mfc="white", mec=fp.GREY, mew=0.6, zorder=5)
axf.plot(own[:, 0], own[:, 1], ls="none", color=fp.COACH, marker="o", ms=4.2, mfc=fp.COACH, mec="white", mew=0.5, zorder=6)
axf.plot(*actor, ls="none", color=fp.INK, marker="o", ms=4.8, mfc="white", mec=fp.INK, mew=0.8, zorder=7); axf.plot(*actor, ls="none", color=fp.INK, marker="o", ms=1.5, mfc=fp.INK, mec="none", zorder=8)
axf.plot([actor[0], nearest[0]], [actor[1], nearest[1]], color=fp.INK, lw=fp.LW_MARK, zorder=6.5, solid_capstyle="butt")         # thin ink line from the ball carrier to the nearest defender, above the Getafe dots and below the carrier's ring
to_cv = lambda xy: (XR + xy[0] * CYD, CY + xy[1] * CYD)                     # pitch yards to canvas millimeters
gx_, gy_ = to_cv((actor[0], 0)); fp.halo(fp.note(cv, gx_ - 1.0, gy_ + 3.0, f"{goal_side} goal-side", ha="right", color=fp.INK))
nx_, ny_ = to_cv(nearest); fp.halo(fp.note(cv, nx_ - 1.6, ny_ + 0.85 * SC, f"{SEL.dnd:.1f} yd", ha="right", color=fp.INK))      # the baseline offset grows with the text, which stays centered on the dot
YCB = CY + CPH + 4.6
fp.small(cv, XR, YCB, f"{case['club_a']} v {SEL.opp}", color=fp.INK); fp.note(cv, XR + CPW, YCB, f"{case['seasons'][0]}", ha="right")

if SHIFT > 0:                                                        # the height b moved down is added to the figure height and the bottom margin is unchanged; the canvas grows downward and the pitches and color bar keep their positions in mm (not triggered at the base text size)
    H_old = H; H = H + np.ceil(SHIFT * 300 / 25.4) * 25.4 / 300               # the growth is rounded to whole 300 dpi pixels, so the pixel phase of the panels above is unchanged
    for ax_ in fig.axes:
        if ax_ is cv: continue
        l_, b_, wf_, h_ = ax_.get_position(original=True).bounds; top_, hh_ = (1 - b_ - h_) * H_old, h_ * H_old
        ax_.set_position([l_, 1 - (top_ + hh_) / H, wf_, hh_ / H])
    fig.set_size_inches(W / 25.4, H / 25.4); fig.mm = (W, H); cv.set_ylim(H, 0)
    print(f"figure height {H_old:.1f} mm grown by {SHIFT:.2f} mm to {H:.2f} mm for the enlarged text")
assert max(YAX_B + 9.7 + 0.8, YCB + 1.0) + 2.0 <= H <= max(YAX_B + 9.7 + 0.8, YCB + 1.0) + 4.0, (YAX_B, YCB, H)    # leave 2 to 4 mm at the bottom
print("numbers as drawn  " + "  ".join(t.get_text() for t in cv.texts if t.get_gid() == "stat" and t.get_text() != fp.R_LEAD))
print("font sizes used  " + str(sorted({round(t.get_fontsize(), 1) for t in cv.texts if t.get_text().strip()})))
fp.save(fig, OUT / "fig4_shape")

# ====================================================================
# 4. Caption (every number comes from the results read above)
# ====================================================================
def pv(p): return "P < 0.001" if p < 0.001 else f"P = {p:.3f}"
f2, f3 = (lambda v: fp.fmt(v, 2)), (lambda v: fp.fmt(v, 3))
off, on = fams
n_oth = case["n"][0], case["n"][3]; n_sev = len(case["others"][1]); assert case["others"][0] == ["Pepe Bordalás"] and n_sev == 6
n_pos = J["supplement"]["density_maps"]["per_match"]["n_gap_positive"]; assert n_pos == 7
NUM = {1: "one", 2: "two", 5: "five", 7: "seven", 9: "nine"}
b3, b2, b1 = (int(round(v * 100)) for v in fp.BANDS[::-1])
CAPTION = [
 "<b>Figure 4.</b> Read from the positions of the players, a coach's two teams also share their shape without the ball.",
 f"(a) Out-of-possession positions of Sánchez Flores's teams and of his two clubs under other coaches, pooled (Getafe {n_oth[0]} matches, Sevilla {n_oth[1]}), the clearest of {NUM[len(pairs)]} cases.",
 f"Color, share of visible outfield players in each {int(CELL)} yd square against the league average, each match first normalized to shares to remove differences in time without the ball; r, correlation of adjacent maps; with counts per match instead, {f2(count_r['coach'])} for the same coach and {f2(count_r['club_a'])} and {f2(count_r['club_b'])} for the same clubs.",
 f"(b) Distance between a coach's two teams over its mean under {nperm:,} within-club permutations of coaches, without the ball ({off['n']} measures, {f2(off['ratio'])}, {pv(off['p'])}) and with it ({on['n']}, {f2(on['ratio'])}, {pv(on['p'])}).",
 f"Shading, central {b3}%, {b2}% and {b1}% of permutations; small dots, single measures, dark when P < 0.05.",
 f"(c) One frame, Getafe defending against {SEL.opp} in {case['seasons'][0]}, visible area shaded; {NUM[goal_side]} defenders are goal side of the ringed ball carrier, the nearest {SEL.dnd:.1f} yd away.",
 "Blue and red in (a) show what share of players is seen where; elsewhere dark blue marks the coach and claret the club.",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); print("caption words per sentence", [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION], "total", n_words)
assert n_words <= 200, n_words
cap = OUT / "fig4_shape_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
