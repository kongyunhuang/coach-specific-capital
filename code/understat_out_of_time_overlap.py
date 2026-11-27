"""
understat_out_of_time_overlap.py, how far the out-of-time test overlaps the main data, and whether the results change without the overlap
============================
The analysis plan, written on 2026-11-21 at 15:55 before any result, is plans/understat_later_appointments_overlap.md.
From the merged panel saved by code/understat_out_of_time.py and the Transfermarkt schedule, the script rebuilds the
196 later appointments by the original rules and first reproduces the original result. It then counts how many of
them fall in the Premier League and LaLiga of 2022/23 to 2025/26, and how many of the seven appointments of the main
analysis and of the three held-out appointments are among them. Finally, on the sample without these appointments
(sample A), and on the sample that also drops one appointment where the same coach's name is spelled two ways (sample
B), it recomputes the share of the way at ten and at three matches, the coach term at ten matches, the errors of the
six forecasts and the four comparisons.

Input   data/understat_out_of_time_panel.csv.gz and data/understat_out_of_time_team_map.csv (both written by
        code/understat_out_of_time.py), results/understat_out_of_time.json, results/two_term_forecast.json,
        data/public/transfermarkt_games/games.csv.gz, data/public/understat_archive/team_match.csv (only to know which
        matches have style data)
Output  results/understat_out_of_time_overlap.json, results/understat_out_of_time_overlap.log

Usage
  python -u code/understat_out_of_time_overlap.py

Last modified 2026-11-21
"""
import json, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, RES = ROOT / "data" / "public", ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]; COMPS = ["GB1", "ES1", "L1", "IT1", "FR1", "RU1"]
N_DRAW, SEED = 10000, 20261125
CUT = pd.Timestamp("2019-07-01")
t0 = time.time(); rng = np.random.default_rng(SEED)
LOG = open(RES / "understat_out_of_time_overlap.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

# ---------------- panel and spells (as in understat_out_of_time.py) ----------------
tmr = pd.read_csv(ROOT / "data" / "understat_out_of_time_panel.csv.gz", parse_dates=["date"]).sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
def Z(s): return by_spell[s][DIMS].to_numpy(float)
sv = tmr.groupby("spell_id")[DIMS].mean()
# Matches with style data, rebuilt as in the original script. The matches in the panel, plus the matches merged between the archive and Transfermarkt (same club, season,
# side and score, dates at most 3 days apart) that belong to a league-season in use (the original script recorded this set before dropping rows without a head coach or measures).
ORIG = json.load(open(RES / "understat_out_of_time.json"))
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
    comp, season = r.first_ls.split("_")
    appts.append(dict(coach=r.coach, club=r.club, comp=comp, season=int(season), first_date=str(r.first_date.date()), pred_coach=pr.coach, prior_club=prior.club,
                      a=sv.loc[prior.spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy(), y10=np.nanmean(Z(r.spell_id)[:10], axis=0), y3=np.nanmean(Z(r.spell_id)[:3], axis=0)))
A = np.array([x["a"] for x in appts]); P = np.array([x["p"] for x in appts]); Y10 = np.array([x["y10"] for x in appts]); Y3 = np.array([x["y3"] for x in appts])
coach = np.array([x["coach"] for x in appts]); n = len(appts)
def lam(a_, p_, y_, w=None):
    num = ((y_ - p_) * (a_ - p_)).sum(axis=1); den = ((a_ - p_) ** 2).sum(axis=1)
    return float(num.sum() / den.sum()) if w is None else float((w * num).sum() / (w * den).sum())
card0 = float(np.mean(np.abs(Y10 - 0.5 * (A + P)))); lam0 = lam(A, P, Y10)
ok = bool(n == 196 and abs(card0 - ORIG["frozen_forecast"]["mae"]["midpoint"]) <= 1e-9 and abs(lam0 - ORIG["full"]["lambda_10"]["real"]) <= 1e-9)
log(f"[stage 1] reproduction, {n} appointments, lambda at ten matches {lam0:.12f} (original {ORIG['full']['lambda_10']['real']:.12f}), midpoint card error {card0:.12f} (original {ORIG['frozen_forecast']['mae']['midpoint']:.12f}), {'passed' if ok else 'failed'}")
if not ok:
    log("Reproduction failed, stopping"); LOG.close(); raise SystemExit(1)

# ---------------- counting the overlap ----------------
in_window = np.array([x["comp"] in ("GB1", "ES1") and 2022 <= x["season"] <= 2025 for x in appts])
SEVEN = [("Iraola", "Bournemouth"), ("O'Neil", "Wolverhampton"), ("Lopetegui", "West Ham"), ("Potter", "West Ham"), ("Moyes", "Everton"), ("García Pimienta", "Sevilla"), ("Arrasate", "Mallorca")]
THREE = [("Postecoglou", "Nottingham"), ("Nuno", "West Ham"), ("Frank", "Tottenham")]
def found(lst): return [(c, k, any((c in x["coach"]) and (k in x["club"]) and x["season"] >= 2022 for x in appts)) for c, k in lst]
f7, f3 = found(SEVEN), found(THREE)
variant = np.array([x["coach"] == "Marcel Lička" and x["pred_coach"] == "Marcel Licka" for x in appts])
log(f"\n[stage 2] of the 196, appointments whose new spell starts in the Premier League or LaLiga of 2022/23 to 2025/26 {int(in_window.sum())}")
log("  the seven appointments of the main analysis among them, " + ", ".join(f"{c} to {k} {'in' if z else 'not in'}" for c, k, z in f7) + f", {sum(z for _, _, z in f7)} in all")
log("  the three held-out appointments among them, " + ", ".join(f"{c} to {k} {'in' if z else 'not in'}" for c, k, z in f3) + f", {sum(z for _, _, z in f3)} in all")
log(f"  appointments where the same coach's name is spelled two ways {int(variant.sum())}")
for x in [x for x, w in zip(appts, in_window) if w]: log(f"    {x['comp']}_{x['season']} {x['first_date']} {x['coach']} to {x['club']} (last team {x['prior_club']}, predecessor {x['pred_coach']})")

# ---------------- recomputed without the overlap ----------------
co = json.load(open(RES / "two_term_forecast.json"))["full_sample_coefficients"]; bc, bm, g_ = co["b_c"], co["b_m"], co["g"]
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
def coach_term(a_, p_, y_, w=None):
    x1, x2, t = a_ - p_, 0 - p_, y_ - p_; w_ = np.ones(len(a_)) if w is None else w
    s11 = (w_ * (x1 * x1).sum(1)).sum(); s12 = (w_ * (x1 * x2).sum(1)).sum(); s22 = (w_ * (x2 * x2).sum(1)).sum(); r1 = (w_ * (x1 * t).sum(1)).sum(); r2 = (w_ * (x2 * t).sum(1)).sum()
    return float((r1 * s22 - r2 * s12) / (s11 * s22 - s12 * s12))
def analyse(sel, tag):
    a_, p_, c_, y10, y3 = A[sel], P[sel], coach[sel], Y10[sel], Y3[sel]; m = int(sel.sum())
    Q = shuffles(c_); W = cluster_weights(c_); out = dict(n=m, n_coaches=int(len(set(c_))))
    for k, y_ in ((10, y10), (3, y3)):
        real = lam(a_, p_, y_); sh = np.array([lam(a_[q], p_, y_) for q in Q]); bt = np.array([lam(a_, p_, y_, w) for w in W])
        out[f"lambda_{k}"] = dict(real=real, ci95=[float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))], swap_mean=float(sh.mean()), swap_p97_5=float(np.percentile(sh, 97.5)),
                                  share_ge_real=float(np.mean(sh >= real)), holds=bool(real > np.percentile(sh, 97.5) and np.percentile(bt, 2.5) > sh.mean()))
        log(f"  {tag} lambda_{k} = {real:.3f} ({np.percentile(bt, 2.5):.3f} to {np.percentile(bt, 97.5):.3f}), reassignment mean {sh.mean():.3f}, share at or above the real {np.mean(sh >= real):.4f}")
    b = coach_term(a_, p_, y10); sh = np.array([coach_term(a_[q], p_, y10) for q in Q]); bt = np.array([coach_term(a_, p_, y10, w) for w in W])
    out["coach_term_10"] = dict(beta_coach=b, ci95=[float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))], swap_mean=float(sh.mean()), share_ge_real=float(np.mean(sh >= b)),
                                holds=bool(np.percentile(bt, 2.5) > 0 and np.mean(sh >= b) < 0.025))
    log(f"  {tag} coach term (10 matches) = {b:.3f} ({np.percentile(bt, 2.5):.3f} to {np.percentile(bt, 97.5):.3f}), reassignment mean {sh.mean():.3f}, share at or above the real {np.mean(sh >= b):.4f}")
    F = dict(two_term=p_ + bc * (a_ - p_) + bm * (0 - p_), regression_only=p_ + g_ * (0 - p_), midpoint=0.5 * (a_ + p_), shrink_half=0.5 * p_, keep=p_, copy=a_)
    E = {k: np.mean(np.abs(y10 - v), axis=1) for k, v in F.items()}; out["mae"] = {k: float(v.mean()) for k, v in E.items()}; out["tests"] = {}
    log(f"  {tag} mean absolute error, " + ", ".join(f"{k} {v.mean():.4f}" for k, v in E.items()))
    FL = rng.choice([-1.0, 1.0], size=(N_DRAW, m))
    for better, worse in (("midpoint", "copy"), ("midpoint", "shrink_half"), ("two_term", "regression_only"), ("two_term", "shrink_half")):
        d = E[worse] - E[better]; obs = float(d.mean()); p = float((np.sum((FL * d).mean(axis=1) >= obs) + 1) / (N_DRAW + 1))
        btd = (W * d).sum(axis=1) / W.sum(axis=1); lo, hi = np.percentile(btd, [2.5, 97.5])
        out["tests"][f"{better}_vs_{worse}"] = dict(mean_diff=obs, p_one_sided=p, ci95=[float(lo), float(hi)], holds=bool(p < 0.05 and lo > 0))
        log(f"  {tag} {better} against {worse}, mean difference {obs:+.4f}, one-sided p = {p:.4f}, interval {lo:+.4f} to {hi:+.4f}")
    return out
OUT = dict(note="Analysis plan in plans/understat_later_appointments_overlap.md", generated_by="code/understat_out_of_time_overlap.py", seed=SEED,
           reproduction=dict(n=n, lambda_10=lam0, midpoint_mae=card0, passed=ok),
           overlap=dict(n_in_main_leagues_and_seasons=int(in_window.sum()), seven_main_appointments=[dict(coach=c, club=k, in_196=bool(z)) for c, k, z in f7],
                        n_seven_in_196=int(sum(z for _, _, z in f7)), three_heldout=[dict(coach=c, club=k, in_196=bool(z)) for c, k, z in f3], n_three_in_196=int(sum(z for _, _, z in f3)),
                        n_name_variant=int(variant.sum())))
log(f"\n[stage 3] sample A, without the appointments of the Premier League and LaLiga of 2022/23 to 2025/26, {time.time() - t0:.0f} s so far")
OUT["sample_a_without_main_leagues_and_seasons"] = analyse(~in_window, "sample A")
log(f"\n[stage 4] sample B, also without the appointment whose name is spelled two ways, {time.time() - t0:.0f} s so far")
OUT["sample_b_also_without_name_variant"] = analyse(~in_window & ~variant, "sample B")
OUT["deviations"] = []
json.dump(OUT, open(RES / "understat_out_of_time_overlap.json", "w"), ensure_ascii=False, indent=1)
log(f"\nResult written to {(RES / 'understat_out_of_time_overlap.json').relative_to(ROOT)}, {time.time() - t0:.0f} s in all"); LOG.close()
