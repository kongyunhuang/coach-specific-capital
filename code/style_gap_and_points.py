"""
style_gap_and_points.py, whether points over the first ten matches are lower the further the coach's last team played from the club's previous style
============================
The analysis plan, written on 2026-11-21 at 13:01 before any result, is plans/style_gap_and_early_points.md.
On the team-match panel of six leagues and five seasons written by code/public_replication.py, the script rebuilds the
121 appointments word for word as in code/understat_share_of_way.py (the signature a of the coach's last spell and
the signature p of the predecessor's spell), first reproduces the number of appointments and lambda at k = 10, and
then computes the Spearman correlation of the style gap (the mean absolute difference between a and p over the four
measures) with the excess points over the first ten matches (points per match over the first ten matches minus the
points per match of teams in the same form that kept their coach over the ten matches from the cut). Two-sided p
comes from 10,000 permutations and the interval from 10,000 resamples of whole coaches. Also reported are the version
without the expectation, the slope, the midseason and season-start subsamples, the minimum detectable correlation, the
correlation of the gap with the predecessor's last results, the distribution of the gap, the point-biserial
correlation of the gap with reaching 20 matches, and a per-appointment list. Spells, appointments, control cuts,
permutations and resampling are copied, and no other analysis script is imported.

Input   results/public_replication_panel.csv.gz, results/understat_share_of_way.json (only to check the reproduction)
Output  results/style_gap_and_points.json, results/style_gap_and_points.log (the script writes its own log)

Usage
  python -u code/style_gap_and_points.py

Last modified 2026-11-21
"""
import json, time
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]
FIRST_K = 10                                               # the first ten matches
CTRL_BEFORE, CTRL_AFTER = 10, 10                           # a control cut has at least 10 matches before it and at least 10 more from it on
CALIPER, CALIPER_WIDE, MIN_CTRL = 1, 2, 30                 # total points over the previous 5 matches within 1 point, widened to 2 when fewer than 30 cuts qualify
N_DRAW, SEED = 10000, 20261125
PREREG_MID, PREREG_START = 59, 62                          # numbers of midseason and season-start appointments written in step 4 of the plan
LONG_N, LAST_START_SEASON = 20, 2017                       # step 7, reaching 20 matches; the new spell starts before the end of the 2017/18 season
t0 = time.time(); rng = np.random.default_rng(SEED)
LOG = open(RES / "style_gap_and_points.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

# ---------------- panel, spells and signatures (word for word as in understat_share_of_way.py) ----------------
log(f"[stage 0] reading the panel, {time.strftime('%Y-%m-%d %H:%M:%S')}")
tmr = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"])
tmr = tmr.sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
def Z(s): return by_spell[s][DIMS].to_numpy(float)
def PT(s): return by_spell[s]["pts"].to_numpy(float)
sv = tmr.groupby("spell_id")[DIMS].mean()                 # signature, the mean of the four measures over all matches of the spell
first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
log(f"Panel {len(tmr)} rows, {len(spells)} spells, {int(tmr[DIMS].isna().sum().sum())} missing cells of the four measures, {int(tmr.pts.isna().sum())} rows without points, {int(tmr.manager.isna().sum())} rows without a head coach")

# ---------------- appointments (word for word as in understat_share_of_way.py) ----------------
sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3; appts = []
for r in sp_all[sp_all.n >= 10].itertuples():
    prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
    preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
    if not len(prior) or not len(preds): continue
    pr = preds.iloc[-1]
    if pr.coach == r.coach or pr.n < 10: continue
    appts.append(dict(coach=r.coach, club=r.club, club_id=int(r.club_id), league_season=r.first_ls, first_date=r.first_date, new_n=int(r.n),
                      new_spell=r.spell_id, prior_spell=prior.iloc[-1].spell_id, prior_club=prior.iloc[-1].club, pred_spell=pr.spell_id, pred_coach=pr.coach, pred_n=int(pr.n),
                      a=sv.loc[prior.iloc[-1].spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy(), y=np.nanmean(Z(r.spell_id)[:10], axis=0)))
A = np.array([x["a"] for x in appts]); P = np.array([x["p"] for x in appts]); Y10 = np.array([x["y"] for x in appts]); coaches = np.array([x["coach"] for x in appts])
n_ap = len(appts)

# ---------------- reproduction check, stop if it fails ----------------
log(f"\n[stage 1] reproduction check")
ref = json.load(open(RES / "understat_share_of_way.json"))
ref_lam = ref["full"]["lambda"]["10"]["real"]
lam10 = float(((Y10 - P) * (A - P)).sum() / ((A - P) ** 2).sum()) if n_ap else float("nan")
same_list = bool(n_ap == len(ref["appointments"]) and all(x["new_spell"] == e["new_spell"] and x["prior_spell"] == e["prior_spell"] and x["pred_spell"] == e["pred_spell"]
                                                         for x, e in zip(appts, ref["appointments"])))
REPRO = dict(n_appointments=n_ap, required_n_appointments=121, ref_n_appointments=ref["full"]["n_appointments"], n_coaches=int(len(set(coaches))), ref_n_coaches=ref["full"]["n_coaches"],
             lambda_10=lam10, ref_lambda_10=ref_lam, abs_diff=abs(lam10 - ref_lam), tolerance=1e-9,
             appointment_list_identical_to_reference=same_list)
REPRO["passed"] = bool(n_ap == 121 and REPRO["abs_diff"] <= 1e-9 and same_list)
log(f"Appointments {n_ap} (plan 121, reference {REPRO['ref_n_appointments']}), coaches {REPRO['n_coaches']} (reference {REPRO['ref_n_coaches']}), "
    f"lambda at k = 10 {lam10:.15f} (reference {ref_lam:.15f}, difference {REPRO['abs_diff']:.2e}), the three spell identifiers of every appointment are the same as in the reference {same_list}")
if not REPRO["passed"]:
    log("Reproduction check failed, stopping without any result"); LOG.close(); raise SystemExit(1)
log("Reproduction check passed")

# ---------------- variables ----------------
log(f"\n[stage 2] variables, {time.time() - t0:.0f} s so far")
GAP = np.abs(A - P).mean(axis=1)                           # style gap, the mean absolute difference between a and p over the four measures
PPG10 = np.array([PT(x["new_spell"])[:FIRST_K].mean() for x in appts])          # points per match over the new coach's first 10 matches
assert all(len(PT(x["new_spell"])) >= FIRST_K for x in appts)
PRE5_PTS = np.array([PT(x["pred_spell"])[-5:].sum() for x in appts])            # total points over the predecessor's last 5 matches
PRE5 = PRE5_PTS / 5.0                                                           # points per match over the predecessor's last 5 matches
assert all(len(PT(x["pred_spell"])) >= 10 for x in appts)
NEW_N = np.array([x["new_n"] for x in appts])
MID = np.array([bool(x["first_date"] > first_club_ls[(x["club_id"], x["league_season"])]) for x in appts])
n_mid, n_start = int(MID.sum()), int((~MID).sum())
assert np.isfinite(GAP).all() and np.isfinite(PPG10).all() and np.isfinite(PRE5).all()
log(f"Midseason {n_mid}, season start {n_start} (the plan states {PREREG_MID} and {PREREG_START})")

# ---------------- expected points, cuts of teams in the same form that kept their coach (cuts taken as in understat_early_vs_later.py, conditions as in the plan) ----------------
ctrl = []
el = spells[spells.n >= CTRL_BEFORE + CTRL_AFTER]
for s in el.spell_id:
    Pp = PT(s)
    for c in range(CTRL_BEFORE, len(Pp) - CTRL_AFTER + 1):
        ctrl.append((s, float(Pp[c - 5:c].sum()), float(Pp[c:c + 10].mean())))
ck = np.array([c[0] for c in ctrl]); cp = np.array([c[1] for c in ctrl]); cd = np.array([c[2] for c in ctrl])
assert np.isfinite(cp).all() and np.isfinite(cd).all()
EXPECTED = np.empty(n_ap); N_CTRL = np.empty(n_ap, dtype=int); CAL = np.empty(n_ap, dtype=int); widened = 0
for i in range(n_ap):
    m = np.abs(cp - PRE5_PTS[i]) <= CALIPER; cal = CALIPER
    if m.sum() < MIN_CTRL: m = np.abs(cp - PRE5_PTS[i]) <= CALIPER_WIDE; cal = CALIPER_WIDE; widened += 1
    assert m.sum() > 0
    EXPECTED[i] = cd[m].mean(); N_CTRL[i] = int(m.sum()); CAL[i] = cal
EXCESS = PPG10 - EXPECTED
RAW = PPG10 - PRE5                                         # the version without the expectation, points per match over the first ten matches minus pre5
n_still_short = int(np.sum(N_CTRL < MIN_CTRL))
EXP = dict(n_control_cuts=int(len(ctrl)), n_control_spells=int(len(np.unique(ck))), caliper_widened=int(widened), n_still_below_30_after_widening=n_still_short,
           min_cuts_used=int(N_CTRL.min()), max_cuts_used=int(N_CTRL.max()))
log(f"Control cuts {EXP['n_control_cuts']} ({EXP['n_control_spells']} spells), widened to 2 points {widened} times, still fewer than 30 after widening {n_still_short} times, "
    f"cuts used per appointment at least {EXP['min_cuts_used']} and at most {EXP['max_cuts_used']}")

# ---------------- permutations and resampling ----------------
def sp_perm(x, y, tag):
    """Spearman rho and two-sided p from permuting y, written as in understat_early_vs_later.py"""
    x, y = np.asarray(x, float), np.asarray(y, float); rho = spearmanr(x, y).correlation; null = np.empty(N_DRAW)
    for it in range(N_DRAW):
        null[it] = spearmanr(x, rng.permutation(y)).correlation
        if (it + 1) % 2500 == 0: log(f"    {tag} permutations {it + 1}/{N_DRAW}, {time.time() - t0:.0f} s so far")
    return dict(n=int(len(x)), rho=float(rho), p_two_sided=float((np.sum(np.abs(null) >= abs(rho)) + 1) / (N_DRAW + 1)), n_perm=N_DRAW)

def coach_boot(stat, tag):
    """Resampling whole coaches with replacement, all appointments of a coach entering or leaving together, written as coach_weights of understat_share_of_way.py"""
    names, cidx = np.unique(coaches, return_inverse=True); C = len(names); base = np.arange(n_ap); out = np.empty(N_DRAW)
    for it in range(N_DRAW):
        w = np.bincount(rng.integers(0, C, C), minlength=C)[cidx]
        out[it] = stat(np.repeat(base, w))
        if (it + 1) % 2500 == 0: log(f"    {tag} coach resampling {it + 1}/{N_DRAW} ({C} coaches), {time.time() - t0:.0f} s so far")
    return dict(ci95=[float(np.nanpercentile(out, 2.5)), float(np.nanpercentile(out, 97.5))], n_boot=N_DRAW, n_nan=int(np.isnan(out).sum()), n_coaches=int(C))

def ols_slope(x, y):
    xc = x - x.mean(); return float((xc * (y - y.mean())).sum() / (xc ** 2).sum())

# ---------------- step 1, main test ----------------
log(f"\n[stage 3] step 1, main test, gap against excess")
S1 = sp_perm(GAP, EXCESS, "main test")
S1.update(coach_boot(lambda idx: spearmanr(GAP[idx], EXCESS[idx]).correlation, "main test"))
log(f"    n = {S1['n']}, rho = {S1['rho']:+.4f}, two-sided p = {S1['p_two_sided']:.4f}, coach resampling 95% interval [{S1['ci95'][0]:+.4f}, {S1['ci95'][1]:+.4f}]")

# ---------------- step 2, the version without the expectation ----------------
log(f"\n[stage 4] step 2, gap against points per match over the first ten matches minus pre5")
S2 = sp_perm(GAP, RAW, "without the expectation")
log(f"    n = {S2['n']}, rho = {S2['rho']:+.4f}, two-sided p = {S2['p_two_sided']:.4f}")

# ---------------- step 3, slope ----------------
log(f"\n[stage 5] step 3, least-squares slope of excess on gap")
slope = ols_slope(GAP, EXCESS)
S3 = dict(n=int(n_ap), slope_ppg_per_unit_gap=slope)
S3.update(coach_boot(lambda idx: ols_slope(GAP[idx], EXCESS[idx]), "slope"))
S3["per_0_1_gap"] = dict(ppg_change=slope * 0.1, ppg_change_ci95=[v * 0.1 for v in S3["ci95"]],
                         points_over_ten_matches=slope * 0.1 * FIRST_K, points_over_ten_matches_ci95=[v * 0.1 * FIRST_K for v in S3["ci95"]])
c3 = S3["per_0_1_gap"]
log(f"    slope {slope:+.4f} points per match per unit of gap, coach resampling 95% interval [{S3['ci95'][0]:+.4f}, {S3['ci95'][1]:+.4f}]")
log(f"    per 0.1 more gap, change in points per match over the first ten matches {c3['ppg_change']:+.4f}, over the ten matches together {c3['points_over_ten_matches']:+.4f} points, "
    f"interval [{c3['points_over_ten_matches_ci95'][0]:+.4f}, {c3['points_over_ten_matches_ci95'][1]:+.4f}]")

# ---------------- step 4, two subsamples ----------------
log(f"\n[stage 6] step 4, midseason and season-start subsamples, permutations only within the subsample")
S4_MID = sp_perm(GAP[MID], EXCESS[MID], "midseason")
log(f"    midseason n = {S4_MID['n']}, rho = {S4_MID['rho']:+.4f}, two-sided p = {S4_MID['p_two_sided']:.4f}")
S4_START = sp_perm(GAP[~MID], EXCESS[~MID], "season start")
log(f"    season start n = {S4_START['n']}, rho = {S4_START['rho']:+.4f}, two-sided p = {S4_START['p_two_sided']:.4f}")

# ---------------- step 5, minimum detectable correlation ----------------
r_mde = float(np.tanh(2.802 * np.sqrt(1.06 / (n_ap - 3))))
S5 = dict(n=int(n_ap), alpha=0.05, power=0.8, r_mde=r_mde)
log(f"\n[stage 7] step 5, minimum detectable correlation (n = {n_ap}, two-sided 0.05, power 0.8) {r_mde:.4f}")

# ---------------- step 6, description of confounding ----------------
q1, med, q3 = (float(v) for v in np.percentile(GAP, [25, 50, 75]))
S6 = dict(rho_gap_vs_pre5=float(spearmanr(GAP, PRE5).correlation), n=int(n_ap),
          gap=dict(mean=float(GAP.mean()), median=med, q1=q1, q3=q3))
log(f"\n[stage 8] step 6, rho of gap and pre5 = {S6['rho_gap_vs_pre5']:+.4f}; gap mean {S6['gap']['mean']:.4f}, median {med:.4f}, quartiles {q1:.4f} and {q3:.4f}")

# ---------------- step 7, length of the spell ----------------
log(f"\n[stage 9] step 7, point-biserial correlation of gap with reaching {LONG_N} matches")
START_SEASON = np.array([int(x["league_season"].rsplit("_", 1)[1]) for x in appts])
league_end = tmr[tmr.season == LAST_START_SEASON].groupby("comp").date.max()                 # date of the last match of the 2017/18 season in each league
on_last_day = int(sum(x["first_date"] == league_end[x["league_season"].rsplit("_", 1)[0]] for x in appts))
IN7 = START_SEASON <= LAST_START_SEASON
by_date = np.array([bool(x["first_date"] <= league_end[x["league_season"].rsplit("_", 1)[0]]) for x in appts])
LONG = (NEW_N >= LONG_N).astype(float)
g7, l7 = GAP[IN7], LONG[IN7]
r_pb = float(np.corrcoef(g7, l7)[0, 1]); null = np.empty(N_DRAW)
for it in range(N_DRAW):
    null[it] = np.corrcoef(g7, rng.permutation(l7))[0, 1]
    if (it + 1) % 2500 == 0: log(f"    spell length permutations {it + 1}/{N_DRAW}, {time.time() - t0:.0f} s so far")
S7 = dict(n=int(IN7.sum()), n_reached_20=int(l7.sum()), n_not_reached_20=int((1 - l7).sum()), n_excluded_started_2018_19=int((~IN7).sum()),
          point_biserial_r=r_pb, p_two_sided=float((np.sum(np.abs(null) >= abs(r_pb)) + 1) / (N_DRAW + 1)), n_perm=N_DRAW,
          same_sample_by_date_rule=bool(np.array_equal(IN7, by_date)), n_started_on_last_day_of_2017_18=on_last_day)
log(f"    appointments whose new spell starts before the end of the 2017/18 season {S7['n']} (another {S7['n_excluded_started_2018_19']} start in 2018/19 and do not enter), reaching {LONG_N} matches {S7['n_reached_20']}, not reaching them {S7['n_not_reached_20']}")
log(f"    point-biserial r = {r_pb:+.4f}, two-sided p = {S7['p_two_sided']:.4f}; the sample by the date rule is the same as by league-season {S7['same_sample_by_date_rule']}, appointments starting exactly on the last day of 2017/18 {on_last_day}")

# ---------------- reading, checked mechanically against the plan ----------------
rho, p = S1["rho"], S1["p_two_sided"]
if p < 0.05 and rho < 0:
    case = "main test rho < 0 and p < 0.05"; text = "In the public data, the larger the change of style asked for, the lower the points over the first ten matches relative to teams in the same form that kept their coach. This is a correlation, not a cause; clubs that dare to hire a coach whose style is far from theirs may differ in themselves."
elif p < 0.05 and rho > 0:
    case = "rho > 0 and p < 0.05"; text = "Reported as it is, and read as appointments with a larger gap taking more points over the first ten matches; any explanation is only a conjecture."
else:
    case = "main test p >= 0.05"; text = "With these appointments and these coarse measures, appointments with a larger style gap cannot be told to take fewer points over the first ten matches; the interval of rho and the minimum detectable correlation are reported to make clear how large a relation can be ruled out. It is not written as \"changing style has no cost\"."
def opposite(r): return bool(np.sign(r) != 0 and np.sign(rho) != 0 and np.sign(r) != np.sign(rho))
READ = dict(case=case, reading=text, main_rho=rho, main_p=p, main_ci95=S1["ci95"], r_mde=r_mde,
            ci_excludes_minus_r_mde=bool(S1["ci95"][0] > -r_mde), ci_excludes_plus_r_mde=bool(S1["ci95"][1] < r_mde),
            opposite_sign_to_main=dict(no_expectation_version=opposite(S2["rho"]), midseason=opposite(S4_MID["rho"]), season_start=opposite(S4_START["rho"])))
log(f"\n[stage 10] reading")
log(f"    Case written in the plan, \"{case}\". {text}")
log(f"    interval of rho [{S1['ci95'][0]:+.4f}, {S1['ci95'][1]:+.4f}], minimum detectable correlation {r_mde:.4f}; lower end of the interval above -{r_mde:.4f} {READ['ci_excludes_minus_r_mde']}, upper end below +{r_mde:.4f} {READ['ci_excludes_plus_r_mde']}")
o = READ["opposite_sign_to_main"]
log(f"    opposite in sign to the main test, version without the expectation {o['no_expectation_version']}, midseason {o['midseason']}, season start {o['season_start']}")

# ---------------- per-appointment list ----------------
listing = [dict(coach=x["coach"], club=x["club"], league_season=x["league_season"], midseason=bool(MID[i]), gap=float(GAP[i]), pre5=float(PRE5[i]),
                ppg_first10=float(PPG10[i]), expected=float(EXPECTED[i]), excess=float(EXCESS[i]), new_n=int(NEW_N[i]),
                predecessor=x["pred_coach"], prior_club=x["prior_club"], first_match=str(x["first_date"].date()), pre5_pts=float(PRE5_PTS[i]),
                n_ctrl_used=int(N_CTRL[i]), caliper=int(CAL[i]), in_tenure_sample=bool(IN7[i]), reached_20=bool(NEW_N[i] >= LONG_N),
                new_spell=x["new_spell"], prior_spell=x["prior_spell"], pred_spell=x["pred_spell"])
           for i, x in enumerate(appts)]
log(f"\n[stage 11] {len(listing)} appointments listed")
for e in sorted(listing, key=lambda e: -e["gap"])[:5] + sorted(listing, key=lambda e: e["gap"])[:5][::-1]:
    log(f"  {e['coach'][:24]:24s} {e['club'][:22]:22s} {e['league_season']}  gap {e['gap']:.3f}  predecessor's last 5 {e['pre5']:.2f}  first ten {e['ppg_first10']:.2f}  expected {e['expected']:.2f}  excess {e['excess']:+.2f}  spell {e['new_n']} matches")

# ---------------- departures from the letter of the plan ----------------
DEV = []
if (n_mid, n_start) != (PREREG_MID, PREREG_START):
    DEV.append(f"Numbers of midseason and season-start appointments. With the definition of understat_share_of_way.py this script finds {n_mid} and {n_start}, while step 4 of the plan states {PREREG_MID} and {PREREG_START}. They differ, and the script groups by its own numbers")
if n_still_short:
    DEV.append(f"Expected points. For {n_still_short} appointments fewer than 30 cuts qualify even after widening to 2 points. The plan does not cover this case; here all cuts within 2 points are used, and the caliper is not widened further")
DEV += [
    "Reproduction check. The plan requires 121 appointments and lambda at k = 10 within 1e-9 of the reference. Here one more item is checked, that the new spell, the coach's last spell and the predecessor's spell of every appointment have the same identifiers as in the reference file, and the analysis proceeds only when all three items pass.",
    "For the order in which random numbers are used, the plan only says by the order of the steps. Here it is the permutations of step 1, the coach resampling of step 1, the permutations of step 2, the coach resampling of step 3, the permutations of step 4 for the midseason subsample, the permutations of step 4 for the season-start subsample, and the permutations of step 7. The resampling of step 3 is a new set of 10,000 draws and does not reuse that of step 1.",
    "In the coach resampling each draw takes 90 coaches with replacement, and all appointments of a coach enter as many times as he is drawn, so the number of appointments varies between draws, and repeated appointments are treated as tied ranks in the Spearman correlation. The expected points of each appointment are not recomputed in the resampling, and the pool of control cuts is fixed.",
    "The control pool of the expected points, as in understat_early_vs_later.py, pools the six leagues and takes all spells of at least 20 matches, without removing the spells of the new coaches of these 121 appointments or those of their predecessors. \"The next 10 matches\" are the 10 consecutive matches starting at the cut (the previous 5 matches do not include the match at the cut).",
    "Conversion in step 3. The plan says \"per 0.1 standard deviation more gap\". The four measures are standardized within league-season, so the unit of the gap is the standard deviation of a measure, and it is taken as the gap increasing by 0.1, not converted by the standard deviation of the gap over the 121 appointments. The change in points over ten matches equals the slope times 0.1 times 10 matches.",
    "The permutations of step 4 are done only within the subsample. For the subsamples the plan asks only for rho and p, with no interval; step 2 likewise has only rho and p.",
    "Step 5 computes a single minimum detectable correlation, for the n = 121 of the main test, and none for the n of the two subsamples.",
    "Step 7. \"The new spell starts before the end of the 2017/18 season\" is decided by the league-season of the first match of the new spell being no later than 2017/18; whether deciding by the date of the last match of 2017/18 in that league gives the same sample is in step7_tenure_length.same_sample_by_date_rule. \"Reaching 20 matches\" is decided by the spell having at least 20 matches in the panel in total, so a club relegated out of the panel also makes the spell shorter in the panel. The column permuted is \"reaching 20 matches\", which the plan does not specify, and the point-biserial correlation is computed as a Pearson correlation.",
    "The reading is written in the script as mechanical rules, p < 0.05 and rho < 0, p < 0.05 and rho > 0, and everything else as p >= 0.05. For how large a relation can be ruled out, the script only compares the two ends of the interval with the size of the minimum detectable correlation and makes no further test.",
]
log("")
for d in DEV: log("  departure  " + d)

OUT = dict(note="Analysis plan in plans/style_gap_and_early_points.md; the data are the panel written by code/public_replication.py, with points from the Understat scores", generated_by="code/style_gap_and_points.py",
           seed=SEED, n_draws=N_DRAW, reproduction=REPRO,
           sample=dict(n_appointments=int(n_ap), n_coaches=int(len(set(coaches))), midseason=n_mid, season_start=n_start, prereg_midseason=PREREG_MID, prereg_season_start=PREREG_START,
                       matches_prereg=bool((n_mid, n_start) == (PREREG_MID, PREREG_START))),
           definitions=dict(gap="the mean absolute difference over the four measures between the signature a of the coach's last spell and the signature p of the predecessor's spell", ppg_first10="points per match over the new coach's first 10 matches", pre5="points per match over the last 5 matches of the predecessor's spell",
                            expected="among the cuts of teams that kept their coach (at least 10 matches managed before the cut and at least 10 more from it on), the mean points per match over the next 10 matches of all cuts whose total points over the previous 5 matches are within 1 point of the predecessor's total over his last 5, widened to 2 points when fewer than 30 cuts qualify",
                            excess="ppg_first10 minus expected", new_n="total number of matches of the new coach's spell in the panel; the data window ends in 2018/19, so it may be cut short"),
           expected_points=EXP,
           step1_main_test=S1, step2_no_expectation=S2, step3_slope=S3, step4_subsamples=dict(midseason=S4_MID, season_start=S4_START),
           step5_mde=S5, step6_confounding=S6, step7_tenure_length=S7, reading=READ, deviations=DEV, appointments=listing)
json.dump(OUT, open(RES / "style_gap_and_points.json", "w"), indent=2, ensure_ascii=False, default=float)
log(f"\nWritten {(RES / 'style_gap_and_points.json').relative_to(ROOT)}")
log(f"Key numbers, main test rho = {rho:+.4f}, p = {p:.4f}, interval [{S1['ci95'][0]:+.4f}, {S1['ci95'][1]:+.4f}], {time.time() - t0:.0f} s in all")
LOG.close()
