"""
figS2_shape_checks.py, Figure S2 of the paper, two further checks on shape, the first match and the card, plus its caption file
============================
Two panels side by side, 180 mm wide.
a, the first match, drawn like Figure 5c (hill_row of fig5_style_vs_points.py) on the 12 shape measures only. The two gray
  hills are teams that kept their coach, the upper one 1,000 placebo sets at random dates and the lower one 1,000 control
  sets matched on points over the five matches before the change, each with its mean written above; the navy dot is the
  pooled shift of the 21 changes, the reading segment runs to the control mean, and a thin gray vertical line is the
  ceiling that noise allows. Axis and axis name as in Figure 5c.
b, the card on the two shape families, drawn like Figure 6c (panel c of fig6_card_accuracy.py). The claret hill and the
  fine ticks below it are the errors of the 1,854 ways of giving the appointments another coach's record, the light navy
  dot is the card's error (one step lighter because it is not beyond 0.05), and three ink ticks named through thin elbow
  lines are shrinking by half, keeping the predecessor and copying the last team. Axis as in Figure 6c. The baseline of b
  lines up with the first row of a, and the two panels share one axis row.
Drawing comes entirely from figstyle_p. The script only reads result files and writes no result file; the caption is
written as plain English text in one paragraph.
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text both row names of a are broken into two lines at the comma when they crowd a number, the observed number under the dot
in a moves a little up toward the dot and may move further aside, and the spacing between the note and the number in b and
between the names of the three ticks grows with the text; the canvas keeps its height. At FIG_TEXT_SCALE=1 none of this is
triggered.

Input   shipped in results/
          shape_360.json, shape_360_nulls.npz (the two first-match null sets and the ceiling, the card's mismatches and
          the errors of the three methods)
        licensed, not shipped
          none
        code
          figstyle_p.py (style)
Output  figures/figS2_shape_checks.png (300 dpi), figures/figS2_shape_checks.pdf, figures/figS2_shape_checks_caption.txt

Usage
  python code/figS2_shape_checks.py
  python code/figS2_shape_checks.py --out <dir>                    writes the PNG, PDF and caption to another directory
  FIG_TEXT_SCALE=1 python code/figS2_shape_checks.py               draw at the base text size

Last modified 2026-11-27
"""
import json, re, sys
sys.dont_write_bytecode = True                                       # do not add files to code/__pycache__
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp

RES = ROOT / "results"
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = Path(arg("--out", ROOT / "figures"))

# ====================================================================
# 1. Loading
# ====================================================================
J = json.load(open(RES / "shape_360.json")); Z = np.load(RES / "shape_360_nulls.npz")
pg = lambda null, o: float((np.sum(null >= o) + 1) / (len(null) + 1))
sh = dict(obs=float(Z["firstmatch_shape_obs"]), ceil=float(Z["firstmatch_shape_ceiling"]), placebo=Z["firstmatch_shape_placebo_null"].astype(float), matched=Z["firstmatch_shape_matched_null"].astype(float))
sh["p_placebo"], sh["p_matched"] = pg(sh["placebo"], sh["obs"]), pg(sh["matched"], sh["obs"])
CARD = dict(err=Z["card_shape_derangement_err"].astype(float), obs=float(Z["card_shape_obs"]), keep=float(Z["card_shape_keep"]), imp=float(Z["card_shape_import"]), shrink=float(Z["card_shape_shrink"]))
CARD["n_le"] = int((CARD["err"] <= CARD["obs"]).sum()); CARD["n"] = len(CARD["err"])

# ====================================================================
# 2. Check against the result files (every number in the figure and the caption is recomputed here)
# ====================================================================
jf, cS = J["first_match"]["shape"], J["supplement"]["first_match_ceiling"]["shape"]
assert sh["obs"] == jf["jump"] == cS["jump"] and sh["ceil"] == cS["ceiling"] and jf["n_events"] == 21 and jf["n_dims"] == 12
assert len(sh["placebo"]) == jf["placebo"]["n_draws"] == 1000 and len(sh["matched"]) == jf["matched_pre5_points"]["n_rep"] == 1000
assert abs(sh["placebo"].mean() - jf["placebo"]["null_mean"]) < 1e-12 and sh["p_placebo"] == jf["placebo"]["p_greater"]
assert abs(sh["matched"].mean() - jf["matched_pre5_points"]["null_mean"]) < 1e-12 and sh["p_matched"] == jf["matched_pre5_points"]["p_greater"]
jc = J["card"]["shape_families"]
assert CARD["obs"] == jc["equal_blend"] and CARD["keep"] == jc["keep"] and CARD["imp"] == jc["import_coach"] and CARD["shrink"] == jc["shrink_half"]
assert CARD["n"] == 1854 and CARD["n_le"] == jc["n_placebo_le_real"] == 262 and abs(CARD["err"].mean() - jc["placebo_mean"]) < 1e-12 and len(J["card"]["appointments"]) == 7
assert len(J["card"]["families_used"]) == 2
print("numbers on the figure, recomputed against the result files")
print(f"  a  jump {sh['obs']:.4f}  placebo mean {sh['placebo'].mean():.4f} p {sh['p_placebo']:.4f}  matched mean {sh['matched'].mean():.4f} p {sh['p_matched']:.4f}  ceiling {sh['ceil']:.4f}  MATCH")
print(f"  b  card {CARD['obs']:.4f}  predecessor {CARD['keep']:.4f}  last team {CARD['imp']:.4f}  halfway {CARD['shrink']:.4f}  derangements {CARD['n_le']} of {CARD['n']} at or below, mean {CARD['err'].mean():.4f}  MATCH")

# ====================================================================
# 3. Layout in mm. Two panels side by side, the left from page margin ML, the right from XR, panel titles shifted right by LETTER_DX
# ====================================================================
fp.setup()
W, ML = 180.0, fp.MARGIN; XR = ML + (W - 2 * ML + fp.PANEL_GAP) / 2; XL_END = XR - fp.PANEL_GAP      # two panels of equal width
YH = 6.8; YC = YH + fp.TITLE_GAP - 0.8

# -------------------- a, the first match (drawn like Figure 5c) --------------------
KEPT_FILL = [fp.tint(fp.GREY, a) for a in (0.12, 0.27, 0.46)]        # the three gray layers for teams that kept their coach, as in Figure 5
def mountain_kept(cv, xmap, values, y, k):
    """Gray hill, drawn exactly with fp.mountain, only the layer colors are switched to light steps of gray for the call and switched back afterwards (as in Figure 5)"""
    keep = fp.BAND_FILL, fp.MOUNT_EDGE; fp.BAND_FILL, fp.MOUNT_EDGE = KEPT_FILL, fp.GREY
    try: fp.mountain(cv, xmap, values, y, k)
    finally: fp.BAND_FILL, fp.MOUNT_EDGE = keep
C0, C1 = -1.1, 1.45; xc = lambda v: ML + (np.asarray(v, float) - C0) / (C1 - C0) * (XL_END - ML)     # axis range and ticks as in Figure 5c
assert C0 < min(sh["placebo"].min(), sh["matched"].min()) and max(sh["placebo"].max(), sh["matched"].max()) < C1   # all draws fall inside the axis, no clipping needed
HM = 5.6; kd = HM / max(fp.peak(sh["placebo"]), fp.peak(sh["matched"])); RB = 13.4                 # the two hills have equal areas and the taller is HM mm; from the top of a row to its baseline
H = YC + RB + 3.0 + RB + 3.6 + 12.4
fig, cv = fp.fig_mm(W, H)
fp.panel_label(cv, ML, YH, "a", "The first match")
xce = float(xc(sh["ceil"]))                                                 # position of the ceiling, which the number under the observed value must not overlap
ROW_LAB, ROW_NUM = [], []                                                   # the row names of the two rows and the three numbers of a, checked for crowding once both rows are drawn
def hill_row(yt, label, null, obs, write_obs):
    yb = yt + RB; xm, xo = float(xc(null.mean())), float(xc(obs))
    ROW_LAB.append(fp.name(cv, ML, yt + 2.8, label)); fp.line(cv, [ML, XL_END], [yb, yb], color=fp.LGREY, lw=fp.LW_HAIR, z=1); mountain_kept(cv, xc, null, yb, kd)
    fp.line(cv, [xm] * 2, [yb, yb + 1.9], color=fp.GREY, lw=fp.LW_MARK, z=5); fp.reading(cv, xo, xm, yb, color=fp.COACH, size=6.2)
    ROW_NUM.append(fp.num(cv, xm, yb - fp.peak(null) * kd - 1.7, fp.fmt(float(null.mean()), 2, plus=True), ha="center"))
    if write_obs:                                                            # the number goes right under the dot and moves left when needed to keep 0.8 mm clear of the ceiling line
        t = fp.num(cv, xo, yb + 5.4 - 1.7 * (fp.fs.TEXT_SCALE - 1), fp.fmt(obs, 2, plus=True), ha="center"); w = fp.text_w(t); ROW_NUM.append(t)      # with enlarged text the number moves a little up toward the dot, away from the number on the hill of the next row (unchanged at the base text size)
        t.set_x(min(xo, xce - 0.8 - w / 2)); assert abs(t.get_position()[0] - xo) < 1.0 * fp.fs.TEXT_SCALE, "moved too far, the number is too far from the dot"      # the distance it may move aside grows with the text (still 1 mm at the base text size)"
    return yb
yb1 = hill_row(YC, "Kept coach, any form", sh["placebo"], sh["obs"], True)
yb2 = hill_row(yb1 + 3.0, "Kept coach, equally poor form", sh["matched"], sh["obs"], False)
def box(t):
    """Bounding box of a text in mm, (left, top, right, bottom), y downwards"""
    b = t.get_window_extent(fig.canvas.get_renderer()); f = fig.dpi / 25.4
    return b.x0 / f, H - b.y1 / f, b.x1 / f, H - b.y0 / f
crowd = lambda p, q, pad: p[0] - pad < q[2] and q[0] - pad < p[2] and p[1] - pad < q[3] and q[1] - pad < p[3]      # the two boxes intersect after widening each by pad mm on all sides
if any(crowd(box(a_), box(b_), 0.8) for a_ in ROW_LAB for b_ in ROW_NUM):  # with enlarged text a row name reaches next to the mean of a hill or the observed number, so both row names are broken into two lines at the comma (not triggered at the base text size)
    for t in list(ROW_LAB):
        first, rest = t.get_text().split(", ", 1); t.set_text(first + ","); x_, y_ = t.get_position()
        ROW_LAB.append(fp.name(cv, x_, y_ + 1.2 * fp.FS_NAME * 25.4 / 72, rest))      # the second line is 1.2 times the font size lower
    assert not any(crowd(box(a_), box(b_), 0.8) for a_ in ROW_LAB for b_ in ROW_NUM), "after the line break a row name still crowds a number"
fp.line(cv, [xce, xce], [yb1 - HM - 0.6, yb2 + 1.2], color=fp.GREY, lw=fp.LW_FINE, z=4)      # ceiling, one thin gray vertical line
fp.note(cv, xce, yb1 - HM - 1.6, "ceiling", ha="center")
YAX = yb2 + 3.6
fp.ruler(cv, xc, C0, C1, YAX, (-1.0, 0.0, 1.0), "Shift toward the new coach's style", minor=(-0.5, 0.5), nd=0)

# -------------------- b, the card (drawn like Figure 6c) --------------------
E0, E1 = 0.08, 0.28; ex = lambda v: XR + (np.asarray(v) - E0) / (E1 - E0) * (W - ML - XR)            # axis range and ticks as in Figure 6c
HC = 5.6; YPC = yb1                                                        # peak height of the hill (as in Figure 6c); baseline aligned with the first row of a
fp.panel_label(cv, XR, YH, "b", "The card")
fp.line(cv, [XR, W - ML], [YPC] * 2, color=fp.LGREY, lw=fp.LW_HAIR, z=1); fp.mountain(cv, ex, CARD["err"], YPC, HC / fp.peak(CARD["err"]))
cv.vlines(ex(CARD["err"]), YPC + 0.7, YPC + 1.8, color=fp.MOUNT_EDGE, lw=fp.LW_HAIR, alpha=0.22, zorder=2)      # one fine line for each of the 1,854 mismatches
xo, xm = float(ex(CARD["obs"])), float(ex(CARD["err"].mean())); fp.reading(cv, xo, xm, YPC, color=fp.COACH_SOFT, size=6.2)
fp.note(cv, xm, YPC - HC - 5.4 - 3.7 * (fp.fs.TEXT_SCALE - 1), "another coach's record", ha="center"); fp.num(cv, xm, YPC - HC - 1.7, fp.fmt(float(CARD["err"].mean()), 3), ha="center")
fp.note(cv, xo - 1.6, YPC + 4.8, "forecast", ha="right"); fp.num(cv, xo - 1.6, YPC + 8.1 + 3.3 * (fp.fs.TEXT_SCALE - 1), fp.fmt(CARD["obs"], 3), ha="right")   # the dot sits on the left slope of the hill, so its name goes below left of it (the hill is above); the spacing of note and number and of name and number grows with the text (unchanged at the base text size)
YL = [YPC + 6.2, YPC + 9.0 + 2.8 * (fp.fs.TEXT_SCALE - 1), YPC + 11.8 + 5.6 * (fp.fs.TEXT_SCALE - 1)]      # the names of the three ticks on three lines, clear of each other and of the dot; their spacing grows with the text (2.8 at the base text size)
assert YL[-1] + 4.6 <= YAX, "the three name lines would overlap the axis"
for v, nm, yl, side in ((CARD["keep"], "keep predecessor", YL[0], 1), (CARD["imp"], "copy last team", YL[1], -1), (CARD["shrink"], "shrink by half", YL[2], 1)):
    x = float(ex(v)); fp.line(cv, [x, x], [YPC + 0.3, YPC + 2.9], color=fp.INK, lw=fp.LW_MARK, z=6); t = fp.callout(cv, x, YPC + 2.0, yl, nm, side=side)
    assert XR - 0.5 <= t.get_position()[0] - (fp.text_w(t) if side < 0 else 0) and t.get_position()[0] + (fp.text_w(t) if side > 0 else 0) <= W - ML + 0.5, nm
fp.ruler(cv, ex, E0, E1, YAX, (0.10, 0.15, 0.20, 0.25), "Forecast error (s.d.)", minor=(0.125, 0.175, 0.225), nd=2)
assert YAX + 9.7 + 0.8 <= H, (YAX, H)

drawn = [t.get_text() for t in cv.texts if t.get_gid() == "stat"]
print("numbers as drawn  " + "  ".join(drawn))
for v in (fp.fmt(sh["obs"], 2, plus=True), fp.fmt(sh["placebo"].mean(), 2, plus=True), fp.fmt(sh["matched"].mean(), 2, plus=True), fp.fmt(CARD["obs"], 3), fp.fmt(CARD["err"].mean(), 3)): assert v in drawn, v
print("font sizes used  " + str(sorted({round(t.get_fontsize(), 1) for t in cv.texts if t.get_text().strip()})))
fp.save(fig, OUT / "figS2_shape_checks")

# ====================================================================
# 4. Caption (all numbers come from the results read above)
# ====================================================================
def pv(p): return "P < 0.001" if p < 0.001 else f"P = {p:.3f}"
f2, f3, f2p = (lambda v: fp.fmt(v, 2)), (lambda v: fp.fmt(v, 3)), (lambda v: fp.fmt(float(v), 2, plus=True))
b3, b2, b1 = (int(round(v * 100)) for v in fp.BANDS[::-1])
CAPTION = [
 "<b>Figure S2.</b> On shape, the first-match shift stands against random dates but not against teams in equally poor form, and the card does not clearly gain from the coach's own record.",
 f"(a) Shift toward the new coach's style in the first match on the 12 shape measures, pooled over {jf['n_events']} mid-season changes ({f2p(sh['obs'])}), against {len(sh['placebo']):,} sets of pseudo-changes at random points in tenures without a change (mean {f2p(sh['placebo'].mean())}, one-sided {pv(sh['p_placebo'])}) and {len(sh['matched']):,} sets matched within 1 point over the previous five matches ({f2p(sh['matched'].mean())}, {pv(sh['p_matched'])}).",
 f"Hills shaded over the central {b3}%, {b2}% and {b1}%; gray line, the ceiling that match-to-match noise allows ({f2(sh['ceil'])}).",
 f"(b) Mean absolute forecast error (s.d.) of the half-and-half card on the two shape families across seven appointments, {f3(CARD['obs'])}, against all {CARD['n']:,} ways of giving every appointment another coach's record (hill, ticks; mean {f3(CARD['err'].mean())}; {CARD['n_le']} as good), keeping the predecessor ({f3(CARD['keep'])}), shrinking it halfway to the league average ({f3(CARD['shrink'])}) and copying the coach's last team ({f3(CARD['imp'])}).",
 "Gray marks teams that kept their coach and claret other coaches' records; dark blue marks the coach, light blue where the evidence is not clear.",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); print("caption words per sentence", [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION], "total", n_words)
assert n_words <= 200, n_words
cap = OUT / "figS2_shape_checks_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
