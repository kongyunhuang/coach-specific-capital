"""
understat_early_vs_later.py, whether an early arrival of style foretells later points in the public data
============================
The analysis plan, written on 2026-11-21 at 03:35 before any result, is plans/understat_early_style_later_points.md.
On the team-match panel of six leagues and five seasons written by code/public_replication.py, and with the
definitions of analysis four of the main sample (plans/board_baseline.md), the script takes the mean position of a new
coach's first 5 matches between the predecessor's style and the style the new coach settles into, and correlates it
(Spearman, two-sided p from 10,000 permutations, interval from 2,000 resamples) with points per match over matches 11
to 20 minus points per match over the predecessor's last 5 matches. The same change in points of teams in the same form
that kept their coach serves as a control. Matches 1 to 10, split-half reliability, the minimum detectable
correlation and a sensitivity check are also reported. Spells, coaching changes and the axis of position follow
code/public_replication.py word for word, and its 140 changes and its first-match jump are reproduced first.

Input   results/public_replication_panel.csv.gz, results/public_replication.json (only to check the reproduction),
        results/board_baseline.json (only the rho of analysis four of the main sample, as a check of direction)
Output  results/understat_early_vs_later.json (the log goes to the screen)

Usage
  python -u code/understat_early_vs_later.py | tee results/understat_early_vs_later.log

Last modified 2026-11-21
"""
import json, time
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]
PRE, MINBASE, NEWMIN, TARG = 5, 5, 15, 10                 # as in public_replication.py
LATER = 20                                                # the new coach manages at least 20 matches
CTRL_BEFORE, CTRL_AFTER = 10, 20                          # a control cut has at least 10 matches before it and at least 20 from it on
N_PERM, N_BOOT, SEED = 10000, 2000, 20261121
t0 = time.time(); rng = np.random.default_rng(SEED)
def log(*a): print(*a, flush=True)

# ---------------- panel, spells and coaching changes (word for word as in public_replication.py) ----------------
tmr = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"])
tmr = tmr.sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
def Z(s): return by_spell[s][DIMS].to_numpy(float)
def PT(s): return by_spell[s]["pts"].to_numpy(float)
log(f"Panel {len(tmr)} rows, {len(spells)} spells")

first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
sp = spells.copy(); sp["care"] = sp.n <= 3; events = []
for cid, gg in sp.groupby("club_id"):
    gg = gg.sort_values("first_date").reset_index(drop=True)
    for i in range(1, len(gg)):
        row = gg.loc[i]
        if not row.first_date > first_club_ls.get((cid, row.first_ls)): continue
        if row.care: continue
        pred = next((gg.loc[j] for j in range(i - 1, -1, -1) if not gg.loc[j].care), None)
        if pred is None: continue
        if pred.coach == row.coach: continue
        events.append(dict(club_id=cid, club=row.club, league_season=row.first_ls, new_spell=row.spell_id, new_coach=row.coach, new_n=int(row.n),
                           pred_spell=pred.spell_id, pred_coach=pred.coach, pred_n=int(pred.n)))
ev = pd.DataFrame(events)
log(f"In-season changes {len(ev)}; with a predecessor of at least 10 and a new coach of at least 15 matches {((ev.pred_n >= PRE + MINBASE) & (ev.new_n >= NEWMIN)).sum()}")

# ---------------- reproduction check (terms and pj of analysis four of public_replication.py) ----------------
def terms(P, Mn):
    if len(P) < PRE + MINBASE or len(Mn) <= TARG: return None
    b = np.nanmean(P[:-PRE], 0); t = np.nanmean(Mn[TARG:], 0); u_ = t - b; den = np.nansum(u_ ** 2)
    if not np.isfinite(den) or den <= 0: return None
    return dict(den=den, b=b, u=u_, pre=np.array([np.nansum((P[-PRE + j] - b) * u_) for j in range(PRE)]),
                post=np.array([np.nansum((Mn[k] - b) * u_) for k in range(min(len(Mn), 10))]))
def pj(T):
    D = sum(t["den"] for t in T); return sum(t["post"][0] for t in T) / D - np.mean([sum(t["pre"][j] for t in T) / D for j in range(PRE)])
sub = ev[(ev.pred_n >= PRE + MINBASE) & (ev.new_n >= NEWMIN)].reset_index(drop=True)
T = [(r, terms(Z(r.pred_spell), Z(r.new_spell))) for r in sub.itertuples()]
T = [(r, t) for r, t in T if t is not None]
jump = pj([t for _, t in T]); ref = json.load(open(RES / "public_replication.json"))["installation"]
log(f"Reproduction, {len(T)} changes (reference {ref['n_events']}), first-match jump {jump:.12f} (reference {ref['jump']:.12f})")
assert len(T) == ref["n_events"] and abs(jump - ref["jump"]) < 1e-9, "does not match public_replication.json, stopping"

# ---------------- per-event variables ----------------
rows = []
for r, t in T:
    N = Z(r.new_spell); Pp, Pn = PT(r.pred_spell), PT(r.new_spell)
    s = np.array([np.nansum((N[k] - t["b"]) * t["u"]) for k in range(len(N))]) / t["den"]
    rows.append(dict(club=r.club, league_season=r.league_season, new_coach=r.new_coach, pred_coach=r.pred_coach, new_n=int(r.new_n), pred_n=int(r.pred_n),
                     early5=float(s[:5].mean()), s_odd=float(s[[0, 2, 4]].mean()), s_even=float(s[[1, 3]].mean()), u2=float(t["den"]),
                     pre5_ppg=float(Pp[-5:].mean()), pre5_pts=float(Pp[-5:].sum()), ppg_1_10=float(Pn[:10].mean()),
                     ppg_11_20=(float(Pn[10:20].mean()) if len(Pn) >= LATER else None)))
for e in rows:
    e["y110"] = e["ppg_1_10"] - e["pre5_ppg"]
    e["y"] = (e["ppg_11_20"] - e["pre5_ppg"]) if e["ppg_11_20"] is not None else None
main = [e for e in rows if e["y"] is not None]
log(f"All events {len(rows)}; main test sample, new coaches who managed at least {LATER} matches, {len(main)}")
log("Main test sample by league " + ", ".join(f"{k} {v}" for k, v in pd.Series([e["league_season"][:3] for e in main]).value_counts().sort_index().items()))

def sp_perm(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); rho = spearmanr(x, y).correlation
    null = np.array([spearmanr(x, rng.permutation(y)).correlation for _ in range(N_PERM)])
    return dict(n=int(len(x)), rho=float(rho), p_two_sided=float((np.sum(np.abs(null) >= abs(rho)) + 1) / (N_PERM + 1)))
def boot_ci(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); n = len(x); bs = []
    for _ in range(N_BOOT):
        i = rng.integers(0, n, n); bs.append(spearmanr(x[i], y[i]).correlation)
    bs = np.array(bs, float)
    return dict(ci95=[float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))], n_boot=N_BOOT, n_nan=int(np.isnan(bs).sum()))

# ---------------- 1. main test ----------------
x_main = [e["early5"] for e in main]; y_main = [e["y"] for e in main]
H1 = sp_perm(x_main, y_main); H1.update(boot_ci(x_main, y_main))
log(f"\n[1] Main test, early5 against matches 11 to 20 minus the predecessor's last 5, n = {H1['n']}, rho = {H1['rho']:+.3f}, two-sided p = {H1['p_two_sided']:.4f}, "
    f"resampling 95% interval [{H1['ci95'][0]:+.3f}, {H1['ci95'][1]:+.3f}]")

# ---------------- 2. control of teams in the same form that kept their coach ----------------
ctrl = []
el = spells[spells.n >= CTRL_BEFORE + CTRL_AFTER]
for s in el.spell_id:
    P = PT(s)
    for c in range(CTRL_BEFORE, len(P) - CTRL_AFTER + 1):
        ctrl.append((s, float(P[c - 5:c].sum()), float(P[c + 10:c + 20].mean() - P[c - 5:c].mean())))
ck = np.array([c[0] for c in ctrl]); cp = np.array([c[1] for c in ctrl]); cd = np.array([c[2] for c in ctrl])
widened = 0
for e in main:
    m = np.abs(cp - e["pre5_pts"]) <= 1
    if m.sum() < 30: m = np.abs(cp - e["pre5_pts"]) <= 2; widened += 1
    e["expected"] = float(cd[m].mean()); e["n_ctrl_used"] = int(m.sum()); e["excess"] = e["y"] - e["expected"]
x_ex = [e["early5"] for e in main]; y_ex = [e["excess"] for e in main]
H2 = sp_perm(x_ex, y_ex); H2.update(boot_ci(x_ex, y_ex))
band = {int(v): dict(n=int((cp == v).sum()), mean_change=float(cd[cp == v].mean())) for v in np.unique(cp)}
H2.update(n_control_cuts=int(len(ctrl)), n_control_spells=int(len(np.unique(ck))), caliper_widened=widened,
          mean_excess=float(np.mean(y_ex)), mean_y=float(np.mean(y_main)), mean_expected=float(np.mean([e["expected"] for e in main])),
          rho_early5_vs_pre5=float(spearmanr(x_main, [e["pre5_ppg"] for e in main]).correlation), control_change_by_pre5_points=band)
log(f"\n[2] Control cut points {H2['n_control_cuts']} ({H2['n_control_spells']} spells), caliper widened to 2 points {widened} times")
log(f"    Main test sample, mean y {H2['mean_y']:+.3f}, mean expected change of teams in the same form that kept their coach {H2['mean_expected']:+.3f}, mean excess {H2['mean_excess']:+.3f}")
log(f"    rho of early5 and pre5 = {H2['rho_early5_vs_pre5']:+.3f}")
log(f"    Controlled test, early5 against the excess, n = {H2['n']}, rho = {H2['rho']:+.3f}, two-sided p = {H2['p_two_sided']:.4f}, resampling 95% interval [{H2['ci95'][0]:+.3f}, {H2['ci95'][1]:+.3f}]")
log("    Controls by total points over the previous 5 matches (count, mean change on the same definition) " + "; ".join(f"{k} points {v['n']} {v['mean_change']:+.2f}" for k, v in band.items()))

# ---------------- 3. matches 1 to 10 ----------------
H3 = sp_perm([e["early5"] for e in rows], [e["y110"] for e in rows])
log(f"\n[3] early5 against matches 1 to 10 minus the predecessor's last 5, n = {H3['n']}, rho = {H3['rho']:+.3f}, two-sided p = {H3['p_two_sided']:.4f}")

# ---------------- 4. size of the noise ----------------
r_half = float(spearmanr([e["s_odd"] for e in rows], [e["s_even"] for e in rows]).correlation)
n_m = len(main); r_mde = float(np.tanh(2.802 * np.sqrt(1.06 / (n_m - 3))))
med = float(np.median([e["u2"] for e in main])); half = [e for e in main if e["u2"] >= med]
S_main = sp_perm([e["early5"] for e in half], [e["y"] for e in half])
S_ctrl = sp_perm([e["early5"] for e in half], [e["excess"] for e in half])
H4 = dict(split_half=dict(n=len(rows), r_half=r_half, spearman_brown=float(2 * r_half / (1 + r_half))), mde=dict(n=n_m, alpha=0.05, power=0.8, r_mde=r_mde),
          sensitivity_large_u=dict(u2_median=med, main=S_main, control=S_ctrl))
log(f"\n[4] Split-half reliability, matches 1, 3 and 5 against matches 2 and 4, rho = {r_half:+.3f}, stepped up to five matches {H4['split_half']['spearman_brown']:+.3f} (n = {len(rows)})")
log(f"    Minimum detectable correlation (n = {n_m}, two-sided 0.05, power 0.8) {r_mde:.3f}")
log(f"    Sensitivity, the {len(half)} events with |u|^2 at or above the median {med:.3f}, main test rho = {S_main['rho']:+.3f}, p = {S_main['p_two_sided']:.4f}; controlled test rho = {S_ctrl['rho']:+.3f}, p = {S_ctrl['p_two_sided']:.4f}")

# ---------------- 5. list of events and comparison with the main sample ----------------
bb = json.load(open(RES / "board_baseline.json"))["early_vs_later"]["early5_vs_ppg11_20_minus_pre5"]
log(f"\nMain sample (StatsBomb), analysis four, n = {bb['n']}, rho = {bb['rho']:+.3f}, p = {bb['p_two_sided']:.3f}; here n = {H1['n']}, rho = {H1['rho']:+.3f}, direction " + ("the same" if np.sign(bb["rho"]) == np.sign(H1["rho"]) else "opposite"))
keep = ["club", "new_coach", "pred_coach", "league_season", "new_n", "pred_n", "early5", "u2", "pre5_ppg", "pre5_pts", "ppg_11_20", "y", "expected", "n_ctrl_used", "excess"]
listing = [{k: e[k] for k in keep} for e in sorted(main, key=lambda e: -e["early5"])]
for e in listing[:5] + listing[-5:]:
    log(f"  {e['new_coach'][:26]:26s} {e['club'][:24]:24s} {e['league_season']}  early5 {e['early5']:+.2f}  |u|^2 {e['u2']:.3f}  predecessor's last 5 {e['pre5_ppg']:.2f}  11-20 {e['ppg_11_20']:.2f}  excess {e['excess']:+.2f}")

OUT = dict(note="Analysis plan in plans/understat_early_style_later_points.md; the data are the panel written by code/public_replication.py, with points from the Understat scores", seed=SEED, n_perm=N_PERM,
           reproduction=dict(n_events=len(T), jump=float(jump), ref_n_events=ref["n_events"], ref_jump=ref["jump"]),
           sample=dict(in_season_changes=int(len(ev)), all_events=len(rows), main_sample=len(main)),
           main_test=H1, control_test=H2, window_1_10=H3, noise=H4,
           statsbomb_main_sample=dict(n=bb["n"], rho=bb["rho"], p_two_sided=bb["p_two_sided"], same_sign=bool(np.sign(bb["rho"]) == np.sign(H1["rho"]))),
           deviations_from_prereg=[], events_main_sample=listing)
json.dump(OUT, open(RES / "understat_early_vs_later.json", "w"), indent=2, ensure_ascii=False, default=float)
log(f"\nWritten {(RES / 'understat_early_vs_later.json').relative_to(ROOT)} in {time.time() - t0:.0f} s")
