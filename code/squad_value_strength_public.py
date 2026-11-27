"""
squad_value_strength_public.py, the public appointments with squad value taken out, and a shorter minimum for the new spell
============================
The analysis plan is plans/squad_value_strength.md, parts two, three and four, written on 2026-11-21 at 18:50 before
the valuations were retrieved and before any computation.
Part two. Each of the four coarse measures is replaced by its residual on the club-season's squad value S within
each league-season, and the share of the way and the coach term are computed again on the residuals.
Part three. The coefficients of the two-term forecast and of the regression-only forecast are refitted on the 121
residualized earlier appointments and applied unchanged to the 196 residualized later appointments, comparing the
forecasts with and without the coach's last team; the secondary version applies the coefficients fitted before the
residualization.
Part four. The minimum length of the new spell is lowered from 10 matches to 5 and to 3 (raw measures), and the
share of the way, the coach term and two pairs of forecasts are reported again.
The construction of the appointments, the exclusion rule, the reassignments and the resampling are copied from
code/understat_out_of_time.py and code/understat_out_of_time_sensitivity.py, not imported.

Input   results/public_replication_panel.csv.gz, data/understat_out_of_time_panel.csv.gz, data/squad_value_club_season.csv,
        results/understat_out_of_time.json, data/understat_out_of_time_team_map.csv, results/two_term_forecast.json,
        results/public_replication.json, data/public/understat_archive/team_match.csv, data/public/transfermarkt_games/games.csv.gz
Output  results/squad_value_strength_public.json, results/squad_value_strength_public.log (with MIN_MINUTE_SHARE set,
        results/squad_value_strength_public_minutes_check.json and .log)

Usage
  python -u code/squad_value_strength_public.py
  MIN_MINUTE_SHARE=0.5 python -u code/squad_value_strength_public.py   # post hoc check, club-seasons whose recorded minutes are below half of the minutes due get no S, results saved under the suffix _minutes_check

Last modified 2026-11-23
"""
import json, os, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, RES = ROOT / "data" / "public", ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]
COMPS = ["GB1", "ES1", "L1", "IT1", "FR1", "RU1"]
N_DRAW, SEED = 10000, 20261127
CUT = pd.Timestamp("2019-07-01")
t0 = time.time(); rng = np.random.default_rng(SEED)
SENS = os.environ.get("MIN_MINUTE_SHARE"); TAG = "_minutes_check" if SENS else ""
LOG = open(RES / f"squad_value_strength_public{TAG}.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
ORIG = json.load(open(RES / "understat_out_of_time.json"))
co = json.load(open(RES / "two_term_forecast.json"))["full_sample_coefficients"]; OLD_COEF = (co["b_c"], co["b_m"], co["g"])
deviations = []

# ---------------- panels and squad value ----------------
cs = pd.read_csv(ROOT / "data" / "squad_value_club_season.csv")
if SENS:
    # Post hoc check. A few club-seasons have incomplete records in the appearances table, and the coverage, whose denominator is the recorded minutes, does not catch them. Here completeness is the recorded minutes over the minutes due (matches times 990).
    _g = pd.read_csv(PUB / "transfermarkt_games" / "games.csv.gz"); _g = _g[_g.competition_id.isin(COMPS) & _g.season.between(2014, 2025)]
    _n = pd.concat([_g.groupby(["competition_id", "season", "home_club_id"]).size().rename_axis(["competition_id", "season", "club_id"]), _g.groupby(["competition_id", "season", "away_club_id"]).size().rename_axis(["competition_id", "season", "club_id"])]).groupby(level=[0, 1, 2]).sum().rename("n_matches").reset_index()
    cs = cs.merge(_n, on=["competition_id", "season", "club_id"]); cs["minute_share"] = cs.minutes / (cs.n_matches * 990)
    _bad = cs[cs.minute_share < float(SENS)]
    log(f"[check] {len(_bad)} club-seasons with recorded minutes below {float(SENS):.0%} of the minutes due, S set to missing, " + ", ".join(f"{r.league_season} {r.club} ({r.minute_share:.2f})" for r in _bad.itertuples()))
    cs = cs[cs.minute_share >= float(SENS)]
SKEY = {(r.competition_id, int(r.season), int(r.club_id)): r.S for r in cs.itertuples()}
def load(path):
    d = pd.read_csv(path, parse_dates=["date"]).sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
    d["S"] = [SKEY.get((c, int(y), int(k)), np.nan) for c, y, k in zip(d.comp, d.season, d.club_id)]
    d["xgd"] = d.xg - d.xga
    return d
old = load(RES / "public_replication_panel.csv.gz"); tmr = load(ROOT / "data" / "understat_out_of_time_panel.csv.gz")
log(f"[stage 0] earlier panel {len(old)} team-matches, {int(old.S.isna().sum())} without S; merged panel {len(tmr)} team-matches, {int(tmr.S.isna().sum())} without S, {time.strftime('%Y-%m-%d %H:%M:%S')}")

def residualize(d):
    """Least squares of each standardized measure on S (with an intercept), separately in each league-season; returns the residual matrix and the pooled R². Team-matches without S get missing residuals."""
    R = np.full((len(d), 4), np.nan); ssr = np.zeros(4); sst = np.zeros(4); slopes = {}
    for ls, ii in d.groupby("league_season").indices.items():
        x = d.S.to_numpy()[ii]
        for j, c in enumerate(DIMS):
            z = d[c].to_numpy(float)[ii]; ok = ~np.isnan(z) & ~np.isnan(x)
            X = np.column_stack([np.ones(ok.sum()), x[ok]]); beta, *_ = np.linalg.lstsq(X, z[ok], rcond=None)
            r = np.full(len(ii), np.nan); r[ok] = z[ok] - X @ beta; R[ii, j] = r
            ssr[j] += np.sum(r[ok] ** 2); sst[j] += np.sum((z[ok] - z[ok].mean()) ** 2); slopes.setdefault(c, {})[ls] = float(beta[1])
    return R, {c: float(1 - ssr[j] / sst[j]) for j, c in enumerate(DIMS)}, slopes
R_old, r2_old, sl_old = residualize(old); R_tmr, r2_tmr, sl_tmr = residualize(tmr)
late = tmr.season >= 2019
_, r2_late, _ = residualize(tmr[late].reset_index(drop=True))
log("  share of match-level variance explained by S, 2014/15 to 2018/19 " + ", ".join(f"{c} {v:.3f}" for c, v in r2_old.items()) + "; from 2019/20 " + ", ".join(f"{c} {v:.3f}" for c, v in r2_late.items()))
med_slope = {c: float(np.median(list(sl_tmr[c].values()))) for c in DIMS}
log("  median slope over league-seasons (standard deviations of the measure per standard deviation of S) " + ", ".join(f"{c} {v:+.3f}" for c, v in med_slope.items()))

class Panel:
    def __init__(self, d, R):
        self.d = d; d["_i"] = np.arange(len(d))
        self.sp = d.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                           n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
        self.sp["care"] = self.sp.n <= 3
        self.idx = {s: gg.sort_values("seq")["_i"].to_numpy() for s, gg in d.groupby("spell_id")}
        self.dates = {s: gg.sort_values("seq")["date"].to_numpy() for s, gg in d.groupby("spell_id")}
        self.raw = d[DIMS].to_numpy(float); self.res = R; self.S = d.S.to_numpy(float); self.pts = d.pts.to_numpy(float); self.xgd = d.xgd.to_numpy(float)
        self.first_club_ls = d.groupby(["club_id", "league_season"]).date.min()
    def candidates(self, min_new, later):
        out = []
        for r in self.sp[self.sp.n >= min_new].itertuples():
            if later and r.first_date < CUT: continue
            prior = self.sp[(self.sp.coach == r.coach) & (self.sp.club_id != r.club_id) & (self.sp.n >= 15) & (self.sp.last_date < r.first_date)].sort_values("last_date")
            preds = self.sp[(self.sp.club_id == r.club_id) & (self.sp.last_date < r.first_date) & (~self.sp.care)].sort_values("last_date")
            if not len(prior) or not len(preds): continue
            pr = preds.iloc[-1]; prior = prior.iloc[-1]
            if pr.coach == r.coach or pr.n < 10: continue
            dk = pd.Timestamp(self.dates[r.spell_id][min(9, r.n - 1)])
            out.append(dict(coach=r.coach, club=r.club, club_id=int(r.club_id), new_spell=r.spell_id, new_n=int(r.n), prior_spell=prior.spell_id, prior_club_id=int(prior.club_id),
                            pred_spell=pr.spell_id, first_date=r.first_date, d_end=dk, pred_first=pr.first_date, prior_first=prior.first_date, prior_last=prior.last_date,
                            mid=bool(r.first_date > self.first_club_ls[(r.club_id, r.first_ls)])))
        return out
    def arrays(self, sample, which, k=10):
        M = self.raw if which == "raw" else self.res
        A = np.array([np.nanmean(M[self.idx[c["prior_spell"]]], axis=0) for c in sample]); P = np.array([np.nanmean(M[self.idx[c["pred_spell"]]], axis=0) for c in sample])
        Y = np.array([np.nanmean(M[self.idx[c["new_spell"]][:k]], axis=0) for c in sample])
        return A, P, Y
    def n_valid(self, c):
        return min(int((~np.isnan(self.res[self.idx[c[s]]]).any(axis=1)).sum()) for s in ("prior_spell", "pred_spell")), int((~np.isnan(self.res[self.idx[c["new_spell"]][:10]]).any(axis=1)).sum())
PO, PL = Panel(old, R_old), Panel(tmr, R_tmr)

# exclusion rule of the later appointments, the merged matches rebuilt as code/understat_out_of_time.py actually applies it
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
sched = pd.concat([gall[["game_id", "date", "home_club_id"]].rename(columns={"home_club_id": "club_id"}), gall[["game_id", "date", "away_club_id"]].rename(columns={"away_club_id": "club_id"})])
sched["merged"] = sched.game_id.isin(have_merged); sched_by_club = {c: gg.sort_values("date") for c, gg in sched.groupby("club_id")}
def n_missing(club_id, d0, d1):
    gg = sched_by_club.get(club_id)
    if gg is None: return 0
    w = gg[(gg.date >= d0 - pd.Timedelta(days=3)) & (gg.date <= d1 + pd.Timedelta(days=3))]
    return int((~w.merged).sum())
def later_sample(min_new):
    return [c for c in PL.candidates(min_new, True) if n_missing(c["club_id"], c["pred_first"], c["d_end"]) + n_missing(c["prior_club_id"], c["prior_first"], c["prior_last"]) == 0]
def earlier_sample(min_new):
    return PO.candidates(min_new, False)

# ---------------- statistics ----------------
def shuffles(c):
    Q = np.empty((N_DRAW, len(c)), dtype=np.int64)
    for it in range(N_DRAW):
        while True:
            q = rng.permutation(len(c))
            for _ in range(100):
                bad = np.where(c[q] == c)[0]
                if not len(bad): break
                for i in bad:
                    j = rng.integers(len(c)); q[i], q[j] = q[j], q[i]
            if not np.any(c[q] == c): break
        Q[it] = q
    return Q
def cluster_weights(c):
    names, cidx = np.unique(c, return_inverse=True); C = len(names); W = np.empty((N_DRAW, len(c)))
    for it in range(N_DRAW): W[it] = np.bincount(rng.integers(0, C, C), minlength=C)[cidx]
    return W
def lam(a_, p_, y_, w=None):
    num = ((y_ - p_) * (a_ - p_)).sum(axis=1); den = ((a_ - p_) ** 2).sum(axis=1)
    return float(num.sum() / den.sum()) if w is None else float((w * num).sum() / (w * den).sum())
def coach_term(a_, p_, y_, w=None):
    x1, x2, t = a_ - p_, 0 - p_, y_ - p_
    w_ = np.ones(len(a_)) if w is None else w
    s11 = (w_ * (x1 * x1).sum(axis=1)).sum(); s12 = (w_ * (x1 * x2).sum(axis=1)).sum(); s22 = (w_ * (x2 * x2).sum(axis=1)).sum()
    r1 = (w_ * (x1 * t).sum(axis=1)).sum(); r2 = (w_ * (x2 * t).sum(axis=1)).sum()
    det = s11 * s22 - s12 * s12
    return float((r1 * s22 - r2 * s12) / det), float((r2 * s11 - r1 * s12) / det)
def fit_reg(p_, y_):
    x2, t = (0 - p_).ravel(), (y_ - p_).ravel(); return float((x2 @ t) / (x2 @ x2))
def errors(A, P, Y, coef):
    bc, bm, g = coef
    F = dict(two_term=P + bc * (A - P) + bm * (0 - P), regression_only=P + g * (0 - P), midpoint=0.5 * (A + P), shrink_half=0.5 * P, keep=P, copy=A)
    return {k: np.mean(np.abs(Y - v), axis=1) for k, v in F.items()}
def test(d, W):
    obs = float(d.mean()); FL = rng.choice([-1.0, 1.0], size=(N_DRAW, len(d))); p = float((np.sum((FL * d).mean(axis=1) >= obs) + 1) / (N_DRAW + 1))
    bt = (W * d).sum(axis=1) / W.sum(axis=1); lo, hi = np.percentile(bt, [2.5, 97.5])
    return dict(n=int(len(d)), mean_diff=obs, share_better=float(np.mean(d > 0)), p_one_sided=p, ci95=[float(lo), float(hi)], holds=bool(p < 0.05 and lo > 0))
def fmt(t): return f"difference {t['mean_diff']:+.4f}, share more accurate {t['share_better']:.3f}, one-sided p = {t['p_one_sided']:.4f}, interval {t['ci95'][0]:+.4f} to {t['ci95'][1]:+.4f}"
def lam_block(A, P, Y, Q, W, tag):
    real = lam(A, P, Y); sh = np.array([lam(A[q], P, Y) for q in Q]); bt = np.array([lam(A, P, Y, w) for w in W])
    r = dict(real=real, ci95=[float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))], swap_mean=float(sh.mean()), swap_p97_5=float(np.percentile(sh, 97.5)), share_ge_real=float(np.mean(sh >= real)))
    r["replicates"] = bool(real > r["swap_p97_5"] and r["ci95"][0] > r["swap_mean"])
    log(f"  {tag} λ = {real:.3f} ({r['ci95'][0]:.3f} to {r['ci95'][1]:.3f}), reassignment mean {sh.mean():.3f}, 97.5th percentile {r['swap_p97_5']:.3f}, share of reassignments at or above the real value {r['share_ge_real']:.4f}")
    return r
def ct_block(A, P, Y, Q, W, tag):
    bc, bm = coach_term(A, P, Y); sh = np.array([coach_term(A[q], P, Y)[0] for q in Q]); bt = np.array([coach_term(A, P, Y, w)[0] for w in W])
    r = dict(beta_coach=bc, beta_mean=bm, ci95=[float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))], swap_mean=float(sh.mean()), share_ge_real=float(np.mean(sh >= bc)))
    r["replicates"] = bool(r["ci95"][0] > 0 and r["share_ge_real"] < 0.025)
    log(f"  {tag} coach term = {bc:.3f} ({r['ci95'][0]:.3f} to {r['ci95'][1]:.3f}), regression term {bm:.3f}, reassignment mean {sh.mean():.3f}, share of reassignments at or above the real value {r['share_ge_real']:.4f}")
    return r

OUT = dict(note="Analysis plan in plans/squad_value_strength.md, parts two, three and four", generated_by="code/squad_value_strength_public.py", seed=SEED, n_draws=N_DRAW,
           variance_explained_by_S=dict(seasons_2014_2018=r2_old, seasons_2019_on=r2_late), median_slope_per_sd_of_S=med_slope)

# ---------------- reproduction ----------------
E0 = earlier_sample(10); L0 = later_sample(10)
Ae, Pe, Ye = PO.arrays(E0, "raw"); Al, Pl, Yl = PL.arrays(L0, "raw")
ref_e = json.load(open(RES / "public_replication.json"))["hiring_card"]["mae"]["equal_blend"]; ref_l = ORIG["frozen_forecast"]["mae"]
ee, el = errors(Ae, Pe, Ye, OLD_COEF), errors(Al, Pl, Yl, OLD_COEF)
fit_old = coach_term(Ae, Pe, Ye) + (fit_reg(Pe, Ye),)
ok = bool(len(E0) == 121 and len(L0) == 196 and abs(ee["midpoint"].mean() - ref_e) < 1e-9 and abs(el["midpoint"].mean() - ref_l["midpoint"]) < 1e-9
          and abs(el["two_term"].mean() - ref_l["two_term"]) < 1e-9 and max(abs(a - b) for a, b in zip(fit_old, OLD_COEF)) < 1e-9)
log(f"\n[stage 1] reproduction, earlier set {len(E0)} appointments, midpoint card {ee['midpoint'].mean():.6f} (original {ref_e:.6f}); later set {len(L0)} appointments, midpoint card {el['midpoint'].mean():.6f} (original {ref_l['midpoint']:.6f}), two-term {el['two_term'].mean():.6f} (original {ref_l['two_term']:.6f}); "
    f"coefficients refitted on the earlier set {fit_old[0]:.4f}, {fit_old[1]:.4f}, {fit_old[2]:.4f}, {'passed' if ok else 'failed'}")
if not ok:
    log("Reproduction failed, stopping"); LOG.close(); raise SystemExit(1)
OUT["reproduction"] = dict(n_earlier=len(E0), n_later=len(L0), passed=ok)
nv = [PO.n_valid(c) for c in E0] + [PL.n_valid(c) for c in L0]
n_short = sum(1 for a, b in nv if a < 5 or b < 5)
OUT["appointments_dropped_for_missing_S"] = n_short
log(f"  appointments with a signature of fewer than 5 matches because S is missing {n_short}")
if n_short:
    assert SENS, "in the main version no appointment should be dropped for missing S"
    E0 = [c for c in E0 if min(PO.n_valid(c)) >= 5]; L0 = [c for c in L0 if min(PL.n_valid(c)) >= 5]
    Ae, Pe, Ye = PO.arrays(E0, "raw"); Al, Pl, Yl = PL.arrays(L0, "raw")
    log(f"  after dropping, earlier set {len(E0)} appointments, later set {len(L0)}")
OUT["n_after_dropping"] = dict(earlier=len(E0), later=len(L0))

# ---------------- part two, share of the way and coach term on the residuals ----------------
log(f"\n[stage 2] share of the way and coach term with squad value taken out, {time.time() - t0:.0f} s so far")
OUT["share_and_coach_term"] = {}; KEEP = {}
for name, PN, smp in (("earlier_121", PO, E0), ("later_196", PL, L0)):
    c_ = np.array([c["coach"] for c in smp]); Q = shuffles(c_); W = cluster_weights(c_); KEEP[name] = (c_, Q, W); blk = {}
    for which, title in (("raw", "raw measures"), ("resid", "residuals on S")):
        A, P, Y10 = PN.arrays(smp, which, 10); _, _, Y3 = PN.arrays(smp, which, 3)
        blk[which] = dict(lambda_10=lam_block(A, P, Y10, Q, W, f"{name} {title} ten matches"), lambda_3=lam_block(A, P, Y3, Q, W, f"{name} {title} three matches"), coach_term_10=ct_block(A, P, Y10, Q, W, f"{name} {title} ten matches"))
    # squad value gap between the coach's last team and the new club
    Sa = np.array([np.nanmean(PN.S[PN.idx[c["prior_spell"]]]) for c in smp]); Sn = np.array([np.nanmean(PN.S[PN.idx[c["new_spell"]][:10]]) for c in smp])
    gap = np.abs(Sa - Sn); gsh = np.array([np.abs(Sa[q] - Sn).mean() for q in Q])
    blk["S_gap_prior_vs_new_club"] = dict(mean_abs_gap=float(gap.mean()), swap_mean=float(gsh.mean()), share_swap_le_real=float(np.mean(gsh <= gap.mean())), corr_S_prior_S_new=float(np.corrcoef(Sa, Sn)[0, 1]))
    log(f"  {name} absolute difference in S between the coach's last team and the new club, mean {gap.mean():.3f}, under reassignment {gsh.mean():.3f}, share of reassignments at or below the real value {np.mean(gsh <= gap.mean()):.4f}; correlation of the two {np.corrcoef(Sa, Sn)[0, 1]:.3f}")
    OUT["share_and_coach_term"][name] = blk
# whether S measures strength, over spells of at least 15 matches
sp15 = PL.sp[PL.sp.n >= 15]
sS = np.array([np.nanmean(PL.S[PL.idx[s]]) for s in sp15.spell_id]); sP = np.array([PL.pts[PL.idx[s]].mean() for s in sp15.spell_id]); sX = np.array([np.nanmean(PL.xgd[PL.idx[s]]) for s in sp15.spell_id])
OUT["validity_of_S"] = dict(n_spells_ge15=int(len(sp15)), corr_points_per_match=float(np.corrcoef(sS, sP)[0, 1]), corr_xg_difference=float(np.corrcoef(sS, sX)[0, 1]))
log(f"  spells of at least 15 matches ({len(sp15)}), correlation of S with points per match {OUT['validity_of_S']['corr_points_per_match']:.3f}, with xG difference per match {OUT['validity_of_S']['corr_xg_difference']:.3f}")
sv = {c: np.array([np.nanmean(PL.raw[PL.idx[s]][:, j]) for s in sp15.spell_id]) for j, c in enumerate(DIMS)}
OUT["validity_of_S"]["corr_spell_style_with_S"] = {c: float(np.corrcoef(sS, v)[0, 1]) for c, v in sv.items()}
OUT["validity_of_S"]["corr_spell_style_with_points"] = {c: float(np.corrcoef(sP, v)[0, 1]) for c, v in sv.items()}
log("  correlation of the four measures over spells with S " + ", ".join(f"{c} {v:+.3f}" for c, v in OUT["validity_of_S"]["corr_spell_style_with_S"].items()) + "; with points per match " + ", ".join(f"{c} {v:+.3f}" for c, v in OUT["validity_of_S"]["corr_spell_style_with_points"].items()))

# ---------------- part three, forecasts ----------------
log(f"\n[stage 3] forecasts with weights fixed in advance, {time.time() - t0:.0f} s so far")
Aer, Per, Yer = PO.arrays(E0, "resid"); Alr, Plr, Ylr = PL.arrays(L0, "resid")
NEW_COEF = coach_term(Aer, Per, Yer) + (fit_reg(Per, Yer),)
log(f"  coefficients refitted on the 121 residualized earlier appointments, coach term {NEW_COEF[0]:.4f}, regression term {NEW_COEF[1]:.4f}, regression-only {NEW_COEF[2]:.4f} (on the raw measures {OLD_COEF[0]:.4f}, {OLD_COEF[1]:.4f}, {OLD_COEF[2]:.4f})")
PAIRS = (("two_term", "regression_only"), ("two_term", "shrink_half"), ("midpoint", "copy"), ("midpoint", "shrink_half"))
OUT["forecast"] = dict(coefficients_refit_on_residualized_earlier=dict(b_c=NEW_COEF[0], b_m=NEW_COEF[1], g=NEW_COEF[2]), coefficients_original=dict(b_c=OLD_COEF[0], b_m=OLD_COEF[1], g=OLD_COEF[2]))
for key, title, A, P, Y, coef, wname in (("later_raw_original_coefficients", "later 196, raw measures, original coefficients (reference)", Al, Pl, Yl, OLD_COEF, "later_196"),
                                         ("later_resid_refit_coefficients", "later 196, residuals, coefficients refitted on the residuals (main version)", Alr, Plr, Ylr, NEW_COEF, "later_196"),
                                         ("later_resid_original_coefficients", "later 196, residuals, original coefficients (secondary version)", Alr, Plr, Ylr, OLD_COEF, "later_196"),
                                         ("earlier_raw", "earlier 121, raw measures (two-term in sample)", Ae, Pe, Ye, OLD_COEF, "earlier_121"),
                                         ("earlier_resid", "earlier 121, residuals (two-term in sample)", Aer, Per, Yer, NEW_COEF, "earlier_121")):
    E = errors(A, P, Y, coef); W = KEEP[wname][2]
    r = dict(mae={k: float(v.mean()) for k, v in E.items()}, tests={f"{b}_vs_{w}": test(E[w] - E[b], W) for b, w in PAIRS})
    OUT["forecast"][key] = r
    log(f"  {title}, errors " + ", ".join(f"{k} {v.mean():.4f}" for k, v in E.items()))
    for b, w in PAIRS: log(f"    {b} against {w}, {fmt(r['tests'][f'{b}_vs_{w}'])}")

# ---------------- part four, shorter minimum for the new spell ----------------
log(f"\n[stage 4] shorter minimum length of the new spell (raw measures), {time.time() - t0:.0f} s so far")
OUT["survival_condition"] = {}
for name, PN, fn in (() if SENS else (("earlier", PO, earlier_sample), ("later", PL, later_sample))):
    OUT["survival_condition"][name] = {}
    for mn in (10, 5, 3):
        smp = fn(mn); c_ = np.array([c["coach"] for c in smp]); Q = shuffles(c_); W = cluster_weights(c_)
        A, P, Y = PN.arrays(smp, "raw", 10); E = errors(A, P, Y, OLD_COEF)
        nn = np.array([c["new_n"] for c in smp]); add = nn < 10
        r = dict(n=len(smp), n_coaches=int(len(set(c_))), n_new_spell_below_10=int(add.sum()), n_midseason=int(sum(c["mid"] for c in smp)),
                 lambda_first_up_to_10=lam_block(A, P, Y, Q, W, f"{name} at least {mn} matches ({len(smp)} appointments, {int(add.sum())} with fewer than ten)"),
                 coach_term=ct_block(A, P, Y, Q, W, f"{name} at least {mn} matches"), mae={k: float(v.mean()) for k, v in E.items()},
                 midpoint_vs_shrink_half=test(E["shrink_half"] - E["midpoint"], W), two_term_vs_regression_only=test(E["regression_only"] - E["two_term"], W), midpoint_vs_copy=test(E["copy"] - E["midpoint"], W))
        log(f"    midpoint card against shrinking halfway, {fmt(r['midpoint_vs_shrink_half'])}")
        log(f"    two-term against regression-only (original coefficients), {fmt(r['two_term_vs_regression_only'])}")
        if add.sum() >= 5:
            ca = c_[add]; Wa = cluster_weights(ca); bt = np.array([lam(A[add], P[add], Y[add], w) for w in Wa])
            r["added_only"] = dict(n=int(add.sum()), n_midseason=int(sum(c["mid"] for c, a in zip(smp, add) if a)), median_new_n=float(np.median(nn[add])),
                                   lambda_real=lam(A[add], P[add], Y[add]), ci95=[float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))],
                                   coach_term=coach_term(A[add], P[add], Y[add])[0], mae_midpoint=float(E["midpoint"][add].mean()), mae_shrink_half=float(E["shrink_half"][add].mean()),
                                   mae_two_term=float(E["two_term"][add].mean()), mae_regression_only=float(E["regression_only"][add].mean()))
            a_ = r["added_only"]
            log(f"    only the {a_['n']} added appointments (median length of the new spell {a_['median_new_n']:.0f}, {a_['n_midseason']} during a season), λ = {a_['lambda_real']:.3f} ({a_['ci95'][0]:.3f} to {a_['ci95'][1]:.3f}), coach term {a_['coach_term']:.3f}, "
                f"midpoint card {a_['mae_midpoint']:.4f} against shrinking halfway {a_['mae_shrink_half']:.4f}, two-term {a_['mae_two_term']:.4f} against regression-only {a_['mae_regression_only']:.4f}")
        OUT["survival_condition"][name][f"min_{mn}"] = r
# readings as written in the plan
def _read_lam(x): return "replicates" if x["replicates"] else ("same direction, but the interval does not exclude the reassignment mean" if x["real"] > x["swap_p97_5"] else "does not replicate")
OUT["reading"] = {name: dict(lambda_10_after_removing_S=_read_lam(b["resid"]["lambda_10"]), lambda_3_after_removing_S=_read_lam(b["resid"]["lambda_3"]),
                             coach_term_10_after_removing_S="replicates" if b["resid"]["coach_term_10"]["replicates"] else "does not replicate") for name, b in OUT["share_and_coach_term"].items()}
OUT["reading"]["two_term_vs_regression_only_later_primary"] = bool(OUT["forecast"]["later_resid_refit_coefficients"]["tests"]["two_term_vs_regression_only"]["holds"])
OUT["reading"]["note"] = "With squad value taken out the measures regress more toward the league average, and the share of the way toward other coaches' last teams rises too, so the share of the way on the residuals cannot be compared in size with the share on the raw measures; the coach term is the quantity to read."
log("\nreading " + json.dumps(OUT["reading"], ensure_ascii=False))
deviations.append("In the appearances table 4 club-seasons (Atlético de Madrid and Villarreal CF in ES1_2014, Burnley FC in GB1_2014, RFK Akhmat Grozny in RU1_2014) have appearance records for less than half of their league minutes. The coverage of the plan has the recorded minutes as its denominator and does not catch them, so the main version, following the plan to the letter, still uses their S. After the results had been seen a check was added that sets the S of these 4 club-seasons to missing and computes everything again (MIN_MINUTE_SHARE=0.5, results in squad_value_strength_public_minutes_check.json); no conclusion changes.")
deviations.append("In the squad value gap between the coach's last team and the new club, the last team takes the mean S over all matches of the previous spell and the new club the mean S of the club-seasons of the new spell's first ten matches. The plan did not state which matches to use.")
deviations.append("The earlier appointments are rebuilt from the panel of 2014/15 to 2018/19, which ends with the 2018/19 season, so some of the new spells admitted under a shorter minimum began late in a season and are cut off by the end of the data; not all of them are short spells ended by a dismissal.")
OUT["deviations"] = deviations
json.dump(OUT, open(RES / f"squad_value_strength_public{TAG}.json", "w"), ensure_ascii=False, indent=1, default=str)
log(f"\nResult written to {(RES / f'squad_value_strength_public{TAG}.json').relative_to(ROOT)}, {time.time() - t0:.0f} s in all"); LOG.close()
