"""
fig6_card_accuracy.py, Figure 6 of the paper, how accurate the hiring expectation card is, plus its caption file
============================
Composite figure 180 mm wide, with seven rows by four family rulers across the top and two panels in the left column and
one in the right column below.
a, the main panel. One row per appointment (seven), one column per style family (Restricting the opponent, Pressing,
  Build-up, Chance creation, in the order of fig1_heldout_cards), one ruler per cell drawn with fig1_heldout_cards.ruler_cell.
  The claret tick is the club under the predecessor, the navy tick the new coach's last team, the heavy black tick the card's
  expectation midway between them and the ink dot the new coach's first 10 matches. Right points toward the new coach's last
  team on every ruler, the four columns share one scale and the claret ticks of each column line up, so a dot left of its
  claret tick means the direction was wrong. When a dot falls outside the end ticks, a finer dashed line in the same gray
  extends the ruler to it (the reach option of ruler_cell), so that the reader sees which column the dot belongs to.
  Each row starts with the coach and the new club, and below them the predecessor and where the coach came from. The right
  end of each row gives the appointment's share of the way λ (on 33 measures, 0 is the club under the predecessor and 1 the
  coach's last team), under the column head λ. The 0.5 s.d. scale bar is drawn once. The gray band of plus or minus
  0.15 s.d. is not drawn, because it is the 80th percentile of the errors of these same 28 cells.
b, how fast the part the coach brings arrives. Four rows, after 1, 3, 5 and 10 matches. Each row has a claret hill of λ over
  all 1,854 ways of mismatching the records of the seven appointments (the claret of c, meaning another coach's record), a
  dot for the pooled λ of the seven and a thin line for the 95% interval from 20,000 resamples of appointments; a dot beyond
  the central 95% of its hill is ink, otherwise gray (as in d). A very pale vertical line at 0.5 is the card's expectation,
  and the last column gives the pooled λ under the head λ, as in a. The axis is named Share of the way (as in Figure 1).
  The numbers come from results/halfway_by_match.json and halfway_by_match_null.npz and are recomputed here from the
  match-level data as a check.
c, pooled forecast error of the seven appointments, drawn like one hill of Figure 3c. The claret hill holds the errors of the
  1,854 ways of giving the appointments another coach's record, the faint lines at its foot are those 1,854 values, the navy
  dot is the card's own error and the segment from the dot to the mismatch mean is the reading; each of the three other
  methods has a short ink tick named through a thin elbow line.
d, early readings. Ten rows. The top seven, in the order of a, give the percentile of the appointment's move along the card
  direction among teams that kept their coach, as three dots of growing size at 3, 5 and 10 matches; dots beyond the 90th
  percentile are ink, the others gray. Below the separator are the three held-out 2025/26 appointments as open circles, with
  the 2 to 7 matches they have so far.
b sits above c in the left column; d takes the right column, whose left edge lines up with the claret ticks of the Pressing
column in a.
The script writes the caption from the result files as plain English text in one paragraph. Drawing comes from
figstyle_p and a single ruler from fig1_heldout_cards.ruler_cell; the script adds a hill with a selectable color
(mountain, drawn like fp.mountain) and an open circle (ring) for held-out appointments. With --write-similarity it also
correlates pressing surfaces and writes results/card_surface_similarity.json (a descriptive table that is not drawn and
not shipped; tenures are written as the labels of pressing_surfaces.tenure_labels); without it the pressure cache is not
touched and no result file is written.
Text sizes are scaled by FIG_TEXT_SCALE (set in figstyle_f.py, default 1.3, the size printed in the paper). With enlarged
text the column gaps of a are set one by one when a column head is wider than its column (taking the largest whole-mm scale
that fits), the name under 1 on the axis of b moves right so that it does not sit under 0.5, the names of 0 and 1 and the
axis name of b move down, and the line spacing of the note and number in c and of the names of the three methods grows with
the text; the canvas keeps its height. At FIG_TEXT_SCALE=1 none of this is triggered.

Input   shipped in results/
          halfway_ruler.json (λ of the seven appointments, numerators, denominators, pooled value, bootstrap settings)
          halfway_by_match.json, halfway_by_match_null.npz (the four rows of b, pooled λ, bootstrap interval, 1,854 mismatches)
          hiring_cards.json (the seven appointments on the four families, last team, predecessor, first ten matches, direction)
          early_read_and_card_baselines.json (early readings and percentiles, errors of the four methods and the mismatches)
          heldout_2025_26.json (family values of the three held-out appointments, used only for recomputation)
          reliability_results.csv (selects the 33 measures)
        licensed, not shipped
          data/panel.parquet, data/spells.parquet (recomputation and spells)
          the pressure cache, read by pressing_surfaces.load_pressures only with --write-similarity
        code
          figstyle_p.py (style), fig1_heldout_cards.py (ruler_cell, family names, finish), style_taxonomy.py (families),
          pressing_surfaces.py (imported by fig1_heldout_cards, used here only with --write-similarity)
Output  figures/fig6_card_accuracy.png (300 dpi), figures/fig6_card_accuracy.pdf, figures/fig6_card_accuracy_caption.txt
        results/card_surface_similarity.json (only with --write-similarity; not shipped)

Usage
  python code/fig6_card_accuracy.py
  python code/fig6_card_accuracy.py --out <dir>                    writes the PNG, PDF and caption to another directory
  python code/fig6_card_accuracy.py --write-similarity             also write the pressing-surface correlation table (--sigma 5 changes the kernel width)
  FIG_TEXT_SCALE=1 python code/fig6_card_accuracy.py               draw at the base text size

Last modified 2026-11-27
"""
import itertools, json, re, sys
sys.dont_write_bytecode = True                                       # do not add files to code/__pycache__
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "code"))
import figstyle_p as fp
import fig1_heldout_cards as C                                            # draws nothing on import; supplies the single ruler, the family names and the finishing step
from style_taxonomy import FAMILY, FAMILY_ORDER
from matplotlib.patches import Polygon

DATA, RES = ROOT / "data", ROOT / "results"
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = Path(arg("--out", ROOT / "figures")); WRITE_SIM = "--write-similarity" in sys.argv

# ====================================================================
# 1. Loading (display names are only abbreviated, values are unchanged)
# ====================================================================
CLUB_SHORT = {"AFC Bournemouth": "Bournemouth", "West Ham United": "West Ham", "Wolverhampton Wanderers": "Wolves", "Tottenham Hotspur": "Tottenham"}
SURNAME = {"Jagoba Arrasate": "Arrasate", "García Pimienta": "García Pimienta", "Andoni Iraola": "Iraola", "David Moyes": "Moyes", "Gary O'Neil": "O'Neil",
           "Graham Potter": "Potter", "Julen Lopetegui": "Lopetegui", "Lopetegui": "Lopetegui", "Sean Dyche": "Dyche", "Javier Aguirre": "Aguirre",
           "Quique Sánchez Flores": "Sánchez Flores", "Thomas Frank": "Frank", "Nuno Herlander Simões Espírito Santo": "Nuno", "Angelos Postecoglou": "Postecoglou"}
FLIP = {"team_match_ppda", "team_match_opp_passing_ratio", "team_match_op_passes_conceded", "team_match_deep_progressions_conceded",
        "team_match_gk_long_pass_ratio", "team_match_np_shot_distance"}   # as in hiring_card.py and early_read_and_card_baselines.py; after flipping, higher means more pressing or more possession
KS, P_ARRIVED, N_FIRST = (3, 5, 10), 0.90, 10                        # match counts of the readings in d, the percentile that counts as arrived, number of the new coach's first matches used in a
ORDER = C.ORDER                                                      # the four columns of a, in the order of Figure 1c
SIGMA_DRAW = float(arg("--sigma", 8.0))                              # used only with --write-similarity, standard deviation of the Gaussian kernel for the pressing surfaces (yd)
SIM_JSON = RES / "card_surface_similarity.json"                      # written only with --write-similarity

ruler = json.load(open(RES / "halfway_ruler.json")); hc = json.load(open(RES / "hiring_cards.json"))
hb = json.load(open(RES / "halfway_by_match.json")); hbn = np.load(RES / "halfway_by_match_null.npz"); KB = (1, 3, 5, 10)      # the four rows of b
er = json.load(open(RES / "early_read_and_card_baselines.json")); ho = json.load(open(RES / "heldout_2025_26.json"))
cards = [c for c in hc["cards"] if c["predecessor"]]; pooled = ruler["pooled"]; base = er["card_baselines"]["study_window"]
rj = {(r["coach"], r["to_club"]): r for r in ruler["appointments"]}; cd = {(r["coach"], r["to_club"]): r for r in er["card_direction"]}
assert len(cards) == len(rj) == 7 and set(rj) == {(c["coach"], c["to_club"]) for c in cards} and len(cd) == 10
assert set(ORDER) == set(FAMILY_ORDER) and len(ORDER) == 4

# the 33 measures per match, standardized within league season and flipped (algorithm as in early_read_and_card_baselines.py)
panel = pd.read_parquet(DATA / "panel.parquet"); spells = pd.read_parquet(DATA / "spells.parquet"); pan0 = panel.copy()
M = pd.read_csv(RES / "reliability_results.csv").query("r_SB > 0.4").metric.tolist(); assert len(M) == 33
panel["pass_completion"] = panel["team_match_successful_passes"] / panel["team_match_passes"]
df = panel.sort_values(["team_id", "match_date", "match_id"])
g = df.groupby("league_season")[M]; Fz = (df[M] - g.transform("mean")) / g.transform("std") * np.array([-1.0 if c in FLIP else 1.0 for c in M])
ok = df.spell_id.notna().to_numpy(); dfo = df[ok].reset_index(drop=True); IDX = dfo.groupby("spell_id").indices      # row numbers of each spell in time order
F = {sid: Fz.to_numpy()[ok][idx] for sid, idx in IDX.items()}
FAM_I = {f: [i for i, m in enumerate(M) if FAMILY[m] == f] for f in FAMILY_ORDER}
famvec = lambda row: np.array([np.nanmean(row[FAM_I[f]]) for f in FAMILY_ORDER])

# the three spells of each of the seven appointments (coach's previous spell, predecessor's spell, new spell), selected as appts in card_coarse_ablation.py
sp = spells.sort_values(["club_id", "first_date"]).reset_index(drop=True); big = sp[sp.n_matches >= 15]; appts = {}
for cid, gg in big.sort_values("first_date").groupby("coach_id"):
    gg = gg.sort_values("first_date").reset_index(drop=True)
    for i in range(len(gg) - 1):
        a, b = gg.iloc[i], gg.iloc[i + 1]
        if a.club_id == b.club_id: continue
        prevs = sp[(sp.club_id == b.club_id) & (sp.first_date < b.first_date) & (sp.coach_id != cid)].sort_values("first_date")
        if len(prevs) and prevs.iloc[-1].n_matches >= 10: appts[(a.coach_name, b.club_name)] = (a.spell_id, prevs.iloc[-1].spell_id, b.spell_id)
assert set(appts) == set(rj), sorted(appts)

# candidate cut points in spells without a coach change (the reference of d), algorithm as in analysis two of early_read_and_card_baselines.py
PRE, MINBASE, NEWMIN = er["params"]["PRE"], er["params"]["MINBASE"], 15
cand_pre, cand_post = [], {k: [] for k in (2, 3, 4, 5, 7, 10)}
for sid in spells[spells.n_matches >= PRE + MINBASE + NEWMIN].spell_id:
    for c in range(PRE + MINBASE, len(F[sid]) - NEWMIN + 1):
        cand_pre.append(famvec(np.nanmean(F[sid][:c], axis=0)))
        for k in cand_post: cand_post[k].append(famvec(np.nanmean(F[sid][c:c + k], axis=0)))
cand_pre = np.array(cand_pre); cand_post = {k: np.array(v) for k, v in cand_post.items()}
assert len(cand_pre) == er["params"]["n_candidates"] == 2220
def read(p, a, x, k):
    """Move S along the card direction (0 is the predecessor's position, 1 the position the card predicts) and its percentile among the cut points of unchanged spells"""
    d = 0.5 * a - 0.5 * p; dd = float(d @ d); s = float((x - p) @ d / dd); return s, float((((cand_post[k] - cand_pre) @ d / dd) < s).mean())

def cells(c):
    """One row of four cells in a; right points toward the new coach's last team in every cell (sign convention as in fig1_heldout_cards.load_cards), gap is the distance between the two inputs and moved the move over the first ten matches (s.d.)"""
    out = {}
    for f in ORDER:
        q = c["families"][f]; a_, p_, y_ = q["coach_prior"], q["predecessor"], q["actual_first10"]; sgn = 1.0 if a_ >= p_ else -1.0
        out[f] = dict(gap=sgn * (a_ - p_), moved=sgn * (y_ - p_), right=bool(q["direction_vs_predecessor"]["correct"]))
    return out

rows = []
for c in cards:
    key = (c["coach"], c["to_club"]); r = rj[key]; s_old, s_pred, s_new = appts[key]
    a33, p33, y33 = np.nanmean(F[s_old], axis=0), np.nanmean(F[s_pred], axis=0), np.nanmean(F[s_new][:N_FIRST], axis=0)
    a, p, y = (np.array([c["families"][f][k] for f in FAMILY_ORDER]) for k in ("coach_prior", "predecessor", "actual_first10"))
    rows.append(dict(key=key, coach=c["coach"].strip(), club=CLUB_SHORT.get(c["to_club"], c["to_club"]), pred=SURNAME[c["predecessor"].strip()],
                     last=CLUB_SHORT.get(c["from_club"], c["from_club"]), s_old=s_old, s_pred=s_pred, s_new=s_new,
                     lam=r["lam"], num=r["numerator"], den=r["denominator"], gap=r["gap_rms"], a=a, p=p, y=y, cell=cells(c),
                     pct={k: cd[key]["null_percentile"][str(k)] for k in KS}, S={k: cd[key]["S"][str(k)] for k in KS},
                     recomputed=dict(lam=float(((y33 - p33) * (a33 - p33)).sum() / ((a33 - p33) ** 2).sum()), fam=(famvec(a33), famvec(p33), famvec(y33)),
                                     read={k: read(p, a, famvec(np.nanmean(F[s_new][:k], axis=0)), k) for k in KS})))
rows.sort(key=lambda r: -r["lam"])                                   # the one that moved furthest on top
held = []
for c in ho["primary"]["cards"]:
    key = (c["coach"], c["to_club"]); k = c["n_new"]; r = cd[key]; assert r["sample"] == "held_out" and r["n_new"] == k
    a, p, y = (np.array([c["families"][f][q] for f in FAMILY_ORDER]) for q in ("coach_prior", "predecessor", "actual"))
    held.append(dict(key=key, coach=SURNAME[c["coach"]], k=k, pct=r["null_percentile"][str(k)], S=r["S"][str(k)], recomputed=read(p, a, y, k)))
held.sort(key=lambda r: -r["pct"])
HELD_CLUB = {"Nottingham Forest": "Forest", "West Ham United": "West Ham", "Tottenham Hotspur": "Tottenham"}

# bootstrap distribution of the pooled λ with the seed and count stored in halfway_ruler.json (resampling appointments, summing numerators and denominators separately before dividing)
num, den = (np.array([rj[k][q] for k in rj]) for q in ("numerator", "denominator"))
idx = np.random.default_rng(pooled["seed"]).integers(0, 7, (pooled["n_boot"], 7)); boot = num[idx].sum(1) / den[idx].sum(1)

# b, pooled λ over the first k matches, interval from resampling appointments and the 1,854 mismatches, algorithm as in halfway_by_match.py (33 measures, whole spells for the coach's previous spell and the predecessor, first k matches of the new spell)
DER = [q for q in itertools.permutations(range(7)) if all(q[i] != i for i in range(7))]
A33 = np.array([np.nanmean(F[appts[k][0]], axis=0) for k in rj]); P33 = np.array([np.nanmean(F[appts[k][1]], axis=0) for k in rj])
BYK = {}
for k in KB:
    Yk = np.array([np.nanmean(F[appts[key][2]][:k], axis=0) for key in rj]); nk = ((Yk - P33) * (A33 - P33)).sum(1); dk = ((A33 - P33) ** 2).sum(1)
    bk = nk[idx].sum(1) / dk[idx].sum(1)
    Lk = np.array([((Yk - P33) * (A33[list(q)] - P33)).sum() / ((A33[list(q)] - P33) ** 2).sum() for q in DER])
    BYK[k] = dict(own=float(nk.sum() / dk.sum()), ci=np.percentile(bk, [2.5, 97.5]), null=Lk, q975=float(np.percentile(Lk, 97.5)))

# errors of the four methods and of the 1,854 mismatches, algorithm as in analysis three of early_read_and_card_baselines.py
A, P, Y = (np.array([[c["families"][f][k] for f in FAMILY_ORDER] for c in cards]) for k in ("coach_prior", "predecessor", "actual_first10"))
mae = lambda pred: float(np.mean(np.abs(Y - pred)))
err = dict(keep=mae(P), import_coach=mae(A), equal_blend=mae(0.5 * A + 0.5 * P), shrink_half=mae(0.5 * P))
placebo = np.array([mae(0.5 * A[list(q)] + 0.5 * P) for q in DER])

# ====================================================================
# 2. Check against the result files (every number on the figure is recomputed here)
# ====================================================================
print("numbers on the figure, recomputed against the result files")
for r in rows:
    q = r["recomputed"]; assert abs(q["lam"] - r["lam"]) < 1e-9 and abs(r["num"] / r["den"] - r["lam"]) < 1e-12, r["coach"]
    for v, w in zip(q["fam"], (r["a"], r["p"], r["y"])): assert np.allclose(v, w, atol=1e-9), r["coach"]       # the family means on the cards can be recomputed from the match-level data
    for k in KS: assert abs(q["read"][k][0] - r["S"][k]) < 1e-9 and abs(q["read"][k][1] - r["pct"][k]) < 1e-12, (r["coach"], k)
    for f in ORDER: assert (r["cell"][f]["moved"] > 0) == r["cell"][f]["right"] and r["cell"][f]["gap"] >= 0, (r["coach"], f)      # a dot right of the claret tick is exactly a correct direction in the result file
    print(f"  a  {r['coach']:<16s} lambda {r['lam']:.4f} drawn as {fp.fmt(r['lam'], 2)}  recomputed from 33 measures {q['lam']:.4f}  MATCH   " +
          "  ".join(f"{f} gap {r['cell'][f]['gap']:.3f} moved {r['cell'][f]['moved']:+.3f}" for f in ORDER))
    print(f"  d  {r['coach']:<16s} percentile at 3, 5, 10 matches " + " ".join(f"{100 * r['pct'][k]:.1f}" for k in KS) + "  MATCH")
n_cells = sum(len(r["cell"]) for r in rows); n_right = sum(v["right"] for r in rows for v in r["cell"].values())
assert n_cells == 28 and n_right == sum(q["direction_vs_predecessor"]["correct"] for c in cards for q in c["families"].values()) == 25, (n_cells, n_right)
print(f"  a  dots right of the claret tick {n_right} of {n_cells}, misses " + ", ".join(f"{SURNAME[r['coach']]} {C.FAM_EN[f]}" for r in rows for f in ORDER if not r["cell"][f]["right"]))
for r in held:
    assert abs(r["recomputed"][0] - r["S"]) < 1e-9 and abs(r["recomputed"][1] - r["pct"]) < 1e-12, r["coach"]
    print(f"  d  {r['coach']:<16s} held out, {r['k']} matches, percentile {100 * r['pct']:.1f}  MATCH")
lam_pool = float(num.sum() / den.sum()); ci = np.percentile(boot, [2.5, 97.5])
assert abs(lam_pool - pooled["lam"]) < 1e-12 and np.allclose(ci, pooled["ci95"], atol=1e-12) and pooled["resample_unit"] == "appointment" and len(boot) == 20000
assert abs(min(r["lam"] for r in rows) - pooled["min_of_seven"]) < 1e-12 and abs(max(r["lam"] for r in rows) - pooled["max_of_seven"]) < 1e-12
print(f"  b  pooled lambda {lam_pool:.4f}  bootstrap 95% {ci[0]:.4f} to {ci[1]:.4f}  MATCH")
for k in KB:
    r_, h_ = BYK[k], hb["by_k"][str(k)]
    assert abs(r_["own"] - h_["own"]) < 1e-9 and np.allclose(r_["ci"], h_["own_ci95"], atol=1e-12) and np.allclose(r_["null"], hbn[f"k{k}"], atol=1e-9), k
    assert abs(r_["null"].mean() - h_["null_mean"]) < 1e-9 and abs(r_["q975"] - h_["null_q025_q975"][1]) < 1e-9, k
    print(f"  b  {k:>2d} matches  lambda {r_['own']:.4f}  95% {r_['ci'][0]:.3f} to {r_['ci'][1]:.3f}  mismatched mean {r_['null'].mean():.3f}  97.5th {r_['q975']:.3f}  "
          f"at or above {(r_['null'] >= r_['own']).mean():.4f}  MATCH")
assert abs(BYK[10]["own"] - lam_pool) < 1e-9 and np.allclose(BYK[10]["ci"], ci, atol=1e-12)
for k in err: assert abs(err[k] - base[k]) < 1e-12, k
assert len(placebo) == base["n_derangements"] == 1854 and abs(placebo.mean() - base["placebo_mae_mean"]) < 1e-12 and abs(placebo.min() - base["placebo_mae_min"]) < 1e-12
n_better = int((placebo <= err["equal_blend"]).sum()); assert n_better == 0 and base["p_placebo_le_real"] == 0
assert [f"{v:.3f}" for v in (placebo.mean(), placebo.min(), err["equal_blend"], err["shrink_half"], err["keep"], err["import_coach"])] == ["0.194", "0.128", "0.121", "0.157", "0.193", "0.201"]
print(f"  c  card {err['equal_blend']:.4f}  shrink {err['shrink_half']:.4f}  keep {err['keep']:.4f}  copy {err['import_coach']:.4f}  "
      f"mismatched mean {placebo.mean():.4f} min {placebo.min():.4f} max {placebo.max():.4f}  at or below card {n_better} of {len(placebo)}  MATCH")

# correlation table of pressing surfaces (descriptive, not drawn), computed and written only with --write-similarity
if WRITE_SIM:
    import pressing_surfaces as PF
    Pr, _ = PF.load_pressures(pan0); raw_dev, _, _, _ = PF.build_surfaces(pan0, Pr)
    pan10 = pan0.copy(); pan10["spell_id"] = pan10["spell_id"].astype(object)
    for r in rows:      # in a copy of the panel the new coach's first ten matches are temporarily marked as a separate spell and passed to the same build_surfaces
        first = dfo.iloc[IDX[r["s_new"]][:N_FIRST]]; assert len(first) == N_FIRST and first.team_id.nunique() == 1 and first.match_date.is_monotonic_increasing
        m = (pan10.team_id == first.team_id.iloc[0]) & pan10.match_id.isin(first.match_id); assert m.sum() == N_FIRST and (pan0.spell_id[m] == r["s_new"]).all()
        pan10.loc[m, "spell_id"] = r["s_new"] + "@first"
    raw10, _, _, n10 = PF.build_surfaces(pan10, Pr)
    for r in rows:
        assert n10[r["s_new"] + "@first"] == N_FIRST and r["s_old"] in raw_dev and r["s_pred"] in raw_dev
        raw3 = [raw_dev[r["s_pred"]], raw10[r["s_new"] + "@first"], raw_dev[r["s_old"]]]
        r["sim"] = {}
        for s in sorted({5.0, 8.0, SIGMA_DRAW}):
            zc, zm, za = (PF.smooth(z, s) for z in raw3)
            r["sim"][s] = dict(r_club=PF.corr(zm, zc), r_coach=PF.corr(zm, za), r_half=PF.corr(zm, 0.5 * zc + 0.5 * za))
    best = {s: sum(r["sim"][s]["r_half"] > max(r["sim"][s]["r_club"], r["sim"][s]["r_coach"]) for r in rows) for s in rows[0]["sim"]}
    LBL = PF.tenure_labels(spells)                                   # tenures are written as labels, without StatsBomb identifiers
    for s in best:
        print(f"  similarity  kernel {s:.0f} yd, half of each is the highest of the three correlations in {best[s]} of 7 rows  " +
              "  ".join(f"{SURNAME[r['coach']]} {r['sim'][s]['r_club']:+.2f}/{r['sim'][s]['r_coach']:+.2f}/{r['sim'][s]['r_half']:+.2f}" for r in rows))
    json.dump(dict(note="Pressing surfaces of the seven appointments of the hiring expectation card. Observed is the new coach's first ten matches; predecessor and coach's last team use whole tenures. A surface is pressures per match per 10-yard square minus the league average of the same season, "
                        "smoothed with a Gaussian kernel, with Pearson correlations over 120 by 80 cells of 1 yd. r_club is observed against predecessor, r_coach observed against coach's last team, r_half observed against half of each. Descriptive only.",
                   source="code/fig6_card_accuracy.py --write-similarity", n_first=N_FIRST, sigma_drawn_yd=SIGMA_DRAW,
                   n_rows_half_highest={f"sigma{s:.0f}": int(v) for s, v in best.items()},
                   appointments=[dict(coach=r["coach"], to_club=r["key"][1], predecessor_spell=LBL[r["s_pred"]], coach_last_spell=LBL[r["s_old"]], new_spell=LBL[r["s_new"]],
                                      n_predecessor=int(len(F[r["s_pred"]])), n_coach_last=int(len(F[r["s_old"]])), lam=r["lam"],
                                      **{f"sigma{s:.0f}": {k: round(float(v), 4) for k, v in d.items()} for s, d in r["sim"].items()}) for r in rows]),
              open(SIM_JSON, "w"), indent=1, ensure_ascii=False)
    print("  similarity  table written", SIM_JSON)

# ====================================================================
# 3. Two drawing helpers added on top of figstyle_p (colors, line widths and font sizes come from figstyle_p)
# ====================================================================
SOFT = fp.GREY                                                       # readings not beyond the 90th percentile, one step lighter than the ink marks
def mountain(cv, xmap, values, y, k, color):
    """Layered hill drawn exactly like fp.mountain, only with the light steps of color (fp.mountain has claret built in)"""
    gx, d = fp.density(values); xs, yt = np.asarray(xmap(gx), float), y - d * k
    for pc, a_ in zip(fp.BANDS, (0.10, 0.21, 0.36)):
        lo, hi = np.quantile(values, [(1 - pc) / 2, (1 + pc) / 2]); m = (gx >= lo) & (gx <= hi)
        cv.add_patch(Polygon(np.c_[np.r_[xs[m], xs[m][::-1]], np.r_[yt[m], np.full(m.sum(), y)]], closed=True, lw=0, fc=fp.tint(color, a_), zorder=2))
    mu = float(values.mean()); xm = float(xmap(mu)); fp.line(cv, [xm, xm], [y, y - float(np.interp(mu, gx, d)) * k], color="white", lw=fp.LW_MARK, z=2.5)
    cv.plot(xs, yt, color=fp.tint(color, 0.62), lw=0.35, solid_capstyle="round", solid_joinstyle="round", zorder=3)
def ring(cv, x, y, color=fp.INK, size=4.6, z=8):
    """Open circle, a held-out 2025/26 appointment (marker convention of figstyle_f)"""
    return cv.plot(x, y, ls="none", color=color, marker="o", ms=size, mfc="white", mec=color, mew=0.8, zorder=z)

# ====================================================================
# 4. Layout in mm. Vertical first (the canvas height depends only on it), then the four columns of a by the width of the row heads, then b and c in the lower left column and d in the lower right
# ====================================================================
fp.setup()
W = 180.0; ML = fp.MARGIN; XR = W - ML                              # page margin, right edge
YA = 6.8                                                             # panel title baseline of a; the four column heads and the λ head share it (as in Figure 1c)
RA = 10.0                                                            # row step of a
Y1 = YA + fp.TITLE_GAP + C.TICK_EXP                                  # row line of the first ruler; the top of the expectation tick sits fp.TITLE_GAP below the title baseline
NAME_DY, NOTE_DY = -0.9, 3.0                                         # baselines of the two lines of row-head text relative to the row line, centered on it together
YS = Y1 + 6 * RA + 5.0                                               # scale bar
A_END = YS + 0.8 + 0.8                                               # baseline of the last text in a (the 0.5 s.d. by the scale bar) plus 0.8, computed as in the other panels
YHB = A_END + fp.PANEL_GAP + 2.2                                     # panel title baseline of b and d in the lower half
HHB, RB = 3.6, 5.6; YBR = [YHB + fp.TITLE_GAP + HHB + i * RB for i in range(len(KB))]      # peak height of the hills in b, row step, row lines of the four rows
YAXB = YBR[-1] + 3.4; YB_END = YAXB + 13.2 + 0.8                     # axis of b and its last text line (the axis name)
YHC = YB_END + fp.PANEL_GAP + 2.2                                    # panel title baseline of c
HC = 5.6; YC1 = YHC + fp.TITLE_GAP - 0.8 + 1.7; YPC = YC1 + 3.7 + 1.7 + HC      # peak height of the hill (as in Figure 3c), baseline of the note above the peak, baseline of c
YL = [YPC + 6.2, YPC + 9.0 + 2.8 * (fp.fs.TEXT_SCALE - 1)]          # the names of the three methods in c, on two lines whose spacing grows with the text size (6.2 and 9.0 at the base size)
YAXC = YPC + 9.0 + 4.6                                               # axis of c; the percentile axis of d is at the same height (with enlarged text the second line of names moves down, the axis stays and the canvas does not grow)
H = round(YAXC + 9.7 + 3.0, 1)                                       # the baseline of the last text (the axis name) is 3 mm above the bottom edge, as in Figure 1
assert H <= 200, H
fig, cv = fp.fig_mm(W, H)

# -------------------- a, rulers for seven appointments by four families (main panel) --------------------
title_a = fp.panel_label(cv, ML, YA, "a", "Seven appointments")
head_r = []                                                          # right edges of the two lines of row-head text
for i, r in enumerate(rows):
    y = Y1 + i * RA; t = fp.name(cv, ML, y + NAME_DY, r["coach"]); s = fp.small(cv, ML + fp.text_w(t) + 1.6, y + NAME_DY, r["club"])
    n = fp.note(cv, ML, y + NOTE_DY, f"after {r['pred']}, from {r['last']}"); head_r.append(max(ML + fp.text_w(t) + 1.6 + fp.text_w(s), ML + fp.text_w(n)))
lam_t = [fp.num(cv, XR, Y1 + i * RA + 1.0, r["lam"], ha="right") for i, r in enumerate(rows)]      # λ at the right end of each row, vertically centered on the ruler (like the family names of Figure 1)
lam_h = fp.small(cv, XR, YA, "λ", ha="right", color=fp.INK)
DOT_R, GC_MIN = 1.1, 9.0                                             # dot radius (5.6 pt diameter plus white edge), minimum mm between columns (clearly more than a dot falls left of its claret tick, so that the dot reads as part of its own column)
lo = {f: min(0.0, min(r["cell"][f]["moved"] for r in rows)) for f in ORDER}
hi = {f: max(max(r["cell"][f]["gap"], r["cell"][f]["moved"]) for r in rows) for f in ORDER}
X0 = max(head_r) + 5.0; X1 = XR - max(fp.text_w(t) for t in lam_t) - 5.0      # left and right limits available to the four ruler columns
span = sum(hi[f] - lo[f] for f in ORDER)
SCA = float(np.floor((X1 - X0 - 3 * GC_MIN - 8 * DOT_R) / span))   # mm per 1 s.d. in a, rounded down to whole mm, the remainder shared among the three column gaps
GC = (X1 - X0 - 8 * DOT_R - SCA * span) / 3; assert GC >= GC_MIN, GC
XO, x = [], X0                                                       # position of the claret tick of each of the four columns (aligned across rows)
for f in ORDER: XO.append(x + DOT_R - lo[f] * SCA); x += (hi[f] - lo[f]) * SCA + 2 * DOT_R + GC
heads = [fp.small(cv, xo, YA, C.FAM_EN[f], color=fp.INK) for f, xo in zip(ORDER, XO)]       # column heads left-aligned to the claret tick
GCS = [GC] * 3                                                       # the three column gaps, equal by default
HW, WL = [fp.text_w(t) for t in heads], fp.text_w(lam_h)
heads_fit = lambda xo: all(xo[j] + HW[j] + 3.0 < (xo[j + 1] if j < 3 else XR - WL) for j in range(4))
if not heads_fit(XO):                                                # with enlarged text a column head is wider than its column and reaches the next head or λ, so each gap is set on its own and the largest whole-mm scale that fits is taken (not triggered at the base text size)
    for sca in range(int(SCA), 0, -1):
        lim = min(X1, XR - WL - 3.05 - HW[3] + hi[ORDER[3]] * sca + DOT_R)                  # upper limit for the right end of the last column, whose head stays at least 3 mm from λ
        mins = [max(GC_MIN, HW[j] + 3.05 - (hi[ORDER[j]] - lo[ORDER[j + 1]]) * sca - 2 * DOT_R) for j in range(3)]      # each gap is at least GC_MIN and keeps the head of its column 3 mm from the next column
        spare = lim - (X0 + span * sca + 8 * DOT_R + sum(mins))
        if spare >= 0: break
    a_, b_ = min(mins), max(mins) + spare                            # the space left over first widens the narrowest gaps until they are equal, then all of them together
    for _ in range(60): m_ = (a_ + b_) / 2; a_, b_ = (m_, b_) if sum(max(v, m_) - v for v in mins) < spare else (a_, m_)
    SCA, GCS = float(sca), [max(v, a_) for v in mins]; GC = min(GCS)
    XO, x = [], X0
    for j, f in enumerate(ORDER): XO.append(x + DOT_R - lo[f] * SCA); x += (hi[f] - lo[f]) * SCA + 2 * DOT_R + (GCS[j] if j < 3 else 0.0)
    for t, xo in zip(heads, XO): t.set_x(xo)
    assert GC >= GC_MIN and XO[3] + hi[ORDER[3]] * SCA + DOT_R <= X1 + 1e-9, (GCS, XO)
for j in range(4):                                                   # at least 3 mm between column heads and between the last head and λ
    nxt = XO[j + 1] if j < 3 else XR - fp.text_w(lam_h); assert XO[j] + fp.text_w(heads[j]) + 3.0 < nxt, (ORDER[j], XO[j] + fp.text_w(heads[j]), nxt)
assert XO[0] > ML + fp.LETTER_DX + fp.text_w(title_a) + 4.0, "the first column head overlaps the panel title"
for xo in XO: fp.line(cv, [xo, xo], [Y1 - C.TICK_EXP - 0.6, Y1 + 6 * RA + C.TICK_EXP + 0.6], color=fp.LGREY, lw=fp.LW_HAIR, z=1)      # zero line of each column, so that a dot left of it is read as part of that column
for i, r in enumerate(rows):
    for f, xo in zip(ORDER, XO): C.ruler_cell(cv, xo, Y1 + i * RA, r["cell"][f]["gap"], r["cell"][f]["moved"], sc=SCA, reach=True)      # when a dot falls outside the end ticks, a fine gray dashed line extends the ruler to it
fp.line(cv, [XO[0], XO[0] + 0.5 * SCA], [YS, YS], color=fp.GREY, lw=fp.LW_FINE)          # the scale bar is drawn once, the four columns share the scale (drawn as in Figure 1)
for x in (XO[0], XO[0] + 0.5 * SCA): fp.line(cv, [x, x], [YS - 0.7, YS + 0.7], color=fp.GREY, lw=fp.LW_FINE)
fp.note(cv, XO[0] + 0.5 * SCA + 1.8, YS + 0.8, "0.5 s.d.")

# vertical guides of the lower half; the left edge of d in the right column lines up with the claret ticks of the Pressing column in a, and b and c take the space to its left
XD0, XD1 = XO[1], XR; XC0, XC1 = ML, XD0 - fp.PANEL_GAP
assert 80 < XD0 < 110, XD0
lab_b = [f"{k} match" + ("es" if k > 1 else "") for k in KB]; XB0 = ML + max(fp.text_w(fp.small(cv, -50, -50, s)) for s in lab_b) + 3.5      # width of the row heads of b (measured off the canvas first)
XB1 = XC1 - fp.text_w(fp.num(cv, -50, -50, 0.66)) - 4.0; V0, V1 = 0.0, 1.25        # ends of the axis of b, leaving room on the right for the number at the row end
rx = lambda v: XB0 + (np.asarray(v) - V0) / (V1 - V0) * (XB1 - XB0)  # axis of b
dx = lambda v: XD0 + np.asarray(v) * (XD1 - XD0)                     # percentile axis of d
fig_note = f"a  {SCA:.0f} mm per s.d., column gap {' '.join(f'{g:.1f}' for g in sorted(set(GCS)))} mm, claret ticks at " + ", ".join(f"{x:.1f}" for x in XO)

# -------------------- b, the seven pooled, one axis --------------------
for t in [t for t in cv.texts if t.get_position()[0] < 0]: t.remove()          # temporary text used to measure widths
fp.panel_label(cv, ML, YHB, "b", "All seven, by match")
fp.small(cv, XC1, YHB, "λ", ha="right", color=fp.INK)                # column head, as in a
KH = HHB / max(fp.peak(BYK[k]["null"]) for k in KB)                  # the four hills share one height factor, so their areas are equal and the narrowest peaks at HHB
fp.line(cv, [float(rx(0.5))] * 2, [YBR[0] - HHB - 0.6, YAXB], color=fp.LGREY, lw=fp.LW_HAIR, z=1)      # the card's expectation
for k, y, s in zip(KB, YBR, lab_b):
    r_ = BYK[k]; col = fp.INK if r_["own"] > r_["q975"] else SOFT
    fp.small(cv, ML, y + 0.85, s, color=fp.INK); fp.line(cv, [XB0, XB1], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1)
    fp.mountain(cv, rx, r_["null"], y, KH)
    fp.line(cv, [float(rx(r_["ci"][0])), float(rx(r_["ci"][1]))], [y, y], color=col, lw=fp.LW_MARK, z=6, cap="round")
    fp.dot(cv, float(rx(r_["own"])), y, color=col, size=5.0); fp.num(cv, XC1, y + 1.0, r_["own"], ha="right")
    assert float(rx(r_["ci"][1])) < XB1 and float(rx(r_["null"].max())) < XB1, k
fp.line(cv, [XB0, XB1], [YAXB, YAXB], color=fp.INK, lw=fp.LW_FINE, z=3)
tick_b = {}
for v in (0.0, 0.5, 1.0): fp.line(cv, [float(rx(v))] * 2, [YAXB, YAXB + 1.0], color=fp.INK, lw=fp.LW_FINE, z=3); tick_b[v] = fp.small(cv, float(rx(v)), YAXB + 5.3, fp.fmt(v, 1), ha="center")
YNB = YAXB + 8.6 + 1.5 * (fp.fs.TEXT_SCALE - 1)                       # baseline of the names of 0 and 1, moved down with enlarged text to leave nearly 1 mm to the tick numbers and to the axis name (8.6 at the base text size)
fp.note(cv, XB0 - 1.3, YNB, "club as it was"); t = fp.note(cv, float(rx(1.0)) + 1.3, YNB, "coach's last team", ha="right")      # who 0 and 1 are on the axis
over = float(rx(0.5)) + fp.text_w(tick_b[0.5]) / 2 + 2.0 - (t.get_position()[0] - fp.text_w(t))   # with enlarged text the name of 1 reaches left under 0.5 and would read as naming 0.5, so it moves right, at most to the right edge of the left column (not triggered at the base text size)
if over > 0: t.set_x(min(t.get_position()[0] + over, XC1)); assert t.get_position()[0] - fp.text_w(t) > float(rx(0.5)) + fp.text_w(tick_b[0.5]) / 2 + 1.0, "the name of 1 reaches under 0.5"
fp.axis_name(cv, (XB0 + XB1) / 2, YAXB + 13.2 + 1.0 * (fp.fs.TEXT_SCALE - 1), "Share of the way")    # same name as the reading rows of Figures 1 and S3; with enlarged text it moves down with the line above, into the space between b and c, and the canvas does not grow

# -------------------- c, against other methods --------------------
E0, E1 = 0.08, 0.28; ex = lambda v: XC0 + (np.asarray(v) - E0) / (E1 - E0) * (XC1 - XC0)
fp.panel_label(cv, ML, YHC, "c", "Other forecasts")
fp.line(cv, [XC0, XC1], [YPC] * 2, color=fp.LGREY, lw=fp.LW_HAIR, z=1); fp.mountain(cv, ex, placebo, YPC, HC / fp.peak(placebo))
cv.vlines(ex(placebo), YPC + 0.7, YPC + 1.8, color=fp.MOUNT_EDGE, lw=fp.LW_HAIR, alpha=0.22, zorder=2)        # one faint line for each of the 1,854 mismatches
xo, xm = float(ex(err["equal_blend"])), float(ex(placebo.mean())); fp.reading(cv, xo, xm, YPC, size=6.2)
fp.note(cv, xm, YC1 - 3.7 * (fp.fs.TEXT_SCALE - 1), "another coach's record", ha="center"); fp.num(cv, xm, YPC - HC - 1.7, float(placebo.mean()), ha="center")      # the spacing between the note and the number below it grows with the text, the note moving up (unchanged at the base text size)
fp.num(cv, xo, YPC - 2.6, err["equal_blend"], ha="center", bold=True); fp.note(cv, xo, YPC - 2.6 - 3.5 * fp.fs.TEXT_SCALE, "forecast", ha="center")      # likewise
for v, s, yl, side in ((err["shrink_half"], "shrink by half", YL[0], -1), (err["import_coach"], "copy last team", YL[0], 1), (err["keep"], "keep predecessor", YL[1], -1)):
    x = float(ex(v)); fp.line(cv, [x, x], [YPC + 0.3, YPC + 2.9], color=fp.INK, lw=fp.LW_MARK, z=6); t = fp.callout(cv, x, YPC + 2.0, yl, s, side=side)
    assert XC0 - 0.5 <= t.get_position()[0] - (fp.text_w(t) if side < 0 else 0) and t.get_position()[0] + (fp.text_w(t) if side > 0 else 0) <= XC1 + 0.5, s      # names stay inside the left column
fp.ruler(cv, ex, E0, E1, YAXC, (0.10, 0.15, 0.20, 0.25), "Forecast error (s.d.)", minor=(0.125, 0.175, 0.225), nd=2)

# -------------------- d, readings of the first matches --------------------
YHD, YAXD = YHB, YAXC; YD0 = YHD + fp.TITLE_GAP - 0.8 + 1.7 + 5.4  # panel title baseline of d, axis row, row line of the first row
SEP = 1.6; QD = (YAXD - 4.4 - SEP - YD0) / 9; assert QD >= 5.5, QD   # extra space around the separator, row step (ten rows filling the space down to the axis)
fp.panel_label(cv, XD0, YHD, "d", "First matches")
fp.note(cv, XD1, YD0 - 5.4, "after 3, 5 and 10 matches", ha="right")
x90 = float(dx(P_ARRIVED)); fp.line(cv, [x90] * 2, [YD0 - 3.6, YAXD], color=fp.GREY, lw=fp.LW_FINE, z=1)
TRAIL = dict(zip(KS, ((-2.8, 2.5), (-1.4, 3.4), (0.0, 5.0))))        # upward offset from the row line and dot size of the readings at 3, 5 and 10 matches
shade = lambda p: fp.INK if p > P_ARRIVED else SOFT
for i, r in enumerate(rows):
    y = YD0 + i * QD; t = fp.small(cv, XD0, y + 0.85, SURNAME[r["coach"]], color=fp.INK)
    fp.line(cv, [XD0 + fp.text_w(t) + 1.5, XD1], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1)
    fp.line(cv, [float(dx(r["pct"][k])) for k in KS], [y + TRAIL[k][0] for k in KS], color=shade(r["pct"][10]), lw=fp.LW_FINE, z=5, solid_joinstyle="round")
    for k in KS: fp.dot(cv, float(dx(r["pct"][k])), y + TRAIL[k][0], color=shade(r["pct"][k]), size=TRAIL[k][1], z=8 if k == 10 else 7)
YSEP = YD0 + 6 * QD + (QD + SEP) / 2; fp.line(cv, [XD0, XD1], [YSEP] * 2, color=fp.LGREY, lw=fp.LW_HAIR)
for j, r in enumerate(held):
    y = YD0 + (7 + j) * QD + SEP; t = fp.small(cv, XD0, y + 0.85, r["coach"], color=fp.INK); t2 = fp.note(cv, XD0 + fp.text_w(t) + 1.6, y + 0.85, f"{HELD_CLUB[r['key'][1]]}, {r['k']} matches")      # the club name keeps the Nuno row from being read as Forest
    fp.line(cv, [XD0 + fp.text_w(t) + 1.6 + fp.text_w(t2) + 1.5, XD1], [y, y], color=fp.LGREY, lw=fp.LW_HAIR, z=1); ring(cv, float(dx(r["pct"])), y, color=shade(r["pct"]))
fp.line(cv, [XD0, XD1], [YAXD, YAXD], color=fp.INK, lw=fp.LW_FINE, z=3)
for v in (0, 0.5, P_ARRIVED, 1.0):
    fp.line(cv, [float(dx(v))] * 2, [YAXD, YAXD + 1.0], color=fp.INK, lw=fp.LW_FINE, z=3); fp.small(cv, float(dx(v)), YAXD + 5.3, f"{100 * v:.0f}", ha="center")
for v in (0.25, 0.75): fp.line(cv, [float(dx(v))] * 2, [YAXD, YAXD + 0.6], color=fp.INK, lw=fp.LW_FINE, z=3)
fp.axis_name(cv, (XD0 + XD1) / 2, YAXD + 9.7, "Percentile, unchanged teams")

drawn = [t.get_text() for t in cv.texts if t.get_gid() == "stat"]
assert [t.get_text() for t in lam_t] == [fp.fmt(r["lam"], 2) for r in rows], [t.get_text() for t in lam_t]      # the λ at the row ends are the values in the result file
print(f"figure {W:.0f} by {H:.1f} mm  {fig_note}  b and c {XC1 - XC0:.1f} mm wide, d {XD1 - XD0:.1f} mm wide, d row step {QD:.2f} mm")
print("numbers as drawn  " + "  ".join(drawn))
C.finish(fig, OUT / "fig6_card_accuracy")                            # check font sizes against the figstyle_p scale, print the word count and save

# ====================================================================
# 5. Caption (all numbers come from the results read above)
# ====================================================================
f2, f3 = (lambda v: fp.fmt(v, 2)), (lambda v: fp.fmt(v, 3))
b3, b2, b1 = (int(round(v * 100)) for v in fp.BANDS[::-1]); nboot, nder, ncand = f"{len(boot):,}", f"{len(placebo):,}", f"{len(cand_pre):,}"
kh = sorted(r["k"] for r in held); assert (kh[0], kh[-1]) == (2, 7)
CAPTION = [
 f"<b>Figure 6.</b> Seven teams moved about halfway from the club's previous style toward their new coach's last team, and a half-and-half forecast erred less than the alternatives.",
 f"(a) Rulers in within-season s.d.; claret tick, the club under its previous coach; navy tick, the coach's last team; "
  f"black tick, the card's expectation midway between them; dot, the first {N_FIRST} matches, moving toward the last team on {n_right} of {n_cells} rulers.",
 f"At each row's end, λ = Σ(y−p)(a−p) / Σ(a−p)² over {len(M)} standardized measures, the share of the way from the predecessor (p, 0) to the last team (a, 1) covered by those matches (y).",
 f"(b) λ after {KB[0]}, {KB[1]}, {KB[2]} and {KB[3]} matches (dot; line, 95% bootstrap interval; black, beyond the central {b1}% of the hill) "
  f"against all {nder} ways of giving each appointment another coach's record (hill); vertical line, the card's expectation.",
 f"(c) Mean absolute forecast error (s.d.) across appointments and families, {f3(err['equal_blend'])}, against the same {nder} reassignments (hill, ticks; mean {f3(placebo.mean())}, minimum {f3(placebo.min())}) "
  f"and against the predecessor shrunk halfway to the league average ({f3(err['shrink_half'])}), kept ({f3(err['keep'])}) or replaced by the coach's last team ({f3(err['import_coach'])}).",
 f"(d) Percentile of the move along the forecast direction after {KS[0]}, {KS[1]} and {KS[2]} matches (growing dots) among {ncand} windows of teams keeping their coach; black, beyond the {int(P_ARRIVED * 100)}th; "
  f"open circles, three held-out 2025/26 appointments.",
]
for e in CAPTION: assert not re.search(r"[:\uff1a\u2014\u2013]", e), e
TEXT = " ".join(re.sub(r"<[^>]+>", "", e) for e in CAPTION)       # the caption as plain text in one paragraph, without the bold tags
n_words = len(TEXT.split()); assert 160 <= n_words <= 220, (n_words, [len(re.sub(r"<[^>]+>", "", e).split()) for e in CAPTION])
cap = OUT / "fig6_card_accuracy_caption.txt"; cap.write_text(TEXT + "\n", encoding="utf-8")
print(f"caption  {len(CAPTION)} sentences, about {n_words} English words, saved {cap}")
