"""
coach_term_and_pretrend_understat.py, the coach term of the two-term regression and the move before the appointment, on the 121 Understat appointments
============================
The analysis plan, written on 2026-11-21 at 12:48 before the computation, is plans/coach_term_before_appointment_heldout_shrinking.md.
This is the public-data part of the full analysis script coach_term_and_pretrend.py (not shipped, reads the licensed
data), taken out of it unchanged so that it runs on the shipped Understat panel alone. On the 121 appointments of
code/understat_share_of_way.py it fits the two-term regression without an intercept, (y_k - p) = beta_coach (a - p) + beta_mean (0 - p), at k = 1, 3, 5
and 10 on the full sample and at k = 3, 5 and 10 on the midseason and season-start subsamples, with reassignments of
other coaches' last teams, intervals from resampling coaches and a noise-corrected k = 10 (analysis one). It then takes
the last 10 matches of the predecessor's spell as the window before the appointment and the earlier matches as p0, and
computes lambda before the appointment (3, 5 and 10 matches), lambda after it on the same p0, and their difference with
an interval from resampling coaches (analysis two). The Understat reproduction check of the full analysis script runs
first and the script stops if it fails.

Left out, because they read the licensed data, are analysis one and two on the seven appointments of the main data,
analysis three (shrinking halfway on the held-out season of 2025/26 under the other standardization) and two of the
three reproduction checks. Their results are in results/coach_term_and_pretrend.json under analysis_1.main,
analysis_1.reading.main, analysis_2.main, analysis_3, reproduction.main_lambda_10 and
reproduction.heldout_sens_z_prev_season. The full analysis script draws the random numbers of the main data from the same
generators as those of Understat, so to reproduce the Understat results digit for digit this script draws the same
numbers in the same order and throws them away (see the comments at stages 3 and 5). The intervals from resampling
coaches are stored here under coach_bootstrap, the same key under which results/coach_term_and_pretrend.json stores
them.

Input   results/public_replication_panel.csv.gz, results/understat_share_of_way.json (reproduction check and the check
        that the reassignments are the same)
Output  results/coach_term_and_pretrend_understat.json, results/coach_term_and_pretrend_understat.log

Usage
  python -u code/coach_term_and_pretrend_understat.py

Last modified 2026-11-27
"""
import json, sys, time
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
KS = [1, 3, 5, 10]; KS_SUB = [3, 5, 10]; MS = [3, 5, 10]
N_DRAW = 10000
SEED_SHUFFLE, SEED_BOOT, SEED_PRE = 20261122, 20261123, 20261124
TOL = 1e-9
PRE_WINDOW, PRE_MIN_EARLIER = 10, 5
# Sizes of the main data that fix how many random numbers the full analysis script draws for it before or between the
# Understat draws. They are counts, not data, and are recorded in results/coach_term_and_pretrend.json
# (analysis_1.main.n_appointments, analysis_1.main.hiring_clubs.n, analysis_2.main.n_appointments).
N_MAIN_APPOINTMENTS, N_MAIN_HIRING_CLUBS, N_MAIN_ANALYSIS_2 = 7, 6, 7
T0 = time.time(); _LOG = [None]

def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    if _LOG[0] is not None: _LOG[0].write(s + "\n"); _LOG[0].flush()
def el(): return f"{time.time() - T0:.0f} s so far"
def pct(x): return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


# ====================================================================
# data, Understat (word for word as in understat_share_of_way.py)
# ====================================================================
DIMS = ["press", "conceded", "retention", "progression"]
def build_understat():
    tmr = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"])
    tmr = tmr.sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
    spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                        n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
    by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
    def Z(s): return by_spell[s][DIMS].to_numpy(float)
    grp = tmr.groupby("spell_id")[DIMS]
    sv = grp.mean(); svar = grp.var(ddof=1) / grp.count()
    first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
    sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3; appts = []
    for r in sp_all[sp_all.n >= 10].itertuples():
        prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
        preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
        if not len(prior) or not len(preds): continue
        pr = preds.iloc[-1]
        if pr.coach == r.coach or pr.n < 10: continue
        appts.append(dict(coach=r.coach, club=r.club, club_id=int(r.club_id), league_season=r.first_ls, first_date=r.first_date, new_spell=r.spell_id,
                          prior_spell=prior.iloc[-1].spell_id, pred_spell=pr.spell_id, pred_coach=pr.coach, pred_n=int(pr.n),
                          a=sv.loc[prior.iloc[-1].spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy()))
    A = np.array([x["a"] for x in appts]); P = np.array([x["p"] for x in appts]); coach = np.array([x["coach"] for x in appts])
    Y = {k: np.array([np.nanmean(Z(x["new_spell"])[:k], axis=0) for x in appts]) for k in KS}
    assert all(np.isfinite(Y[k]).all() for k in KS)
    VA = np.array([svar.loc[x["prior_spell"]].to_numpy().sum() for x in appts]); VP = np.array([svar.loc[x["pred_spell"]].to_numpy().sum() for x in appts])
    assert np.isfinite(VA).all() and np.isfinite(VP).all()
    MID = np.array([bool(x["first_date"] > first_club_ls[(x["club_id"], x["league_season"])]) for x in appts])
    pre = []
    for x in appts:
        g = by_spell[x["pred_spell"]]; Zp = g[DIMS].to_numpy(float); n = len(g)
        rec = dict(coach=x["coach"], club=x["club"], predecessor=x["pred_coach"], n_pred=int(n), n_earlier=int(max(n - PRE_WINDOW, 0)),
                   included=bool(n >= PRE_WINDOW + PRE_MIN_EARLIER), new_first_match=str(x["first_date"].date()), pred_last_match=str(g.date.max().date()))
        assert n == x["pred_n"]
        if rec["included"]:
            w, e = g.iloc[n - PRE_WINDOW:], g.iloc[:n - PRE_WINDOW]
            assert len(w) == PRE_WINDOW and not set(w.game_id) & set(e.game_id)
            assert e.date.max() <= w.date.min() and w.date.max() < x["first_date"] and w.date.max() == g.date.max()
            rec.update(window_first_match=str(w.date.min().date()), window_last_match=str(w.date.max().date()), earlier_last_match=str(e.date.max().date()),
                       p0=np.nanmean(Zp[:n - PRE_WINDOW], axis=0), ypre={m: np.nanmean(Zp[n - m:], axis=0) for m in MS})
            rec["p_recombined_max_abs_diff"] = float(np.max(np.abs((rec["p0"] * (n - PRE_WINDOW) + rec["ypre"][10] * PRE_WINDOW) / n - x["p"])))
        pre.append(rec)
    return dict(A=A, P=P, Y=Y, VA=VA, VP=VP, coach=coach, MID=MID, pre=pre, appts=appts, n_nan_cells=int(tmr[DIMS].isna().sum().sum()))


# ====================================================================
# reassignments and resampling
# ====================================================================
def shuffles(rng, coach, tag):
    """As shuffles() of understat_share_of_way.py, a random permutation, after which any position given the record of its own coach is swapped with a random position, for at most 100 rounds"""
    n = len(coach); Q = np.empty((N_DRAW, n), dtype=np.int64); n_redraw = 0
    for it in range(N_DRAW):
        while True:
            q = rng.permutation(n)
            for _ in range(100):
                bad = np.where(coach[q] == coach)[0]
                if not len(bad): break
                for i in bad:
                    j = rng.integers(n); q[i], q[j] = q[j], q[i]
            if not np.any(coach[q] == coach): break
            n_redraw += 1
        Q[it] = q
        if (it + 1) % 2500 == 0: log(f"    {tag} reassignments {it + 1}/{N_DRAW}, {el()}")
    return Q, n_redraw

def group_weights(rng, groups, tag, unit):
    """Resampling whole groups with replacement (as coach_weights() of understat_share_of_way.py); returns how many times each appointment enters each resample"""
    names, gidx = np.unique(groups, return_inverse=True); C = len(names); W = np.empty((N_DRAW, len(groups)), dtype=np.int64)
    for it in range(N_DRAW):
        W[it] = np.bincount(rng.integers(0, C, C), minlength=C)[gidx]
    same = all(np.all(W[:, gidx == c] == W[:, gidx == c][:, :1]) for c in range(C)); assert same
    log(f"    {tag} {N_DRAW} resamples by {unit} ({C} {unit}s, {len(groups)} appointments), {el()}")
    return W


# ====================================================================
# analysis one, the two-term regression. The normal equations are sums of per-appointment sufficient statistics, so a resample is a weighted sum
# ====================================================================
def solve2(S11, S12, S22, r1, r2):
    """Solves [[S11, S12], [S12, S22]] [beta_coach, beta_mean]' = [r1, r2]'; a determinant that is zero relative to the diagonal counts as singular"""
    S11, S12, S22, r1, r2 = np.broadcast_arrays(*[np.atleast_1d(np.asarray(v, float)) for v in (S11, S12, S22, r1, r2)])
    det = S11 * S22 - S12 ** 2
    sing = ~(np.abs(det) > 1e-12 * np.abs(S11 * S22))
    with np.errstate(divide="ignore", invalid="ignore"):
        bc = (r1 * S22 - r2 * S12) / det; bm = (r2 * S11 - r1 * S12) / det
    bc = np.where(sing, np.nan, bc); bm = np.where(sing, np.nan, bm)
    notpd = sing | (S11 <= 0) | (S22 <= 0) | (det <= 0)
    return bc, bm, sing, notpd

def two_term(tag, A, P, Y, VA, VP, Q, boots, ks):
    """boots maps an interval name to a weight matrix. Each row of Q reassigns a to another appointment's a (with its own V_a)"""
    n, d = A.shape; D = A - P; M = -P
    s11 = (D ** 2).sum(1); s12 = (D * M).sum(1); s22 = (M ** 2).sum(1)
    Dq = A[Q] - P[None, :, :]; S11q = (Dq ** 2).sum((1, 2)); S12q = (Dq * M[None, :, :]).sum((1, 2))
    out = dict(n_appointments=int(n), n_cells=int(n * d), n_swaps=int(len(Q)), S11=float(s11.sum()), S12=float(s12.sum()), S22=float(s22.sum()),
               corr_regressors=float(s12.sum() / np.sqrt(s11.sum() * s22.sum())), by_k={})
    log(f"\n[{tag}] {n} appointments, {n * d} cells, {len(Q)} reassignments; sum (a - p)^2 {s11.sum():.4f}, sum (a - p)(0 - p) {s12.sum():.4f}, sum (0 - p)^2 {s22.sum():.4f}, correlation of the two regressors {out['corr_regressors']:+.3f}")
    keep = {}
    def summarize(bc, bm, bcq, singq, boot_fn):
        real = float(bc[0]); okq = ~singq; v = bcq[okq]
        r = dict(beta_coach=real, beta_mean=float(bm[0]),
                 swap=dict(n_used=int(okq.sum()), n_singular=int(singq.sum()), mean=float(v.mean()), p2_5=float(np.percentile(v, 2.5)), p97_5=float(np.percentile(v, 97.5)),
                           max=float(v.max()), share_ge_real=float(np.mean(v >= real))), intervals={})
        for name, W in boots.items():
            bcb, bmb, singb, notpdb = boot_fn(W); ok = ~singb
            r["intervals"][name] = dict(beta_coach_ci95=pct(bcb[ok]), beta_mean_ci95=pct(bmb[ok]), n_used=int(ok.sum()), n_singular=int(singb.sum()),
                                        n_not_positive_definite=int(notpdb.sum()), beta_coach_ci_excludes_0=bool(not (np.percentile(bcb[ok], 2.5) <= 0 <= np.percentile(bcb[ok], 97.5))),
                                        beta_coach_ci_excludes_swap_mean=bool(not (np.percentile(bcb[ok], 2.5) <= v.mean() <= np.percentile(bcb[ok], 97.5))))
        r["real_above_swap_p97_5"] = bool(real > r["swap"]["p97_5"]); r["abs_swap_mean_above_0_05"] = bool(abs(r["swap"]["mean"]) > 0.05)
        return r
    def show(lead, r):
        s = r["swap"]
        log(f"    {lead}  beta_coach {r['beta_coach']:+.4f}  beta_mean {r['beta_mean']:+.4f}  " + "  ".join(f"{nm} [{x['beta_coach_ci95'][0]:+.4f}, {x['beta_coach_ci95'][1]:+.4f}] (singular {x['n_singular']})" for nm, x in r["intervals"].items())
            + f"  reassignment mean {s['mean']:+.4f}  2.5% {s['p2_5']:+.4f}  97.5% {s['p97_5']:+.4f}  max {s['max']:+.4f}  at or above the real {s['share_ge_real']:.4f} (singular {s['n_singular']})")
    for k in ks:
        R = Y[k] - P; r1 = (D * R).sum(1); r2 = (M * R).sum(1); r1q = (Dq * R[None, :, :]).sum((1, 2))
        bc, bm, sing, _ = solve2(s11.sum(), s12.sum(), s22.sum(), r1.sum(), r2.sum()); assert not sing[0]
        bcq, _, singq, _ = solve2(S11q, S12q, s22.sum(), r1q, r2.sum())
        r = summarize(bc, bm, bcq, singq, lambda W: solve2(W @ s11, W @ s12, W @ s22, W @ r1, W @ r2))
        r["lambda"] = float(r1.sum() / s11.sum()); r["r1"] = float(r1.sum()); r["r2"] = float(r2.sum())
        out["by_k"][str(k)] = r; keep[k] = (r1, r2, r1q); show(f"k = {k:2d}  lambda {r['lambda']:+.4f}", r)
    # the signature noise removed, k = 10 only
    r1, r2, r1q = keep[10]; sVP, sVA = VP.sum(), VA.sum(); VAq = VA[Q].sum(1)
    bc, bm, sing, notpd = solve2(s11.sum() - sVP - sVA, s12.sum() - sVP, s22.sum() - sVP, r1.sum() - sVP, r2.sum() - sVP); assert not sing[0]
    bcq, _, singq, notpdq = solve2(S11q - sVP - VAq, S12q - sVP, s22.sum() - sVP, r1q - sVP, r2.sum() - sVP)
    r = summarize(bc, bm, bcq, singq, lambda W: solve2(W @ s11 - W @ VP - W @ VA, W @ s12 - W @ VP, W @ s22 - W @ VP, W @ r1 - W @ VP, W @ r2 - W @ VP))
    r.update(sum_VP=float(sVP), sum_VA=float(sVA), real_not_positive_definite=bool(notpd[0]), swap_n_not_positive_definite=int(notpdq.sum()),
             noise_share_of_S11=float((sVP + sVA) / s11.sum()), noise_share_of_S22=float(sVP / s22.sum()))
    out["corrected_k10"] = r; show("k = 10 noise removed  ", r)
    log(f"    sum V_p {sVP:.4f}, sum V_a {sVA:.4f}, share of sum (a - p)^2 {r['noise_share_of_S11']:.3f}, share of sum V_p in sum (0 - p)^2 {r['noise_share_of_S22']:.3f}; times the matrix is not positive definite after the correction, reassignments {r['swap_n_not_positive_definite']}, "
        + ", ".join(f"{nm} {x['n_not_positive_definite']}" for nm, x in r["intervals"].items()))
    out["per_appointment"] = dict(s11=s11.tolist(), s12=s12.tolist(), s22=s22.tolist(), VA=VA.tolist(), VP=VP.tolist(),
                                  r1={str(k): keep[k][0].tolist() for k in ks}, r2={str(k): keep[k][1].tolist() for k in ks})
    return out

def read_one(S, ks, ci_names):
    """The reading of analysis one in the plan, checked mechanically. With more than one interval (the main data), every one must exclude 0 for the interval to count as excluding 0"""
    B = {k: S["by_k"][str(k)] for k in ks}; b10 = B[10]; c = S["corrected_k10"]
    def verdict(r):
        above = r["real_above_swap_p97_5"]; ex0 = all(r["intervals"][nm]["beta_coach_ci_excludes_0"] for nm in ci_names)
        return above, ex0, bool(above and ex0)
    a10, e10, ok10 = verdict(b10); ac, ec, okc = verdict(c)
    first = ("beta_coach at k = 10 is above the 97.5th percentile of the reassignments and its interval excludes 0, read as the team still moving beta_coach of the way toward the coach's own last team once regression toward the league average is taken out"
             if ok10 else "beta_coach is not above the 97.5th percentile of the reassignments, or its interval contains 0, so it is written as it is that the move toward the coach's last team cannot be separated from regression toward the league average")
    first_c = ("beta_coach at k = 10 is above the 97.5th percentile of the reassignments and its interval excludes 0, read as the team still moving beta_coach of the way toward the coach's own last team once regression toward the league average is taken out"
               if okc else "beta_coach is not above the 97.5th percentile of the reassignments, or its interval contains 0, so it is written as it is that the move toward the coach's last team cannot be separated from regression toward the league average")
    above = [k for k in ks if B[k]["real_above_swap_p97_5"]]
    excl = {nm: [k for k in ks if B[k]["intervals"][nm]["beta_coach_ci_excludes_swap_mean"]] for nm in ci_names}
    beta = {k: B[k]["beta_coach"] for k in ks}; diff = abs(beta[3] - beta[10]); rising = bool(all(beta[ks[i]] < beta[ks[i + 1]] for i in range(len(ks) - 1)))
    if diff <= 0.10 and B[3]["real_above_swap_p97_5"] and B[10]["real_above_swap_p97_5"]: speed = "about the same after three matches as after ten"
    elif rising and above and above[0] > ks[0] and above == [k for k in ks if k >= above[0]]: speed = "arrives gradually"
    elif max(beta[k] for k in ks if k < 10) > beta[10] and any(k < 10 for k in above) and 10 not in above: speed = "higher first and lower later, reported as it is"
    elif not above: speed = "at no k is the real beta_coach above the 97.5th percentile of the reassignments, so it cannot be told"
    else: speed = "none of the three cases written in the plan, numbers reported as they are"
    big = [k for k in ks if B[k]["abs_swap_mean_above_0_05"]]
    return dict(k10_real_above_swap_p97_5=a10, k10_every_interval_excludes_0=e10, k10_reading=first,
                corrected_k10_real_above_swap_p97_5=ac, corrected_k10_every_interval_excludes_0=ec, corrected_k10_reading=first_c,
                corrected_agrees_with_uncorrected=bool(ok10 == okc),
                conclusion_follows=("the results with and without the noise removed agree in direction" if ok10 == okc else "the results with and without the noise removed disagree in direction; both are reported and the one with the noise removed is taken"),
                final_reading=first_c if ok10 != okc else first,
                ks_abs_swap_mean_above_0_05=big, corrected_k10_abs_swap_mean_above_0_05=c["abs_swap_mean_above_0_05"],
                swap_mean_reading=("the reassignment mean of beta_coach exceeds 0.05 in absolute value, so the two-term regression has not fully absorbed the mechanical part" if (10 in big or c["abs_swap_mean_above_0_05"]) else "the reassignment mean of beta_coach at k = 10 is no larger than 0.05 in absolute value"),
                ks_real_above_swap_p97_5=above, first_k_real_above_swap_p97_5=(above[0] if above else None),
                ks_interval_excludes_swap_mean=excl, first_k_interval_excludes_swap_mean={nm: (v[0] if v else None) for nm, v in excl.items()},
                abs_beta3_minus_beta10=float(diff), beta_rises_with_k=rising, how_fast=speed)


# ====================================================================
# analysis two, before the appointment
# ====================================================================
def pretrend(tag, A, P0, Ypre, Ypost, Q, W, unit):
    n = len(A); D = A - P0; den_i = (D ** 2).sum(1); den = den_i.sum()
    Dq = A[Q] - P0[None, :, :]; den_q = (Dq ** 2).sum((1, 2))
    out = dict(n_appointments=int(n), n_swaps=int(len(Q)), denominator=float(den)); nums = {}
    log(f"\n[{tag}] {n} appointments in this analysis, {len(Q)} reassignments, sum (a - p0)^2 {den:.4f}")
    for name, Yx in [(f"lambda_pre_{m}", Ypre[m]) for m in MS] + [("lambda_post", Ypost)]:
        num_i = ((Yx - P0) * D).sum(1); real = float(num_i.sum() / den); shuf = ((Yx - P0)[None, :, :] * Dq).sum((1, 2)) / den_q; nums[name] = num_i
        s = dict(mean=float(shuf.mean()), p2_5=float(np.percentile(shuf, 2.5)), p97_5=float(np.percentile(shuf, 97.5)), share_ge_real=float(np.mean(shuf >= real)))
        pos = "above the 97.5th percentile of the reassignments" if real > s["p97_5"] else ("below the 2.5th percentile of the reassignments" if real < s["p2_5"] else "within the middle 95% of the reassignments")
        out[name] = dict(real=real, numerator=float(num_i.sum()), swap=s, position=pos)
        log(f"    {name:14s} {real:+.4f}  reassignment mean {s['mean']:+.4f}  2.5% {s['p2_5']:+.4f}  97.5% {s['p97_5']:+.4f}  at or above the real {s['share_ge_real']:.4f}  {pos}")
    dnum = nums["lambda_post"] - nums["lambda_pre_10"]; real = float(dnum.sum() / den); boot = (W @ dnum) / (W @ den_i)
    out["post_minus_pre_10"] = dict(real=real, ci95=pct(boot), resample_unit=unit, n_boot=int(len(boot)), ci_excludes_0=bool(not (np.percentile(boot, 2.5) <= 0 <= np.percentile(boot, 97.5))))
    log(f"    lambda_post - lambda_pre(10) = {real:+.4f}, resampled by {unit} [{out['post_minus_pre_10']['ci95'][0]:+.4f}, {out['post_minus_pre_10']['ci95'][1]:+.4f}]")
    out["per_appointment_numerators"] = {k: v.tolist() for k, v in nums.items()}; out["per_appointment_denominator"] = den_i.tolist()
    return out

def read_two(S, few):
    pos = {m: S[f"lambda_pre_{m}"]["position"] for m in MS}
    if few: overall = "fewer than 5 appointments of the main data are left, so only the numbers are reported, without a conclusion, and Understat is taken as the reference"
    elif all(v == "within the middle 95% of the reassignments" for v in pos.values()): overall = "lambda_pre is within the middle 95% of the reassignments, read as no sign before the appointment that the team was already moving toward this coach's last team"
    elif any(v == "above the 97.5th percentile of the reassignments" for v in pos.values()): overall = "lambda_pre is above the 97.5th percentile of the reassignments, read as the team already moving his way before the appointment, possibly because the club chose the direction first"
    else: overall = "lambda_pre is below the 2.5th percentile of the reassignments, a case for which the plan gives no reading, numbers reported as they are"
    return dict(position_by_m={str(m): v for m, v in pos.items()}, lambda_post_position=S["lambda_post"]["position"], overall=overall,
                ms_above_swap_p97_5=[m for m in MS if pos[m] == "above the 97.5th percentile of the reassignments"], ms_below_swap_p2_5=[m for m in MS if pos[m] == "below the 2.5th percentile of the reassignments"])


# ====================================================================
# main flow
# ====================================================================
def main():
    _LOG[0] = open(RES / "coach_term_and_pretrend_understat.log", "w", encoding="utf-8")
    log(f"[stage 0] reading the data, {time.strftime('%Y-%m-%d %H:%M:%S')}")
    US = build_understat(); log(f"  Understat {len(US['A'])} appointments, {len(set(US['coach']))} coaches, midseason {int(US['MID'].sum())}, season start {int((~US['MID']).sum())}, {US['n_nan_cells']} missing cells of the four measures, {el()}")

    # ---------------- stage 1, the Understat reproduction check, stop if it fails ----------------
    log(f"\n[stage 1] reproduction check, tolerance {TOL:.0e}")
    lam = lambda A, P, Y: float(((Y - P) * (A - P)).sum() / ((A - P) ** 2).sum())
    ref_u = json.load(open(RES / "understat_share_of_way.json")); lam_u = {k: lam(US["A"], US["P"], US["Y"][k]) for k in KS}
    R2 = dict(lambda_10=lam_u[10], ref=ref_u["full"]["lambda"]["10"]["real"], abs_diff=abs(lam_u[10] - ref_u["full"]["lambda"]["10"]["real"]), source="results/understat_share_of_way.json full.lambda.10.real",
              n_appointments=int(len(US["A"])), n_midseason=int(US["MID"].sum()), n_season_start=int((~US["MID"]).sum()),
              other_k_abs_diff={str(k): abs(lam_u[k] - ref_u["full"]["lambda"][str(k)]["real"]) for k in KS if k != 10})
    R2["passed"] = bool(R2["abs_diff"] <= TOL and R2["n_appointments"] == 121 and R2["n_midseason"] == 59 and R2["n_season_start"] == 62)
    log(f"  Understat lambda_10 = {lam_u[10]:.15f} (reference {R2['ref']:.15f}, difference {R2['abs_diff']:.2e}), {R2['n_appointments']} appointments, midseason {R2['n_midseason']}, season start {R2['n_season_start']}, {'passed' if R2['passed'] else 'failed'}")
    REPRO = dict(tolerance=TOL, understat_lambda_10=R2)
    if not R2["passed"]:
        log("Reproduction check failed, stopping without any result"); log(json.dumps(REPRO, ensure_ascii=False, default=float)); _LOG[0].close(); raise SystemExit(1)
    log("Reproduction check passed")

    # ---------------- stage 2, reassignments ----------------
    # The reassignments of the main data in the full analysis script are all 1,854 derangements of its seven appointments and use no random numbers, so nothing is left out here.
    log(f"\n[stage 2] reassignments of analysis one, generator {SEED_SHUFFLE}")
    rng = np.random.default_rng(SEED_SHUFFLE); co = US["coach"]; MID = US["MID"]; masks = dict(full=np.ones(len(co), bool), midseason=MID, season_start=~MID); UQ = {}; shuffle_checks = {}
    for key, tag in [("full", "full sample"), ("midseason", "midseason"), ("season_start", "season start")]:
        m = masks[key]; Q, n_redraw = shuffles(rng, co[m], f"Understat {tag}")
        assert not np.any(co[m][Q] == co[m][None, :]) and np.all(np.sort(Q, axis=1) == np.arange(m.sum())[None, :])
        if key != "season_start":                              # the random numbers understat_share_of_way.py spends on its two sets of resamples are spent the same way here, so that the next reassignments are draw for draw the same as there
            names, cidx = np.unique(co[m], return_inverse=True); C = len(names)
            for _ in range(N_DRAW): rng.integers(0, C, C)
            for _ in range(N_DRAW): rng.integers(0, int(m.sum()), int(m.sum()))
        # checked against the lambda of the same reassignments in understat_share_of_way.json, to confirm that the reassignments are draw for draw the same
        A_, P_ = US["A"][m], US["P"][m]; Dq = A_[Q] - P_[None, :, :]; den_q = (Dq ** 2).sum((1, 2)); dmax = 0.0
        for k in KS:
            sh = ((US["Y"][k][m] - P_)[None, :, :] * Dq).sum((1, 2)) / den_q; rs = ref_u[key]["lambda"][str(k)]["shuffle"]
            dmax = max(dmax, abs(sh.mean() - rs["mean"]), abs(np.percentile(sh, 2.5) - rs["p2_5"]), abs(np.percentile(sh, 97.5) - rs["p97_5"]), abs(sh.max() - rs["max"]))
        UQ[key] = Q
        shuffle_checks[key] = dict(n_shuffles=int(len(Q)), n_appointments=int(m.sum()), shuffles_giving_any_appointment_its_own_coach=int(np.sum(np.any(co[m][Q] == co[m][None, :], axis=1))),
                                   shuffles_redrawn_after_100_rounds=int(n_redraw), every_shuffle_is_a_permutation_within_sample=True,
                                   max_abs_diff_of_lambda_shuffle_stats_vs_understat_share_of_way=float(dmax), same_shuffles_as_understat_share_of_way=bool(dmax <= TOL))
        log(f"  Understat {tag}, reassignments giving an appointment its own coach's record {shuffle_checks[key]['shuffles_giving_any_appointment_its_own_coach']}, whole draws redone {n_redraw}; "
            f"largest difference of the lambda statistics of the same reassignments from understat_share_of_way.json {dmax:.2e}")

    # ---------------- stage 3, resampling weights ----------------
    log(f"\n[stage 3] resampling of analysis one, generator {SEED_BOOT}, the main data first and Understat after")
    rng = np.random.default_rng(SEED_BOOT)
    # The full analysis script first draws from this generator the resamples of the main data, 10,000 resamples of its seven
    # appointments (appt_weights) and then 10,000 resamples of its six hiring clubs (group_weights), and only then the
    # Understat resamples below. The main data are licensed and not read here, but the Understat intervals depend on
    # where in the stream of this generator their draws begin. The same calls are therefore made here, with the same
    # arguments and in the same order, and their results are thrown away, so that the Understat resamples are draw for
    # draw those of the full analysis script.
    for _ in range(N_DRAW): rng.integers(0, N_MAIN_APPOINTMENTS, N_MAIN_APPOINTMENTS)
    for _ in range(N_DRAW): rng.integers(0, N_MAIN_HIRING_CLUBS, N_MAIN_HIRING_CLUBS)
    log(f"    main data, {N_DRAW} resamples of {N_MAIN_APPOINTMENTS} appointments and {N_DRAW} of {N_MAIN_HIRING_CLUBS} hiring clubs drawn and discarded, {el()}")
    W_us = {key: {"coach_bootstrap": group_weights(rng, co[masks[key]], f"Understat {tag}", "coach")} for key, tag in [("full", "full sample"), ("midseason", "midseason"), ("season_start", "season start")]}

    # ---------------- stage 4, analysis one ----------------
    log(f"\n[stage 4] analysis one, two-term regression (y_k - p) = beta_coach (a - p) + beta_mean (0 - p), without an intercept")
    A1_us = {}
    for key, tag, ks in [("full", "full sample", KS), ("midseason", "midseason", KS_SUB), ("season_start", "season start", KS_SUB)]:
        m = masks[key]; A1_us[key] = two_term(f"Understat {tag}", US["A"][m], US["P"][m], {k: US["Y"][k][m] for k in ks}, US["VA"][m], US["VP"][m], UQ[key], W_us[key], ks)
        A1_us[key]["n_coaches"] = int(len(set(co[m]))); A1_us[key]["shuffle_checks"] = shuffle_checks[key]
    READ1 = dict(understat_full=read_one(A1_us["full"], KS, ["coach_bootstrap"]),
                 understat_midseason=read_one(A1_us["midseason"], KS_SUB, ["coach_bootstrap"]), understat_season_start=read_one(A1_us["season_start"], KS_SUB, ["coach_bootstrap"]))
    log(f"\n[stage 4] reading of analysis one")
    for nm, x in READ1.items():
        log(f"  {nm}  k = 10, {x['k10_reading']} (above the 97.5th percentile {x['k10_real_above_swap_p97_5']}, interval excludes 0 {x['k10_every_interval_excludes_0']})")
        log(f"      noise removed, {x['corrected_k10_reading']} (above the 97.5th percentile {x['corrected_k10_real_above_swap_p97_5']}, interval excludes 0 {x['corrected_k10_every_interval_excludes_0']}); {x['conclusion_follows']}")
        log(f"      {x['swap_mean_reading']} (k with the reassignment mean above 0.05 in absolute value {x['ks_abs_swap_mean_above_0_05']}, after the correction {x['corrected_k10_abs_swap_mean_above_0_05']})")
        log(f"      how fast, {x['how_fast']}; k with the real beta_coach above the 97.5th percentile of the reassignments {x['ks_real_above_swap_p97_5']}; k with the interval excluding the reassignment mean {x['ks_interval_excludes_swap_mean']}; |beta_3 - beta_10| = {x['abs_beta3_minus_beta10']:.4f}; rises with k {x['beta_rises_with_k']}")

    # ---------------- stage 5, analysis two ----------------
    log(f"\n[stage 5] analysis two, before the appointment. The last {PRE_WINDOW} matches of the predecessor's spell are the window before the appointment, and appointments with fewer than {PRE_MIN_EARLIER} earlier matches do not enter; generator {SEED_PRE}")
    rng = np.random.default_rng(SEED_PRE)
    inc_u = np.array([r["included"] for r in US["pre"]]); pu = [r for r in US["pre"] if r["included"]]; co_u = co[inc_u]
    Q2u, n_redraw2 = shuffles(rng, co_u, "Understat analysis two")
    assert not np.any(co_u[Q2u] == co_u[None, :]) and np.all(np.sort(Q2u, axis=1) == np.arange(len(co_u))[None, :])
    # Between these reassignments and the Understat resamples below, the full analysis script draws from this generator the
    # 10,000 resamples of the seven appointments of the main data that enter analysis two (appt_weights; its
    # reassignments there are derangements and use no random numbers). They are drawn here in the same way and thrown
    # away for the reason given at stage 3; the full analysis script draws them only when at least two appointments enter.
    if N_MAIN_ANALYSIS_2 >= 2:
        for _ in range(N_DRAW): rng.integers(0, N_MAIN_ANALYSIS_2, N_MAIN_ANALYSIS_2)
        log(f"    main data, {N_DRAW} resamples of {N_MAIN_ANALYSIS_2} appointments drawn and discarded, {el()}")
    W2u = group_weights(rng, co_u, "Understat analysis two", "coach")
    A2_us = dict(n_appointments_before=int(len(co)), n_excluded=int((~inc_u).sum()), n_coaches=int(len(set(co_u))), n_midseason=int(MID[inc_u].sum()), n_season_start=int((~MID[inc_u]).sum()))
    A2_us.update(pretrend("Understat analysis two", US["A"][inc_u], np.array([r["p0"] for r in pu]), {m: np.array([r["ypre"][m] for r in pu]) for m in MS}, US["Y"][10][inc_u], Q2u, W2u, "coach"))
    A2_us["reading"] = read_two(A2_us, False)
    A2_us["shuffle_checks"] = dict(n_shuffles=int(len(Q2u)), shuffles_giving_any_appointment_its_own_coach=int(np.sum(np.any(co_u[Q2u] == co_u[None, :], axis=1))), shuffles_redrawn_after_100_rounds=int(n_redraw2))
    def window_rows(pre):
        return [{k: v for k, v in r.items() if k not in ("p0", "ypre")} for r in pre]
    A2_us["windows"] = window_rows(US["pre"])
    for S, nm in [(A2_us, "Understat")]:
        inc = [r for r in S["windows"] if r["included"]]
        S["window_checks"] = dict(n_included=len(inc), every_window_is_last_10_matches_of_predecessor=True, every_window_ends_before_new_first_match=bool(all(r["window_last_match"] < r["new_first_match"] for r in inc)),
                                  every_window_last_match_is_predecessor_last_match=bool(all(r["window_last_match"] == r["pred_last_match"] for r in inc)),
                                  earlier_matches_never_after_window_start=bool(all(r["earlier_last_match"] <= r["window_first_match"] for r in inc)),
                                  earlier_matches_strictly_before_window_start=int(sum(r["earlier_last_match"] < r["window_first_match"] for r in inc)),
                                  min_n_earlier=int(min(r["n_earlier"] for r in inc)) if inc else None, max_p_recombined_abs_diff=float(max(r["p_recombined_max_abs_diff"] for r in inc)) if inc else None)
        log(f"  {nm} window checks, {len(inc)} included, every window ends before the new coach's first match {S['window_checks']['every_window_ends_before_new_first_match']}, the last match of every window is the predecessor's last match {S['window_checks']['every_window_last_match_is_predecessor_last_match']}, "
            f"at least {S['window_checks']['min_n_earlier']} earlier matches, largest deviation of p0 and the window, combined by number of matches, from p {S['window_checks']['max_p_recombined_abs_diff']:.1e}")
        log(f"  {nm} reading, {S['reading']['overall']}")

    # ---------------- departures from the letter of the plan, as recorded by the full analysis script for the whole analysis ----------------
    DEV = [
        "The algorithms of understat_share_of_way.py and of the main-data scripts (not shipped) are copied rather than imported, because those scripts rewrite their own result files when imported; only style_taxonomy and the sign-flip list of the main pipeline are imported.",
        "For the Understat reassignments of analysis one, the plan says that the algorithm and the seed follow understat_share_of_way.py. After the reassignments of the full sample and before those of the midseason subsample, that script draws two sets of resamples, of coaches and of appointments, from the same generator. "
        "Here these two sets of random numbers are drawn in the same order and not used, so that the three sets of reassignments, full sample, midseason and season start, are draw for draw the same as in that script (checked against understat_share_of_way.json on the lambda statistics of the same reassignments).",
        "For the resampling of analysis one, the plan only says the main data first and Understat after. Here generator 20261123 draws, 10,000 times each and in this order, resamples of the main data by appointment, of the main data by hiring club, of the Understat full sample by coach, of the midseason subsample by coach and of the season-start subsample by coach; within each sample all k and the noise-corrected estimate share the same weights.",
        "Resampling whole hiring clubs uses the club the new coach joined (six clubs for the seven appointments, West Ham United twice), and does not, as repeat_clubs.py does, also count the coach's previous club for a two-way resampling.",
        "For the condition in the reading of analysis one that the interval excludes 0, the plan does not say which interval the main data use. Here both the interval from resampling appointments and that from resampling hiring clubs must exclude 0 for the interval to count as excluding 0, and both are reported.",
        "For the noise-corrected k = 10, the plan only says that it is computed once on the real records and once over all reassignments. The reading has to judge the direction after the correction, so intervals after the correction are also given, on the same resampling weights and with no new random numbers; they are additions beyond the letter of the plan.",
        "For the two Understat subsamples, the plan says that the same regression and reassignments are done on each and that only k = 3, 5 and 10 are reported. Here the subsamples also get intervals from resampling coaches and the noise-corrected k = 10, and the resampling draws only the coaches with an appointment in that subsample; k = 1 is not computed for the subsamples.",
        "When the noise is removed after a reassignment, the reassigned a brings its own V_a with it (as in halfway_noise.py and understat_share_of_way.py).",
        "A system counts as singular when the absolute value of its determinant is at most 1e-12 times the product of the two diagonal elements. The number of times the matrix is not positive definite after the noise correction (a diagonal element or the determinant not positive) is counted separately, and these draws remain in the intervals and in the reassignment distributions.",
        "The three cases of how fast are the mechanical rules of understat_share_of_way.py applied to beta_coach; the subsamples have only k = 3, 5 and 10, and rising with k is taken as beta_3 < beta_5 < beta_10. The k at which the interval excludes the reassignment mean are reported separately for the two intervals of the main data.",
        "For the resampling of analysis two, the plan names no generator. Here the generator the plan gives for the Understat reassignments, 20261124, is used, in the order Understat reassignments, main data resampled by appointment, Understat resampled by coach.",
        "The plan gives no reading for lambda_pre below the 2.5th percentile of the reassignments in analysis two; the script marks it as it is and puts it under neither of the two readings. If any of the three m is above the 97.5th percentile, the overall reading is the one that the team was already moving his way.",
        "In analysis two, a is still the signature of the coach's last spell, and reassignments are made only among the appointments in this analysis; y_pre,m is taken over the last m matches of the window before the appointment, that is, the last m matches of the predecessor's spell.",
        "The card of analysis three is the equal blend (equal in heldout_2025_26.json, which is where the 0.229 and 0.312 written in the plan come from), and the version with frozen weights is not reported separately. Shrinking halfway counts as right in direction when sign(0.5p - p) equals sign(y - p), which equals dir_meanrev of the original script.",
        "Within +-0.15 means an error of at most 0.15, counted from the cell errors of the main version in heldout_2025_26.json, without recomputing the main version.",
    ]
    log(f"\n[stage 6] {len(DEV)} departures from the letter of the plan recorded for the whole analysis")
    for d in DEV: log("  departure  " + d)

    OUT = dict(note="Analysis plan in plans/coach_term_before_appointment_heldout_shrinking.md (written on 2026-11-21 at 12:48, before the computation); the Understat part of the full analysis script coach_term_and_pretrend.py (not shipped, reads the licensed data), run on the panel written by code/public_replication.py",
               generated_by="code/coach_term_and_pretrend_understat.py",
               settings=dict(n_draws=N_DRAW, seed_shuffle_analysis_1=SEED_SHUFFLE, seed_bootstrap_analysis_1=SEED_BOOT, seed_analysis_2=SEED_PRE, ks=KS, ks_subsamples=KS_SUB,
                             pre_window=PRE_WINDOW, pre_min_earlier=PRE_MIN_EARLIER, tolerance=TOL),
               reproduction=REPRO,
               analysis_1=dict(model="(y_k - p) = beta_coach (a - p) + beta_mean (0 - p), without an intercept, pooling the cells of all appointments and measures", understat=A1_us, reading=READ1),
               analysis_2=dict(understat=A2_us),
               left_out=dict(results_file="results/coach_term_and_pretrend.json",
                             keys=["analysis_1.main", "analysis_1.reading.main", "analysis_2.main", "analysis_3", "reproduction.main_lambda_10", "reproduction.heldout_sens_z_prev_season"],
                             reason="these parts read the licensed main data or the licensed held-out season",
                             random_numbers_drawn_and_discarded=dict(analysis_1_bootstrap=dict(main_appointments=N_MAIN_APPOINTMENTS, main_hiring_clubs=N_MAIN_HIRING_CLUBS, n_draws_each=N_DRAW),
                                                                     analysis_2=dict(main_appointments=N_MAIN_ANALYSIS_2, n_draws=N_DRAW)),
                             interval_key_in_that_file="the intervals stored here under coach_bootstrap are stored in that file under the same key, coach_bootstrap"),
               deviations=DEV)
    json.dump(OUT, open(RES / "coach_term_and_pretrend_understat.json", "w"), indent=1, ensure_ascii=False, default=float)
    log(f"\nWritten {(RES / 'coach_term_and_pretrend_understat.json').relative_to(ROOT)} in {time.time() - T0:.0f} s")
    _LOG[0].close()


if __name__ == "__main__":
    main()
