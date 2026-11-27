"""
understat_share_of_way.py, the share of the way in the public data and how it changes with the number of matches
============================
The analysis plan, written on 2026-11-21 at 12:31 before any result, is plans/understat_share_of_way.md.
On the team-match panel of six leagues and five seasons written by code/public_replication.py, the script rebuilds
the 121 appointments of its analysis three word for word (the signature a of the coach's last spell and the signature
p of the predecessor's spell), first reproduces the number of appointments and the card error, and then computes
lambda_k = sum((y_k - p)(a - p)) / sum((a - p)^2) for k = 1, 3, 5 and 10. It compares lambda with 10,000
reassignments of other coaches' last teams, gives intervals from 10,000 resamples of whole coaches (and, as a second
version, of appointments), repeats everything on the midseason and season-start appointments, removes the sampling
noise of the signatures at k = 10 with the formula of plans/halfway_noise_correction.md, and writes per-appointment
descriptive quantities.

Input   results/public_replication_panel.csv.gz, results/public_replication.json (only to check the reproduction)
Output  results/understat_share_of_way.json, results/understat_share_of_way.log (the script writes its own log)

Usage
  python -u code/understat_share_of_way.py

Last modified 2026-11-21
"""
import json, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]
KS = [1, 3, 5, 10]
N_DRAW, SEED = 10000, 20261122
TEXT_MID, TEXT_START = 59, 62                              # numbers of midseason and season-start appointments stated in the text
t0 = time.time(); rng = np.random.default_rng(SEED)
LOG = open(RES / "understat_share_of_way.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

# ---------------- panel, spells and signatures (word for word as in public_replication.py) ----------------
log(f"[stage 0] reading the panel, {time.strftime('%Y-%m-%d %H:%M:%S')}")
tmr = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"])
tmr = tmr.sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
def Z(s): return by_spell[s][DIMS].to_numpy(float)
grp = tmr.groupby("spell_id")[DIMS]
sv = grp.mean()                                           # signature, the mean of the four measures over all matches of the spell
svar = grp.var(ddof=1) / grp.count()                      # sampling variance of the signature, the variance over the spell's matches divided by their number (as in plans/halfway_noise_correction.md)
first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
log(f"Panel {len(tmr)} rows, {len(spells)} spells, {int(tmr[DIMS].isna().sum().sum())} missing cells of the four measures, {int(tmr.manager.isna().sum())} rows without a head coach")

# ---------------- appointments (word for word as in analysis three of public_replication.py, with a few extra fields for description) ----------------
sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3; appts = []
for r in sp_all[sp_all.n >= 10].itertuples():
    prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
    preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
    if not len(prior) or not len(preds): continue
    pr = preds.iloc[-1]
    if pr.coach == r.coach or pr.n < 10: continue
    appts.append(dict(coach=r.coach, club=r.club, club_id=int(r.club_id), league_season=r.first_ls, first_date=r.first_date, new_n=int(r.n),
                      new_spell=r.spell_id, prior_spell=prior.iloc[-1].spell_id, prior_club=prior.iloc[-1].club, pred_spell=pr.spell_id, pred_coach=pr.coach,
                      a=sv.loc[prior.iloc[-1].spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy(), y=np.nanmean(Z(r.spell_id)[:10], axis=0)))
A = np.array([x["a"] for x in appts]); P = np.array([x["p"] for x in appts]); Y10 = np.array([x["y"] for x in appts]); coaches = np.array([x["coach"] for x in appts])
n_ap = len(appts)

# ---------------- reproduction check, stop if it fails ----------------
log(f"\n[stage 1] reproduction check")
ref = json.load(open(RES / "public_replication.json"))["hiring_card"]
card = float(np.mean(np.abs(Y10 - (0.5 * A + 0.5 * P))))
REPRO = dict(n_appointments=n_ap, ref_n_appointments=ref["n_appointments"], n_coaches=int(len(set(coaches))), ref_n_coaches=ref["n_coaches"],
             mae_equal_blend=card, ref_mae_equal_blend=ref["mae"]["equal_blend"], abs_diff=abs(card - ref["mae"]["equal_blend"]), tolerance=1e-9)
REPRO["passed"] = bool(n_ap == 121 and n_ap == ref["n_appointments"] and REPRO["abs_diff"] <= 1e-9)
log(f"Appointments {n_ap} (reference {ref['n_appointments']}), coaches {REPRO['n_coaches']} (reference {ref['n_coaches']}), "
    f"card error {card:.15f} (reference {ref['mae']['equal_blend']:.15f}, difference {REPRO['abs_diff']:.2e})")
if not REPRO["passed"]:
    log("Reproduction check failed, stopping without any result"); LOG.close(); raise SystemExit(1)
log("Reproduction check passed")

# ---------------- means over the first k matches, signature noise, midseason and season start ----------------
Y = {k: np.array([np.nanmean(Z(x["new_spell"])[:k], axis=0) for x in appts]) for k in KS}
assert np.array_equal(Y[10], Y10) and all(np.isfinite(Y[k]).all() for k in KS)
VA = np.array([svar.loc[x["prior_spell"]].to_numpy().sum() for x in appts])     # V_a of each appointment, summed over the four measures
VP = np.array([svar.loc[x["pred_spell"]].to_numpy().sum() for x in appts])      # V_p of each appointment, summed over the four measures
assert np.isfinite(VA).all() and np.isfinite(VP).all()
MID = np.array([bool(x["first_date"] > first_club_ls[(x["club_id"], x["league_season"])]) for x in appts])
n_mid, n_start = int(MID.sum()), int((~MID).sum())
log(f"\n[stage 2] midseason {n_mid}, season start {n_start} (the text states {TEXT_MID} and {TEXT_START})")

# ---------------- reassignments and resampling ----------------
def shuffles(coach, tag):
    """As in the placebo of analysis three, a random permutation, after which any position given the record of its own coach is swapped with a random position, for at most 100 rounds"""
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
            n_redraw += 1                                  # reached only if after 100 rounds an appointment still has its own coach's record; the whole draw is redone and counted
        Q[it] = q
        if (it + 1) % 2500 == 0: log(f"    {tag} reassignments {it + 1}/{N_DRAW}, {time.time() - t0:.0f} s so far")
    return Q, n_redraw

def coach_weights(coach, tag):
    """Resampling whole coaches with replacement; returns how many times each appointment enters each resample"""
    names, cidx = np.unique(coach, return_inverse=True); C = len(names); W = np.empty((N_DRAW, len(coach)), dtype=np.int64)
    for it in range(N_DRAW):
        W[it] = np.bincount(rng.integers(0, C, C), minlength=C)[cidx]
    log(f"    {tag} {N_DRAW} resamples of coaches ({C} coaches), {time.time() - t0:.0f} s so far")
    return W, cidx

def appt_weights(n, tag):
    W = np.empty((N_DRAW, n), dtype=np.int64)
    for it in range(N_DRAW):
        W[it] = np.bincount(rng.integers(0, n, n), minlength=n)
    log(f"    {tag} {N_DRAW} resamples of appointments, {time.time() - t0:.0f} s so far")
    return W

def ci(x): return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
def summarise(real, shuf, boot_c, boot_a):
    s = dict(mean=float(shuf.mean()), p2_5=float(np.percentile(shuf, 2.5)), p97_5=float(np.percentile(shuf, 97.5)), max=float(shuf.max()),
             share_ge_real=float(np.mean(shuf >= real)))
    cc = ci(boot_c)
    return dict(real=float(real), coach_bootstrap_ci95=cc, appointment_bootstrap_ci95=ci(boot_a), shuffle=s,
                real_above_shuffle_p97_5=bool(real > s["p97_5"]), coach_ci_excludes_shuffle_mean=bool(s["mean"] < cc[0] or s["mean"] > cc[1]))

def analyse(tag, m):
    """Steps 1, 2, 3 and 5 of the plan; m is the boolean mask of the sample; random numbers are used for the reassignments, the resamples of coaches and the resamples of appointments, in that order"""
    A_, P_, VA_, VP_, co = A[m], P[m], VA[m], VP[m], coaches[m]; n = len(co)
    log(f"\n[{tag}] {n} appointments, {len(set(co))} coaches")
    D = A_ - P_; den_i = (D ** 2).sum(1); num_i = {k: ((Y[k][m] - P_) * D).sum(1) for k in KS}
    den = den_i.sum(); sVP, sVA = VP_.sum(), VA_.sum()
    Q, n_redraw = shuffles(co, tag)
    assert not np.any(co[Q] == co[None, :]) and np.all(np.sort(Q, axis=1) == np.arange(n)[None, :])
    Wc, cidx = coach_weights(co, tag); Wa = appt_weights(n, tag)
    same_inout = all(np.all(Wc[:, cidx == c] == Wc[:, cidx == c][:, :1]) for c in range(cidx.max() + 1))
    assert same_inout and np.all(Wa.sum(1) == n)
    Dq = A_[Q] - P_[None, :, :]; den_q = (Dq ** 2).sum((1, 2))                 # denominator after reassigning the records
    den_c, den_a = Wc @ den_i, Wa @ den_i
    out = dict(n_appointments=int(n), n_coaches=int(len(set(co))), denominator=float(den), **{"lambda": {}})
    for k in KS:
        real = num_i[k].sum() / den
        shuf = ((Y[k][m] - P_)[None, :, :] * Dq).sum((1, 2)) / den_q
        r = summarise(real, shuf, (Wc @ num_i[k]) / den_c, (Wa @ num_i[k]) / den_a); r["numerator"] = float(num_i[k].sum())
        out["lambda"][str(k)] = r; s = r["shuffle"]
        log(f"    k = {k:2d}  lambda = {real:+.4f}  coach resampling [{r['coach_bootstrap_ci95'][0]:+.4f}, {r['coach_bootstrap_ci95'][1]:+.4f}]  appointment resampling [{r['appointment_bootstrap_ci95'][0]:+.4f}, {r['appointment_bootstrap_ci95'][1]:+.4f}]"
            f"  reassignment mean {s['mean']:+.4f}  2.5% {s['p2_5']:+.4f}  97.5% {s['p97_5']:+.4f}  max {s['max']:+.4f}  at or above the real {s['share_ge_real']:.4f}")
    # step 5, k = 10 only; a reassigned a brings its own V_a with it
    real_c = (num_i[10].sum() - sVP) / (den - sVP - sVA)
    num_q10 = ((Y[10][m] - P_)[None, :, :] * Dq).sum((1, 2)); den_qc = den_q - sVP - VA_[Q].sum(1)
    den_cc = den_c - Wc @ VP_ - Wc @ VA_; den_ac = den_a - Wa @ VP_ - Wa @ VA_
    r = summarise(real_c, (num_q10 - sVP) / den_qc, (Wc @ num_i[10] - Wc @ VP_) / den_cc, (Wa @ num_i[10] - Wa @ VP_) / den_ac)
    r.update(sum_VP=float(sVP), sum_VA=float(sVA), numerator_corrected=float(num_i[10].sum() - sVP), denominator_corrected=float(den - sVP - sVA),
             noise_share_of_denominator=float((sVP + sVA) / den), n_shuffle_nonpositive_denominator=int(np.sum(den_qc <= 0)),
             n_coach_boot_nonpositive_denominator=int(np.sum(den_cc <= 0)), n_appointment_boot_nonpositive_denominator=int(np.sum(den_ac <= 0)))
    out["corrected_k10"] = r; s = r["shuffle"]
    log(f"    k = 10 noise removed  lambda_c = {real_c:+.4f}  coach resampling [{r['coach_bootstrap_ci95'][0]:+.4f}, {r['coach_bootstrap_ci95'][1]:+.4f}]  appointment resampling [{r['appointment_bootstrap_ci95'][0]:+.4f}, {r['appointment_bootstrap_ci95'][1]:+.4f}]"
        f"  reassignment mean {s['mean']:+.4f}  2.5% {s['p2_5']:+.4f}  97.5% {s['p97_5']:+.4f}  max {s['max']:+.4f}  at or above the real {s['share_ge_real']:.4f}")
    log(f"    sum V_p {sVP:.4f}, sum V_a {sVA:.4f}, sum (a - p)^2 {den:.4f}, noise share of the denominator {r['noise_share_of_denominator']:.3f}; times the denominator is not positive, reassignments {r['n_shuffle_nonpositive_denominator']}, "
        f"coach resampling {r['n_coach_boot_nonpositive_denominator']}, appointment resampling {r['n_appointment_boot_nonpositive_denominator']}")
    out["checks"] = dict(n_shuffles=N_DRAW, shuffles_giving_any_appointment_its_own_coach=int(np.sum(np.any(co[Q] == co[None, :], axis=1))), shuffles_redrawn_after_100_rounds=int(n_redraw),
                         every_shuffle_is_a_permutation_within_sample=True, coach_bootstrap_same_coach_in_and_out_together=bool(same_inout),
                         coaches_with_more_than_one_appointment=int(np.sum(np.bincount(cidx) > 1)), max_appointments_per_coach=int(np.bincount(cidx).max()))
    log(f"    Checks, reassignments giving an appointment its own coach's record {out['checks']['shuffles_giving_any_appointment_its_own_coach']}, whole draws redone after 100 rounds {n_redraw}; "
        f"in the coach resampling all appointments of a coach have the same weight {same_inout} ({out['checks']['coaches_with_more_than_one_appointment']} coaches with more than one appointment)")
    return out

log(f"\n[stage 3] full sample, steps 1, 2, 3 and 5")
FULL = analyse("full sample", np.ones(n_ap, bool))
log(f"\n[stage 4] midseason subsample, reassignments only within the subsample")
SUB_MID = analyse("midseason", MID)
log(f"\n[stage 5] season-start subsample, reassignments only within the subsample")
SUB_START = analyse("season start", ~MID)

# ---------------- reading, checked mechanically against the plan ----------------
def reading(S):
    L = {k: S["lambda"][str(k)] for k in KS}; lam = {k: L[k]["real"] for k in KS}
    above = [k for k in KS if L[k]["real_above_shuffle_p97_5"]]; excl = [k for k in KS if L[k]["coach_ci_excludes_shuffle_mean"]]
    diff = abs(lam[3] - lam[10]); rising = bool(lam[1] < lam[3] < lam[5] < lam[10])
    if diff <= 0.10 and L[3]["real_above_shuffle_p97_5"] and L[10]["real_above_shuffle_p97_5"]: speed = "about the same after three matches as after ten, which also holds in the public data"
    elif rising and above and above[0] > KS[0] and above == [k for k in KS if k >= above[0]]: speed = "arrives gradually"
    elif max(lam[k] for k in KS if k < 10) > lam[10] and any(k < 10 for k in above) and 10 not in above: speed = "higher first and lower later, reported as it is"
    elif not above: speed = "at none of the four k is the real lambda above the 97.5th percentile of the reassignments, so it cannot be told"
    else: speed = "none of the three cases written in the plan, numbers reported as they are"
    c = S["corrected_k10"]
    return dict(ten_matches=("the real lambda_10 is above the 97.5th percentile of the reassignments and can be written as a replication" if L[10]["real_above_shuffle_p97_5"] else "the real lambda_10 is not above the 97.5th percentile of the reassignments, so it cannot be told on the coarse measures of the public data"),
                ten_coach_ci_excludes_shuffle_mean=L[10]["coach_ci_excludes_shuffle_mean"], ks_real_above_shuffle_p97_5=above, first_k_real_above_shuffle_p97_5=(above[0] if above else None),
                ks_coach_ci_excludes_shuffle_mean=excl, first_k_coach_ci_excludes_shuffle_mean=(excl[0] if excl else None),
                abs_lambda3_minus_lambda10=float(diff), lambda_rises_with_k=rising, how_fast=speed,
                corrected_k10_real_above_shuffle_p97_5=c["real_above_shuffle_p97_5"], corrected_k10_coach_ci_excludes_shuffle_mean=c["coach_ci_excludes_shuffle_mean"],
                corrected_agrees_with_uncorrected=bool(c["real_above_shuffle_p97_5"] == L[10]["real_above_shuffle_p97_5"]),
                conclusion_follows="the results with and without the noise removed agree in direction" if c["real_above_shuffle_p97_5"] == L[10]["real_above_shuffle_p97_5"] else "the results with and without the noise removed disagree in direction; both are reported and the one with the noise removed is taken")
READ = dict(full=reading(FULL), midseason=reading(SUB_MID), season_start=reading(SUB_START))
log(f"\n[stage 6] reading")
for nm, key in [("full sample", "full"), ("midseason", "midseason"), ("season start", "season_start")]:
    x = READ[key]
    log(f"  {nm}  ten matches, {x['ten_matches']}; the coach resampling interval excludes the reassignment mean {x['ten_coach_ci_excludes_shuffle_mean']}")
    log(f"        k with the real lambda above the 97.5th percentile of the reassignments {x['ks_real_above_shuffle_p97_5']}; k with the coach resampling interval excluding the reassignment mean {x['ks_coach_ci_excludes_shuffle_mean']}; "
        f"|lambda_3 - lambda_10| = {x['abs_lambda3_minus_lambda10']:.4f}; rises with k {x['lambda_rises_with_k']}; how fast, {x['how_fast']}")
    log(f"        k = 10 with the noise removed, above the 97.5th percentile of the reassignments {x['corrected_k10_real_above_shuffle_p97_5']}, interval excludes the reassignment mean {x['corrected_k10_coach_ci_excludes_shuffle_mean']}; {x['conclusion_follows']}")

# ---------------- step 6, per-appointment descriptive quantities ----------------
D_all = A - P
listing = [dict(coach=x["coach"], club=x["club"], predecessor=x["pred_coach"], league_season=x["league_season"], midseason=bool(MID[i]),
                first_match=str(x["first_date"].date()), prior_club=x["prior_club"], new_spell=x["new_spell"], prior_spell=x["prior_spell"], pred_spell=x["pred_spell"],
                a_minus_p_sq=float((D_all[i] ** 2).sum()), numerator={str(k): float(((Y[k][i] - P[i]) * D_all[i]).sum()) for k in KS})
           for i, x in enumerate(appts)]
log(f"\n[stage 7] {len(listing)} appointments listed, sum |a - p|^2 = {sum(e['a_minus_p_sq'] for e in listing):.4f}")

# ---------------- departures from the letter of the plan ----------------
DEV = []
if (n_mid, n_start) != (TEXT_MID, TEXT_START):
    DEV.append(f"Numbers of midseason and season-start appointments. With the definition of the plan this script finds {n_mid} and {n_start}, while the text states {TEXT_MID} and {TEXT_START}. They differ; as the plan says, the script does not stop and groups by its own numbers")
DEV += [
    "The plan does not say whether the 10,000 reassignments of step 5 are drawn anew. Here the same reassignments as in step 2 are reused (each sample its own set), with no new random numbers, so that the results with and without the noise removed are compared on the same reassignments.",
    "For step 5 the plan only says that it is reported as in step 2. Here intervals of lambda_c from resampling coaches and from resampling appointments are also given, on the same resamples as in step 3 and with no new random numbers; they are additions beyond the letter of the plan.",
    "For the order in which random numbers are used, the plan only says by the order of the steps. Here it is the reassignments, the resamples of coaches and the resamples of appointments of the full sample, then the same three for the midseason subsample, then the same three for the season-start subsample.",
    "The lambda of a subsample is summed over the appointments of that subsample only, and resampling coaches draws only the coaches with an appointment in that subsample, so that an appointment of the same coach in the other subsample does not enter.",
    "The reassignment algorithm is that of analysis three, with at most 100 rounds of swaps. Here one more check is added after the 100 rounds, and if an appointment still has its own coach's record, the whole draw is redone and counted. The counts for the three samples are in their checks, and when they are 0 the algorithm is step by step the same as that of analysis three.",
    "The three cases of the reading are written in the script as mechanical rules (rising with k is taken as lambda_1 < lambda_3 < lambda_5 < lambda_10, and only the larger k separating is taken as the k above the 97.5th percentile of the reassignments forming one run starting from some k greater than 1). Cases outside these rules are marked as none of the three cases written in the plan.",
]
for d in DEV: log("  departure  " + d)

OUT = dict(note="Analysis plan in plans/understat_share_of_way.md; the data are the panel written by code/public_replication.py", generated_by="code/understat_share_of_way.py", seed=SEED, n_draws=N_DRAW, ks=KS,
           reproduction=REPRO, season_timing=dict(midseason=n_mid, season_start=n_start, text_midseason=TEXT_MID, text_season_start=TEXT_START,
                                                  matches_text=bool((n_mid, n_start) == (TEXT_MID, TEXT_START)),
                                                  definition="an appointment counts as season start when the first match of the new spell is the club's first match of that league-season, and as midseason otherwise"),
           full=FULL, midseason=SUB_MID, season_start=SUB_START, reading=READ, deviations=DEV, appointments=listing)
json.dump(OUT, open(RES / "understat_share_of_way.json", "w"), indent=2, ensure_ascii=False, default=float)
log(f"\nWritten {(RES / 'understat_share_of_way.json').relative_to(ROOT)} in {time.time() - t0:.0f} s")
LOG.close()
