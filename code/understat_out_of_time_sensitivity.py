"""
understat_out_of_time_sensitivity.py, three additions to the out-of-time test (size of the margin and the two periods, standardization, wording of the exclusion rule)
============================
The analysis plan, written on 2026-11-21 at 16:47 after the results of an independent recomputation had been seen, is
plans/understat_later_appointments_sensitivity.md. From the merged panel saved by code/understat_out_of_time.py, the
original panel and the Transfermarkt schedule, the script rebuilds the later appointments and the 121 earlier ones,
first reproduces the original results, and then computes three kinds of quantity. First, the margin of the midpoint
card over shrinking halfway (and of the two-term forecast over the regression-only forecast) on the 196 appointments
with the share of appointments where it is more accurate, its difference from the 121 earlier appointments with an
interval, and the result of the two periods together. Second, the same two comparisons under three standardizations
(within league-season, only the scored first ten matches with the previous season's statistics, every match with the
previous season's statistics). Third, the sample size and the midpoint card against shrinking halfway under four
wordings of the exclusion rule.

Input   data/understat_out_of_time_panel.csv.gz, results/public_replication_panel.csv.gz, results/understat_out_of_time.json,
        results/public_replication.json, results/two_term_forecast.json, data/understat_out_of_time_team_map.csv,
        data/public/transfermarkt_games/games.csv.gz, data/public/understat_archive/team_match.csv
Output  results/understat_out_of_time_sensitivity.json, results/understat_out_of_time_sensitivity.log

Usage
  python -u code/understat_out_of_time_sensitivity.py

Last modified 2026-11-21
"""
import json, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, RES = ROOT / "data" / "public", ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]; RAW = [("press", -1, "ppda_own"), ("conceded", -1, "deep_opp"), ("retention", 1, "ppda_opp"), ("progression", 1, "deep_own")]
COMPS = ["GB1", "ES1", "L1", "IT1", "FR1", "RU1"]
N_DRAW, SEED = 10000, 20261126
CUT = pd.Timestamp("2019-07-01")
t0 = time.time(); rng = np.random.default_rng(SEED)
LOG = open(RES / "understat_out_of_time_sensitivity.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
ORIG = json.load(open(RES / "understat_out_of_time.json"))
co = json.load(open(RES / "two_term_forecast.json"))["full_sample_coefficients"]; BC, BM, G = co["b_c"], co["b_m"], co["g"]

# ---------------- panel and spells ----------------
tmr = pd.read_csv(ROOT / "data" / "understat_out_of_time_panel.csv.gz", parse_dates=["date"]).sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}

# Matches with style data, two definitions. Merged (the criterion actually applied, rebuilt as in the original script), and having a row for this team in the panel (stricter).
PAGE2COMP = {"EPL": "GB1", "La_liga": "ES1", "Bundesliga": "L1", "Serie_A": "IT1", "Ligue_1": "FR1", "RFPL": "RU1"}
PAGE2LEAGUE = {"EPL": "EPL", "La_liga": "La liga", "Bundesliga": "Bundesliga", "Serie_A": "Serie A", "Ligue_1": "Ligue 1", "RFPL": "RFPL"}
used_ls = {(PAGE2COMP[k.rsplit("_", 1)[0]], int(k.rsplit("_", 1)[1])) for k, v in ORIG["coverage"].items() if v.get("used")}
gall = pd.read_csv(PUB / "transfermarkt_games" / "games.csv.gz"); gall = gall[gall.competition_id.isin(COMPS) & gall.season.between(2014, 2025)].copy()
gall["date"] = pd.to_datetime(gall["date"]); gall["day"] = gall.date.dt.normalize()
arc = pd.read_csv(PUB / "understat_archive" / "team_match.csv"); arc = arc[arc.season >= 2019].copy()
tmap = pd.read_csv(ROOT / "data" / "understat_out_of_time_team_map.csv"); MAP = {(r.league, r.understat): r.tm_club_id for r in tmap.itertuples()}
arc["comp"] = arc.league.map(PAGE2COMP); arc["club_id"] = [MAP.get((PAGE2LEAGUE[L], t)) for L, t in zip(arc.league, arc.team)]
arc["day"] = pd.to_datetime(arc["date"]).dt.normalize(); arc["home"] = (arc.h_a == "h").astype(int); arc["uid"] = np.arange(len(arc))
tl = pd.concat([pd.DataFrame(dict(game_id=gall.game_id, comp=gall.competition_id, season=gall.season, day_tm=gall.day, home=1, club_id=gall.home_club_id, gf=gall.home_club_goals.astype(float), ga=gall.away_club_goals.astype(float))),
                pd.DataFrame(dict(game_id=gall.game_id, comp=gall.competition_id, season=gall.season, day_tm=gall.day, home=0, club_id=gall.away_club_id, gf=gall.away_club_goals.astype(float), ga=gall.home_club_goals.astype(float)))])
mm = arc.merge(tl, on=["comp", "season", "club_id", "home"]); mm["gap"] = (mm.day - mm.day_tm).dt.days.abs()
mm = mm[(mm.gap <= 3) & (mm.scored.astype(float) == mm.gf) & (mm.missed.astype(float) == mm.ga)].sort_values(["uid", "gap"]).drop_duplicates("uid")
mm = mm[[(c, y) in used_ls for c, y in zip(mm.comp, mm.season)]]
have_merged = set(tmr.game_id) | set(mm.game_id)
have_row = set(zip(tmr.game_id, tmr.club_id))
sched = pd.concat([gall[["game_id", "date", "home_club_id"]].rename(columns={"home_club_id": "club_id"}), gall[["game_id", "date", "away_club_id"]].rename(columns={"away_club_id": "club_id"})])
sched["merged"] = sched.game_id.isin(have_merged); sched["row"] = [(g, c) in have_row for g, c in zip(sched.game_id, sched.club_id)]
sched_by_club = {c: gg.sort_values("date") for c, gg in sched.groupby("club_id")}
def n_missing(club_id, d0, d1, col, pad=3):
    gg = sched_by_club.get(club_id)
    if gg is None: return 0
    w = gg[(gg.date >= d0 - pd.Timedelta(days=pad)) & (gg.date <= d1 + pd.Timedelta(days=pad))]
    return int((~w[col]).sum())

# candidate appointments (before the exclusion rule), first match of the new spell on or after 2019-07-01
cands = []
for r in sp_all[sp_all.n >= 10].itertuples():
    if r.first_date < CUT: continue
    prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
    preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
    if not len(prior) or not len(preds): continue
    pr = preds.iloc[-1]; prior = prior.iloc[-1]
    if pr.coach == r.coach or pr.n < 10: continue
    d10 = by_spell[r.spell_id].date.iloc[min(9, r.n - 1)]
    rule = dict(
        executed=n_missing(r.club_id, pr.first_date, d10, "merged") + n_missing(prior.club_id, prior.first_date, prior.last_date, "merged") == 0,
        none=True,
        literal=(n_missing(r.club_id, pr.first_date, pr.last_date, "row", 0) + n_missing(prior.club_id, prior.first_date, prior.last_date, "row", 0) + n_missing(r.club_id, r.first_date, r.last_date, "row", 0)) == 0,
        strict=n_missing(r.club_id, pr.first_date, r.last_date, "row") + n_missing(prior.club_id, prior.first_date, prior.last_date, "row") == 0)
    cands.append(dict(coach=r.coach, new_spell=r.spell_id, prior_spell=prior.spell_id, pred_spell=pr.spell_id, **rule))
log(f"[stage 0] candidate appointments before the exclusion rule {len(cands)}; kept under the four wordings " + ", ".join(f"{k} {sum(c[k] for c in cands)}" for k in ("executed", "none", "literal", "strict")))

# ---------------- standardization ----------------
stats = {ls: {raw: (g[raw].mean(), g[raw].std()) for _, _, raw in RAW} for ls, g in tmr.groupby("league_season")}
seasons = {}
for ls in stats:
    c, y = ls.split("_"); seasons.setdefault(c, []).append(int(y))
def prev_ls(ls):
    c, y = ls.split("_"); earlier = [s for s in seasons[c] if s < int(y)]
    return f"{c}_{max(earlier)}" if earlier else ls
def zscore(df, use_prev):
    out = np.empty((len(df), 4))
    for j, (_, sgn, raw) in enumerate(RAW):
        key = df.league_season.map(prev_ls) if use_prev else df.league_season
        mu = key.map(lambda k: stats[k][raw][0]).to_numpy(); sd = key.map(lambda k: stats[k][raw][1]).to_numpy()
        out[:, j] = sgn * (df[raw].to_numpy() - mu) / sd
    return out
z_own_re = zscore(tmr, False); z_prev = zscore(tmr, True); z_stored = tmr[DIMS].to_numpy(float)
max_dev = float(np.nanmax(np.abs(z_own_re - z_stored)))
log(f"  largest difference between the values standardized again from the team-matches now in the panel and the values stored in the panel, on the original standardization {max_dev:.4f}")
tmr["_i"] = np.arange(len(tmr)); idx_by_spell = {s: gg.sort_values("seq")["_i"].to_numpy() for s, gg in tmr.groupby("spell_id")}
def build(sample, mode):
    """mode, within uses the stored values; y_prev puts only the first ten matches on the previous season's statistics; all_prev puts every match on them"""
    za = z_prev if mode == "all_prev" else z_stored; zy = z_stored if mode == "within" else z_prev
    A = np.array([np.nanmean(za[idx_by_spell[c["prior_spell"]]], axis=0) for c in sample]); P = np.array([np.nanmean(za[idx_by_spell[c["pred_spell"]]], axis=0) for c in sample])
    Y = np.array([np.nanmean(zy[idx_by_spell[c["new_spell"]][:10]], axis=0) for c in sample])
    return A, P, Y
def errors(A, P, Y):
    F = dict(two_term=P + BC * (A - P) + BM * (0 - P), regression_only=P + G * (0 - P), midpoint=0.5 * (A + P), shrink_half=0.5 * P, keep=P, copy=A)
    return {k: np.mean(np.abs(Y - v), axis=1) for k, v in F.items()}
def cluster_weights(c):
    names, cidx = np.unique(c, return_inverse=True); C = len(names); W = np.empty((N_DRAW, len(c)))
    for it in range(N_DRAW): W[it] = np.bincount(rng.integers(0, C, C), minlength=C)[cidx]
    return W
def test(d, c):
    obs = float(d.mean()); FL = rng.choice([-1.0, 1.0], size=(N_DRAW, len(d))); p = float((np.sum((FL * d).mean(axis=1) >= obs) + 1) / (N_DRAW + 1))
    W = cluster_weights(c); bt = (W * d).sum(axis=1) / W.sum(axis=1); lo, hi = np.percentile(bt, [2.5, 97.5])
    return dict(n=int(len(d)), mean_diff=obs, share_better=float(np.mean(d > 0)), n_better=int(np.sum(d > 0)), p_one_sided=p, ci95=[float(lo), float(hi)], holds=bool(p < 0.05 and lo > 0))
def fmt(t): return f"difference {t['mean_diff']:+.4f}, share more accurate {t['share_better']:.3f}, one-sided p = {t['p_one_sided']:.4f}, interval {t['ci95'][0]:+.4f} to {t['ci95'][1]:+.4f}"

exe = [c for c in cands if c["executed"]]; coach_l = np.array([c["coach"] for c in exe])
A, P, Y = build(exe, "within"); E = errors(A, P, Y)
ok = bool(len(exe) == 196 and abs(E["midpoint"].mean() - ORIG["frozen_forecast"]["mae"]["midpoint"]) <= 1e-9 and abs(E["shrink_half"].mean() - ORIG["frozen_forecast"]["mae"]["shrink_half"]) <= 1e-9)
log(f"\n[stage 1] reproduction, {len(exe)} appointments under the rule actually applied, midpoint card {E['midpoint'].mean():.10f}, shrinking halfway {E['shrink_half'].mean():.10f}, {'passed' if ok else 'failed'}")
if not ok:
    log("Reproduction failed, stopping"); LOG.close(); raise SystemExit(1)
OUT = dict(note="Analysis plan in plans/understat_later_appointments_sensitivity.md, written after the results of an independent recomputation had been seen", generated_by="code/understat_out_of_time_sensitivity.py", seed=SEED,
           reproduction=dict(n=len(exe), midpoint=float(E["midpoint"].mean()), shrink_half=float(E["shrink_half"].mean()), passed=ok), max_abs_dev_recomputed_within_z=max_dev)

# ---------------- 1. size of the margin and the two periods ----------------
log("\n[stage 2] size of the margin and the two periods")
old = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"]).sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
osp = old.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), first_date=("date", "min"), last_date=("date", "max"), n=("date", "size")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
osp["care"] = osp.n <= 3; osv = old.groupby("spell_id")[DIMS].mean(); oby = {s: gg.sort_values("seq")[DIMS].to_numpy(float) for s, gg in old.groupby("spell_id")}
Ao, Po, Yo, co_o = [], [], [], []
for r in osp[osp.n >= 10].itertuples():
    prior = osp[(osp.coach == r.coach) & (osp.club_id != r.club_id) & (osp.n >= 15) & (osp.last_date < r.first_date)].sort_values("last_date")
    preds = osp[(osp.club_id == r.club_id) & (osp.last_date < r.first_date) & (~osp.care)].sort_values("last_date")
    if not len(prior) or not len(preds): continue
    pr = preds.iloc[-1]
    if pr.coach == r.coach or pr.n < 10: continue
    Ao.append(osv.loc[prior.iloc[-1].spell_id].to_numpy()); Po.append(osv.loc[pr.spell_id].to_numpy()); Yo.append(np.nanmean(oby[r.spell_id][:10], axis=0)); co_o.append(r.coach)
Ao, Po, Yo, co_o = np.array(Ao), np.array(Po), np.array(Yo), np.array(co_o); Eo = errors(Ao, Po, Yo)
ref = json.load(open(RES / "public_replication.json"))["hiring_card"]
ok2 = bool(len(Ao) == 121 and abs(Eo["midpoint"].mean() - ref["mae"]["equal_blend"]) <= 1e-9)
log(f"  reproduction of the earlier period, {len(Ao)} appointments, midpoint card {Eo['midpoint'].mean():.10f} (original {ref['mae']['equal_blend']:.10f}), {'passed' if ok2 else 'failed'}")
if not ok2:
    log("Reproduction failed, stopping"); LOG.close(); raise SystemExit(1)
OUT["size_and_periods"] = {}
for name, worse, better in (("midpoint_vs_shrink_half", "shrink_half", "midpoint"), ("two_term_vs_regression_only", "regression_only", "two_term"), ("midpoint_vs_keep", "keep", "midpoint")):
    dl, de = E[worse] - E[better], Eo[worse] - Eo[better]
    tl_, te_ = test(dl, coach_l), test(de, co_o)
    allc = np.concatenate([coach_l, co_o]); dall = np.concatenate([dl, de]); is_l = np.concatenate([np.ones(len(dl), bool), np.zeros(len(de), bool)])
    W = cluster_weights(allc); ml = (W[:, is_l] * dl).sum(1) / W[:, is_l].sum(1); me = (W[:, ~is_l] * de).sum(1) / W[:, ~is_l].sum(1); dd = ml - me
    between = dict(diff=float(dl.mean() - de.mean()), ci95=[float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))], share_le_0=float(np.mean(dd <= 0)))
    pooled = test(dall, allc)
    OUT["size_and_periods"][name] = dict(later_196=tl_, earlier_121=te_, later_minus_earlier=between, pooled_317=pooled)
    log(f"  {name}, the 196 later appointments {fmt(tl_)}")
    log(f"    the 121 earlier appointments {fmt(te_)}")
    log(f"    difference between the two periods {between['diff']:+.4f}, interval {between['ci95'][0]:+.4f} to {between['ci95'][1]:+.4f}, share of resamples not above 0 {between['share_le_0']:.3f}")
    log(f"    together, {pooled['n']} appointments {fmt(pooled)}")

# ---------------- 2. standardization ----------------
log(f"\n[stage 3] standardization, {time.time() - t0:.0f} s so far")
OUT["standardization"] = {}
for mode, title in (("within", "within league-season (original)"), ("y_prev", "only the scored first ten matches on the previous season's statistics"), ("all_prev", "every match on the previous season's statistics")):
    A_, P_, Y_ = build(exe, mode); E_ = errors(A_, P_, Y_)
    r = dict(mae={k: float(v.mean()) for k, v in E_.items()}, midpoint_vs_shrink_half=test(E_["shrink_half"] - E_["midpoint"], coach_l), two_term_vs_regression_only=test(E_["regression_only"] - E_["two_term"], coach_l))
    OUT["standardization"][mode] = r
    log(f"  {title}, midpoint card {r['mae']['midpoint']:.4f}, shrinking halfway {r['mae']['shrink_half']:.4f}, {fmt(r['midpoint_vs_shrink_half'])}")
    log(f"    two-term {r['mae']['two_term']:.4f}, regression-only {r['mae']['regression_only']:.4f}, {fmt(r['two_term_vs_regression_only'])}")

# ---------------- 3. wording of the exclusion rule ----------------
log(f"\n[stage 4] wording of the exclusion rule, {time.time() - t0:.0f} s so far")
OUT["exclusion_rules"] = {}
for k, title in (("executed", "as actually applied"), ("none", "no exclusion at all"), ("literal", "literal, between the start and end of each of the three spells"), ("strict", "strict, window extended to the last match of the new spell, and every match without a row for this team counted as missing")):
    smp = [c for c in cands if c[k]]; A_, P_, Y_ = build(smp, "within"); E_ = errors(A_, P_, Y_)
    r = dict(n=len(smp), n_coaches=int(len({c["coach"] for c in smp})), mae={kk: float(v.mean()) for kk, v in E_.items()},
             midpoint_vs_shrink_half=test(E_["shrink_half"] - E_["midpoint"], np.array([c["coach"] for c in smp])))
    OUT["exclusion_rules"][k] = r
    log(f"  {title}, {r['n']} appointments, midpoint card {r['mae']['midpoint']:.4f}, shrinking halfway {r['mae']['shrink_half']:.4f}, {fmt(r['midpoint_vs_shrink_half'])}")
exe_set = {c["new_spell"] for c in cands if c["executed"]}; lit_set = {c["new_spell"] for c in cands if c["literal"]}; strict_set = {c["new_spell"] for c in cands if c["strict"]}
OUT["exclusion_rules"]["overlap_counts"] = dict(executed_not_literal=len(exe_set - lit_set), literal_not_executed=len(lit_set - exe_set), executed_not_strict=len(exe_set - strict_set), strict_not_executed=len(strict_set - exe_set))
log("  appointments entering or leaving between the wordings " + json.dumps(OUT["exclusion_rules"]["overlap_counts"], ensure_ascii=False))
OUT["deviations_addendum"] = [
    "When understat_out_of_time.py merges the archives of the later seasons with Transfermarkt match by match, it requires the same club, season and side, the same score on both sides and dates at most 3 days apart. The original plan says that the merge follows public_replication.py word for word, and that script merges by league, season, home club and away club without requiring the same score. This condition is a departure not written in the original plan, and because of it 8 team-matches (4 matches, 3 with the score changed by a ruling and 1 replayed after an interruption) were not merged.",
    "The exclusion rule actually applied is that an appointment is not used if, over the time from the first match of the predecessor's spell to the tenth match of the new spell, and over the coach's last spell, a single match of the Transfermarkt league schedule was not merged with the archive. The interval between the predecessor's last match and the new coach's first match is within the range checked, matches after the tenth of the new spell are not checked, and matches awarded by forfeit do not trigger the exclusion because they were merged (they have no usable style data and no row in the panel)."]
json.dump(OUT, open(RES / "understat_out_of_time_sensitivity.json", "w"), ensure_ascii=False, indent=1)
log(f"\nResult written to {(RES / 'understat_out_of_time_sensitivity.json').relative_to(ROOT)}, {time.time() - t0:.0f} s in all"); LOG.close()
