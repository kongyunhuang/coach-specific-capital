"""
figS1_nine_coaches.py, Figure S1 of the paper, the nine coaches shown one by one and family by family, plus its caption file
============================
Small multiples, three by three, 180 mm wide and about 187 mm high. Figure 3 gives the pooled result of the nine coaches and
the gradient across the four families; this figure spreads the nine out coach by coach and family by family.
Each coach has a small panel. Above it, as in Figure 3b, are pitch icons of his two teams (real pressing surfaces at 60%
opacity, used only as icons), his name and his two clubs. Inside, each of the four families is a row, and all nine panels
share one horizontal scale (family means after standardizing within league season; 0 is the league average, marked by a
thin gray vertical line), drawn only under the bottom row. Each row line splits the two clubs into an upper lane (first
club) and a lower lane (second club).
  navy dot            the coach's value at that club
  thick navy line     joins his values at the two clubs; it is the reading, and the shorter (closer to vertical) it is,
                      the more alike his two teams are on that family
  long claret tick    mean of the club's other coaches in the window (tenures of at least 15 matches), the value in
                      results/case_profiles.json
  short claret tick   each of those other coaches (1 to 3 per club)
  thin claret line    joins the coach's dot to the other coaches' mean in the same lane; the longer it is, the more he
                      differs from the club's other coaches
The order is that of Figure 3b (the 33-measure difference minus the mean after swapping coaches, with the coach whose style
travels most first). Family names appear only in the left column, and the cell at the right end of the first row carries
two direct labels (same coach, another coach) and names the club of each lane, instead of a legend. The footer shares the
baseline of the axis name, with the attack direction on the left and the color bar of the icons on the right.
Drawing (font sizes, line widths, spacing, semantic colors, dots, icons, rulers, color bar) comes entirely from
figstyle_p; this script only loads, checks, lays out and writes the caption, as plain English text in one paragraph. It writes
no result file.
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the club line under each name is split into one line per club in all nine panels when it does not fit right of the
icons, the gap from the icons to the text narrows when the longest name does not fit, the name and club lines are centered on
the icon center line and the first row line moves down with them, the family names of the left column are centered again
between the marks of the rows above and below, and the club of the lower lane in the labeled cell keeps at least 0.7 mm
below its row line. At FIG_TEXT_SCALE=1 none of this is triggered.

Input   shipped in results/
          case_profiles.json (the nine coaches on the four families and the means of the clubs' other coaches; every
          value drawn is checked against it)
          inference_addenda.json (the 33-measure difference of each coach, used to check the order)
          pressing_surface_similarity.json (the tenures used for the icons, joined to the spells table through
          pressing_surfaces.tenure_labels)
          reliability_results.csv (selects the 33 measures)
        licensed, not shipped
          data/panel.parquet, data/spells.parquet (values of each other coach, algorithm as in case_profiles.py)
          the pressure cache read by pressing_surfaces.load_pressures, which rebuilds it from the StatsBomb event files
          under SSAC_EVENTS_DIR when it is missing
        code
          figstyle_p.py (style), style_taxonomy.py (family assignment), pressing_surfaces.py (pressing surfaces, tenure labels)
Output  figures/figS1_nine_coaches.png (300 dpi), figures/figS1_nine_coaches.pdf, figures/figS1_nine_coaches_caption.txt

Usage
  python code/figS1_nine_coaches.py
  python code/figS1_nine_coaches.py --out <dir>                    writes the PNG, PDF and caption to another directory
  FIG_TEXT_SCALE=1 python code/figS1_nine_coaches.py               draw at the base text size

Last modified 2026-11-27
"""
import json, re, sys
sys.dont_write_bytecode = True                                       # do not add files to code/__pycache__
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
# 1. Loading (family means and the club's other coaches as in case_profiles.py, order as in Figure 3; display names are only abbreviated, values are unchanged)
# ====================================================================
CLUB_SHORT = {"AFC Bournemouth": "Bournemouth", "West Ham United": "West Ham", "Wolverhampton Wanderers": "Wolves", "Rayo Vallecano": "Rayo"}
COACH_SHORT = {"David Moyes": "Moyes", "Quique Sánchez Flores": "Sánchez Flores", "Graham Potter": "Potter", "Andoni Iraola": "Iraola", "Julen Lopetegui": "Lopetegui",
               "Jagoba Arrasate": "Arrasate", "Diego Martínez Penas": "Diego Martínez", "García Pimienta": "García Pimienta", "Gary O'Neil": "O'Neil"}
FAMS = ["CONCEDED", "OUT", "POSS", "PROG"]                           # same order as Figure 3c, the first two families without the ball, the last two with it
FAM_EN = {"CONCEDED": "Restricting the opponent", "OUT": "Pressing", "POSS": "Build-up", "PROG": "Chance creation"}
NMIN = 15

cp = json.load(open(RES / "case_profiles.json")); FLIP = set(cp["flipped"]); prof = cp["coaches"]
rel = pd.read_csv(RES / "reliability_results.csv"); M = rel[rel.r_SB > 0.4].metric.tolist(); assert len(M) == 33
FM = {f: [m for m in M if FAMILY[m] == f] for f in FAMS}
panel = pd.read_parquet(DATA / "panel.parquet"); spells = pd.read_parquet(DATA / "spells.parquet")
pan0 = panel.copy()                                                  # unchanged panel for the surfaces
panel["pass_completion"] = panel["team_match_successful_passes"] / panel["team_match_passes"]
df = panel.dropna(subset=["spell_id"]).copy()
for c in M:
    g = df.groupby("league_season")[c]; df["z_" + c] = (df[c] - g.transform("mean")) / g.transform("std")
sv = df.groupby("spell_id")[["z_" + c for c in M]].mean(); sv.columns = M
svs = sv.copy()
for c in FLIP: svs[c] = -svs[c]                                      # oriented so that larger means more (restricting, pressing, possession, progression)
fam_of = lambda sid: {f: float(svs.loc[sid, FM[f]].mean()) for f in FAMS}
big = spells[spells.n_matches >= NMIN].sort_values("first_date")
rows = []
for cid, g in big.groupby("coach_id"):
    g = g.sort_values("first_date").reset_index(drop=True)
    for i in range(len(g) - 1):
        a, b = g.iloc[i], g.iloc[i + 1]
        if a.club_id == b.club_id: continue
        oth = [big[(big.club_id == club) & (big.coach_id != cid)].spell_id.tolist() for club in (a.club_id, b.club_id)]
        A, B = sv.loc[a.spell_id].to_numpy(), sv.loc[b.spell_id].to_numpy()
        alts = [float(np.abs(sv.loc[s].to_numpy() - keep).mean()) for ss, keep in zip(oth, (B, A)) for s in ss]      # the swap values of Figure 3b, used only for ordering
        rows.append(dict(raw=a.coach_name, coach=COACH_SHORT[a.coach_name], club_a=a.club_name, club_b=b.club_name, n_a=int(a.n_matches), n_b=int(b.n_matches),
                         clubs=", ".join(CLUB_SHORT.get(n, n) for n in (a.club_name, b.club_name)), spell_a=a.spell_id, spell_b=b.spell_id,
                         va=fam_of(a.spell_id), vb=fam_of(b.spell_id), oa=[fam_of(s) for s in oth[0]], ob=[fam_of(s) for s in oth[1]],
                         obs=float(np.abs(A - B).mean()), swap=float(np.mean(alts)), n_alts=len(alts)))
rows.sort(key=lambda r: r["obs"] - r["swap"])                        # same order as Figure 3b, the coach whose style travels most first

surf_json = json.load(open(RES / "pressing_surface_similarity.json")); movers = {m["coach"]: m for m in surf_json["movers"]}
LBL = PF.tenure_labels(spells)                                       # tenure labels of the results file, by spell_id
P, _ = PF.load_pressures(pan0); raw_dev, _, _, _ = PF.build_surfaces(pan0, P)
DEV = {sid: PF.smooth(raw_dev[sid]) for r in rows for sid in (r["spell_a"], r["spell_b"])}

# ====================================================================
# 2. Check against the result files (every value on the figure is recomputed here)
# ====================================================================
ranks = {r["coach"]: r for r in json.load(open(RES / "inference_addenda.json"))["coach_ranks"]}
assert len(rows) == 9 and {r["raw"] for r in rows} == set(prof) == set(ranks) == set(movers)
n_checked = 0
for r in rows:
    j = prof[r["raw"]]
    assert (j["clubA"], j["clubB"], j["nA"], j["nB"]) == (r["club_a"], r["club_b"], r["n_a"], r["n_b"]), r["raw"]
    assert (j["n_other_coaches_A"], j["n_other_coaches_B"]) == (len(r["oa"]), len(r["ob"])), r["raw"]
    assert abs(r["obs"] - ranks[r["raw"]]["obs"]) < 1e-9 and r["n_alts"] == ranks[r["raw"]]["n_alts"], r["raw"]
    assert (LBL[r["spell_a"]], LBL[r["spell_b"]]) == (movers[r["raw"]]["old_spell"], movers[r["raw"]]["new_spell"]), r["raw"]      # the spells of the icons are the spells of the family means
    r["ma"] = {f: float(np.mean([o[f] for o in r["oa"]])) for f in FAMS}; r["mb"] = {f: float(np.mean([o[f] for o in r["ob"]])) for f in FAMS}
    for f in FAMS:
        jf = j["families"][f]; assert jf["n_dims"] == len(FM[f]) and jf["off_ball"] == (f in OFF_BALL)
        for mine, theirs in ((r["va"][f], jf["coach_A"]), (r["vb"][f], jf["coach_B"]), (r["ma"][f], jf["clubA_others"]), (r["mb"][f], jf["clubB_others"])):
            assert abs(mine - theirs) < 1e-9, (r["raw"], f, mine, theirs); n_checked += 1
print(f"values on the figure, recomputed against results/case_profiles.json  {n_checked} of {9 * 4 * 4} MATCH")
for r in rows:
    # in each family, the gap between the coach's own two teams against his gap to the mean of the club's other coaches (averaged over the two clubs)
    r["d_self"] = {f: abs(r["va"][f] - r["vb"][f]) for f in FAMS}; r["d_club"] = {f: (abs(r["va"][f] - r["ma"][f]) + abs(r["vb"][f] - r["mb"][f])) / 2 for f in FAMS}
    r["closer"] = [f for f in FAMS if r["d_self"][f] < r["d_club"][f]]
    off = [f for f in FAMS if f in OFF_BALL]
    r["clear"] = all(r["d_club"][f] >= 2 * r["d_self"][f] for f in off); r["reverse"] = all(r["d_self"][f] > r["d_club"][f] for f in off)      # clear on both families without the ball, or reversed on both
    print(f"  {r['coach']:<16s} {r['clubs']:<22s} others {len(r['oa'])} and {len(r['ob'])}  own two teams closer in {len(r['closer'])} of 4 families  "
          + "  ".join(f"{f} {r['d_self'][f]:.2f} vs {r['d_club'][f]:.2f}" for f in FAMS) + ("  CLEAR without the ball" if r["clear"] else "  REVERSED without the ball" if r["reverse"] else ""))

# ====================================================================
# 3. Layout in mm. Three equal columns, fp.PANEL_GAP between columns and between panel rows, one horizontal scale for all nine panels
# ====================================================================
fp.setup()
PX = 300 / 25.4; snap = lambda v: round(v * PX) / PX                 # panel pitch rounded to 300 dpi pixels, so that the icons and thin lines of all nine panels fall on the same pixel phase
W = 180.0; ML = fp.MARGIN; G = fp.PANEL_GAP; PITCH_X = snap((W - 2 * ML + G) / 3); PW = PITCH_X - G; DY = 10.0      # row step 1 mm more than fp.ROW, leaving room for the family names written between rows in the left column
IW = 11.1; IH = IW * 80 / 120; IDX = snap(IW + 1.3)                  # icon width and height, as in Figure 3b; the step between the two icons is also rounded to pixels
V0, V1 = -0.75, 0.55                                                 # values at the two ends of the horizontal scale
LANE, TICK, TICK_MEAN = 1.45, 1.9, 2.7                               # distance of the dots from the row line (the upper lane is the first club, the lower the second), lengths of the short and long ticks
KEY_PANEL = 2                                                        # the cell with the direct labels, at the right end of the first row (in the left column this place holds the family names)
HEAD = IH / 2 + 10.15                                                # from the icon center line to the first row line
# Room made for enlarged text (none of it is triggered at the base text size, where the layout is unchanged). The widths of the names and of the club line are first measured on a scratch canvas.
# When the club line does not fit right of the icons, all nine panels split it into one line per club; when the longest name does not fit, the gap from the icons to the text narrows;
# the name and the two club lines, three lines in all, are centered on the icon center line, and the first row line moves down to leave GAP_HF between them and the first family name of the left column
PT = 25.4 / 72; CAP, DESC = 0.716, 0.21                              # points to mm, cap height and descender of Arial (in units of the font size)
_mf, _mc = fp.fig_mm(W, 20.0)
def _w(s, f): t_ = f(_mc, 0, 10, s); w_ = fp.text_w(t_); t_.remove(); return w_
NAME_W, CLUB_W = max(_w(r["coach"], fp.name) for r in rows), max(_w(r["clubs"], fp.small) for r in rows)
fp.fs.plt.close(_mf)                                                 # the scratch canvas only measures text widths and is not part of the figure
XN_GAP = 3.2 if IDX + IW + 3.2 + NAME_W <= PW + 0.3 else PW + 0.3 - IDX - IW - NAME_W         # right edge of the icons to the left edge of the name
CLUB_SPLIT = IDX + IW + XN_GAP + CLUB_W > PW + 0.3
FAM_UP = 4.25 - (CAP - DESC) / 2 * (fp.FS_NAME - 8) * PT             # how far the family-name baseline sits above the row line; larger text moves it down a little, still centered between the marks of the rows above and below
if CLUB_SPLIT:
    LS1 = (DESC * fp.FS_NAME + CAP * fp.FS_TICK) * PT + 0.45; LS2 = (DESC + CAP) * fp.FS_TICK * PT + 0.45      # line spacing from the name to the first club and from the first club to the second
    Y_NAME = -(CAP * fp.FS_NAME * PT + LS1 + LS2) / 2 + CAP * fp.FS_NAME * PT; Y_CLUBS = (Y_NAME + LS1, Y_NAME + LS1 + LS2)   # relative to the icon center line
    GAP_HF = 3.2                                                     # from the baseline of the second club to the cap top of the first family name in the left column
    HEAD = max(HEAD, Y_CLUBS[1] + GAP_HF + CAP * fp.FS_NAME * PT + FAM_UP)
else:
    Y_NAME, Y_CLUBS = -0.7, (2.75,)
BODY = 3 * DY + TICK_MEAN                                            # from the first row line to the bottom of the panel content
PITCH_Y = snap(IH / 2 + HEAD + BODY + G)                             # vertical pitch of the panels
YAX = ML + IH / 2 + HEAD + BODY + 2 * PITCH_Y + 3.2                  # the shared axis row
H = snap(YAX + 12.4)
fig, cv = fp.fig_mm(W, H)
allv = [v for r in rows for f in FAMS for v in [r["va"][f], r["vb"][f]] + [o[f] for o in r["oa"] + r["ob"]]]; assert V0 + 0.05 < min(allv) and max(allv) < V1 - 0.05
drawn = []                                                           # marks as drawn; before saving, their coordinates are converted back to values and checked again

for i, r in enumerate(rows):
    row_, col = divmod(i, 3); x0 = ML + col * PITCH_X; x1 = x0 + PW; yh = ML + IH / 2 + row_ * PITCH_Y; y1 = yh + HEAD
    sx = lambda v, x0=x0, x1=x1: x0 + (np.asarray(v, float) - V0) / (V1 - V0) * (x1 - x0)
    # above the panel, two icons, the name and the clubs, laid out as in Figure 3b
    for x, sid in zip((x0, x0 + IDX), (r["spell_a"], r["spell_b"])): fp.icon(cv, x, yh - IH / 2, DEV[sid], IW)
    xn = x0 + IDX + IW + XN_GAP; t = fp.name(cv, xn, yh + Y_NAME, r["coach"]); assert xn + fp.text_w(t) <= x1 + 0.3, r["coach"]
    for lab, dy in zip([r["clubs"]] if not CLUB_SPLIT else [s + ("," if j == 0 else "") for j, s in enumerate(r["clubs"].split(", "))], Y_CLUBS):     # one or two lines of clubs under the name, none past the right edge of the panel
        t = fp.small(cv, xn, yh + dy, lab); assert xn + fp.text_w(t) <= x1 + 0.3, r["coach"]
    fp.line(cv, [float(sx(0))] * 2, [y1 - TICK_MEAN, y1 + 3 * DY + TICK_MEAN], color=fp.LGREY, lw=fp.LW_HAIR, z=1)                      # league average
    for k, f in enumerate(FAMS):
        y = y1 + k * DY
        fp.line(cv, [x0, x1], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1)                                                 # row line
        if col == 0: fp.name(cv, x0, y - FAM_UP, FAM_EN[f])
        xa, xb = float(sx(r["va"][f])), float(sx(r["vb"][f]))
        for vals, mean, s, xc in ((r["oa"], r["ma"][f], -1, xa), (r["ob"], r["mb"][f], 1, xb)):                           # the club's other coaches, a short tick for each and a long tick for their mean
            for o in vals: fp.line(cv, [float(sx(o[f]))] * 2, [y, y + s * TICK], color=fp.CLUB_MID, lw=fp.LW_FINE + 0.15, z=4)
            drawn.append((r["raw"], f, "clubA_others" if s < 0 else "clubB_others", fp.line(cv, [float(sx(mean))] * 2, [y, y + s * TICK_MEAN], color=fp.CLUB, lw=fp.LW_KEY, z=5)[0], x0, x1))
            fp.line(cv, [xc, float(sx(mean))], [y + s * LANE] * 2, color=fp.CLUB_MID, lw=fp.LW_FINE, z=3.5)                    # from the coach's value at this club to the other coaches' mean
        fp.line(cv, [xa, xb], [y - LANE, y + LANE], color=fp.COACH, lw=fp.LW_KEY, z=6, cap="round")                       # the reading, between the coach's two teams
        drawn.append((r["raw"], f, "coach_A", fp.dot(cv, xa, y - LANE, size=4.8)[0], x0, x1)); drawn.append((r["raw"], f, "coach_B", fp.dot(cv, xb, y + LANE, size=4.8)[0], x0, x1))
    if i == KEY_PANEL:                                               # two direct labels instead of a legend, and the club of each lane
        y = y1; xs_ = float(sx((r["va"][FAMS[0]] + r["vb"][FAMS[0]]) / 2)); xo_ = float(sx((r["ma"][FAMS[0]] + r["mb"][FAMS[0]]) / 2))
        ta = fp.note(cv, xs_, y - TICK_MEAN - 1.2, "same coach", ha="center"); tb = fp.note(cv, xo_, y - TICK_MEAN - 1.2, "another coach", ha="center")
        assert abs(xo_ - xs_) > (fp.text_w(ta) + fp.text_w(tb)) / 2 + 2.0 and xo_ + fp.text_w(tb) / 2 <= x1
        xr = float(sx(max([r["va"][FAMS[0]], r["vb"][FAMS[0]]] + [o[FAMS[0]] for o in r["oa"] + r["ob"]]))) + 1.6            # the club of each lane, written to the right of every mark in this row
        for lab, yb in zip(r["clubs"].split(", "), (y - 0.65, y + max(2.35, 0.7 + CAP * fp.FS_NOTE * PT))): t = fp.note(cv, xr, yb, lab); assert xr + fp.text_w(t) <= x1      # the cap top of the lower lane's club stays at least 0.7 mm below the row line (still 2.35 at the base text size)
    if row_ == 2:
        t = fp.ruler(cv, sx, V0, V1, YAX, (-0.5, 0.0, 0.5), "Relative to league average (s.d.)", minor=(-0.25, 0.25))
        if col != 1: t.remove()

YF = YAX + 9.7                                                       # footer on the axis name baseline, attack direction on the left, color bar of the icons on the right
t = fp.note(cv, ML, YF, "attack"); xa = ML + fp.text_w(t) + 1.6
cv.annotate("", xy=(xa + 5.6, YF - 0.75), xytext=(xa, YF - 0.75), arrowprops=dict(arrowstyle="-|>", color=fp.GREY, lw=fp.LW_FINE, mutation_scale=4.5, shrinkA=0, shrinkB=0))
fp.colorbar(cv, ML + 2 * PITCH_X + PW, YF, "fewer pressures", "more")

for raw, f, key, h, xl, xr_ in drawn:                                 # x coordinates of the marks converted back to values and compared one by one with the result file
    v = V0 + (float(np.atleast_1d(h.get_xdata())[0]) - xl) / (xr_ - xl) * (V1 - V0); assert abs(v - prof[raw]["families"][f][key]) < 1e-9, (raw, f, key, v)
print(f"marks as drawn, positions converted back to values  {len(drawn)} of {9 * 4 * 4} MATCH")
print("font sizes used  " + str(sorted({round(t.get_fontsize(), 1) for t in cv.texts if t.get_text().strip()})))
fp.save(fig, OUT / "figS1_nine_coaches")

# ====================================================================
# 4. Caption (the coaches named follow from the checks above, numbers come from the result files)
# ====================================================================
clear = [r["coach"] for r in rows if r["clear"]]; rev = [r["coach"] for r in rows if r["reverse"]]; assert len(clear) == 2 and len(rev) == 2, (clear, rev)
n_fam = [len(FM[f]) for f in FAMS]; n_oth = sorted({len(o) for r in rows for o in (r["oa"], r["ob"])}); assert [FAM_EN[f] for f in FAMS[:2]] == ["Restricting the opponent", "Pressing"]
assert all(f in OFF_BALL for f in FAMS[:2]) and not any(f in OFF_BALL for f in FAMS[2:])
fam_n_en = ", ".join(str(n) for n in n_fam[:-1]) + f" and {n_fam[-1]}"
CAPTION = [
 f"<b>Figure S1.</b> How much style travels differs by coach, clearest without the ball for {clear[0]} and {clear[1]}, reversed for {rev[0]} and {rev[1]}.",
 f"Panels, nine coaches who led two clubs for at least {NMIN} matches each, ordered by similarity of their two teams relative to coach swaps.",
 f"Rows, four style families (means of {fam_n_en} measures in league-season s.d.; higher is more restricting, pressing, possession and progression), upper two without the ball.",
 f"Dots, the coach at his first club (above the line) and second (below); a shorter thick line between them means more similar teams.",
 f"Long ticks, mean of the same club's other coaches ({n_oth[0]} to {n_oth[-1]}, at least {NMIN} matches each); short ticks, each of them; thin lines join dot and mean.",
 f"Small pitches, pressing maps (red fewer, blue more than league average), only identify the teams; elsewhere dark blue marks the coach, claret the club.",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); assert 90 <= n_words <= 150, (n_words, [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION])
cap = OUT / "figS1_nine_coaches_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
