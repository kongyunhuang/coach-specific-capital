"""
fig1_heldout_cards.py, Figure 1 of the paper, the three held-out 2025/26 appointments on one chain of coach changes
============================
Two rows of pitches (Nottingham Forest, Tottenham Hotspur) above one panel with the rulers of three clubs side by side.
Panels a and b each show three equal pitches for one club. From left to right they are the club before the appointment
(labeled "at <club>, before", in the same form as "at <old club>" on the right pitch), the card's expectation and the
new coach's last team. All three are 2024/25 pressing surfaces minus the league average of that season, the expectation is
the mean of the left and right surfaces, and the two brackets below the pitches each carry a half (claret joins the club
before the appointment, navy the new coach's last team).
Panel c places the rulers of three clubs side by side, Forest (Postecoglou), West Ham (Nuno, 2 matches) and Tottenham
(Frank), with the four style family names written once at the far left. The first two moved as expected and Tottenham did
not; Nuno is the coach Postecoglou replaced, so the reader can follow the chain. The columns share one scale (SC mm per
s.d.) and one set of marks, and the scale bar is drawn once under the first column. Each column's extent includes the dots,
both end ticks and the pale gray error band, and the columns are spaced evenly from the row names to the right page margin.
Each ruler is a thin gray line. The claret tick at its left end is the club before the appointment, the navy tick at its
right end is the new coach's last team, and its length is the gap between them on that family (s.d.). The heavy ink tick in
the middle is the expectation, the short pale gray segment on the line is the error band, and the ink dot with a white edge
is where the team stood in the new coach's first matches; when a dot falls outside the end ticks, a finer dashed line in the
same gray extends the ruler to it. Right always points toward the new coach's last team.
Two rows of readings sit under the rulers. Share of the way is 0 for the club as it was, 0.5 for the card's expectation and
1 for the new coach's last team (it equals half of the share S along the card direction, written with two decimals and
followed by its percentile among teams that kept their coach); Points gives the points won in those matches.
Font sizes, line widths, spacing, colors, pitches, surfaces, brackets, color bar, dots and ticks all come from figstyle_p.
The script writes no result file, and the caption with units and color limits is in the paper.
Loading and the drawing of the two panel types and of a single ruler are functions (load_cards, add_surfaces, pitch_panel,
ruler_layout, ruler_cell, ruler_panel); fig6_card_accuracy.py (Figure 6) imports them, and nothing is drawn on import.
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the note after each pitch name moves to a line under the name and the pitches move down by that line, and the three
ruler columns of panel c are placed row by row (the first column clears each row name, the column heads clear the panel
title, and the reading of the last column stays inside the right page margin). At FIG_TEXT_SCALE=1 none of this is triggered.

Input   shipped in results/
          heldout_2025_26.json (primary.cards, predecessor, last-team, observed and equal-weight expected values on the four families)
          early_read_and_card_baselines.json (the three card_direction entries with sample held_out)
          heldout_points.json (points in the new coaches' first matches)
          hiring_cards.json (cards of the study window, used for the error band)
        licensed, not shipped
          data/panel.parquet, data/spells.parquet
          the pressure cache read by pressing_surfaces.load_pressures, which rebuilds it from the StatsBomb event files
          under SSAC_EVENTS_DIR when it is missing
        code
          figstyle_p.py (style), pressing_surfaces.py (pressing surfaces)
Output  figures/fig1_heldout_cards.png, figures/fig1_heldout_cards.pdf
        The environment variable SSAC_ROOT, when set, replaces the repository root as the folder holding code/, data/,
        results/ and figures/, so that the script can be run against another copy of the repository and its data.

Usage
  python code/fig1_heldout_cards.py
  python code/fig1_heldout_cards.py --out <dir>        writes the PNG and PDF to another directory
  FIG_TEXT_SCALE=1 python code/fig1_heldout_cards.py   draw at the base text size

Last modified 2026-11-27
"""
import json, os, re, sys
sys.dont_write_bytecode = True                                       # do not add files to code/__pycache__
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(os.environ.get("SSAC_ROOT") or Path(__file__).resolve().parents[1]); sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp
import pressing_surfaces as F
from matplotlib.patches import Rectangle
from matplotlib.text import Text
DATA, RES, FIG = ROOT / "data", ROOT / "results", ROOT / "figures"
arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
OUT = Path(arg("--out") or FIG)

# ---------- loading (display names are only abbreviated, values are unchanged) ----------
ORDER = ["CONCEDED", "OUT", "POSS", "PROG"]                        # row order as in Figure 3c
FAM_EN = {"CONCEDED": "Restricting the opponent", "OUT": "Pressing", "POSS": "Build-up", "PROG": "Chance creation"}
COACHES = ["Angelos Postecoglou", "Thomas Frank"]                  # pitches of panels a and b
RULER_COACHES = ["Angelos Postecoglou", "Nuno Herlander Simões Espírito Santo", "Thomas Frank"]      # the three columns of panel c, Forest, West Ham, Tottenham
FIRST = {"Angelos Postecoglou": "Ange Postecoglou", "Thomas Frank": "Thomas Frank", "Nuno Herlander Simões Espírito Santo": "Nuno Espírito Santo"}
PRED = {"Nuno Espírito Santo": "Nuno Espírito Santo", "Ange Postecoglou": "Ange Postecoglou", "Graham Potter": "Graham Potter"}
SHORT = {"Tottenham Hotspur": "Tottenham", "Nottingham Forest": "Forest", "Brentford": "Brentford", "West Ham United": "West Ham"}
SEASON = "2_317"                                                   # the pitches show the 2024/25 season only

def ordinal(n):
    """97 becomes 97th, 92 becomes 92nd"""
    n = int(n); return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

def load_cards(coaches):
    """Read the held-out cards, the readings along the card direction and the points, checking each item against the result files. Returns the list of cards and the error band (s.d.)"""
    ho = {c["coach"]: c for c in json.load(open(RES / "heldout_2025_26.json"))["primary"]["cards"]}
    cd = {c["coach"]: c for c in json.load(open(RES / "early_read_and_card_baselines.json"))["card_direction"] if c["sample"] == "held_out"}
    PTS = json.load(open(RES / "heldout_points.json"))
    hc = [c for c in json.load(open(RES / "hiring_cards.json"))["cards"] if c["predecessor"]]
    err = np.abs(np.array([[c["families"][f]["actual_first10"] - 0.5 * c["families"][f]["coach_prior"] - 0.5 * c["families"][f]["predecessor"] for f in ORDER] for c in hc]))
    band = float(np.percentile(err, 80)); assert abs(band - 0.153) < 0.001 and err.shape == (7, 4), (band, err.shape)      # the seven appointments and the plus or minus 0.15 given in the caption
    cards = []
    for coach in coaches:
        c, r = ho[coach], cd[coach]; k = c["n_new"]; assert r["n_new"] == k and PTS[coach]["matches"] == k and PTS[coach]["club"] == c["to_club"]
        rows = []
        for f in ORDER:
            q = c["families"][f]; exp = 0.5 * q["coach_prior"] + 0.5 * q["predecessor"]; assert abs(exp - q["pred_equal"]) < 1e-9
            sgn = 1.0 if q["coach_prior"] >= q["predecessor"] else -1.0                 # right points toward the new coach's last team on every ruler
            rows.append(dict(key=f, name=FAM_EN[f], club=q["predecessor"], coach=q["coach_prior"], exp=exp, act=q["actual"],
                             gap=sgn * (q["coach_prior"] - q["predecessor"]), moved=sgn * (q["actual"] - q["predecessor"])))
        S, pct = r["S"][str(k)], 100 * r["null_percentile"][str(k)]
        p = np.array([x["club"] for x in rows]); a = np.array([x["coach"] for x in rows]); y = np.array([x["act"] for x in rows]); dvec = 0.5 * (a - p)
        assert abs(float((y - p) @ dvec / (dvec @ dvec)) - S) < 1e-9 and abs(float((a - p) @ dvec / (dvec @ dvec)) - 2.0) < 1e-12     # the reading is recomputed from the four families; the last team sits exactly at 200%
        share = float((y - p) @ (a - p) / ((a - p) @ (a - p)))       # share of the way, club as it was 0, expectation 0.5, new coach's last team 1
        assert abs(share - S / 2) < 1e-9 and abs(float((0.5 * a + 0.5 * p - p) @ (a - p) / ((a - p) @ (a - p))) - 0.5) < 1e-12, (coach, share, S)
        cards.append(dict(raw=coach, coach=FIRST[coach], pred=PRED[c["predecessor"]], club=c["to_club"], last=c["from_club"], k=k, rows=rows,
                          S=S, share=share, pct=pct, arrived=pct >= 90, points=PTS[coach]["points"]))
    return cards, band, err.shape[0]

def add_surfaces(cards):
    """Pitch surfaces for the 2024/25 season, same algorithm as pressing_surfaces (only the panel is restricted to that season); the expected surface is the mean of the left and right ones, so its colors are paler.
    Adds z (three surfaces) to every card and returns the 99.5th percentile of the absolute drawn values rounded up to one decimal, and the number of matches of each spell in that season"""
    pan = pd.read_parquet(DATA / "panel.parquet"); spells = pd.read_parquet(DATA / "spells.parquet")
    P, _ = F.load_pressures(pan); pan24 = pan[pan.league_season == SEASON]
    raw_dev, _, _, n24 = F.build_surfaces(pan24, P)
    def spell_of(coach, club):
        s = spells[(spells.coach_name.str.strip() == coach) & (spells.club_name == club)]; assert len(s) == 1, (coach, club)
        return s.spell_id.iloc[0]
    for c in cards: c["sp_club"], c["sp_coach"] = spell_of(c["pred"], c["club"]), spell_of(c["coach"], c["last"])
    drawn = sorted({c[k] for c in cards for k in ("sp_club", "sp_coach")})
    DEV = {s: F.smooth(raw_dev[s]) for s in drawn}
    for c in cards: c["z"] = [DEV[c["sp_club"]], 0.5 * DEV[c["sp_club"]] + 0.5 * DEV[c["sp_coach"]], DEV[c["sp_coach"]]]
    vmax = float(np.ceil(np.percentile(np.abs(np.concatenate([DEV[s].ravel() for s in drawn])), 99.5) * 10) / 10)
    return vmax, [(s, n24[s]) for s in drawn]

def print_cards(cards):
    """Print the cards for an item-by-item check against the result files"""
    for c in cards:
        print(f"{c['club']}  new coach {c['coach']} from {c['last']}  replaces {c['pred']}  matches {c['k']}")
        for r in c["rows"]: print(f"  {r['name']:<26s} club {r['club']:+.3f}  last team {r['coach']:+.3f}  expected {r['exp']:+.3f}  actual {r['act']:+.3f}  gap {r['gap']:.3f}  moved {r['moved']:+.3f}")
        print(f"  S {c['S']:.4f}  share of the way S/2 {c['share']:.4f} drawn as {fp.fmt(c['share'], 2)}  percentile {c['pct']:.2f} drawn as {ordinal(round(c['pct']))}  "
              f"arrived {c['arrived']}  points {c['points']} from {c['k']}")

# ---------- layout in mm. Only three vertical guides, the left edges PX of the three pitches; the row names and columns of the ruler panel align to them ----------
W, ML = 180.0, fp.MARGIN
PW = 46.0; YD = PW / 120; PH = 80 * YD; G = (W - 2 * ML - 3 * PW) / 2; PX = [ML + j * (PW + G) for j in range(3)]     # each pitch is 46 by 30.7 mm; the three fill the text width with 16 mm between them
NAME_UP, BR_DOWN, HALF_DOWN = 2.0, 3.3, 4.3                        # name baseline above the pitch top, bracket below the pitch bottom, bracket to the baseline of the text under it (the three values follow Figure 3a)
NOTE_DOWN = 0.0 if fp.fs.TEXT_SCALE <= 1 else 3.7                  # with enlarged text a name and its note no longer fit in one pitch width, so the note moves to a line under the name and the pitches move down by that line (0 at the base text size, not triggered)
D_PITCH = fp.TITLE_GAP + 1.6 + 2.0 + NAME_UP + NOTE_DOWN           # panel title baseline to pitch top; the top of the names sits fp.TITLE_GAP plus 1.6 below the title baseline, leaving room for the word under the color bar
D_NEXT = HALF_DOWN + 0.8 + fp.PANEL_GAP + 2.2                      # bracket to the next panel title baseline; from the last text line of a panel to the top of the next title is fp.PANEL_GAP
PITCH_STEP = D_PITCH + PH + BR_DOWN + D_NEXT                       # from the title baseline of a pitch panel to that of the next panel
YT0 = 6.8                                                          # baseline of the first panel title
DY = fp.ROW / 2                                                    # row step of the rulers, half a ROW for single-line rulers
TICK_END, TICK_EXP, BAND_H = 1.5, 1.9, 1.0                         # half height of the end ticks, half height of the expectation tick, height of the error band segment
SC = 40.0                                                          # mm per 1 s.d. on the rulers, the whole number of mm that fits three columns
BAND_C = fp.tint(fp.GREY, 0.36)                                    # pale gray of the error band, a light step of the gray

def pitch_panel(fig, cv, yt, let, c, vmax, keys=False):
    """One club, one row of three pitches with two brackets below. yt is the panel title baseline; when keys is true this row also carries the color bar and the attack direction (placed as in Figure 2a)"""
    py = yt + D_PITCH; yb = py + PH + BR_DOWN
    fp.panel_label(cv, ML, yt, let, c["club"])
    for x, z in zip(PX, c["z"]): fp.surface(fp.pitch(fig, x, py, YD), z, vmax=vmax)
    yn = py - NAME_UP - NOTE_DOWN                                  # baseline of the names, NAME_UP above the pitch top at the base text size
    for x, name, sub, bold in [(PX[0], c["pred"], f"at {SHORT[c['club']]}, before", False), (PX[2], c["coach"], f"at {SHORT[c['last']]}", True)]:      # the left pitch is the club before the appointment, labeled in the same form as the "at" of the right pitch
        t = fp.name(cv, x, yn, name, bold=bold)
        if NOTE_DOWN: s = fp.note(cv, x, py - NAME_UP, sub); assert max(fp.text_w(t), fp.text_w(s)) < PW, name      # with enlarged text the note sits on a line under the name, left edge with the pitch
        else: s = fp.note(cv, x + fp.text_w(t) + 1.6, py - NAME_UP, sub); assert fp.text_w(t) + 1.6 + fp.text_w(s) < PW, name
    fp.name(cv, PX[1], yn, "Expected")
    for j, (col, lw) in enumerate([(fp.CLUB, fp.LW_MARK), (fp.COACH, fp.LW_RULE)]):
        xa, xb = PX[j] + PW / 2 + 2.0, PX[j + 1] + PW / 2 - 2.0; fp.bracket(cv, xa, xb, yb, col, lw); fp.num(cv, (xa + xb) / 2, yb + HALF_DOWN, "½", ha="center")
    if keys:
        fp.colorbar(cv, W - ML, yt, "fewer", "more", "pressures")
        t = fp.note(cv, PX[0], yb + HALF_DOWN, "attack"); xa = PX[0] + fp.text_w(t) + 1.6
        cv.annotate("", xy=(xa + 5.6, yb + HALF_DOWN - 0.75), xytext=(xa, yb + HALF_DOWN - 0.75), arrowprops=dict(arrowstyle="-|>", color=fp.GREY, lw=fp.LW_FINE, mutation_scale=4.5, shrinkA=0, shrinkB=0))

def ruler_layout(yt):
    """Vertical positions in the ruler panel. yt is the panel title baseline; returns the first ruler, the scale bar, the baselines of the two reading rows and the canvas height"""
    y1 = yt + fp.TITLE_GAP + TICK_EXP                              # tick tops sit fp.TITLE_GAP below the title baseline
    ys = y1 + 3 * DY + 4.0; yq = [ys + 3 * DY / 2, ys + 5 * DY / 2]
    return y1, ys, yq, yq[1] + fp.MARGIN - 2.0

def ruler_cell(cv, xo, y, gap, moved, band=None, sc=SC, reach=False):
    """One ruler with its row line at y. xo is the claret tick (the club before the appointment), gap the distance to the navy tick (the new coach's last team) and moved the observed move,
    all in s.d. with right pointing toward the new coach's last team; sc is mm per 1 s.d. The heavy ink tick in the middle is the expectation, band (when given) lays a short pale gray segment on both sides of it, and the ink dot is the observed position.
    When reach is true and the dot falls outside the end ticks, a finer dashed line in the same gray extends the ruler to the dot, so that with several columns side by side the reader sees at once which column a dot belongs to (Figures 1 and 6 both turn it on and draw it the same way)"""
    g, m, e = gap * sc, moved * sc, 0.5 * gap * sc
    if band: cv.add_patch(Rectangle((xo + e - band * sc, y - BAND_H / 2), 2 * band * sc, BAND_H, fc=BAND_C, ec="none", zorder=1))
    fp.line(cv, [xo, xo + g], [y, y], color=fp.GREY, lw=fp.LW_FINE, z=2)
    if reach and not 0 <= m <= g: fp.line(cv, [xo + (0 if m < 0 else g), xo + m], [y, y], color=fp.GREY, lw=fp.LW_HAIR + 0.1, z=2, dashes=(2.2, 1.4))
    fp.line(cv, [xo] * 2, [y - TICK_END, y + TICK_END], color=fp.CLUB, lw=fp.LW_RULE, z=4); fp.line(cv, [xo + g] * 2, [y - TICK_END, y + TICK_END], color=fp.COACH, lw=fp.LW_RULE, z=4)
    fp.line(cv, [xo + e] * 2, [y - TICK_EXP, y + TICK_EXP], color=fp.INK, lw=fp.LW_KEY, z=5)
    fp.dot(cv, xo + m, y, color=fp.INK)

def ruler_xos(cards, band, x_left, x_right, gap_min=8.0, pad=1.0, xo0=None):
    """Claret-end positions of several ruler columns. Each column's extent includes the dots, both end ticks and the pale gray error band, all columns use the same scale SC,
    the first column starts at x_left, the last ends at x_right, and the gaps between columns are equal and at least gap_min mm.
    When xo0 is given the claret end of the first column is put at xo0 instead of using x_left (passed in by ruler_panel with enlarged text, after the first column has cleared the row names line by line; not used by default)"""
    ext = [(min(0.0, min(r["moved"] for r in c["rows"]), min(0.5 * r["gap"] - band for r in c["rows"])),
            max(max(r["gap"], r["moved"], 0.5 * r["gap"] + band) for r in c["rows"])) for c in cards]
    if xo0 is not None: x_left = xo0 - pad + ext[0][0] * SC
    need = sum((hi - lo) * SC + 2 * pad for lo, hi in ext); g = (x_right - x_left - need) / max(len(cards) - 1, 1)
    assert g >= gap_min, (g, need, x_right - x_left)
    xos, x = [], x_left
    for lo, hi in ext: xos.append(x + pad - lo * SC); x += (hi - lo) * SC + 2 * pad + g
    return xos, g

def ruler_panel(cv, yt, let, cards, xos, band, heads=True):
    """The ruler panel. Each card takes one column with its claret end at the position given in xos (with None, ruler_xos spaces them evenly from 8 mm right of the row names to the right page margin);
    the family names and the reading row names are written once at the far left, and with heads true the club name tops each column. Returns the claret-end positions of the columns"""
    y1, ys, yq, _ = ruler_layout(yt)
    title = fp.panel_label(cv, ML, yt, let, "Expected and observed")
    left = [fp.name(cv, ML, y1 + i * DY + 1.0, FAM_EN[f]) for i, f in enumerate(ORDER)]
    left += [fp.name(cv, ML, yq[0], "Share of the way"), fp.name(cv, ML, yq[1], "Points")]
    prev_hi = max(ML + fp.text_w(t) for t in left)                 # right edge of the row-name column
    prev_row = [ML + fp.text_w(t) for t in left[:len(ORDER)]]      # right edge of each row name
    by_row = xos is None and ruler_xos(cards, band, prev_hi + 8.0, W - ML, gap_min=-np.inf)[1] < 8.0      # with enlarged text three columns no longer fit between the whole-column bounds, so they are placed row by row (not triggered at the base text size)
    if by_row:                                                     # each row of the first column clears only its own row name by 8 mm and the column head clears the panel title by 5 mm; the 8 mm between columns is measured row by row, with at least 5 mm between whole-column bounds
        xo0 = max([p + 8.0 + 1.0 - min(0.0, r["moved"], 0.5 * r["gap"] - band) * SC for p, r in zip(prev_row, cards[0]["rows"])]
                  + ([ML + fp.LETTER_DX + fp.text_w(title) + 5.0] if heads else []))
        t = fp.num(cv, 0, 0, fp.fmt(cards[-1]["share"], 2), bold=True); u = fp.small(cv, 0, 0, f"{ordinal(round(cards[-1]['pct']))} percentile")
        rw = fp.text_w(t) + 2.0 + fp.text_w(u); t.remove(); u.remove()      # width of the reading line of the last column, whose right end stays inside the right page margin
        hi_last = max(max(r["gap"], r["moved"], 0.5 * r["gap"] + band) for r in cards[-1]["rows"]) * SC + 1.0
        xos, g = ruler_xos(cards, band, None, min(W - ML, W - ML + hi_last - rw), gap_min=5.0, xo0=xo0); print(f"ruler columns at {', '.join(f'{x:.1f}' for x in xos)} mm, {SC:.0f} mm per s.d., gap {g:.1f} mm, placed row by row")
    elif xos is None: xos, g = ruler_xos(cards, band, prev_hi + 8.0, W - ML); print(f"ruler columns at {', '.join(f'{x:.1f}' for x in xos)} mm, {SC:.0f} mm per s.d., gap {g:.1f} mm")
    if heads: assert xos[0] > ML + fp.LETTER_DX + fp.text_w(title) + 3.0, "the first column head overlaps the panel title"
    read_r = []                                                    # right edge of the reading text in each column
    for xo, c in zip(xos, cards):
        if heads: fp.small(cv, xo, yt, c["club"], color=fp.INK)    # column head, the club name, on the panel title baseline
        lo = xo + min(min(r["moved"] for r in c["rows"]), 0) * SC - 1.0; hi = xo + max(max(r["gap"], r["moved"]) for r in c["rows"]) * SC + 1.0
        if by_row:                                                 # measured row by row, the leftmost mark of each row is at least 8 mm from the rightmost mark of the same row in the column to its left (for the first column, from the row name), nothing beyond the right page margin
            lo_r, hi_r = [xo + min(r["moved"], 0) * SC - 1.0 for r in c["rows"]], [xo + max(r["gap"], r["moved"]) * SC + 1.0 for r in c["rows"]]
            assert all(a >= b + 8.0 - 1e-6 for a, b in zip(lo_r, prev_row)) and hi <= W - ML + 1e-6, (c["club"], lo_r, prev_row); prev_row = hi_r
        else: assert lo >= prev_hi + 8.0 - 1e-6 and hi <= W - ML + 1e-6, (c["club"], lo, hi, prev_hi); prev_hi = hi      # at least 8 mm between columns, nothing beyond the right page margin
        for i, r in enumerate(c["rows"]): ruler_cell(cv, xo, y1 + i * DY, r["gap"], r["moved"], band, reach=True)      # a fine gray dashed line extends to dots outside the end ticks, as in Figure 6
        t = fp.num(cv, xo, yq[0], fp.fmt(c["share"], 2), bold=True); u = fp.small(cv, xo + fp.text_w(t) + 2.0, yq[0], f"{ordinal(round(c['pct']))} percentile")      # share of the way, two decimals
        read_r.append(xo + fp.text_w(t) + 2.0 + fp.text_w(u))
        t = fp.num(cv, xo, yq[1], f"{c['points']}"); fp.small(cv, xo + fp.text_w(t) + 2.0, yq[1], f"from {c['k']} matches")
    fp.line(cv, [xos[0], xos[0] + 0.5 * SC], [ys, ys], color=fp.GREY, lw=fp.LW_FINE)                    # the scale bar is drawn once, all columns share the scale
    for x in (xos[0], xos[0] + 0.5 * SC): fp.line(cv, [x, x], [ys - 0.7, ys + 0.7], color=fp.GREY, lw=fp.LW_FINE)
    fp.note(cv, xos[0] + 0.5 * SC + 1.8, ys + 0.8, "0.5 s.d.")
    for r_, xb, c in zip(read_r, xos[1:], cards): assert r_ + 3.0 < xb, c["club"]      # reading text does not reach into the next column
    if by_row: assert read_r[-1] <= W - ML + 1e-6, read_r[-1]      # with enlarged text the reading of the last column also stays inside the right page margin
    return xos

def finish(fig, stem):
    """Check that all font sizes are on the figstyle_p scale, print the size and the number of words in the figure, and save"""
    texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    sizes = sorted({round(t.get_fontsize(), 1) for t in texts}); assert set(sizes) <= {round(v, 1) for v in (fp.FS_LETTER, fp.FS_TITLE, fp.FS_NAME, fp.FS_AXIS, fp.FS_TICK, fp.FS_NOTE)}, sizes
    w, h = fig.mm
    print(f"figure {w:.0f} by {h:.1f} mm  font sizes used {sizes}  words in figure {sum(len(re.findall(r'[A-Za-zÀ-ÿ]+', t.get_text())) for t in texts)}")
    fp.save(fig, stem)


if __name__ == "__main__":
    rcards, BAND, n_app = load_cards(RULER_COACHES)                   # the three columns of c, Forest, West Ham, Tottenham
    want = {"Angelos Postecoglou": ("0.75", "97th", 1, 4), "Nuno Herlander Simões Espírito Santo": ("1.15", "92nd", 1, 2),
            "Thomas Frank": ("0.05", "57th", 14, 7)}                   # share of the way, percentile, points and matches as drawn; stop if they disagree with the result files
    for c in rcards: assert (fp.fmt(c["share"], 2), ordinal(round(c["pct"])), c["points"], c["k"]) == want[c["raw"]], (c["raw"], c["share"], c["pct"])
    assert [c["club"] for c in rcards] == ["Nottingham Forest", "West Ham United", "Tottenham Hotspur"] and rcards[1]["pred"] == "Graham Potter" and rcards[1]["last"] == "Nottingham Forest"
    assert max(abs(c["share"] - v) for c, v in zip(rcards, (0.7503, 1.1522, 0.0506))) < 5e-5, [c["share"] for c in rcards]      # S/2 recomputed to four decimals
    cards = [c for c in rcards if c["raw"] in COACHES]; assert [c["raw"] for c in cards] == COACHES      # the pitch rows a and b are Forest and Tottenham
    VMAX, drawn = add_surfaces(cards); assert VMAX == 1.0, VMAX        # color limit given in the caption
    print_cards(rcards); print(f"band {BAND:.4f} from {n_app} appointments  surfaces {drawn}  color limit {VMAX:.1f}")
    fp.setup()
    YT = [YT0, YT0 + PITCH_STEP, YT0 + 2 * PITCH_STEP]               # panel title baselines of a, b and c
    fig, cv = fp.fig_mm(W, ruler_layout(YT[2])[3])
    for let, yt, c in zip("ab", YT[:2], cards): pitch_panel(fig, cv, yt, let, c, VMAX, keys=let == "a")
    ruler_panel(cv, YT[2], "c", rcards, None, BAND)                 # three ruler columns spaced evenly between the row names and the right page margin, one scale
    finish(fig, OUT / "fig1_heldout_cards")
