"""
understat_out_of_time.py, an out-of-time test that extends the public data to 2025/26
============================
The analysis plan, written on 2026-11-21 at 15:02 before any data were fetched, is plans/understat_later_appointments.md.
The script reads the team-match data of the 2019 to 2025 seasons fetched by code/understat_archive_fetch.py, first
checks the fields match by match against the 2018 Premier League season of the OpenML copy, then attaches the head
coaches named in Transfermarkt, computes the four measures as defined in code/public_replication.py, standardizes them
within league-season, appends them to the original panel (2014/15 to 2018/19) and divides the spells again. On the
appointments whose new spell starts on or after 2019-07-01 it then does four things, the share of the way lambda (1, 3,
5 and 10 matches, with reassignments and coach resampling), the coach term of the two-term regression, forecasts with
the coefficients fitted on 2014/15 to 2018/19 and left unchanged, and readings of the first 3, 5 and 10 matches of the
three held-out appointments of 2025/26. The merged panel and the team-name map are derived from the archived pages, so
they are written under data/, which is not shipped.

Input   data/public/understat_archive/team_match.csv and manifest.json, data/public/openml_43655/football_xg_match_stats.arff,
        data/public/transfermarkt_games/games.csv.gz, results/public_replication_panel.csv.gz,
        results/public_replication_team_map.csv, results/two_term_forecast.json
Output  results/understat_out_of_time.json, results/understat_out_of_time.log,
        data/understat_out_of_time_team_map.csv, data/understat_out_of_time_panel.csv.gz

Usage
  MAP_ONLY=1 python -u code/understat_out_of_time.py     # field check and team-name map only, to be looked at by hand before the full run
  python -u code/understat_out_of_time.py

Last modified 2026-11-21
"""
import csv, difflib, json, os, re, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, RES, ARC = ROOT / "data" / "public", ROOT / "results", ROOT / "data" / "public" / "understat_archive"
PAGE2LEAGUE = {"EPL": "EPL", "La_liga": "La liga", "Bundesliga": "Bundesliga", "Serie_A": "Serie A", "Ligue_1": "Ligue 1", "RFPL": "RFPL"}
LEAGUE = {"EPL": "GB1", "La liga": "ES1", "Bundesliga": "L1", "Serie A": "IT1", "Ligue 1": "FR1", "RFPL": "RU1"}
DIMS = ["press", "conceded", "retention", "progression"]
KS = [1, 3, 5, 10]
N_DRAW, SEED = 10000, 20261124
CUT = pd.Timestamp("2019-07-01")
t0 = time.time(); rng = np.random.default_rng(SEED)
LOG = open(RES / "understat_out_of_time.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

# ---------------- reading the archive ----------------
log(f"[stage 0] reading the archive, {time.strftime('%Y-%m-%d %H:%M:%S')}")
manifest = json.load(open(ARC / "manifest.json"))
a = pd.read_csv(ARC / "team_match.csv")
a["league"] = a.league.map(PAGE2LEAGUE); a["comp"] = a.league.map(LEAGUE)
a["dt"] = pd.to_datetime(a["date"]); a["day"] = a.dt.dt.normalize()
a["home"] = (a.h_a == "h").astype(int)
a["ppda_own"] = a.ppda_att / a.ppda_def.replace(0, np.nan); a["ppda_opp"] = a.ppda_allowed_att / a.ppda_allowed_def.replace(0, np.nan)
a["deep_own"] = a.deep.astype(float); a["deep_opp"] = a.deep_allowed.astype(float)
a["scored"] = a.scored.astype(float); a["missed"] = a.missed.astype(float)
cover = {}
for k, v in manifest.items():
    if v.get("missing"): cover[k] = dict(missing=True); continue
    cover[k] = dict(kind=v["kind"], timestamp=v["timestamp"], after_season_end=v["after_season_end"], n_teams=v["n_teams"], per_team_min=v["matches_per_team_min"],
                    per_team_max=v["matches_per_team_max"], last_match=v["last_match_date"][:10])
    log(f"  {k:18s} {v['kind']:4s} {v['timestamp']} after the end of the season {v['after_season_end']}, {v['n_teams']} teams, {v['matches_per_team_min']} to {v['matches_per_team_max']} matches per team, last match {v['last_match_date'][:10]}")

# ---------------- field check, Premier League 2018 against OpenML ----------------
log("\n[stage 1] field check, 2018 Premier League season, archive against the OpenML copy")
lines = open(PUB / "openml_43655" / "football_xg_match_stats.arff", encoding="utf-8").read().split("\n")
i_data = [k for k, l in enumerate(lines) if l.strip().upper() == "@DATA"][0]
cols = [re.search(r'@ATTRIBUTE\s+("?[^"\s]+"?)', l, re.I).group(1).strip('"') for l in lines[:i_data] if l.upper().startswith("@ATTRIBUTE")]
u = pd.DataFrame([r for r in csv.reader(lines[i_data + 1:], quotechar="'", skipinitialspace=True) if r], columns=cols)
u["day"] = pd.to_datetime(u["Date"], format="%b %d %Y"); u["season"] = u.day.apply(lambda d: d.year if d.month >= 7 else d.year - 1)
u = u[(u.League == "EPL") & (u.season == 2018)].copy()
for c in ["Home_PPDA", "Away_PPDA", "Home_Deep", "Away_Deep"]: u[c] = pd.to_numeric(u[c], errors="coerce")
o = pd.concat([pd.DataFrame(dict(team=u.Home_Team, day=u.day, home=1, o_ppda_own=u.Home_PPDA, o_ppda_opp=u.Away_PPDA, o_deep_own=u.Home_Deep, o_deep_opp=u.Away_Deep)),
               pd.DataFrame(dict(team=u.Away_Team, day=u.day, home=0, o_ppda_own=u.Away_PPDA, o_ppda_opp=u.Home_PPDA, o_deep_own=u.Away_Deep, o_deep_opp=u.Home_Deep))])
v18 = a[(a.league == "EPL") & (a.season == 2018)].merge(o, on=["team", "home"], how="inner", suffixes=("", "_o"))
v18 = v18[(v18.day - v18.day_o).dt.days.abs() <= 1]
agree = {c: float(np.mean(np.abs(v18[c] - v18["o_" + c]) <= (0.011 if c.startswith("ppda") else 0.0))) for c in ["ppda_own", "ppda_opp", "deep_own", "deep_opp"]}
VAL = dict(n_archive=int(((a.league == "EPL") & (a.season == 2018)).sum()), n_openml=int(len(o)), n_matched=int(len(v18)), agreement=agree)
log(f"  archive {VAL['n_archive']} team-matches, OpenML {VAL['n_openml']} team-matches, matched by team name, home or away and dates at most a day apart {VAL['n_matched']}, agreement of the four fields " + ", ".join(f"{k} {x:.4f}" for k, x in agree.items()))
VAL["passed"] = bool(VAL["n_matched"] >= 0.99 * VAL["n_archive"] and min(agree.values()) >= 0.99)
if not VAL["passed"]:
    log("Field check failed, stopping without any result"); LOG.close(); raise SystemExit(1)
log("  Field check passed")
a = a[a.season >= 2019].copy()

# ---------------- team-name map (co-occurrences on the same day, on the same side and with the same score) ----------------
log("\n[stage 2] team-name map")
g = pd.read_csv(PUB / "transfermarkt_games" / "games.csv.gz")
g = g[g.competition_id.isin(LEAGUE.values()) & g.season.between(2019, 2025)].copy(); g["day"] = pd.to_datetime(g["date"]).dt.normalize()
tl = pd.concat([pd.DataFrame(dict(game_id=g.game_id, comp=g.competition_id, season=g.season, day=g.day, home=1, club_id=g.home_club_id, club=g.home_club_name, opp_id=g.away_club_id,
                                  manager=g.home_club_manager_name, gf=g.home_club_goals, ga=g.away_club_goals)),
                pd.DataFrame(dict(game_id=g.game_id, comp=g.competition_id, season=g.season, day=g.day, home=0, club_id=g.away_club_id, club=g.away_club_name, opp_id=g.home_club_id,
                                  manager=g.away_club_manager_name, gf=g.away_club_goals, ga=g.home_club_goals))], ignore_index=True)
log(f"  Transfermarkt, six leagues, 2019 to 2025 seasons, {len(g)} matches; team-matches without a head coach {int(tl.manager.isna().sum())}")
tl["gf"] = tl.gf.astype(float); tl["ga"] = tl.ga.astype(float)
co = a.merge(tl, left_on=["comp", "season", "day", "home", "scored", "missed"], right_on=["comp", "season", "day", "home", "gf", "ga"])
cnt = co.groupby(["league", "team", "club_id"]).size().rename("n").reset_index()
tm_name = tl.dropna(subset=["club"]).drop_duplicates("club_id").set_index("club_id").club
old = pd.read_csv(RES / "public_replication_team_map.csv"); OLD = {(r.league, r.understat): int(r.tm_club_id) for r in old.itertuples()}
rows = []; n_flag = 0
for (L, team), gg in cnt.groupby(["league", "team"]):
    gg = gg.sort_values("n", ascending=False); best = int(gg.iloc[0].club_id); n_best = int(gg.iloc[0].n); n_second = int(gg.iloc[1].n) if len(gg) > 1 else 0
    n_u = int(((a.league == L) & (a.team == team)).sum()); sim = difflib.SequenceMatcher(None, team.lower(), str(tm_name.get(best, "")).lower()).ratio()
    flag = (n_best < 0.8 * n_u) or (n_second > 0.2 * n_best) or ((L, team) in OLD and OLD[(L, team)] != best)
    n_flag += flag
    rows.append(dict(league=L, understat=team, tm_club_id=best, tm_name=tm_name.get(best), n_understat=n_u, n_cooccur=n_best, n_second=n_second, similarity=round(sim, 2),
                     in_old_map=(L, team) in OLD, agrees_with_old=OLD.get((L, team)) == best if (L, team) in OLD else None, flag=bool(flag)))
tmap = pd.DataFrame(rows); tmap.to_csv(ROOT / "data" / "understat_out_of_time_team_map.csv", index=False)
for r in tmap.itertuples():
    log(f"  {r.league:10s} {r.understat:28s} -> {str(r.tm_name):40s} {r.n_understat:4d} {r.n_cooccur:4d} {r.n_second:3d} {r.similarity:.2f}" + ("  <- to be checked by hand" if r.flag else ""))
unmapped = sorted(set(zip(a.league, a.team)) - set(zip(tmap.league, tmap.understat)))
dup = tmap[tmap.duplicated(["league", "tm_club_id"], keep=False)]
log(f"  team names {len(tmap)}, to be checked by hand {n_flag}, with no match at all {len(unmapped)} {unmapped}, rows in which one Transfermarkt club is taken by two Understat names {len(dup)}")
if os.environ.get("MAP_ONLY"):
    LOG.close(); raise SystemExit("field check and team-name map only")
MAP = {(r.league, r.understat): r.tm_club_id for r in tmap.itertuples()}
a = a[[(L, t) in MAP for L, t in zip(a.league, a.team)]].copy()
a["club_id"] = [MAP[(L, t)] for L, t in zip(a.league, a.team)]

# ---------------- match-by-match merge with Transfermarkt (same club, season and side, nearest date at most 3 days apart) ----------------
log(f"\n[stage 3] match-by-match merge, {time.time() - t0:.0f} s so far")
a = a.reset_index(drop=True); a["uid"] = np.arange(len(a))
m = a.merge(tl, on=["comp", "season", "club_id", "home"], suffixes=("", "_tm"))
m["gap"] = (m.day - m.day_tm).dt.days.abs()
m = m[(m.gap <= 3) & (m.scored == m.gf) & (m.missed == m.ga)].sort_values(["uid", "gap"]).drop_duplicates("uid")
log(f"  archive team-matches {len(a)}, merged {len(m)} (same score and dates at most 3 days apart), not merged {len(a) - len(m)}; date difference 0 days {(m.gap == 0).sum()}, 1 day {(m.gap == 1).sum()}, 2 to 3 days {(m.gap >= 2).sum()}")
MERGE = dict(n_archive=int(len(a)), n_merged=int(len(m)), n_unmerged=int(len(a) - len(m)))
by_ls = a.groupby(["league", "season"]).size().rename("n").to_frame().join(m.groupby(["league", "season"]).size().rename("merged")).fillna(0)
by_ls["share"] = by_ls.merged / by_ls.n
n_tm = tl.groupby(["comp", "season"]).size()
ls_keep = []
for (L, y), r in by_ls.iterrows():
    key = [k for k, v in PAGE2LEAGUE.items() if v == L][0] + f"_{y}"; mv = manifest.get(key, {})
    covg = float(r.n / n_tm.get((LEAGUE[L], y), np.nan))
    ok = bool(covg >= 0.95 and r.share >= 0.95)
    cover[key].update(n_team_matches=int(r.n), coverage_vs_transfermarkt=covg, merged_share=float(r.share), used=ok)
    if ok: ls_keep.append((L, y))
    log(f"  {L:10s} {y}, team-matches {int(r.n)}, {covg:.3f} of the Transfermarkt team-matches of that season, merged {r.share:.3f}, archive after the end of the season {mv.get('after_season_end')}, {'used' if ok else 'not used'}")
m = m[[(L, y) in ls_keep for L, y in zip(m.league, m.season)]].copy()
new = pd.DataFrame(dict(game_id=m.game_id.astype(int), league=m.league, comp=m.comp, season=m.season, date=m.day_tm, home=m.home, club_id=m.club_id.astype(int), club=m.club,
                        opp_id=m.opp_id.astype(int), manager=m.manager, gf=m.gf.astype(float), ga=m.ga.astype(float), ppda_own=m.ppda_own, ppda_opp=m.ppda_opp,
                        deep_own=m.deep_own, deep_opp=m.deep_opp, xg=m.xG, xga=m.xGA))
new["pts"] = np.where(new.gf > new.ga, 3, np.where(new.gf == new.ga, 1, 0)).astype(float)
new["league_season"] = new.comp + "_" + new.season.astype(str)
for c, sgn, raw in [("press", -1, "ppda_own"), ("conceded", -1, "deep_opp"), ("retention", 1, "ppda_opp"), ("progression", 1, "deep_own")]:
    gr = new.groupby("league_season")[raw]; new[c] = sgn * (new[raw] - gr.transform("mean")) / gr.transform("std")
n_miss_mgr = int(new.manager.isna().sum()); n_miss_style = int(new[DIMS].isna().any(axis=1).sum())
log(f"  new team-matches {len(new)}, without a head coach {n_miss_mgr}, without measures {n_miss_style}")
have_new = set(new.game_id)
new = new[new.manager.notna() & new[DIMS].notna().all(axis=1)].copy()

# ---------------- combined panel and spells ----------------
oldp = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"]).drop(columns=["spell_id", "seq"])
tmr = pd.concat([oldp, new[oldp.columns]], ignore_index=True).sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
sid = np.empty(len(tmr), dtype=object)
for cid, gg in tmr.groupby("club_id", sort=False):
    prev, k = None, 0
    for idx, mg in zip(gg.index, gg.manager):
        if mg != prev: k += 1; prev = mg
        sid[idx] = f"{cid}_{k}"
tmr["spell_id"] = sid; tmr["seq"] = tmr.groupby("spell_id").cumcount()
tmr.to_csv(ROOT / "data" / "understat_out_of_time_panel.csv.gz", index=False)
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
def Z(s): return by_spell[s][DIMS].to_numpy(float)
def PT(s): return by_spell[s]["pts"].to_numpy(float)
sv = tmr.groupby("spell_id")[DIMS].mean()
first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
# When no archive was obtained for a league-season, a club's sequence of matches has a gap in the middle, and spells and "first ten matches" across the gap cannot be trusted.
# The full league schedule of Transfermarkt is checked, and an appointment is not used if a single league match with style data is missing over the time spanned by the three spells it depends on.
gall = pd.read_csv(PUB / "transfermarkt_games" / "games.csv.gz"); gall = gall[gall.competition_id.isin(LEAGUE.values()) & gall.season.between(2014, 2025)].copy()
gall["date"] = pd.to_datetime(gall["date"])
sched = pd.concat([gall[["game_id", "date", "home_club_id"]].rename(columns={"home_club_id": "club_id"}), gall[["game_id", "date", "away_club_id"]].rename(columns={"away_club_id": "club_id"})])
have = set(tmr.game_id) | have_new
sched["have"] = sched.game_id.isin(have); sched_by_club = {c: gg.sort_values("date") for c, gg in sched.groupby("club_id")}
def n_missing(club_id, d0, d1):
    gg = sched_by_club.get(club_id)
    if gg is None: return 0
    w = gg[(gg.date >= d0 - pd.Timedelta(days=3)) & (gg.date <= d1 + pd.Timedelta(days=3))]
    return int((~w.have).sum())
log(f"\n[stage 4] combined panel {len(tmr)} team-matches (original {len(oldp)}, new {len(new)}), {len(spells)} spells, {spells.coach.nunique()} coaches")

# ---------------- appointments ----------------
sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3
def find_refs(r):
    prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
    preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
    if not len(prior) or not len(preds): return None
    pr = preds.iloc[-1]
    if pr.coach == r.coach or pr.n < 10: return None
    return prior.iloc[-1], pr
appts = []; n_gap = 0
for r in sp_all[sp_all.n >= 10].itertuples():
    ref = find_refs(r)
    if ref is None: continue
    prior, pr = ref
    d10 = by_spell[r.spell_id].date.iloc[min(9, r.n - 1)]
    gap = n_missing(r.club_id, pr.first_date, d10) + n_missing(prior.club_id, prior.first_date, prior.last_date)
    if gap > 0:
        n_gap += 1; continue
    appts.append(dict(coach=r.coach, club=r.club, club_id=int(r.club_id), league_season=r.first_ls, first_date=r.first_date, new_n=int(r.n), new_spell=r.spell_id,
                      prior_club=prior.club, pred_coach=pr.coach, a=sv.loc[prior.spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy()))
n_all = len(appts); n_old = sum(x["first_date"] < CUT for x in appts)
appts = [x for x in appts if x["first_date"] >= CUT]
A = np.array([x["a"] for x in appts]); P = np.array([x["p"] for x in appts]); coach = np.array([x["coach"] for x in appts]); n = len(appts)
Y = {k: np.array([np.nanmean(Z(x["new_spell"])[:k], axis=0) for x in appts]) for k in KS}
MID = np.array([bool(x["first_date"] > first_club_ls[(x["club_id"], x["league_season"])]) for x in appts])
log(f"  appointments not used because a league match with style data is missing over the time spanned by their three spells {n_gap}")
log(f"  appointments on the combined panel {n_all}, of which {n_old} with the new spell starting before 2019-07-01 (the original analysis reported 121), later appointments {n}, coaches {len(set(coach))}, midseason {int(MID.sum())}, season start {int((~MID).sum())}")
log("  later appointments by league-season " + json.dumps(pd.Series([x["league_season"] for x in appts]).value_counts().sort_index().to_dict(), ensure_ascii=False))

# ---------------- reassignments and resampling ----------------
def shuffles(c, n_draw):
    Q = np.empty((n_draw, len(c)), dtype=np.int64)
    for it in range(n_draw):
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
def cluster_weights(c, n_draw):
    names, cidx = np.unique(c, return_inverse=True); C = len(names); W = np.empty((n_draw, len(c)))
    for it in range(n_draw): W[it] = np.bincount(rng.integers(0, C, C), minlength=C)[cidx]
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
def block(sel, tag):
    a_, p_, c_ = A[sel], P[sel], coach[sel]; out = dict(n=int(sel.sum()), n_coaches=int(len(set(c_))))
    Q = shuffles(c_, N_DRAW); W = cluster_weights(c_, N_DRAW)
    for k in KS:
        y_ = Y[k][sel]; real = lam(a_, p_, y_)
        sh = np.array([lam(a_[q], p_, y_) for q in Q]); bt = np.array([lam(a_, p_, y_, w) for w in W])
        out[f"lambda_{k}"] = dict(real=real, ci95=[float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))], swap_mean=float(sh.mean()),
                                  swap_p97_5=float(np.percentile(sh, 97.5)), swap_max=float(sh.max()), share_ge_real=float(np.mean(sh >= real)))
        log(f"  {tag} lambda_{k} = {real:.3f} (coach resampling {np.percentile(bt, 2.5):.3f} to {np.percentile(bt, 97.5):.3f}), reassignment mean {sh.mean():.3f}, 97.5th percentile {np.percentile(sh, 97.5):.3f}, share at or above the real {np.mean(sh >= real):.4f}")
    for k in (3, 10):
        y_ = Y[k][sel]; bc, bm = coach_term(a_, p_, y_)
        sh = np.array([coach_term(a_[q], p_, y_)[0] for q in Q]); bt = np.array([coach_term(a_, p_, y_, w)[0] for w in W])
        out[f"coach_term_{k}"] = dict(beta_coach=bc, beta_mean=bm, ci95=[float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))], swap_mean=float(sh.mean()),
                                      swap_p97_5=float(np.percentile(sh, 97.5)), share_ge_real=float(np.mean(sh >= bc)))
        log(f"  {tag} coach term ({k} matches) = {bc:.3f} ({np.percentile(bt, 2.5):.3f} to {np.percentile(bt, 97.5):.3f}), regression term {bm:.3f}, reassignment mean {sh.mean():.3f}, share at or above the real {np.mean(sh >= bc):.4f}")
    return out, W

OUT = dict(note="Analysis plan in plans/understat_later_appointments.md", generated_by="code/understat_out_of_time.py", seed=SEED, coverage=cover, field_check=VAL, merge=MERGE,
           team_map=dict(n=int(len(tmap)), n_flagged=int(n_flag), unmapped=[list(x) for x in unmapped]),
           appointments=dict(n_dropped_for_gaps=n_gap, n_all_combined=n_all, n_before_cut=n_old, n_out_of_time=n, n_coaches=int(len(set(coach))), n_midseason=int(MID.sum()), n_season_start=int((~MID).sum())))
log(f"\n[stage 5] share of the way and coach term, {time.time() - t0:.0f} s so far")
OUT["full"], Wfull = block(np.ones(n, bool), "all")
OUT["midseason"], _ = block(MID, "midseason")
OUT["season_start"], _ = block(~MID, "season start")

# ---------------- forecasts with frozen coefficients ----------------
log(f"\n[stage 6] forecasts with the coefficients fitted on 2014/15 to 2018/19 and left unchanged, {time.time() - t0:.0f} s so far")
co = json.load(open(RES / "two_term_forecast.json"))["full_sample_coefficients"]; bc, bm, gg_ = co["b_c"], co["b_m"], co["g"]
y10 = Y[10]
F = dict(two_term=P + bc * (A - P) + bm * (0 - P), regression_only=P + gg_ * (0 - P), midpoint=0.5 * (A + P), shrink_half=0.5 * P, keep=P, copy=A)
E = {k: np.mean(np.abs(y10 - v), axis=1) for k, v in F.items()}
OUT["frozen_forecast"] = dict(coefficients=co, mae={k: float(v.mean()) for k, v in E.items()}, tests={})
log("  mean absolute error, " + ", ".join(f"{k} {v.mean():.4f}" for k, v in E.items()))
FL = rng.choice([-1.0, 1.0], size=(N_DRAW, n))
for better, worse in (("midpoint", "copy"), ("midpoint", "shrink_half"), ("two_term", "regression_only"), ("two_term", "shrink_half")):
    d = E[worse] - E[better]; obs = float(d.mean()); p = float((np.sum((FL * d).mean(axis=1) >= obs) + 1) / (N_DRAW + 1))
    bt = (Wfull * d).sum(axis=1) / Wfull.sum(axis=1); lo, hi = np.percentile(bt, [2.5, 97.5])
    OUT["frozen_forecast"]["tests"][f"{better}_vs_{worse}"] = dict(mean_diff=obs, p_one_sided=p, ci95=[float(lo), float(hi)], share_better=float(np.mean(d > 0)),
                                                                 holds=bool(p < 0.05 and lo > 0))
    log(f"  {better} against {worse}, mean difference {obs:+.4f}, one-sided p = {p:.4f}, interval {lo:+.4f} to {hi:+.4f}, share of appointments more accurate {np.mean(d > 0):.3f}")

# ---------------- the three held-out appointments ----------------
log(f"\n[stage 7] the three held-out appointments of 2025/26")
HELD = [("Postecoglou", "Nottingham"), ("Nuno", "West Ham"), ("Frank", "Tottenham")]
OUT["heldout_three"] = []
for cname, clubname in HELD:
    cand = sp_all[sp_all.coach.str.contains(cname, na=False) & sp_all.club.str.contains(clubname, na=False) & (sp_all.first_date >= pd.Timestamp("2025-07-01"))]
    if not len(cand):
        log(f"  {cname} to {clubname}, this spell is not found in the combined panel"); OUT["heldout_three"].append(dict(coach=cname, club=clubname, found=False)); continue
    r = cand.sort_values("first_date").iloc[0]; ref = find_refs(r)
    if ref is None:
        log(f"  {cname} to {clubname}, no last spell or predecessor meets the rule"); OUT["heldout_three"].append(dict(coach=r.coach, club=r.club, found=True, refs=False, n=int(r.n))); continue
    prior, pr = ref; a_, p_ = sv.loc[prior.spell_id].to_numpy(), sv.loc[pr.spell_id].to_numpy(); z = Z(r.spell_id); pts = PT(r.spell_id)
    rec = dict(coach=r.coach, club=r.club, found=True, refs=True, n=int(r.n), first_date=str(r.first_date.date()), prior_club=prior.club, prior_n=int(prior.n), pred_coach=pr.coach, pred_n=int(pr.n),
               in_out_of_time_set=bool(r.n >= 10), readings={})
    for k in (3, 5, 10):
        kk = min(k, len(z)); y_ = np.nanmean(z[:kk], axis=0)
        rec["readings"][str(k)] = dict(matches_used=int(kk), share_of_way=float(((y_ - p_) * (a_ - p_)).sum() / ((a_ - p_) ** 2).sum()), points_per_match=float(pts[:kk].mean()))
    log(f"  {r.coach} to {r.club} ({r.n} matches from {r.first_date.date()}, last team {prior.club}, predecessor {pr.coach}), " +
        ", ".join(f"first {v['matches_used']} matches lambda = {v['share_of_way']:+.2f}, {v['points_per_match']:.2f} points per match" for v in rec["readings"].values()))
    OUT["heldout_three"].append(rec)

# ---------------- reading as written in the plan ----------------
def read_lambda(b, k):
    x = b[f"lambda_{k}"]; c1 = x["real"] > x["swap_p97_5"]; c2 = x["ci95"][0] > x["swap_mean"]
    return dict(above_swap_p97_5=bool(c1), interval_excludes_swap_mean=bool(c2), text="replicated" if (c1 and c2) else ("consistent in direction, the interval does not exclude the reassignment mean" if c1 else "not replicated"))
ct = OUT["full"]["coach_term_10"]
OUT["reading"] = dict(lambda_10=read_lambda(OUT["full"], 10), lambda_3=read_lambda(OUT["full"], 3),
                      coach_term_10=dict(interval_excludes_0=bool(ct["ci95"][0] > 0), share_ge_real_below_0_025=bool(ct["share_ge_real"] < 0.025),
                                         text="replicated" if (ct["ci95"][0] > 0 and ct["share_ge_real"] < 0.025) else "not replicated"),
                      forecast={k: v["holds"] for k, v in OUT["frozen_forecast"]["tests"].items()})
log("\nReading " + json.dumps(OUT["reading"], ensure_ascii=False))
OUT["deviations"] = ["When the data were fetched, the archives of Serie A 2022, Ligue 1 2024, the Bundesliga 2025 and the Russian Premier League 2025 were incomplete and Ligue 1 2025 had no archive, so these five league-seasons are not used, as the plan provides. The plan did not foresee that a missing league-season breaks a club's sequence of matches in the middle, so before any result was looked at a rule was added, that an appointment is not used if, over the time spanned by the three spells it depends on (from the start of the predecessor's spell to the tenth match of the new spell, and the coach's last spell), a single match of the Transfermarkt league schedule has no style data."]
json.dump(OUT, open(RES / "understat_out_of_time.json", "w"), ensure_ascii=False, indent=1, default=str)
log(f"\nResult written to {(RES / 'understat_out_of_time.json').relative_to(ROOT)}, {time.time() - t0:.0f} s in all"); LOG.close()
