"""
two_term_forecast.py, an out-of-sample test of the two-term forecast in the public data
============================
The analysis plan, written on 2026-11-21 at 14:26 before any result, is plans/fitted_two_term_forecast.md.
On the 121 Understat appointments and their four coarse measures, five forecasts of the first ten matches of the new
spell are compared, keeping the club's previous style, shrinking halfway and the midpoint card (these three estimate
nothing), the regression-only forecast y = p + g(0 - p) and the two-term forecast y = p + b_c(a - p) + b_m(0 - p)
(the coefficients of the last two are fitted by least squares on the training folds only). The main version leaves
out one league at a time and the secondary version one coach at a time. The main test is a paired sign-flip test of
the two-term forecast against the regression-only forecast with an interval from resampling coaches; a placebo with
reassigned coaches follows, and the full-sample coefficients are applied unchanged to the seven appointments of the
main data and to the three held-out appointments (description only). The appointments are rebuilt word for word as
in code/understat_share_of_way.py.

Input   results/public_replication_panel.csv.gz, results/public_replication.json (to check the reproduction),
        results/hiring_cards.json, results/heldout_2025_26.json (step 5, only their family means are read)
Output  results/two_term_forecast.json, results/two_term_forecast.log

Usage
  python -u code/two_term_forecast.py

Last modified 2026-11-21
"""
import json, time, itertools
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]
N_FLIP, N_BOOT, N_SHUF, SEED = 10000, 10000, 2000, 20261123
t0 = time.time(); rng = np.random.default_rng(SEED)
LOG = open(RES / "two_term_forecast.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

# ---------------- panel, spells and appointments (word for word as in understat_share_of_way.py) ----------------
log(f"[stage 0] reading the panel, {time.strftime('%Y-%m-%d %H:%M:%S')}")
tmr = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"])
tmr = tmr.sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
def Z(s): return by_spell[s][DIMS].to_numpy(float)
sv = tmr.groupby("spell_id")[DIMS].mean()
sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3; appts = []
for r in sp_all[sp_all.n >= 10].itertuples():
    prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
    preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
    if not len(prior) or not len(preds): continue
    pr = preds.iloc[-1]
    if pr.coach == r.coach or pr.n < 10: continue
    appts.append(dict(coach=r.coach, club=r.club, league_season=r.first_ls, a=sv.loc[prior.iloc[-1].spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy(),
                      y=np.nanmean(Z(r.spell_id)[:10], axis=0)))
A = np.array([x["a"] for x in appts]); P = np.array([x["p"] for x in appts]); Y = np.array([x["y"] for x in appts])
coach = np.array([x["coach"] for x in appts]); league = np.array([x["league_season"].split("_")[0] for x in appts])
n = len(appts)

log("\n[stage 1] reproduction check")
ref = json.load(open(RES / "public_replication.json"))["hiring_card"]
card_ref = float(np.mean(np.abs(Y - 0.5 * (A + P))))
ok = bool(n == 121 and n == ref["n_appointments"] and abs(card_ref - ref["mae"]["equal_blend"]) <= 1e-9)
log(f"Appointments {n} (reference {ref['n_appointments']}), midpoint card error {card_ref:.12f} (reference {ref['mae']['equal_blend']:.12f}), leagues {sorted(set(league))}")
if not ok:
    log("Reproduction check failed, stopping"); LOG.close(); raise SystemExit(1)
log("Reproduction check passed")

# ---------------- fitting and forecasts ----------------
def fit_two(a, p, y):
    x1, x2, t = (a - p).ravel(), (0 - p).ravel(), (y - p).ravel()
    S = np.array([[x1 @ x1, x1 @ x2], [x1 @ x2, x2 @ x2]]); r = np.array([x1 @ t, x2 @ t])
    bc, bm = np.linalg.solve(S, r); return float(bc), float(bm)
def fit_reg(p, y):
    x2, t = (0 - p).ravel(), (y - p).ravel(); return float((x2 @ t) / (x2 @ x2))
def cv_predict(a, groups):
    """Folds by groups; returns the held-out forecasts of the two-term and regression-only versions and the coefficients of each fold"""
    T = np.empty_like(Y); R = np.empty_like(Y); coefs = {}
    for g in np.unique(groups):
        te = groups == g; tr = ~te
        bc, bm = fit_two(a[tr], P[tr], Y[tr]); gg = fit_reg(P[tr], Y[tr])
        T[te] = P[te] + bc * (a[te] - P[te]) + bm * (0 - P[te]); R[te] = P[te] + gg * (0 - P[te])
        coefs[str(g)] = dict(b_c=bc, b_m=bm, g=gg, n_test=int(te.sum()))
    return T, R, coefs
def per_app(F): return np.mean(np.abs(Y - F), axis=1)
FIXED = dict(keep=per_app(P), shrink_half=per_app(0.5 * P), midpoint=per_app(0.5 * (A + P)), copy=per_app(A))

names, cidx = np.unique(coach, return_inverse=True); C = len(names)
FLIPS = rng.choice([-1.0, 1.0], size=(N_FLIP, n))
BOOTW = np.empty((N_BOOT, n))
for it in range(N_BOOT):
    BOOTW[it] = np.bincount(rng.integers(0, C, C), minlength=C)[cidx]
def compare(e_other, e_two, tag):
    """e_other minus e_two; a positive value means the two-term forecast is more accurate"""
    d = e_other - e_two; obs = float(d.mean())
    null = (FLIPS * d).mean(axis=1); p = float((np.sum(null >= obs) + 1) / (N_FLIP + 1))
    bm_ = (BOOTW * d).sum(axis=1) / BOOTW.sum(axis=1); lo, hi = np.percentile(bm_, [2.5, 97.5])
    out = dict(mean_diff=obs, p_one_sided=p, ci95=[float(lo), float(hi)], share_appointments_better=float(np.mean(d > 0)))
    log(f"  {tag}, mean difference {obs:+.4f}, one-sided p = {p:.4f}, coach resampling 95% interval {lo:+.4f} to {hi:+.4f}, share of appointments where the two-term forecast is more accurate {np.mean(d > 0):.3f}")
    return out

OUT = dict(note="Analysis plan in plans/fitted_two_term_forecast.md", generated_by="code/two_term_forecast.py", seed=SEED,
           n_appointments=n, n_coaches=int(C), leagues={k: int(v) for k, v in zip(*np.unique(league, return_counts=True))},
           reproduction=dict(midpoint_mae=card_ref, ref=ref["mae"]["equal_blend"], passed=ok))
full_bc, full_bm = fit_two(A, P, Y); full_g = fit_reg(P, Y)
OUT["full_sample_coefficients"] = dict(b_c=full_bc, b_m=full_bm, g=full_g)
log(f"\nFull-sample coefficients, b_c = {full_bc:.4f}, b_m = {full_bm:.4f}, regression-only g = {full_g:.4f}")

for key, groups, title in (("leave_one_league_out", league, "leaving out one league (main version)"), ("leave_one_coach_out", coach, "leaving out one coach (secondary version)")):
    log(f"\n[stage 2] {title}, {time.time() - t0:.0f} s so far")
    T, R, coefs = cv_predict(A, groups)
    eT, eR = per_app(T), per_app(R)
    mae = dict(two_term=float(eT.mean()), regression_only=float(eR.mean()), **{k: float(v.mean()) for k, v in FIXED.items()})
    log("  mean absolute error, " + ", ".join(f"{k} {v:.4f}" for k, v in mae.items()))
    res = dict(mae=mae, tests=dict(
        two_term_vs_regression_only=compare(eR, eT, "two-term against regression-only"),
        two_term_vs_shrink_half=compare(FIXED["shrink_half"], eT, "two-term against shrinking halfway"),
        two_term_vs_midpoint=compare(FIXED["midpoint"], eT, "two-term against the midpoint card"),
        two_term_vs_keep=compare(FIXED["keep"], eT, "two-term against keeping the club's previous style"),
        regression_only_vs_shrink_half=compare(FIXED["shrink_half"], eR, "regression-only against shrinking halfway (a positive value means the fitted regression term is more accurate)")))
    bcs = [c["b_c"] for c in coefs.values()]; bms = [c["b_m"] for c in coefs.values()]; gs = [c["g"] for c in coefs.values()]
    res["fold_coefficient_ranges"] = dict(b_c=[min(bcs), max(bcs)], b_m=[min(bms), max(bms)], g=[min(gs), max(gs)], n_folds=len(coefs))
    if key == "leave_one_league_out": res["folds"] = coefs
    log(f"  coefficients of the folds, b_c {min(bcs):.3f} to {max(bcs):.3f}, b_m {min(bms):.3f} to {max(bms):.3f}, g {min(gs):.3f} to {max(gs):.3f} ({len(coefs)} folds)")
    OUT[key] = res

# ---------------- placebo with reassigned coaches (leaving out one league) ----------------
log(f"\n[stage 3] placebo with {N_SHUF} reassignments of coaches, {time.time() - t0:.0f} s so far")
real = OUT["leave_one_league_out"]["mae"]["two_term"]; sh = np.empty(N_SHUF); n_redraw = 0
for it in range(N_SHUF):
    while True:
        q = rng.permutation(n)
        for _ in range(100):
            bad = np.where(coach[q] == coach)[0]
            if not len(bad): break
            for i in bad:
                j = rng.integers(n); q[i], q[j] = q[j], q[i]
        if not np.any(coach[q] == coach): break
        n_redraw += 1
    Ts, _, _ = cv_predict(A[q], league); sh[it] = per_app(Ts).mean()
    if (it + 1) % 500 == 0: log(f"    reassignments {it + 1}/{N_SHUF}, {time.time() - t0:.0f} s so far")
OUT["placebo_reassigned_last_teams"] = dict(n=N_SHUF, real=real, mean=float(sh.mean()), p2_5=float(np.percentile(sh, 2.5)), min=float(sh.min()),
                                            share_le_real=float(np.mean(sh <= real)), n_redraw=n_redraw)
log(f"  real {real:.4f}, reassignment mean {sh.mean():.4f}, 2.5th percentile {np.percentile(sh, 2.5):.4f}, minimum {sh.min():.4f}, share not above the real {np.mean(sh <= real):.4f}")

# ---------------- carried over to the main data (descriptive) ----------------
log(f"\n[stage 5] full-sample coefficients applied to the seven appointments and the three held-out appointments of the main data (descriptive), {time.time() - t0:.0f} s so far")
FAM = ("CONCEDED", "OUT", "POSS", "PROG")
def transfer(cards, ykey, tag, test):
    a = np.array([[c["families"][f]["coach_prior"] for f in FAM] for c in cards]); p = np.array([[c["families"][f]["predecessor"] for f in FAM] for c in cards])
    y = np.array([[c["families"][f][ykey] for f in FAM] for c in cards])
    F = dict(two_term=p + full_bc * (a - p) + full_bm * (0 - p), regression_only=p + full_g * (0 - p), midpoint=0.5 * (a + p), shrink_half=0.5 * p, keep=p, copy=a)
    e = {k: np.mean(np.abs(y - v), axis=1) for k, v in F.items()}
    res = dict(n=len(cards), mae={k: float(v.mean()) for k, v in e.items()})
    log(f"  {tag} ({len(cards)}), " + ", ".join(f"{k} {v.mean():.4f}" for k, v in e.items()))
    if test:
        signs = np.array(list(itertools.product([-1.0, 1.0], repeat=len(cards))))
        for other in ("shrink_half", "midpoint"):
            d = e[other] - e["two_term"]; obs = d.mean(); pv = float(np.mean((signs * d).mean(axis=1) >= obs - 1e-12))
            res[f"two_term_vs_{other}"] = dict(mean_diff=float(obs), wins=int(np.sum(d > 0)), p_one_sided_exact=pv)
            log(f"    two-term against {other}, mean difference {obs:+.4f}, more accurate {int(np.sum(d > 0))} times, one-sided p over all signs = {pv:.4f}")
    return res
HC = [c for c in json.load(open(RES / "hiring_cards.json"))["cards"] if c["predecessor"]]
HO = json.load(open(RES / "heldout_2025_26.json"))["primary"]["cards"]
assert len(HC) == 7 and len(HO) == 3
OUT["transfer_to_main_data"] = dict(coefficients=dict(b_c=full_bc, b_m=full_bm, g=full_g),
                                    seven_appointments=transfer(HC, "actual_first10", "seven appointments", True), heldout_three=transfer(HO, "actual", "three held-out appointments", False))

# ---------------- reading as written in the plan ----------------
m = OUT["leave_one_league_out"]["tests"]["two_term_vs_regression_only"]
c1, c2 = m["p_one_sided"] < 0.05, m["ci95"][0] > 0
plac = OUT["placebo_reassigned_last_teams"]["share_le_real"]
level = 2 if (c1 and c2) else (1 if (c1 or c2) else 0)
if plac > 0.05: level = max(0, level - 1)
OUT["reading"] = dict(p_below_0_05=bool(c1), interval_excludes_0=bool(c2), placebo_share_le_real=plac, level=level,
                      text={2: "in leagues left out of the fitting, knowing the coach's last team forecasts better than not knowing it", 1: "consistent in direction but not clear", 0: "out of sample, a forecast that includes the coach's last team cannot be told to be more accurate"}[level])
log(f"\nReading, p below 0.05 {c1}, interval excludes 0 {c2}, placebo share not above the real {plac:.4f}, conclusion {OUT['reading']['text']}")
OUT["deviations"] = []
json.dump(OUT, open(RES / "two_term_forecast.json", "w"), ensure_ascii=False, indent=1)
log(f"\nResult written to {(RES / 'two_term_forecast.json').relative_to(ROOT)}, {time.time() - t0:.0f} s in all"); LOG.close()
