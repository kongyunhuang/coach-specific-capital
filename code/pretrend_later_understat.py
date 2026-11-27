"""
pretrend_later_understat.py, the move before the appointment (lambda_pre) in the 196 later Understat appointments, a post hoc analysis
============================
A post hoc analysis without a prior plan. It asks whether teams in the later appointments had already moved toward the
incoming coach's last team before the appointment; the script was written with the results of the 121 earlier
appointments known.
It copies analysis two of code/coach_term_and_pretrend_understat.py (the predecessor's last 10 matches as the
window before the appointment, at least 5 earlier matches for p0, predecessors with at least 15 matches, the same
reassignments, N_DRAW, generator seed and resampling of coaches; plans/coach_term_before_appointment_heldout_shrinking.md)
and first reproduces the stored numbers on the 121 earlier appointments, stopping if any differs by more than 1e-9.
It then rebuilds the 196 later appointments from the merged panel and the Transfermarkt schedule as
code/understat_out_of_time_overlap.py does (checking first the 196 appointments, the ten-match share of the way and the
error of the midpoint card) and computes with the same algorithm lambda_pre after 3, 5 and 10 matches, lambda_post
under the same p0 and their difference. Reassignments are drawn only among the later appointments in this analysis,
as the out-of-time test reassigns among its 196. The original scripts are not imported, because importing them would
rerun them and rewrite their result files.

Input   results/public_replication_panel.csv.gz, results/coach_term_and_pretrend.json (only to check the reproduction),
        data/understat_out_of_time_panel.csv.gz, results/understat_out_of_time.json, data/understat_out_of_time_team_map.csv,
        data/public/transfermarkt_games/games.csv.gz, data/public/understat_archive/team_match.csv
Output  results/pretrend_later_understat.json, results/pretrend_later_understat.log (written by the script itself)

Usage
  python -u code/pretrend_later_understat.py

Last modified 2026-11-27
"""
import json, sys, time
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, RES = ROOT / "data" / "public", ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]; COMPS = ["GB1", "ES1", "L1", "IT1", "FR1", "RU1"]
MS = [3, 5, 10]
N_DRAW = 10000
SEED_PRE = 20261124                       # generator seed of analysis two, as in code/coach_term_and_pretrend_understat.py
N_MAIN_7 = 7                              # between the two Understat draws, analysis two resamples the seven appointments of the main data; the reproduction uses up the same draws
TOL = 1e-9
PRE_WINDOW, PRE_MIN_EARLIER = 10, 5
CUT = pd.Timestamp("2019-07-01")
T0 = time.time(); _LOG = [None]

def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    if _LOG[0] is not None: _LOG[0].write(s + "\n"); _LOG[0].flush()
def el(): return f"{time.time() - T0:.0f} s so far"
def pct(x): return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


# ====================================================================
# the 121 earlier appointments, word for word as build_understat() of code/coach_term_and_pretrend_understat.py (only what analysis two uses)
# ====================================================================
def build_earlier():
    tmr = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"])
    tmr = tmr.sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
    spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                        n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
    by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
    def Z(s): return by_spell[s][DIMS].to_numpy(float)
    sv = tmr.groupby("spell_id")[DIMS].mean()
    first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
    sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3; appts = []
    for r in sp_all[sp_all.n >= 10].itertuples():
        prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
        preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
        if not len(prior) or not len(preds): continue
        pr = preds.iloc[-1]
        if pr.coach == r.coach or pr.n < 10: continue
        appts.append(dict(coach=r.coach, club=r.club, club_id=int(r.club_id), league_season=r.first_ls, first_date=r.first_date, new_spell=r.spell_id,
                          prior_spell=prior.iloc[-1].spell_id, pred_spell=pr.spell_id, pred_coach=pr.coach, pred_n=int(pr.n), pred_first_date=pr.first_date,
                          a=sv.loc[prior.iloc[-1].spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy()))
    A = np.array([x["a"] for x in appts]); coach = np.array([x["coach"] for x in appts])
    Y10 = np.array([np.nanmean(Z(x["new_spell"])[:10], axis=0) for x in appts]); assert np.isfinite(Y10).all()
    MID = np.array([bool(x["first_date"] > first_club_ls[(x["club_id"], x["league_season"])]) for x in appts])
    return dict(A=A, Y10=Y10, coach=coach, MID=MID, pre=pre_windows(appts, by_spell), appts=appts, n_nan_cells=int(tmr[DIMS].isna().sum().sum()))


# ====================================================================
# the 196 later appointments, word for word as the rebuild in understat_out_of_time_overlap.py (which follows understat_out_of_time.py)
# ====================================================================
def build_later():
    ORIG = json.load(open(RES / "understat_out_of_time.json"))
    tmr = pd.read_csv(ROOT / "data" / "understat_out_of_time_panel.csv.gz", parse_dates=["date"]).sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
    spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                        n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
    by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
    def Z(s): return by_spell[s][DIMS].to_numpy(float)
    sv = tmr.groupby("spell_id")[DIMS].mean()
    first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
    # matches with style data, those in the panel plus those of the used league-seasons merged between the archive and Transfermarkt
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
    gall["have"] = gall.game_id.isin(set(tmr.game_id) | set(mm.game_id))
    sched = pd.concat([gall[["game_id", "date", "home_club_id", "have"]].rename(columns={"home_club_id": "club_id"}), gall[["game_id", "date", "away_club_id", "have"]].rename(columns={"away_club_id": "club_id"})])
    sched_by_club = {c: gg.sort_values("date") for c, gg in sched.groupby("club_id")}
    def n_missing(club_id, d0, d1):
        gg = sched_by_club.get(club_id)
        if gg is None: return 0
        w = gg[(gg.date >= d0 - pd.Timedelta(days=3)) & (gg.date <= d1 + pd.Timedelta(days=3))]
        return int((~w.have).sum())
    sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3; appts = []
    for r in sp_all[sp_all.n >= 10].itertuples():
        prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
        preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
        if not len(prior) or not len(preds): continue
        pr = preds.iloc[-1]; prior = prior.iloc[-1]
        if pr.coach == r.coach or pr.n < 10: continue
        d10 = by_spell[r.spell_id].date.iloc[min(9, r.n - 1)]
        if n_missing(r.club_id, pr.first_date, d10) + n_missing(prior.club_id, prior.first_date, prior.last_date) > 0: continue
        if r.first_date < CUT: continue
        appts.append(dict(coach=r.coach, club=r.club, club_id=int(r.club_id), league_season=r.first_ls, first_date=r.first_date, new_spell=r.spell_id,
                          prior_spell=prior.spell_id, prior_club=prior.club, pred_spell=pr.spell_id, pred_coach=pr.coach, pred_n=int(pr.n), pred_first_date=pr.first_date,
                          a=sv.loc[prior.spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy()))
    A = np.array([x["a"] for x in appts]); P = np.array([x["p"] for x in appts]); coach = np.array([x["coach"] for x in appts])
    Y10 = np.array([np.nanmean(Z(x["new_spell"])[:10], axis=0) for x in appts]); assert np.isfinite(Y10).all()
    MID = np.array([bool(x["first_date"] > first_club_ls[(x["club_id"], x["league_season"])]) for x in appts])
    lam10 = float(((Y10 - P) * (A - P)).sum() / ((A - P) ** 2).sum()); card = float(np.mean(np.abs(Y10 - 0.5 * (A + P))))
    ap = ORIG["appointments"]
    chk = dict(n=len(appts), ref_n=ap["n_out_of_time"], lambda_10=lam10, ref_lambda_10=ORIG["full"]["lambda_10"]["real"], midpoint_mae=card, ref_midpoint_mae=ORIG["frozen_forecast"]["mae"]["midpoint"],
               n_coaches=int(len(set(coach))), ref_n_coaches=ap["n_coaches"], n_midseason=int(MID.sum()), ref_n_midseason=ap["n_midseason"],
               source="results/understat_out_of_time.json appointments, full.lambda_10.real, frozen_forecast.mae.midpoint")
    chk["passed"] = bool(chk["n"] == 196 == chk["ref_n"] and abs(lam10 - chk["ref_lambda_10"]) <= TOL and abs(card - chk["ref_midpoint_mae"]) <= TOL
                         and chk["n_coaches"] == chk["ref_n_coaches"] and chk["n_midseason"] == chk["ref_n_midseason"])
    return dict(A=A, Y10=Y10, coach=coach, MID=MID, pre=pre_windows(appts, by_spell), appts=appts, check=chk, n_nan_cells=int(tmr[DIMS].isna().sum().sum()))


# ====================================================================
# window before the appointment, word for word as the pre loop in build_understat() of code/coach_term_and_pretrend_understat.py
# ====================================================================
def pre_windows(appts, by_spell):
    pre = []
    for x in appts:
        g = by_spell[x["pred_spell"]]; Zp = g[DIMS].to_numpy(float); n = len(g)
        rec = dict(coach=x["coach"], club=x["club"], predecessor=x["pred_coach"], n_pred=int(n), n_earlier=int(max(n - PRE_WINDOW, 0)),
                   included=bool(n >= PRE_WINDOW + PRE_MIN_EARLIER), new_first_match=str(x["first_date"].date()), pred_last_match=str(g.date.max().date()),
                   pred_first_match=str(g.date.min().date()), league_season=x["league_season"])
        assert n == x["pred_n"]
        if rec["included"]:
            w, e = g.iloc[n - PRE_WINDOW:], g.iloc[:n - PRE_WINDOW]
            assert len(w) == PRE_WINDOW and not set(w.game_id) & set(e.game_id)
            assert e.date.max() <= w.date.min() and w.date.max() < x["first_date"] and w.date.max() == g.date.max()
            rec.update(window_first_match=str(w.date.min().date()), window_last_match=str(w.date.max().date()), earlier_last_match=str(e.date.max().date()),
                       p0=np.nanmean(Zp[:n - PRE_WINDOW], axis=0), ypre={m: np.nanmean(Zp[n - m:], axis=0) for m in MS})
            rec["p_recombined_max_abs_diff"] = float(np.max(np.abs((rec["p0"] * (n - PRE_WINDOW) + rec["ypre"][10] * PRE_WINDOW) / n - x["p"])))
        pre.append(rec)
    return pre


# ====================================================================
# reassignments, resampling and analysis two, word for word as in code/coach_term_and_pretrend_understat.py
# ====================================================================
def shuffles(rng, coach, tag):
    """As shuffles() of understat_share_of_way.py, a random permutation in which positions given their own coach's record are swapped with random positions, for at most 100 rounds"""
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
        if (it + 1) % 2500 == 0: log(f"    {tag} reassignment {it + 1}/{N_DRAW}, {el()}")
    return Q, n_redraw

def group_weights(rng, groups, tag, unit):
    """Resamples whole groups with replacement (as coach_weights() of understat_share_of_way.py); returns how many times each appointment enters each resample"""
    names, gidx = np.unique(groups, return_inverse=True); C = len(names); W = np.empty((N_DRAW, len(groups)), dtype=np.int64)
    for it in range(N_DRAW):
        W[it] = np.bincount(rng.integers(0, C, C), minlength=C)[gidx]
    same = all(np.all(W[:, gidx == c] == W[:, gidx == c][:, :1]) for c in range(C)); assert same
    log(f"    {tag} resampled by {unit} {N_DRAW}/{N_DRAW} times ({C} groups by {unit}, {len(groups)} appointments), {el()}")
    return W

def burn_appt_weights(rng, n, tag):
    """Uses up as many random numbers as the resampling of the seven main-data appointments that code/coach_term_and_pretrend_understat.py draws and discards at stage 5; the result is not used"""
    for it in range(N_DRAW):
        np.bincount(rng.integers(0, n, n), minlength=n)
    log(f"    {tag} random numbers of the resampling of the main-data appointments used up, {N_DRAW}/{N_DRAW} times ({n} appointments), result not used, {el()}")

def pretrend(tag, A, P0, Ypre, Ypost, Q, W, unit):
    n = len(A); D = A - P0; den_i = (D ** 2).sum(1); den = den_i.sum()
    Dq = A[Q] - P0[None, :, :]; den_q = (Dq ** 2).sum((1, 2))
    out = dict(n_appointments=int(n), n_swaps=int(len(Q)), denominator=float(den)); nums = {}
    log(f"\n[{tag}] {n} appointments in this analysis, {len(Q)} reassignments, Σ(a − p₀)² {den:.4f}")
    for name, Yx in [(f"lambda_pre_{m}", Ypre[m]) for m in MS] + [("lambda_post", Ypost)]:
        num_i = ((Yx - P0) * D).sum(1); real = float(num_i.sum() / den); shuf = ((Yx - P0)[None, :, :] * Dq).sum((1, 2)) / den_q; nums[name] = num_i
        s = dict(mean=float(shuf.mean()), p2_5=float(np.percentile(shuf, 2.5)), p97_5=float(np.percentile(shuf, 97.5)), share_ge_real=float(np.mean(shuf >= real)))
        pos = "above the 97.5th percentile of the reassignments" if real > s["p97_5"] else ("below the 2.5th percentile of the reassignments" if real < s["p2_5"] else "within the middle 95% of the reassignments")
        out[name] = dict(real=real, numerator=float(num_i.sum()), swap=s, position=pos)
        log(f"    {name:14s} {real:+.4f}  reassignment mean {s['mean']:+.4f}  2.5% {s['p2_5']:+.4f}  97.5% {s['p97_5']:+.4f}  at or above the real value {s['share_ge_real']:.4f}  {pos}")
    dnum = nums["lambda_post"] - nums["lambda_pre_10"]; real = float(dnum.sum() / den); boot = (W @ dnum) / (W @ den_i)
    out["post_minus_pre_10"] = dict(real=real, ci95=pct(boot), resample_unit=unit, n_boot=int(len(boot)), ci_excludes_0=bool(not (np.percentile(boot, 2.5) <= 0 <= np.percentile(boot, 97.5))))
    log(f"    λ_post minus λ_pre(10) = {real:+.4f}, resampled by {unit} [{out['post_minus_pre_10']['ci95'][0]:+.4f}, {out['post_minus_pre_10']['ci95'][1]:+.4f}]")
    out["per_appointment_numerators"] = {k: v.tolist() for k, v in nums.items()}; out["per_appointment_denominator"] = den_i.tolist()
    return out

def read_two(S):
    pos = {m: S[f"lambda_pre_{m}"]["position"] for m in MS}
    if all(v == "within the middle 95% of the reassignments" for v in pos.values()): overall = "lambda_pre is within the middle 95% of the reassignments, read as no sign before the appointment that the team was already moving toward this coach's last team"
    elif any(v == "above the 97.5th percentile of the reassignments" for v in pos.values()): overall = "lambda_pre is above the 97.5th percentile of the reassignments, read as the team already moving his way before the appointment, possibly because the club chose the direction first"
    else: overall = "lambda_pre is below the 2.5th percentile of the reassignments, a case for which the plan gives no reading, numbers reported as they are"
    return dict(position_by_m={str(m): v for m, v in pos.items()}, lambda_post_position=S["lambda_post"]["position"], overall=overall,
                ms_above_swap_p97_5=[m for m in MS if pos[m] == "above the 97.5th percentile of the reassignments"], ms_below_swap_p2_5=[m for m in MS if pos[m] == "below the 2.5th percentile of the reassignments"])

def window_checks(pre):
    inc = [r for r in pre if r["included"]]
    return dict(n_included=len(inc), every_window_ends_before_new_first_match=bool(all(r["window_last_match"] < r["new_first_match"] for r in inc)),
                every_window_last_match_is_predecessor_last_match=bool(all(r["window_last_match"] == r["pred_last_match"] for r in inc)),
                earlier_matches_never_after_window_start=bool(all(r["earlier_last_match"] <= r["window_first_match"] for r in inc)),
                min_n_earlier=int(min(r["n_earlier"] for r in inc)), max_p_recombined_abs_diff=float(max(r["p_recombined_max_abs_diff"] for r in inc)))

def run_block(D, tag, burn_main):
    """The Understat part of analysis two. With burn_main true, the random numbers of the resampling of the main-data appointments are used up between the reassignments and the resampling of coaches, in the order of the original script"""
    rng = np.random.default_rng(SEED_PRE)
    co = D["coach"]; inc = np.array([r["included"] for r in D["pre"]]); pu = [r for r in D["pre"] if r["included"]]; co_u = co[inc]
    log(f"  {tag} {len(co)} appointments, {int(inc.sum())} with a predecessor of at least {PRE_WINDOW + PRE_MIN_EARLIER} matches, {int((~inc).sum())} left out, {len(set(co_u))} coaches, {el()}")
    Q, n_redraw = shuffles(rng, co_u, f"{tag} analysis two")
    assert not np.any(co_u[Q] == co_u[None, :]) and np.all(np.sort(Q, axis=1) == np.arange(len(co_u))[None, :])
    if burn_main: burn_appt_weights(rng, N_MAIN_7, f"{tag} analysis two")
    W = group_weights(rng, co_u, f"{tag} analysis two", "coach")
    S = dict(n_appointments_before=int(len(co)), n_excluded=int((~inc).sum()), n_coaches=int(len(set(co_u))), n_midseason=int(D["MID"][inc].sum()), n_season_start=int((~D["MID"][inc]).sum()))
    S.update(pretrend(f"{tag} analysis two", D["A"][inc], np.array([r["p0"] for r in pu]), {m: np.array([r["ypre"][m] for r in pu]) for m in MS}, D["Y10"][inc], Q, W, "coach"))
    S["reading"] = read_two(S)
    S["shuffle_checks"] = dict(n_shuffles=int(len(Q)), shuffles_giving_any_appointment_its_own_coach=int(np.sum(np.any(co_u[Q] == co_u[None, :], axis=1))), shuffles_redrawn_after_100_rounds=int(n_redraw))
    S["windows"] = [{k: v for k, v in r.items() if k not in ("p0", "ypre")} for r in D["pre"]]
    S["window_checks"] = window_checks(D["pre"])
    wc = S["window_checks"]
    log(f"  {tag} window checks, {wc['n_included']} included, every window ends before the new coach's first match {wc['every_window_ends_before_new_first_match']}, every window ends with the predecessor's last match {wc['every_window_last_match_is_predecessor_last_match']}, "
        f"at least {wc['min_n_earlier']} earlier matches, largest deviation of p₀ and the window recombined by matches from p {wc['max_p_recombined_abs_diff']:.1e}")
    log(f"  {tag} reading (the wording of analysis two applied to a post hoc analysis) {S['reading']['overall']}")
    return S


# ====================================================================
# main
# ====================================================================
def main():
    _LOG[0] = open(RES / "pretrend_later_understat.log", "w", encoding="utf-8")
    log(f"[stage 0] reading the data, {time.strftime('%Y-%m-%d %H:%M:%S')}. A post hoc analysis, written with the results of the 121 earlier appointments known")
    E = build_earlier(); log(f"  earlier 121, {len(E['A'])} appointments, {len(set(E['coach']))} coaches, {int(E['MID'].sum())} during a season, {E['n_nan_cells']} missing cells in the four measures, {el()}")
    L = build_later(); c = L["check"]
    log(f"  later appointments {c['n']} (original {c['ref_n']}), {c['n_coaches']} coaches (original {c['ref_n_coaches']}), {c['n_midseason']} during a season (original {c['ref_n_midseason']}), "
        f"ten-match share of the way {c['lambda_10']:.12f} (original {c['ref_lambda_10']:.12f}), midpoint card error {c['midpoint_mae']:.12f} (original {c['ref_midpoint_mae']:.12f}), {L['n_nan_cells']} missing cells in the four measures, "
        f"{'passed' if c['passed'] else 'failed'}, {el()}")
    if not (len(E["A"]) == 121 and c["passed"]):
        log("Check of the appointment sets failed, stopping without any result"); _LOG[0].close(); raise SystemExit(1)

    # ---------------- stage 1, reproducing analysis two on the 121 earlier appointments ----------------
    log(f"\n[stage 1] reproducing analysis two on the 121 earlier appointments, generator {SEED_PRE}, in the order of the original script (reassignments, resampling of the main-data appointments, resampling of coaches), tolerance {TOL:.0e}")
    SE = run_block(E, "earlier 121", burn_main=True)
    ref = json.load(open(RES / "coach_term_and_pretrend.json")); ref_u = ref["analysis_2"]["understat"]
    assert ref["analysis_2"]["main"]["n_appointments"] == N_MAIN_7
    pairs = []
    for nm in [f"lambda_pre_{m}" for m in MS] + ["lambda_post"]:
        pairs += [(f"{nm}.real", SE[nm]["real"], ref_u[nm]["real"])] + [(f"{nm}.swap.{k}", SE[nm]["swap"][k], ref_u[nm]["swap"][k]) for k in ("mean", "p2_5", "p97_5", "share_ge_real")]
    pairs += [("post_minus_pre_10.real", SE["post_minus_pre_10"]["real"], ref_u["post_minus_pre_10"]["real"]),
              ("post_minus_pre_10.ci95_lo", SE["post_minus_pre_10"]["ci95"][0], ref_u["post_minus_pre_10"]["ci95"][0]),
              ("post_minus_pre_10.ci95_hi", SE["post_minus_pre_10"]["ci95"][1], ref_u["post_minus_pre_10"]["ci95"][1]),
              ("denominator", SE["denominator"], ref_u["denominator"])]
    num_diff = max(float(np.max(np.abs(np.array(SE["per_appointment_numerators"][k]) - np.array(ref_u["per_appointment_numerators"][k])))) for k in SE["per_appointment_numerators"])
    counts_same = all(SE[k] == ref_u[k] for k in ("n_appointments", "n_appointments_before", "n_excluded", "n_coaches", "n_midseason", "n_season_start"))
    windows_same = [ {k: v for k, v in r.items() if k not in ("pred_first_match", "league_season")} for r in SE["windows"]] == ref_u["windows"]
    REPRO = dict(tolerance=TOL, source="results/coach_term_and_pretrend.json analysis_2.understat",
                 values=[dict(quantity=q, here=float(h), logged=float(r), abs_diff=float(abs(h - r))) for q, h, r in pairs],
                 max_abs_diff=float(max(abs(h - r) for _, h, r in pairs)), per_appointment_numerators_max_abs_diff=num_diff, counts_same=bool(counts_same), windows_same=bool(windows_same))
    REPRO["passed"] = bool(REPRO["max_abs_diff"] <= TOL and num_diff <= TOL and counts_same and windows_same)
    log(f"\n  reproduction (here against the stored values)")
    for v in REPRO["values"]: log(f"    {v['quantity']:28s} {v['here']:.15f}  {v['logged']:.15f}  difference {v['abs_diff']:.1e}")
    log(f"  largest difference of the per-appointment numerators {num_diff:.1e}, counts the same {counts_same}, windows the same record by record {windows_same}, {'passed' if REPRO['passed'] else 'failed'}")
    if not REPRO["passed"]:
        log("Reproduction failed, stopping without the result of the later appointments"); _LOG[0].close(); raise SystemExit(1)

    # ---------------- stage 2, the 196 later appointments ----------------
    log(f"\n[stage 2] the 196 later appointments, same algorithm, a new generator with seed {SEED_PRE}, reassignments first and then resampling of coaches (without the main-data step); reassignments only among the later appointments in this analysis")
    SL = run_block(L, "later 196", burn_main=False)
    inc = [r for r in SL["windows"] if r["included"]]
    n_pred_before_cut = int(sum(pd.Timestamp(r["pred_first_match"]) < CUT for r in inc))
    n_window_before_cut = int(sum(pd.Timestamp(r["window_first_match"]) < CUT for r in inc))
    by_ls = pd.Series([r["league_season"] for r in inc]).value_counts().sort_index().to_dict()
    log(f"  of the {len(inc)} in this analysis, {n_pred_before_cut} have a predecessor spell starting before 2019-07-01 and {n_window_before_cut} a window starting before 2019-07-01")
    log("  appointments by league-season of the new spell's first match " + json.dumps(by_ls, ensure_ascii=False))
    excl = [r for r in SL["windows"] if not r["included"]]
    log(f"  the {len(excl)} left out, by the predecessor's number of matches " + json.dumps(pd.Series([r["n_pred"] for r in excl]).value_counts().sort_index().to_dict()))

    # ---------------- summary ----------------
    log(f"\n[stage 3] the two sets side by side (window of 10 matches before the appointment)")
    for tag, S in (("earlier 121", SE), ("later 196", SL)):
        x, y, d = S["lambda_pre_10"], S["lambda_post"], S["post_minus_pre_10"]
        log(f"  {tag}  {S['n_appointments']} appointments ({S['n_coaches']} coaches), λ_pre {x['real']:.4f}, middle 95% of the reassignments {x['swap']['p2_5']:.4f} to {x['swap']['p97_5']:.4f}, mean {x['swap']['mean']:.4f}, "
            f"at or above the real value {x['swap']['share_ge_real']:.4f}; λ_post {y['real']:.4f}, reassignment mean {y['swap']['mean']:.4f}; difference {d['real']:.4f} ({d['ci95'][0]:.4f} to {d['ci95'][1]:.4f})")

    CHOICES = [
        "A post hoc analysis without a prior plan. It asks whether teams in the later appointments had already moved toward the incoming coach's last team before the appointment, and it was written when it was known that lambda_pre(10) of the 121 earlier appointments is above the 97.5th percentile of the reassignments.",
        "The later appointments follow the definition of understat_out_of_time.py and are rebuilt as in understat_out_of_time_overlap.py from the merged panel data/understat_out_of_time_panel.csv.gz and the Transfermarkt schedule, with the new spell's first match on or after 2019-07-01, under the exclusion rule of the original script for missing matches (an appointment is not used if any match between the predecessor's first match and the new coach's tenth, or within the coach's previous spell, has no style data); checked are the 196 appointments, 142 coaches, 111 made during a season, the ten-match share of the way and the error of the midpoint card.",
        "The exclusion rule for missing matches covers the whole predecessor spell, so no predecessor spell in this analysis contains a league match that is on the schedule but was not merged with the archive (matches awarded by forfeit are merged but have no style data and, as in the original script, do not trigger the exclusion). The 121 earlier appointments come from the original panel, which has no such rule, as in analysis two.",
        "For the later appointments a, p0 and the window before the appointment use the standardized values stored in the merged panel (rows before 2019 keep the original panel, later rows are standardized within the new league-seasons), as in the out-of-time test. A predecessor spell may start before 2019-07-01.",
        "The pool of reassignments is the later appointments in this analysis themselves, without the 121 earlier ones, because the out-of-time test reassigns among its 196 and analysis two among the appointments in the analysis; together these give this pool.",
        "The generator seed is 20261124 as in analysis two, with a separate generator for the later appointments, reassignments first and then resampling of coaches. Between these two steps the original script resamples the seven appointments of the main data; here the same random numbers are used up only when the 121 earlier appointments are reproduced, and the later appointments have no such step.",
        "The reading follows the readings written in advance for analysis two, applied mechanically as a label only; this analysis itself is post hoc.",
    ]
    log(f"\n[stage 4] {len(CHOICES)} judgments and choices")
    for x in CHOICES: log("  choice  " + x)

    OUT = dict(note="A post hoc analysis without a prior plan, of whether teams in the later appointments had already moved toward the incoming coach's last team before the appointment, written with the results of the 121 earlier appointments known",
               generated_by="code/pretrend_later_understat.py", algorithm_from="analysis two of code/coach_term_and_pretrend_understat.py, the Understat part of the full analysis (copied, not imported)",
               later_set_from="the definition of code/understat_out_of_time.py, rebuilt as in code/understat_out_of_time_overlap.py",
               settings=dict(n_draws=N_DRAW, seed=SEED_PRE, pre_window=PRE_WINDOW, pre_min_earlier=PRE_MIN_EARLIER, min_predecessor_matches=PRE_WINDOW + PRE_MIN_EARLIER, ms=MS, tolerance=TOL, cut=str(CUT.date())),
               later_set_check=L["check"], reproduction_earlier_121=REPRO, earlier_121=SE,
               later_196=dict(SL, n_predecessor_spell_starts_before_cut=n_pred_before_cut, n_window_starts_before_cut=n_window_before_cut, included_by_league_season=by_ls),
               choices=CHOICES)
    json.dump(OUT, open(RES / "pretrend_later_understat.json", "w"), indent=1, ensure_ascii=False, default=float)
    log(f"\nWritten to {(RES / 'pretrend_later_understat.json').relative_to(ROOT)} and {(RES / 'pretrend_later_understat.log').relative_to(ROOT)}, {time.time() - T0:.0f} s")
    _LOG[0].close()


if __name__ == "__main__":
    main()
