"""
fig2_design.py, Figure 2 of the paper, the study design from event data to club use
============================
Draws the structure of the whole study on a full page width of 180 mm (data, representation, tenures, three analyses,
use) and writes its caption. The figure reads from the top left downwards, then to the right, then the
lower row, then the last strip. Every stage is a small plot of real data and carries its sample size.
  a  Data. All located events of one team in one real match (Iraola's first match at Bournemouth), with the numbers of
     matches and team-matches.
  b  Representation. The signature strip of that tenure, one column per style measure (33). Light gray dashes are the
     matches of the tenure, the darker dash is the match in a, ink ticks are the match means, that is the signature.
     Four thin brackets mark the families, names centered below them (with enlarged text the two lines of the first
     family are left-aligned to the panel edge and the other family names move right); a 1 s.d. scale bar on the left.
  c  Tenures. One row per club (48), three seasons across, one bar per tenure (144); this is the design itself. Dark blue
     bars and links are the 9 coaches with at least 15 matches at each of two clubs, claret ticks the 21 selected
     mid-season changes, ink dots the 7 appointments with a qualifying predecessor, open circles the 3 appointments of
     2025/26 that entered no analysis. Link routes and name positions are layout choices; names must not overlap
     (asserted).
  d  Analysis one, does style travel with the coach. Rayo Vallecano's three coaches on the left, Bournemouth's two on
     the right, Iraola's two tenures joined by a dark blue line, each of the three swaps a thin claret line with its
     distance; the same-coach distance and the mean of the swaps are the pair to read.
  e  Analysis two, how fast the new style arrives. Each match projected onto the axis from the predecessor's signature
     (0) to the new coach's (1), pooled over the 21 changes, drawn as in Figure 5b. The example signatures are Valencia,
     Gattuso to Baraja, the change drawn in Figure 5a (Bournemouth's change to Iraola came in the summer and is not
     among the 21).
  f  Analysis three, can it be forecast. Half the predecessor's signature and half the signature of the coach's last
     team, against the new coach's first ten matches; the dot on the vertical ruler shows where they went.
  g  Use. A timeline around the appointment, three steps, each led by a marker seen above (the half-and-half ruler of
     f, the ruler with a reading dot, and the win, draw and loss dots of Figure 5).
Font sizes, line widths, spacing, colors, pitch, dots and brackets come from figstyle_p; the few elements it lacks are
added here (strip, cloud, vaxis, link, route, ring). Every number on the figure is recomputed and checked against the
result files before drawing. The script writes no results file and changes no existing file.
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the match date in a moves to the line under the pitch when the title line would reach into c, the family names of b
keep clear of each other (and the first family is left-aligned when it still reaches past the panel edge), the 2025/26
label of c stays inside the right page margin, two left-aligned names on the same line of c keep 2 mm apart, the distance
values of d move right when they would touch the names, the signature column of f moves left so that the two name lines
do not reach into it, and the vertical ruler of f moves right of the three text lines. At FIG_TEXT_SCALE=1 none of this is
triggered.

Input   shipped in results/
          reliability_results.csv, inference_addenda.json, portability_rewire_vector.json (9 coaches, permutations,
          example distance), adoption_index.json, install_event_curves.csv (21 changes and pooled values),
          hiring_cards.json, halfway_ruler.json, heldout_2025_26.json (7 appointments, position of the
          example, 3 held out), pressing_surface_similarity.json (example tenures, as in Figure 3a, joined to the
          spells table through pressing_surfaces.tenure_labels),
          gk_pass_distance_by_period.json (check that the example of e is the change drawn in Figure 5a)
        licensed, not shipped
          data/panel.parquet, data/spells.parquet, data/change_events.csv
          one StatsBomb event file <SSAC_EVENTS_DIR>/<league season folder>/<match_id>_events.json (folder taken from
          pressing_surfaces.DATOS, default data/statsbomb)
        code/figstyle_p.py (style), code/style_taxonomy.py (the four families), code/pressing_surfaces.py (event folder, tenure labels)
Output  figures/fig2_design.png (300 dpi), figures/fig2_design.pdf, figures/fig2_design_caption.txt

Usage
  python -u code/fig2_design.py
  python -u code/fig2_design.py --out <folder>      writes the PNG, PDF and caption to another folder
  FIG_TEXT_SCALE=1 python -u code/fig2_design.py    draw at the base text size

Last modified 2026-11-27
"""
import json, re, sys
sys.dont_write_bytecode = True                                       # keep code/__pycache__ free of new files
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp
import pressing_surfaces as PF
from style_taxonomy import FAMILY
from matplotlib.text import Text
from matplotlib.collections import LineCollection
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch

DATA, RES = ROOT / "data", ROOT / "results"
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = Path(arg("--out", ROOT / "figures"))

# ====================================================================
# 1. Data (standardization and sign flips as in the hiring-card analysis, the three samples filtered as in their own analyses, display names only shortened, no number changed)
# ====================================================================
ORDER = ["CONCEDED", "OUT", "POSS", "PROG"]                          # family order as in Figure 3c and Figure 1c
FAM_EN = {"CONCEDED": "Restricting the opponent", "OUT": "Pressing", "POSS": "Build-up", "PROG": "Chance creation"}
FLIP = {"team_match_ppda", "team_match_opp_passing_ratio", "team_match_op_passes_conceded", "team_match_deep_progressions_conceded",
        "team_match_gk_long_pass_ratio", "team_match_np_shot_distance"}   # after the sign flip, high means more pressing, less for the opponent, more control
CLUB_SHORT = {"AFC Bournemouth": "Bournemouth", "Rayo Vallecano": "Rayo", "West Ham United": "West Ham"}
SURNAME = {"Andoni Iraola": "Iraola", "Gary O'Neil": "O'Neil", "Iñigo Pérez": "Pérez", "Francisco": "Francisco", "David Moyes": "Moyes", "Graham Potter": "Potter",
           "Julen Lopetegui": "Lopetegui", "Jagoba Arrasate": "Arrasate", "García Pimienta": "García Pimienta", "Quique Sánchez Flores": "Sánchez Flores",
           "Diego Martínez Penas": "Diego Martínez", "Rubén Baraja": "Baraja", "Gennaro Gattuso": "Gattuso"}
LEAGUE_EN = {"2": "Premier League", "11": "LaLiga"}; SEASON_EN = {"235": "2022/23", "281": "2023/24", "317": "2024/25"}
PRE, MINBASE, NEWMIN, TARG, N_FIRST, MIN_SPELL, MIN_PRED = 5, 5, 15, 10, 10, 15, 10       # thresholds of the analyses, as in the adoption index and hiring-card analyses

panel = pd.read_parquet(DATA / "panel.parquet"); spells = pd.read_parquet(DATA / "spells.parquet"); pan0 = panel.copy()
rel = pd.read_csv(RES / "reliability_results.csv"); M_ALL = rel[rel.r_SB > 0.4].metric.tolist()
M = [m for f in ORDER for m in FAMILY if FAMILY[m] == f and m in M_ALL]       # 33 measures ordered by family, in style_taxonomy order within a family
N_FAM = [sum(FAMILY[m] == f for m in M) for f in ORDER]; assert len(M) == 33 == len(M_ALL) and N_FAM == [3, 12, 8, 10], N_FAM
panel["pass_completion"] = panel["team_match_successful_passes"] / panel["team_match_passes"]
df = panel.dropna(subset=["spell_id"]).sort_values(["spell_id", "match_date", "match_id"]).copy()
g = df.groupby("league_season")[M]; Z = (df[M] - g.transform("mean")) / g.transform("std") * np.array([-1.0 if m in FLIP else 1.0 for m in M])
MAT = {sid: Z.loc[idx].to_numpy() for sid, idx in df.groupby("spell_id").groups.items()}      # per spell, the match matrix in time order, matches by 33
sig = lambda sid, sl=slice(None): MAT[sid][sl].mean(axis=0)          # signature, the mean over the matches of a spell (or a slice of them)
dist = lambda a, b: float(np.abs(a - b).mean())                      # distance between two signatures, mean absolute difference over the 33 measures, s.d.
srow = spells.set_index("spell_id"); LBL = PF.tenure_labels(spells); SID = {v: k for k, v in LBL.items()}      # tenure labels of the results files and their spell_id

# size of the data
N_MATCH, N_TM, N_SPELL, N_CLUB = int(panel.match_id.nunique()), len(panel), len(spells), int(spells.club_id.nunique())
N_LEAGUE, N_SEASON = panel.league_season.str.split("_").str[0].nunique(), panel.league_season.str.split("_").str[1].nunique()
assert df.spell_id.nunique() == N_SPELL and len(df) == N_TM and int(spells.n_matches.sum()) == N_TM             # every team-match falls in one spell

# example, the same four spells as in Figure 3a plus the second other coach at Rayo Vallecano
surf = json.load(open(RES / "pressing_surface_similarity.json")); case = {m["coach"]: m for m in surf["movers"]}[surf["summary"]["largest_gap"]]
S_OLD, S_NEW, S_OLD_OTHER, S_PRED = SID[case["old_spell"]], SID[case["new_spell"]], SID[case["drawn_old_other"]["spell"]], SID[case["drawn_new_other"]["spell"]]
COACH, OTHER, PRED = case["coach"], case["drawn_old_other"]["coach"], case["drawn_new_other"]["coach"]
OLD_CLUB, NEW_CLUB = CLUB_SHORT[case["old_club"]], CLUB_SHORT[case["new_club"]]
assert (COACH, PRED, OLD_CLUB, NEW_CLUB) == ("Andoni Iraola", "Gary O'Neil", "Rayo", "Bournemouth")
assert srow.loc[S_PRED, "last_date"] < srow.loc[S_NEW, "first_date"] and srow.loc[S_PRED, "club_id"] == srow.loc[S_NEW, "club_id"]     # O'Neil is his predecessor at Bournemouth

# a, the first match of this spell, every located event of this team (StatsBomb coordinates of 120 by 80 yards, origin top left, y downwards, every team attacking left to right)
m0 = df[df.spell_id == S_NEW].iloc[0]; MATCH_ID, MATCH_DATE, OPP = int(m0.match_id), pd.Timestamp(m0.match_date), CLUB_SHORT.get(m0.opposition_name, m0.opposition_name)
ev_file = list(PF.DATOS.glob(f"*/{MATCH_ID}_events.json")); assert len(ev_file) == 1, f"event file of match {MATCH_ID} not found"
EVENTS = np.array([e["location"][:2] for e in json.load(open(ev_file[0])) if e["team"]["id"] == int(m0.team_id) and "location" in e and e["period"] in (1, 2)], float)
assert len(EVENTS) > 1000 and EVENTS[:, 0].max() <= 120 and EVENTS[:, 1].max() <= 80
# b, match values and signature of this spell
X_A = MAT[S_NEW]; SIG_A = sig(S_NEW); N_A = len(X_A); X_M0 = X_A[0]; assert int(df[df.spell_id == S_NEW].match_id.iloc[0]) == MATCH_ID

# c, the three samples
sp = spells.sort_values(["club_id", "first_date"]).reset_index(drop=True); big = sp[sp.n_matches >= MIN_SPELL]
MOVERS, APPTS = [], []                                               # the 9 coaches with at least 15 matches at each of two clubs, and among their moves the 7 appointments with a qualifying predecessor
for cid, gg in big.sort_values("first_date").groupby("coach_id"):
    gg = gg.sort_values("first_date").reset_index(drop=True)
    for i in range(len(gg) - 1):
        a, b = gg.iloc[i], gg.iloc[i + 1]
        if a.club_id == b.club_id: continue
        MOVERS.append((a.spell_id, b.spell_id, a.coach_name.strip()))
        prevs = sp[(sp.club_id == b.club_id) & (sp.first_date < b.first_date) & (sp.coach_id != cid)].sort_values("first_date")
        if len(prevs) and prevs.iloc[-1].n_matches >= MIN_PRED: APPTS.append(b.spell_id)
chg = pd.read_csv(DATA / "change_events.csv")
CHANGES = [r.new_spell for r in chg[chg.new_n >= NEWMIN].itertuples() if srow.loc[r.pred_spell, "n_matches"] >= PRE + MINBASE and srow.loc[r.new_spell, "n_matches"] > TARG]
HELD = [(c["coach"], c["to_club"], pd.Timestamp(c["first_match"])) for c in json.load(open(RES / "heldout_2025_26.json"))["primary"]["cards"]]

# d, every swap value of the example, computed as in fig3_what_travels.py, one swap per other coach with at least 15 matches at either club within the window
alts = {}
for club, keep in ((srow.loc[S_OLD, "club_id"], S_NEW), (srow.loc[S_NEW, "club_id"], S_OLD)):
    for sid in big[(big.club_id == club) & (big.coach_id != srow.loc[S_OLD, "coach_id"])].spell_id: alts[sid] = dist(sig(sid), sig(keep))
S_OLD_OTHER2 = [sid for sid in alts if sid not in (S_OLD_OTHER, S_PRED)]; assert len(alts) == 3 and len(S_OLD_OTHER2) == 1; S_OLD_OTHER2 = S_OLD_OTHER2[0]
assert srow.loc[S_OLD_OTHER2, "club_id"] == srow.loc[S_OLD, "club_id"]
B_OBS = dist(sig(S_OLD), sig(S_NEW)); B_SWAP = float(np.mean(list(alts.values())))      # the coach's two spells, and the mean of the three swaps (the dot and long tick of his row in Figure 3b)
# e, the two ends of the axis (example) and the pooled values of the 21 changes
E_ROW = chg[(chg.club == "Valencia") & (chg.new_coach == "Rubén Baraja")]; assert len(E_ROW) == 1
E_PRED, E_NEW = E_ROW.pred_spell.iloc[0], E_ROW.new_spell.iloc[0]       # the Bournemouth change came in the summer window, not among the 21, so it cannot be the example
C_BASE, C_TARG = sig(E_PRED, slice(None, -PRE)), sig(E_NEW, slice(TARG, None))
E_COACH, E_PRED_COACH, E_CLUB = SURNAME[srow.loc[E_NEW, "coach_name"].strip()], SURNAME[srow.loc[E_PRED, "coach_name"].strip()], srow.loc[E_NEW, "club_name"]
adopt = json.load(open(RES / "adoption_index.json")); S_PRE, S_POST = np.array(adopt["s_pre"]), np.array(adopt["s_post"][:N_FIRST])
PRE_MEAN, JUMP = float(S_PRE.mean()), float(adopt["jump"])
# f, predecessor, the coach's last team, the half-and-half forecast, the actual first ten matches
D_P, D_A, D_Y = sig(S_PRED), sig(S_OLD), sig(S_NEW, slice(None, N_FIRST)); D_E = 0.5 * D_P + 0.5 * D_A
LAM = float((D_Y - D_P) @ (D_A - D_P) / ((D_A - D_P) @ (D_A - D_P)))

# ====================================================================
# 2. Checks against the result files (every number on the figure is recomputed here)
# ====================================================================
assert (N_MATCH, N_TM, N_SPELL, N_CLUB, N_LEAGUE, N_SEASON) == (2280, 4560, 144, 48, 2, 3)
rig = json.load(open(RES / "inference_addenda.json")); vec = json.load(open(RES / "portability_rewire_vector.json"))["variants"]["main_z33_ge15"]
ranks = {r["coach"]: r for r in rig["coach_ranks"]}; rank = ranks[COACH]
assert len(MOVERS) == vec["n_pairs"] == 9 and {m[2] for m in MOVERS} == set(ranks) and vec["n_perm"] == 20000 and vec["n_dims"] == 33
for a, b, nm in MOVERS: assert abs(dist(sig(a), sig(b)) - ranks[nm]["obs"]) < 1e-9, nm                               # the 9 spell pairs are the 9 pairs of analysis one
assert (S_OLD, S_NEW, COACH) in MOVERS
curves = pd.read_csv(RES / "install_event_curves.csv"); ev_names = set(curves.event.unique())
assert len(CHANGES) == adopt["n_events"] == 21 and {f"{srow.loc[s, 'club_name']} / {srow.loc[s, 'coach_name']}" for s in CHANGES} == ev_names, len(CHANGES)     # the 21 changes are the 21 of the pooled curve
assert adopt["n_dims"] == 33 and adopt["params"] == dict(PRE=PRE, MINBASE=MINBASE, NEWMIN=NEWMIN, TARG=TARG) and S_NEW not in CHANGES
assert E_NEW in CHANGES and (LBL[E_PRED], LBL[E_NEW]) == ("Gennaro Gattuso at Valencia from 2022-08-14", "Rubén Baraja at Valencia from 2023-02-20") and (E_COACH, E_PRED_COACH, E_CLUB) == ("Baraja", "Gattuso", "Valencia")      # the example of e is among the 21
assert json.load(open(RES / "gk_pass_distance_by_period.json"))["drawn"]["event"] == "Valencia / Rubén Baraja"                        # the same change as drawn in Figure 5a
pooled = curves.assign(ws=curves.s * curves.weight).groupby("k").ws.sum()                                          # the values of the single changes, weighted together, should give back the pooled values
assert np.abs(pooled.loc[list(range(-PRE, 0))].to_numpy() - S_PRE).max() < 1e-9 and np.abs(pooled.loc[list(range(1, N_FIRST + 1))].to_numpy() - S_POST).max() < 1e-9
assert abs(S_POST[0] - PRE_MEAN - JUMP) < 1e-12
hc = [c for c in json.load(open(RES / "hiring_cards.json"))["cards"] if c["predecessor"]]
mover_name = {b: nm for _, b, nm in MOVERS}                          # a coach's name may be written differently in his two spells, take the first one
assert len(APPTS) == len(hc) == 7 and {(mover_name[s], srow.loc[s, "club_name"]) for s in APPTS} == {(c["coach"].strip(), c["to_club"]) for c in hc}
assert set(APPTS) <= {m[1] for m in MOVERS} and S_NEW in APPTS and len(HELD) == 3 and all(d > spells.last_date.max() for _, _, d in HELD)
assert abs(B_OBS - rank["obs"]) < 1e-9 and len(alts) == rank["n_alts"] == 3 and rank["rank"] == 1 + sum(v < B_OBS for v in alts.values()) == 2      # one of the three swaps is smaller than the same-coach distance
assert fp.fmt(B_OBS) == "0.25" and fp.fmt(B_SWAP) == "0.34"
ruler = {(r["coach"], r["to_club"]): r for r in json.load(open(RES / "halfway_ruler.json"))["appointments"]}[(COACH, case["new_club"])]
assert abs(LAM - ruler["lam"]) < 1e-9 and ruler["n_metrics"] == 33 and ruler["n_matches_used"] == N_FIRST and ruler["predecessor"] == PRED
card = [c for c in hc if c["coach"].strip() == COACH and c["to_club"] == case["new_club"]][0]
for f, k0, n in zip(ORDER, np.cumsum([0] + N_FAM[:-1]), N_FAM):                 # family means of the signature strips should give back the four family values of the card
    q = card["families"][f]; sl = slice(k0, k0 + n)
    assert abs(D_A[sl].mean() - q["coach_prior"]) < 1e-9 and abs(D_P[sl].mean() - q["predecessor"]) < 1e-9 and abs(D_Y[sl].mean() - q["actual_first10"]) < 1e-9, f
print("numbers on the figure, recomputed against the data and result files")
print(f"  a  {N_MATCH} matches, {N_TM} team-matches, {N_LEAGUE} leagues, {N_SEASON} seasons; match {MATCH_ID} on {MATCH_DATE.date()} against {OPP}, {len(EVENTS)} located events  MATCH")
print(f"  b  {COACH} at {NEW_CLUB}, {N_A} matches by {X_A.shape[1]} measures in families of {N_FAM}  MATCH")
print(f"  c  {N_SPELL} tenures at {N_CLUB} clubs; {len(MOVERS)} coaches with two clubs (inference_addenda {len(ranks)}); {len(CHANGES)} mid-season changes (adoption_index {adopt['n_events']}); "
      f"{len(APPTS)} appointments with a qualifying predecessor (hiring_cards {len(hc)}); {len(HELD)} held out  MATCH")
print(f"  d  same coach {B_OBS:.4f} (inference_addenda {rank['obs']:.4f})  swaps {alts[S_OLD_OTHER2]:.4f} {alts[S_OLD_OTHER]:.4f} {alts[S_PRED]:.4f}  their mean {B_SWAP:.4f}  permutations {vec['n_perm']}  MATCH")
print(f"  e  last five mean {PRE_MEAN:.4f}  first match {S_POST[0]:.4f}  difference {S_POST[0] - PRE_MEAN:.4f} (file {JUMP:.4f})  pooled from {len(ev_names)} event curves  MATCH")
print(f"  f  position of the first ten matches {LAM:.4f} (halfway_ruler {ruler['lam']:.4f})  family means equal hiring_cards.json  MATCH")

# ====================================================================
# 3. Drawing elements missing from figstyle_p (line widths, colors and dots still come from figstyle_p)
# ====================================================================
CLOUD = fp.tint(fp.GREY, 0.55)                                       # color of the per-match dashes, a light shade of gray
BAR = fp.tint(fp.GREY, 0.30)                                         # bars of the other spells, a light shade of gray, much fainter than the coach and change markers
GAP_U, EDGE = 1.2, 0.3                                               # extra columns between families, columns by which the average line extends past each end of a family
K_FAM = np.repeat(np.arange(4), N_FAM); COL = np.arange(33) + GAP_U * K_FAM; SPAN_U = float(COL[-1]) + 2 * EDGE       # column of each measure, total columns of one signature
def strip(cv, x0, y, v, u, sd, lw=fp.LW_MARK, color=fp.INK, ticks=True):
    """Signature strip. x0 is the left edge, y the league average line, u the column spacing, sd millimeters per standard deviation; each measure gets a thin tick from the average line to its value, positive upwards. The average line breaks between families. Returns the x positions of the measures"""
    xs = x0 + (COL + EDGE) * u
    for k in range(4): fp.line(cv, [xs[K_FAM == k][0] - EDGE * u, xs[K_FAM == k][-1] + EDGE * u], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1)
    if ticks:
        for x, val in zip(xs, v): fp.line(cv, [x, x], [y, y - val * sd], color=color, lw=lw, z=4)
    return xs
def cloud(cv, xs, y, X, u, sd, half=0.30, color=CLOUD, lw=fp.LW_HAIR, z=2):
    """Per-match values, one very light short dash per match and measure, its half width half times the column spacing"""
    seg = [[(x - half * u, y - val * sd), (x + half * u, y - val * sd)] for j, x in enumerate(xs) for val in np.atleast_2d(X)[:, j]]
    cv.add_collection(LineCollection(seg, colors=color, linewidths=lw, capstyle="butt", zorder=z))
def vaxis(cv, x, y0, y1, major=(0.0, 1.0), minor=(0.5,)):
    """Vertical ruler, y0 is the position of 0 and y1 that of 1, ticks point right, drawn as in fp.ruler"""
    yy = lambda v: y0 + v * (y1 - y0); fp.line(cv, [x, x], [y0, y1], color=fp.INK, lw=fp.LW_FINE, z=3)
    for v in minor: fp.line(cv, [x, x + 0.6], [yy(v)] * 2, color=fp.INK, lw=fp.LW_FINE, z=3)
    for v in major: fp.line(cv, [x, x + 1.0], [yy(v)] * 2, color=fp.INK, lw=fp.LW_FINE, z=3); fp.small(cv, x + 2.0, yy(v) + 0.9, f"{v:.0f}")
    return yy
def link(cv, xa, ya, xb, yb, color=fp.COACH, lw=fp.LW_FINE, z=5):
    """Curve joining two spells, from the end of the first to the start of the second"""
    dx = max(3.0, 0.5 * abs(xb - xa)); cv.add_patch(PathPatch(MPath([(xa, ya), (xa + dx, ya), (xb - dx, yb), (xb, yb)], [1, 4, 4, 4]), fc="none", ec=color, lw=lw, capstyle="butt", zorder=z))
def route(cv, pts, r=0.55, color=fp.COACH, lw=fp.LW_FINE, z=5):
    """A polyline through horizontal and vertical corner points with rounded corners (quadratic curves); r is the corner radius, reduced when a segment is shorter than twice the radius"""
    P = [np.array(p, float) for p in pts]; P = [P[0]] + [p for q, p in zip(P, P[1:]) if np.linalg.norm(p - q) > 1e-6]; verts, codes = [tuple(P[0])], [1]
    for a, b, c in zip(P, P[1:], P[2:]):
        la, lc = np.linalg.norm(b - a), np.linalg.norm(c - b); ra, rc = min(r, la / 2), min(r, lc / 2)
        verts += [tuple(b + (a - b) / la * ra), tuple(b), tuple(b + (c - b) / lc * rc)]; codes += [2, 3, 3]
    verts.append(tuple(P[-1])); codes.append(2)
    cv.add_patch(PathPatch(MPath(verts, codes), fc="none", ec=color, lw=lw, capstyle="butt", joinstyle="round", zorder=z))
def ring(cv, x, y, size=3.4, z=8): return cv.plot(x, y, ls="none", color=fp.INK, marker="o", ms=size, mfc="white", mec=fp.INK, mew=0.8, zorder=z)       # open circle, held-out 2025/26 appointment, following the marker conventions of figstyle_f

# ====================================================================
# 4. Layout in millimeters. Vertical guides for left edges, page margin ML (a, b, d, g), XC (c and e), XF (f)
# ====================================================================
fp.setup()
W, ML = 180.0, fp.MARGIN
NAME_UP, HALF_DOWN = 2.0, 4.3
LC = 51.0; XC = ML + LC + fp.PANEL_GAP                               # width of the left column, left edge of c
YA = 6.8                                                             # panel title baseline of a and c
# ---- pitch of a
PW = 32.0; YD = PW / 120; PH = 80 * YD; PY = YA + fp.TITLE_GAP + 2.0 + NAME_UP
YL_A = PY + PH + HALF_DOWN                                           # baseline of the text line under the pitch
# ---- signature strip of b
YB = YL_A + 0.8 + fp.PANEL_GAP + 2.2                                 # panel title baseline of b
CLOUD_H = 18.0; SD = CLOUD_H / float(X_A.max() - X_A.min())          # height covered by the per-match values, millimeters per standard deviation, used by every signature strip in the figure
XB0 = ML + 4.5                                                       # left edge of the signature strip, leaving room on the left for the scale bar so that the first family name can be centered
PYB = YB + fp.TITLE_GAP + 2.0 + NAME_UP; Y0B = PYB + float(X_A.max()) * SD; UM = (ML + LC - XB0) / SPAN_U
YBR = PYB + CLOUD_H + 2.2; YL_B = YBR + 3.9                           # family brackets, baseline of the first line of family names
# ---- strip chart of c, running vertically from the top of the pitch to the second line of family names in b
YC0 = PY - 2.2; YC1 = YL_B + 3.1 - 5.0                               # a little room beyond the first and the last row of bars
T0, T1 = pd.Timestamp("2022-07-20"), pd.Timestamp("2025-10-20"); XT0, XT1 = XC + 4.0, W - ML
xt = lambda d: XT0 + (pd.Timestamp(d) - T0).days / (T1 - T0).days * (XT1 - XT0)
clubs = spells.assign(lg=spells.seasons.str.split("_").str[0]).groupby("club_id").agg(name=("club_name", "first"), lg=("lg", "first")).reset_index()
clubs["short"] = clubs.name.map(lambda n: CLUB_SHORT.get(n, n)); clubs = pd.concat([clubs[clubs.lg == k].sort_values("short") for k in ("2", "11")]).reset_index(drop=True)
LG_GAP = 2.4; RP = (YC1 - YC0 - LG_GAP) / (len(clubs) - 1)                      # extra millimeters between the two leagues, row spacing
clubs["y"] = YC0 + np.arange(len(clubs)) * RP + np.where(clubs.lg == "11", LG_GAP, 0.0); YROW = clubs.set_index("club_id").y; assert len(clubs) == N_CLUB
# ---- d, e, f
YT = YL_B + 3.1 + 0.8 + fp.PANEL_GAP + 2.2                           # panel title baseline of d, e and f
US = 0.60; SW = SPAN_U * US                                          # column spacing and width of the small signature strips
smalls = [sig(S_OLD), sig(S_NEW), sig(S_OLD_OTHER), sig(S_OLD_OTHER2), sig(S_PRED), C_BASE, C_TARG, D_E, D_Y]
UP, DOWN = float(max(v.max() for v in smalls)) * SD, float(-min(v.min() for v in smalls)) * SD                     # how far the small signature strips reach above and below the average line at most
YN = YT + fp.TITLE_GAP + 2.0                                         # the line under the title that states the sample
DY = fp.ROW; YR = [YN + 2.0 + 2.1 + 1.3 + UP + i * DY for i in range(3)]        # average lines of the three rows of small signature strips
XF = W - ML - 45.5; XE = XC                                          # left edges of f and e
# d has four rows. The left column holds, top to bottom, the two other coaches at Rayo Vallecano and Iraola, the right column Iraola at Bournemouth and O'Neil. Each row is placed by how far its own signature reaches, tighter than in e and f
ext = lambda sid: (max(float(sig(sid).max()), 0.0) * SD, max(float(-sig(sid).min()), 0.0) * SD)       # how far one signature reaches above and below the average line
HEAD = 0.5 + 2.2 + 1.2                                               # lower edge of one strip to the top of the next name, name height, name baseline to the top of this strip
YD0 = YR[0]; YD1 = YD0 + ext(S_OLD_OTHER2)[1] + HEAD + ext(S_OLD_OTHER)[0]
YD2 = YD1 + ext(S_OLD_OTHER)[1] + HEAD + max(ext(S_OLD)[0], ext(S_NEW)[0]); YD3 = YD2 + ext(S_NEW)[1] + HEAD + ext(S_PRED)[0]
YG = max(YR[2] + DOWN + 2.4, YD3 + ext(S_PRED)[1]) + 0.8 + fp.PANEL_GAP + 2.2      # panel title baseline of g
H = YG + 6.6 + fp.MARGIN - 1.0
assert 120 <= H <= 160, H
fig, cv = fp.fig_mm(W, H)
def header(x, y, nm, sub=None, bold=False):
    """The line above a signature strip, a name and a gray note, y is the average line. Returns the right end of the text"""
    t = fp.name(cv, x, y - UP - 1.3, nm, bold=bold); s = fp.note(cv, x + fp.text_w(t) + 1.4, y - UP - 1.3, sub) if sub else None
    return x + fp.text_w(t) + (1.4 + fp.text_w(s) if s else 0)
def count(x, y, n, label):
    """One sample size, the number first and a gray note after it, y is the baseline. Returns the right end"""
    t = fp.num(cv, x, y, n if isinstance(n, str) else f"{n:,}"); s = fp.note(cv, x + fp.text_w(t) + 1.3, y, label); return x + fp.text_w(t) + 1.3 + fp.text_w(s)

# -------------------- a, data --------------------
fp.panel_label(cv, ML, YA, "a", "Event data")
ax = fp.pitch(fig, ML, PY, YD); ax.plot(EVENTS[:, 0], EVENTS[:, 1], ls="none", color=fp.GREY, marker="o", ms=0.9, mfc=fp.GREY, mec="none", zorder=4)
t = fp.name(cv, ML, PY - NAME_UP, f"{NEW_CLUB} v {OPP}"); td = fp.note(cv, ML + fp.text_w(t) + 1.4, PY - NAME_UP, f"{MATCH_DATE.day} {MATCH_DATE:%b %Y}")
if ML + fp.text_w(t) + 1.4 + fp.text_w(td) > ML + LC + 1.0:          # with enlarged text the title line would reach into c, so the date moves to the line under the pitch, at the right edge of the left column (not triggered at the base text size)
    td.set_position((ML + LC, YL_A)); td.set_ha("right")
t = fp.note(cv, ML, YL_A, "attack"); xa = ML + fp.text_w(t) + 1.6
cv.annotate("", xy=(xa + 5.6, YL_A - 0.75), xytext=(xa, YL_A - 0.75), arrowprops=dict(arrowstyle="-|>", color=fp.GREY, lw=fp.LW_FINE, mutation_scale=4.5, shrinkA=0, shrinkB=0))
XN = ML + PW + 3.0
for i, (n, lab) in enumerate(((N_MATCH, "matches"), (N_TM, "team-matches"))):
    fp.num(cv, XN, PY + 3.4 + i * 9.0, f"{n:,}"); fp.note(cv, XN, PY + 6.6 + i * 9.0, lab)

# -------------------- b, representation --------------------
fp.panel_label(cv, ML, YB, "b", "Style signature")
t = fp.name(cv, ML, PYB - NAME_UP, COACH, bold=True); fp.note(cv, ML + fp.text_w(t) + 1.4, PYB - NAME_UP, f"{N_A} matches")
xs = strip(cv, XB0, Y0B, SIG_A, UM, SD, lw=fp.LW_RULE); cloud(cv, xs, Y0B, X_A, UM, SD); cloud(cv, xs, Y0B, X_M0, UM, SD, half=0.45, color=fp.GREY, lw=fp.LW_MARK, z=3)
fam_labels = []
for k, f in enumerate(ORDER):                                        # one thin bracket per family, family names centered under the brackets, names much wider than their bracket wrapped onto two lines
    xa, xb = xs[K_FAM == k][0] - EDGE * UM, xs[K_FAM == k][-1] + EDGE * UM; fp.bracket(cv, xa, xb, YBR, fp.GREY, fp.LW_FINE, rise=1.1)
    t = fp.note(cv, (xa + xb) / 2, YL_B, FAM_EN[f], ha="center", color=fp.INK); t2 = None
    if " " in FAM_EN[f] and fp.text_w(t) > xb - xa + 1.5:
        first, rest = FAM_EN[f].split(" ", 1); t.set_text(first); t2 = fp.note(cv, (xa + xb) / 2, YL_B + 3.1, rest, ha="center", color=fp.INK)
    fam_labels.append((t, t2))
for (ta, ta2), (tb, tb2) in zip(fam_labels, fam_labels[1:]):          # with enlarged text the names of neighboring families may touch; touching names each move apart by half, to at least 1 mm (not triggered at the base text size)
    gap = (tb.get_position()[0] - fp.text_w(tb) / 2) - (ta.get_position()[0] + fp.text_w(ta) / 2)
    need = 1.0 if fp.fs.TEXT_SCALE == 1 else 1.6                      # a little more room between family names with enlarged text, so that they do not run together
    if gap < need:
        left_edge = min(t_.get_position()[0] - fp.text_w(t_) / 2 for t_ in (ta, ta2) if t_ is not None)
        dl = min((need - gap) / 2, max(0.0, left_edge - (ML - 0.5))); dr = (need - gap) - dl      # the left one moves at most to 0.5 mm inside the page margin, the right one makes up the rest
        for t_, sh in ((ta, -dl), (ta2, -dl), (tb, dr), (tb2, dr)):
            if t_ is not None: t_.set_x(t_.get_position()[0] + sh)
def x_ends(t_):
    """Left and right ends of one line of a family name, in mm (for centered or left-aligned text)"""
    x_, w_ = t_.get_position()[0], fp.text_w(t_); return (x_ - w_ / 2, x_ + w_ / 2) if t_.get_ha() == "center" else (x_, x_ + w_)
NEED0 = 1.0 if fp.fs.TEXT_SCALE == 1 else 2.2                         # minimum gap between the names of the first and second family, so that they do not read as Restricting Pressing; still more than 2 mm once the figure is placed 149 mm wide in Word
(ta, ta2), (tb, _) = fam_labels[0], fam_labels[1]
if ta2 is not None and x_ends(tb)[0] - x_ends(ta)[1] < NEED0 and min(x_ends(ta)[0], x_ends(ta2)[0]) < ML:      # after the step above, the two lines of the first family still reach past the left panel edge and touch the second family (not triggered at the base text size)
    for t_ in (ta, ta2): t_.set_ha("left"); t_.set_x(ML)               # the two lines become left-aligned to the left panel edge and read as one block
    for i, ((ta, ta2), (tb, tb2)) in enumerate(zip(fam_labels, fam_labels[1:])):      # then each pair is checked again from left to right and only the right name is pushed right, so a gap already set is not undone by the next pair
        sh = (NEED0 if i == 0 else need) - (x_ends(tb)[0] - x_ends(ta)[1])
        for t_ in (tb, tb2):
            if t_ is not None and sh > 0: t_.set_x(t_.get_position()[0] + sh)
    for k, (ta, ta2) in enumerate(fam_labels):                       # after the push the midpoint of each family name stays within its own bracket and the last family stays out of c
        xa, xb = xs[K_FAM == k][0] - EDGE * UM, xs[K_FAM == k][-1] + EDGE * UM
        assert xa < sum(x_ends(ta)) / 2 < xb and max(x_ends(t_)[1] for t_ in (ta, ta2) if t_ is not None) < XC - 4.0, FAM_EN[ORDER[k]]
xsb = ML + 3.0; fp.line(cv, [xsb, xsb], [Y0B, Y0B - SD], color=fp.GREY, lw=fp.LW_FINE)      # the scale bar stands on the average line, one scale for every signature strip in the figure
for y in (Y0B, Y0B - SD): fp.line(cv, [xsb - 0.6, xsb + 0.6], [y, y], color=fp.GREY, lw=fp.LW_FINE)
cv.text(ML - 0.2, Y0B - SD / 2, "1 s.d.", fontsize=fp.FS_NOTE, color=fp.GREY, rotation=90, ha="left", va="center", gid="direct_label")

# -------------------- c, spells --------------------
fp.panel_label(cv, XC, YA, "c", f"{N_SPELL} tenures at {N_CLUB} clubs")
mover_spells = {s for a, b, _ in MOVERS for s in (a, b)}; LWB = 1.75
for r in spells.itertuples():                                        # one bar per spell, from its first to its last match
    x0, x1 = xt(r.first_date), xt(r.last_date); x1 = max(x1, x0 + 0.45); mv = r.spell_id in mover_spells
    fp.line(cv, [x0, x1], [YROW[r.club_id]] * 2, color=fp.COACH if mv else BAR, lw=LWB, z=4 if mv else 2)
# all nine links run horizontal, vertical, horizontal. The horizontal parts run in the gaps between rows of bars and cover no bar; each vertical part has its own lane and crosses other lines only at right angles.
# whether a lane sits after the end of the first spell (a) or before the start of the second (b), and from which side a link enters the second spell, are layout choices made link by link, not data
LANE = {"Andoni Iraola": ("a", 1.5), "Gary O'Neil": ("b", 1.7), "David Moyes": ("a", 2.7), "Graham Potter": ("b", 2.3), "Diego Martínez Penas": ("b", 1.5),
        "Quique Sánchez Flores": ("b", 1.5), "García Pimienta": ("a", 4.6)}
ENTER = {"Gary O'Neil": 1.0, "Andoni Iraola": -1.0}                   # enter the second spell from below (1) or from above (-1); links not listed enter from the side facing the first spell
assert set(LANE) <= {m[2] for m in MOVERS} and set(ENTER) <= set(LANE)
for a, b, nm in MOVERS:
    xa, ya, xb, yb = xt(srow.loc[a, "last_date"]), YROW[srow.loc[a, "club_id"]], xt(srow.loc[b, "first_date"]), YROW[srow.loc[b, "club_id"]]
    sgn = 1.0 if yb > ya else -1.0; ga = ya + sgn * RP / 2; gb = yb + ENTER.get(nm, -sgn) * RP / 2
    if nm not in LANE: assert abs(abs(yb - ya) - RP) < 1e-6, nm; route(cv, [(xa, ya), (xa, ga), (xb, ga), (xb, yb)]); continue      # adjacent rows, one horizontal line runs between the two rows
    k, off = LANE[nm]; xv = xa + off if k == "a" else xb - off; assert xa < xv < xb, nm
    route(cv, [(xa, ya), (xa, ga), (xv, ga), (xv, gb), (xb, gb), (xb, yb)])
for s in CHANGES: x = xt(srow.loc[s, "first_date"]) - 0.35; fp.line(cv, [x, x], [YROW[srow.loc[s, "club_id"]] - 1.25, YROW[srow.loc[s, "club_id"]] + 1.25], color=fp.CLUB, lw=fp.LW_RULE, z=6)
for s in APPTS: fp.dot(cv, xt(srow.loc[s, "first_date"]), YROW[srow.loc[s, "club_id"]], color=fp.INK, size=3.4)
club_y = clubs.set_index("name").y
club_end = spells.groupby("club_name").last_date.max()
for _, club, d in HELD:                                              # the three held-out appointments, a very faint thin line joins each open circle back to the row of its club
    fp.line(cv, [xt(club_end[club]) + 0.6, xt(d) - 0.9], [club_y[club]] * 2, color=fp.LGREY, lw=fp.LW_HAIR, z=1); ring(cv, xt(d), club_y[club])
for k in ("2", "11"):
    yy_ = clubs[clubs.lg == k].y; cv.text(XC, (yy_.min() + yy_.max()) / 2, LEAGUE_EN[k], fontsize=fp.FS_NOTE, color=fp.GREY, rotation=90, ha="left", va="center", gid="direct_label")
for ssn, lab in SEASON_EN.items():
    d0, d1 = panel[panel.league_season.str.endswith(ssn)].match_date.min(), panel[panel.league_season.str.endswith(ssn)].match_date.max(); fp.note(cv, (xt(d0) + xt(d1)) / 2, YL_B + 3.1, lab, ha="center")
t = fp.note(cv, (xt(min(d for _, _, d in HELD)) + xt(max(d for _, _, d in HELD))) / 2, YL_B + 3.1, "2025/26", ha="center")
if t.get_position()[0] + fp.text_w(t) / 2 > W - ML + 0.3: t.set_ha("right"); t.set_x(W - ML)      # with enlarged text it stays inside the right page margin (not triggered at the base text size)
# the nine coach names carry a white halo and sit above the start of the second spell; names that would cover another dark blue bar go below,
# and a name followed on the same row by another coach (Potter after Lopetegui) is right aligned inside the end of its own spell to leave room for the next lane (layout choice)
NAME_BELOW, NAME_END = {"Gary O'Neil", "Jagoba Arrasate"}, {"Julen Lopetegui"}; labels = []
for a, b, nm in MOVERS:
    x, y = xt(srow.loc[b, "first_date"]), YROW[srow.loc[b, "club_id"]]; left = nm in NAME_END
    labels.append(fp.halo(fp.note(cv, xt(srow.loc[b, "last_date"]) - 2.4 if left else x + 1.3, y + 3.1 if nm in NAME_BELOW else y - 1.25, SURNAME[nm], color=fp.INK, ha="right" if left else "left"), lw=2.2))
for ta in labels:                                                    # when two left-aligned names on the same line are less than 2 mm apart, the right one moves right so that they do not read as one name (not triggered at the base text size)
    for tb in labels:
        if ta is tb or ta.get_ha() != "left" or tb.get_ha() != "left" or abs(ta.get_position()[1] - tb.get_position()[1]) > 0.5: continue
        gap = tb.get_position()[0] - (ta.get_position()[0] + fp.text_w(ta))
        if 0 <= gap < 2.0: tb.set_x(tb.get_position()[0] + 2.0 - gap)
boxes = [t.get_window_extent(fig.canvas.get_renderer()).expanded(1.03, 1.15) for t in labels]
assert not any(p.overlaps(q) for i, p in enumerate(boxes) for q in boxes[i + 1:]), "coach names overlap"

# -------------------- d, analysis one --------------------
fp.panel_label(cv, ML, YT, "d", "Does style travel")
fp.line(cv, [ML, ML + 2.2], [YN - 1.5] * 2, color=fp.COACH, lw=LWB); fp.line(cv, [ML + 3.6, ML + 5.8], [YN - 0.3] * 2, color=fp.COACH, lw=LWB); link(cv, ML + 2.2, YN - 1.5, ML + 3.6, YN - 0.3)
count(ML + 7.6, YN, len(MOVERS), "coaches")
XD2 = ML + SW + 7.6                                                  # left edge of the right column (new club)
def row_d(sid, x, y, sub=None, bold=False, val=None, base=None):
    """One signature in d, its name written above its own top edge; val is the distance for this swap, in small gray text at the right end of the name line"""
    yb = y - ext(sid)[0] - 1.2 if base is None else base; strip(cv, x, y, sig(sid), US, SD); t = fp.name(cv, x, yb, SURNAME[srow.loc[sid, "coach_name"].strip()], bold=bold)
    if sub: fp.note(cv, x + fp.text_w(t) + 1.4, yb, sub)
    if val is not None: D_VALS.append((x, t, fp.small(cv, x + SW, yb, fp.fmt(val), ha="right", gid="stat")))
    return yb
D_VALS = []                                                          # the distance values at the right end of each signature in d, checked together once drawn; a column whose values touch the names moves right as a whole (not triggered at the base text size)
YH0 = YR[0] - UP - 1.3                                               # baseline of the first name line, level with the first names in e and f
row_d(S_OLD_OTHER2, ML, YD0, val=alts[S_OLD_OTHER2], base=YH0); row_d(S_OLD_OTHER, ML, YD1, val=alts[S_OLD_OTHER])
yh2 = YD2 - max(ext(S_OLD)[0], ext(S_NEW)[0]) - 1.2; row_d(S_OLD, ML, YD2, OLD_CLUB, bold=True, base=yh2); row_d(S_NEW, XD2, YD2, NEW_CLUB, bold=True, base=yh2)
row_d(S_PRED, XD2, YD3, val=alts[S_PRED])
xl, xr = ML + SW + 0.9, XD2 - 0.9
fp.line(cv, [xl, xr], [YD2] * 2, color=fp.COACH, lw=fp.LW_RULE, z=5)                                                   # the coach's pair, one horizontal line
for (xa, ya), (xb, yb) in (((xl, YD1), (xr, YD2 - 0.9)), ((xl, YD0), (xr, YD2 - 1.8)), ((xr, YD3), (xl, YD2 + 0.9))):      # one thin line per swap, each joining Iraola's spell at the other club, none crossing
    fp.line(cv, [xa, xb], [ya, yb], color=fp.CLUB, lw=fp.LW_FINE, z=4)
for x0 in {x for x, _, _ in D_VALS}:
    col = [(t_, v_) for x, t_, v_ in D_VALS if x == x0]
    need = max(fp.text_w(t_) + 1.2 + fp.text_w(v_) - SW for t_, v_ in col)
    if need > 0:
        for _, v_ in col: v_.set_x(v_.get_position()[0] + need)
for i, (v, lab) in enumerate(((B_OBS, "same coach"), (B_SWAP, "another coach"))): t = fp.num(cv, XD2, YH0 + i * 4.2, v); fp.note(cv, XD2 + fp.text_w(t) + 1.3, YH0 + i * 4.2, lab)      # the two empty lines at the top of the right column hold the pair of numbers to read against each other
fp.note(cv, XD2 + fp.text_w(t) + 1.3, YH0 + 4.2 + 3.1, "mean of three")

# -------------------- e, analysis two --------------------
fp.panel_label(cv, XE, YT, "e", "How fast it arrives")
fp.line(cv, [XE + 0.5] * 2, [YN - 2.6, YN + 0.2], color=fp.CLUB, lw=fp.LW_RULE); count(XE + 2.6, YN, len(CHANGES), "mid-season changes, pooled")
ER = XF - fp.PANEL_GAP; XS = ER - 24.6                                # right edge of e, left edge of the two signatures (placed right of the small plot so that the names cover no dot)
def _w(s, size, bold=False):
    t_ = cv.text(0, 0, s, fontsize=size, fontweight="bold" if bold else "normal"); w_ = fp.text_w(t_); t_.remove(); return w_
W_EH = max(_w(E_COACH, fp.FS_NAME, True) + 1.4 + _w(f"from match {TARG + 1}", fp.FS_NOTE), _w(E_PRED_COACH, fp.FS_NAME) + 1.4 + _w("before last five", fp.FS_NOTE))
XS = min(XS, XF - 2.0 - W_EH)                                        # with enlarged text the two name lines do not reach into f, the signature column moves left as a whole (not triggered at the base text size)
strip(cv, XS, YR[0], C_TARG, US, SD); header(XS, YR[0], E_COACH, f"from match {TARG + 1}", bold=True)
strip(cv, XS, YR[2], C_BASE, US, SD); header(XS, YR[2], E_PRED_COACH, "before last five")
yy = lambda v: YR[2] + np.asarray(v) * (YR[0] - YR[2])                # the average lines of the two signatures, extended to the left, are 1 and 0 on the axis
for y, lab in ((YR[0], "1"), (YR[2], "0")): fp.line(cv, [XE + 3.0, XS - 0.9], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1); fp.small(cv, XE, y + 0.9, lab)
XP0 = XE + 4.6; DX = (XS - 2.6 - XP0) / (PRE + N_FIRST - 1 + 1.6); xpre = XP0 + np.arange(PRE) * DX; xpost = XP0 + (PRE + 1.6 + np.arange(N_FIRST)) * DX
fp.line(cv, xpre, yy(S_PRE), color=fp.CLUB, lw=fp.LW_FINE, z=5); fp.line(cv, xpost, yy(S_POST), color=fp.COACH, lw=fp.LW_FINE, z=5)
for x, v in zip(xpre, S_PRE): fp.dot(cv, x, float(yy(v)), color=fp.CLUB, size=2.8)
for x, v in zip(xpost[1:], S_POST[1:]): fp.dot(cv, x, float(yy(v)), color=fp.COACH, size=2.8)
ym_ = float(yy(PRE_MEAN)); fp.line(cv, [xpre[0] - 0.8, xpre[-1] + 0.8], [ym_] * 2, color=fp.CLUB, lw=fp.LW_RULE, z=4)       # mean of the last five matches
fp.line(cv, [xpre[-1] + 0.8, xpost[0]], [ym_] * 2, color=fp.CLUB, lw=fp.LW_HAIR, z=3)
fp.line(cv, [xpost[0]] * 2, [ym_, float(yy(S_POST[0]))], color=fp.COACH, lw=fp.LW_KEY, z=6, cap="round"); fp.dot(cv, xpost[0], float(yy(S_POST[0])), color=fp.COACH, size=4.6)      # reading
fp.num(cv, xpost[0] - 1.4, float(yy(0.56)), fp.fmt(S_POST[0] - PRE_MEAN, 2, plus=True), ha="right")
fp.note(cv, xpre.mean(), YR[2] + 3.4, "last five", ha="center"); fp.note(cv, xpost.mean(), YR[2] + 3.4, "first ten", ha="center")

# -------------------- f, analysis three --------------------
fp.panel_label(cv, XF, YT, "f", "Can it be forecast")
fp.dot(cv, XF + 0.9, YN - 1.1, color=fp.INK, size=3.4); xe = count(XF + 2.9, YN, len(APPTS), "appointments"); ring(cv, xe + 3.0, YN - 1.1); count(xe + 4.9, YN, len(HELD), "held out")
XR = XF + SW + 4.2
strip(cv, XF, YR[0], D_A, US, SD); r0 = header(XF, YR[0], SURNAME[COACH], OLD_CLUB, bold=True)
strip(cv, XF, YR[2], D_P, US, SD); r2 = header(XF, YR[2], SURNAME[PRED], NEW_CLUB)
xs = strip(cv, XF, YR[1], D_E, US, SD, color=fp.GREY); xe = header(XF, YR[1], "Expected"); fp.dot(cv, xe + 2.4, YR[1] - UP - 1.3 - 0.85, color=fp.INK, size=2.0); t = fp.note(cv, xe + 3.6, YR[1] - UP - 1.3, "first ten")
XR = max(XR, max(r0, r2, xe + 3.6 + fp.text_w(t)) + 2.2)            # with enlarged text the vertical ruler on the right moves beyond the right end of the three text lines (XR unchanged at the base text size)
for x, v in zip(xs, D_Y): fp.dot(cv, x, YR[1] - v * SD, color=fp.INK, size=2.0)
# one continuous vertical line serves as the ruler, the club under the predecessor at the bottom (0) and the coach's last team at the top (1); claret and dark blue meet at the middle, where a short tick faces the expected signature
fp.line(cv, [XR - 1.8, XR, XR], [YR[2], YR[2], YR[1]], color=fp.CLUB, lw=fp.LW_MARK, solid_joinstyle="miter"); fp.line(cv, [XR, XR, XR - 1.8], [YR[1], YR[0], YR[0]], color=fp.COACH, lw=fp.LW_RULE, solid_joinstyle="miter")
fp.line(cv, [XR - 1.8, XR], [YR[1], YR[1]], color=fp.INK, lw=fp.LW_FINE, z=3)
fp.num(cv, XR + 2.0, (YR[2] + YR[1]) / 2 + 1.0, "½"); fp.num(cv, XR + 2.0, (YR[0] + YR[1]) / 2 + 1.0, "½")
fp.dot(cv, XR, YR[2] - LAM * (YR[2] - YR[0]), color=fp.INK, size=4.6)

# -------------------- g, use --------------------
fp.panel_label(cv, ML, YG, "g", "For a club")
XG0, XG1 = ML + 28.0, W - ML; yl = YG + 3.4; xap = XG0 + 0.30 * (XG1 - XG0); xm = XG0 + 0.62 * (XG1 - XG0)
fp.line(cv, [XG0, XG1], [yl, yl], color=fp.INK, lw=fp.LW_FINE)
for x in (xap, xm): fp.line(cv, [x, x], [yl - 1.0, yl + 1.0], color=fp.INK, lw=fp.LW_FINE)
GW, yg = 4.4, YG - 0.9                                               # width of the small marker before each step, center line of the markers
for x, s in ((XG0, "read the forecast"), (xap + 1.6, "follow the move along it"), (xm + 1.6, "judge points against equal form")): fp.small(cv, x + GW + 1.8, YG, s, color=fp.INK)
for x, d in ((XG0, None), (xap + 1.6, LAM)):                        # the first two steps use the half-and-half ruler of f laid horizontally, the second with a reading dot
    fp.line(cv, [x, x + GW / 2], [yg, yg], color=fp.CLUB, lw=fp.LW_MARK); fp.line(cv, [x + GW / 2, x + GW], [yg, yg], color=fp.COACH, lw=fp.LW_RULE)
    fp.line(cv, [x + GW / 2] * 2, [yg - 0.8, yg + 0.8], color=fp.INK, lw=fp.LW_FINE, z=3)
    if d is not None: fp.dot(cv, x + d * GW, yg, color=fp.INK, size=3.4)
for i, a in enumerate((1.0, 0.55, 0.25)): fp.dot(cv, xm + 1.6 + 0.6 + i * 1.6, yg, color=fp.tint(fp.COACH, a), size=2.8)      # the third step is three small dots for win, draw and loss, dark, medium and light, as in Figure 5d
for x, s in ((XG0, "before appointing"), (xap + 1.6, "first matches"), (xm + 1.6, "later")): fp.note(cv, x, yl + 3.8, s)

texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
sizes = sorted({round(t.get_fontsize(), 1) for t in texts}); assert set(sizes) <= {round(v, 1) for v in (fp.FS_LETTER, fp.FS_TITLE, fp.FS_NAME, fp.FS_AXIS, fp.FS_TICK, fp.FS_NOTE)}, sizes
right = max(t.get_window_extent(fig.canvas.get_renderer()).x1 for t in texts) / fig.dpi / fp.fs.MM; over = [t.get_text() for t in texts if t.get_window_extent(fig.canvas.get_renderer()).x1 / fig.dpi / fp.fs.MM > W - ML + 0.3]; assert not over, over
print("numbers as drawn  " + "  ".join(t.get_text() for t in cv.texts if t.get_gid() == "stat"))
print(f"figure {W:.0f} by {H:.1f} mm  one s.d. is {SD:.2f} mm  rows {RP:.2f} mm apart  font sizes used {sizes}  words in figure {sum(len(re.findall(r'[A-Za-zÀ-ÿ]+', t.get_text())) for t in texts)}")
fp.save(fig, OUT / "fig2_design")

# ====================================================================
# 5. Caption (every number comes from the data and results read above)
# ====================================================================
f2 = lambda v: fp.fmt(v, 2); nperm = f"{vec['n_perm']:,}"
fam_en = ", ".join(str(n) for n in N_FAM[:-1]) + f" and {N_FAM[-1]}"
ssn = sorted(SEASON_EN.values()); assert len(ssn) == N_SEASON
assert PRE == 5 and N_FIRST == 10 and len(alts) == 3                 # written out as words in the caption, "last five", "first ten", "three swaps"
CAPTION = [
 f"<b>Figure 2.</b> Study structure, from event data to club use.",
 f"(a) StatsBomb events, Premier League and LaLiga, {ssn[0]} to {ssn[-1]} ({N_MATCH:,} matches, {N_TM:,} team-matches); dots, one team in one match.",
 f"(b) Per team-match, {len(M)} style measures excluding goals and points, standardized by league season, in families of {fam_en}; dashes, one tenure's matches (darker, that in a); bars, their mean, the signature (scale, 1 s.d.).",
 f"(c) Bars, tenures (a coach's unbroken run at a club); rows, clubs; navy, {len(MOVERS)} coaches with at least {MIN_SPELL} matches at two clubs; ticks, {len(CHANGES)} mid-season changes; dots, {len(APPTS)} appointments after a predecessor of at least {MIN_PRED} matches; rings, {len(HELD)} held-out 2025/26 appointments.",
 f"(d) Distance between a coach's two signatures (mean absolute difference; Iraola, {f2(B_OBS)}) against replacing either tenure by another coach there (mean {f2(B_SWAP)}); {nperm} within-club permutations.",
 f"(e) Matches between the previous coach's signature (0) and the new coach's from match {TARG + 1} (1), dots pooling all {len(CHANGES)} changes, signatures from {E_CLUB} ({E_PRED_COACH} to {E_COACH}); bar, first match minus last-five mean; controls, equally struggling teams keeping their coach.",
 f"(f) Forecast (gray), half club as it was, half coach's last team, against the first ten matches (dots; large dot, position between the two).",
 f"(g) Readings in the order a club meets them.",
 f"Examples only illustrate; navy, coach; claret, club.",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); assert 150 <= n_words <= 220, (n_words, [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION])
cap = OUT / "fig2_design_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
