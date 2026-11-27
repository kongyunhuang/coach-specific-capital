"""
public_replication.py, external replication with public data on six leagues and five seasons
============================
Understat match statistics (OpenML data set 43655, CC0) are joined to the head coach named on each match sheet in
transfermarkt-datasets (CC0). Every team-match gets four indicators, one per family (pressing, conceded, retention,
progression), standardized within league-season. Four analyses follow the estimators of the main paper: style travels
with the coach (club-restricted permutation), results after an in-season change (intention to treat and survivor
versions, controls matched on points over the previous five matches), the hiring expectation card (shrinkage baseline
and reassigned-coach placebo), and how fast the new style arrives (adoption index and placebo). The analysis plan,
written before any result was computed, is plans/public_replication.md.

Input   data/public/openml_43655/football_xg_match_stats.arff, data/public/transfermarkt_games/games.csv.gz
        (fetch both with code/download_public_data.py)
Output  results/public_replication.json, results/public_replication_team_map.csv, results/public_replication_panel.csv.gz

Usage
  python code/download_public_data.py
  python code/public_replication.py
  MAP_ONLY=1 python code/public_replication.py     stop after the team-name mapping and the merge check of the two sources

Last modified 2026-11-27
"""
import csv, difflib, json, os, re, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, RES = ROOT / "data" / "public", ROOT / "results"
RES.mkdir(exist_ok=True)
LEAGUE = {"EPL": "GB1", "La liga": "ES1", "Bundesliga": "L1", "Serie A": "IT1", "Ligue 1": "FR1", "RFPL": "RU1"}
DIMS = ["press", "conceded", "retention", "progression"]          # one per family; higher = more pressing / less conceded / more retention / more progression
PRE, MINBASE, NEWMIN, TARG = 5, 5, 15, 10
t0 = time.time()
def log(*a): print(*a, flush=True)

# ---------------- read ----------------
lines = open(PUB / "openml_43655" / "football_xg_match_stats.arff", encoding="utf-8").read().split("\n")
i_data = [k for k, l in enumerate(lines) if l.strip().upper() == "@DATA"][0]
cols = [re.search(r'@ATTRIBUTE\s+("?[^"\s]+"?)', l, re.I).group(1).strip('"') for l in lines[:i_data] if l.upper().startswith("@ATTRIBUTE")]
u = pd.DataFrame([r for r in csv.reader(lines[i_data + 1:], quotechar="'", skipinitialspace=True) if r], columns=cols)
u["date"] = pd.to_datetime(u["Date"], format="%b %d %Y"); u["season"] = u.date.apply(lambda d: d.year if d.month >= 7 else d.year - 1)
for c in ["Home_Goals", "Away_Goals", "Home_Deep", "Away_Deep"]: u[c] = pd.to_numeric(u[c], errors="coerce")
for c in ["Home_PPDA", "Away_PPDA", "Home_Expected_Goals", "Away_Expected_Goals"]: u[c] = pd.to_numeric(u[c], errors="coerce")
n_all = len(u); u = u[u.season.between(2014, 2018)].copy(); u["comp"] = u.League.map(LEAGUE)
log(f"Understat has {n_all} matches, {len(u)} in 2014/15 to 2018/19")
log(u.groupby(["League", "season"]).size().unstack().to_string())
g = pd.read_csv(PUB / "transfermarkt_games" / "games.csv.gz")
g = g[g.competition_id.isin(LEAGUE.values()) & g.season.between(2014, 2018)].copy(); g["date"] = pd.to_datetime(g["date"])
assert (g.groupby("season").date.min().dt.month >= 7).all(), "Transfermarkt season is not the starting year"
log(f"Transfermarkt has {len(g)} matches in the same seasons; home manager missing {g.home_club_manager_name.isna().sum()}, away manager missing {g.away_club_manager_name.isna().sum()}")

# ---------------- team-name mapping ----------------
def cooccur(shift_days):
    cnt = {}
    gg = g.copy(); gg["date"] = gg["date"] + pd.Timedelta(days=shift_days)
    m = u.merge(gg, left_on=["comp", "date"], right_on=["competition_id", "date"])
    for side, uc, tc in [("h", "Home_Team", "home_club_id"), ("a", "Away_Team", "away_club_id")]:
        for (L, un, tid), n in m.groupby(["League", uc, tc]).size().items(): cnt[(L, un, tid)] = cnt.get((L, un, tid), 0) + n
    return cnt
cnt = cooccur(0)
tm_name = pd.concat([g[["home_club_id", "home_club_name"]].rename(columns={"home_club_id": "id", "home_club_name": "name"}),
                     g[["away_club_id", "away_club_name"]].rename(columns={"away_club_id": "id", "away_club_name": "name"})]).drop_duplicates("id").set_index("id").name
umatch = u.groupby("League").apply(lambda x: sorted(set(x.Home_Team) | set(x.Away_Team)))
rows = []
for L, names in umatch.items():
    for un in names:
        cand = sorted([(n, tid) for (LL, nn, tid), n in cnt.items() if LL == L and nn == un], reverse=True)
        n_u = int(((u.League == L) & ((u.Home_Team == un) | (u.Away_Team == un))).sum())
        best_n, best = cand[0] if cand else (0, None); second = cand[1][0] if len(cand) > 1 else 0
        rows.append(dict(league=L, understat=un, tm_club_id=best, tm_name=tm_name.get(best), n_understat=n_u, n_cooccur=int(best_n), n_second=int(second),
                         similarity=round(difflib.SequenceMatcher(None, un.lower(), str(tm_name.get(best, "")).lower()).ratio(), 2)))
tmap = pd.DataFrame(rows)
dup = tmap[tmap.duplicated(["league", "tm_club_id"], keep=False)]
log("\nTeam-name mapping (league, Understat name, Transfermarkt name, Understat matches, co-occurrences on the same day and side, runner-up, string similarity)")
for r in tmap.itertuples(): log(f"  {r.league:10s} {r.understat:28s} -> {str(r.tm_name):38s} {r.n_understat:4d} {r.n_cooccur:4d} {r.n_second:3d} {r.similarity:.2f}"
                                + ("  <- check by hand" if (r.n_cooccur < 10 or r.n_cooccur < 0.9 * r.n_understat) else ""))
log(f"Rows in which one Transfermarkt club is taken by two Understat names: {len(dup)}" + (" (" + "; ".join(f"{a} and {b}" for a, b in zip(dup.understat, dup.tm_name)) + ")" if len(dup) else ""))
tmap.to_csv(RES / "public_replication_team_map.csv", index=False)
log("Checked by hand: every pair is the same club; Understat's Parma (2014/15) and Parma Calcio 1913 (2018/19) share one Transfermarkt club id and are treated as one club")
MAP = {(r.league, r.understat): r.tm_club_id for r in tmap.itertuples()}

# ---------------- match merge ----------------
u["h_id"] = [MAP[(L, t)] for L, t in zip(u.League, u.Home_Team)]; u["a_id"] = [MAP[(L, t)] for L, t in zip(u.League, u.Away_Team)]
key = ["competition_id", "home_club_id", "away_club_id", "season"]
m = u.merge(g, left_on=["comp", "h_id", "a_id", "season"], right_on=key, how="left", suffixes=("", "_tm"))
m["date_gap"] = (m["date"] - m["date_tm"]).dt.days.abs()
unmatched = m[m.game_id.isna()]
log(f"\nMerge on league, season, home and away club: {m.game_id.notna().sum()} of {len(u)} matches found, {len(unmatched)} not found")
for r in unmatched.itertuples(): log(f"  not found {r.League} {r.date.date()} {r.Home_Team} v {r.Away_Team}")
m = m[m.game_id.notna()].copy()
log(f"Date difference between the sources: 0 days {(m.date_gap == 0).sum()}, 1 day {(m.date_gap == 1).sum()}, 2 days or more {(m.date_gap >= 2).sum()}")
big_gap = m[m.date_gap >= 2]
for r in big_gap.itertuples(): log(f"  date difference {int(r.date_gap)} days {r.League} {r.Home_Team} v {r.Away_Team}, Understat {r.date.date()}, Transfermarkt {r.date_tm.date()}")
gchk = ((m.Home_Goals == m.home_club_goals) & (m.Away_Goals == m.away_club_goals)).mean()
log(f"Share of matches with the same score in both sources {gchk:.4f}")
if os.environ.get("MAP_ONLY"): raise SystemExit("mapping and merge check only")

# ---------------- team-match panel ----------------
def side(df, s):
    o = "a" if s == "h" else "h"; S, O = ("Home", "Away") if s == "h" else ("Away", "Home"); tS, tO = ("home", "away") if s == "h" else ("away", "home")
    return pd.DataFrame(dict(game_id=df.game_id.astype(int), league=df.League, comp=df.comp, season=df.season, date=df.date, home=int(s == "h"),
                             club_id=df[f"{s}_id"].astype(int), club=df[f"{tS}_club_name"], opp_id=df[f"{o}_id"].astype(int), manager=df[f"{tS}_club_manager_name"],
                             gf=df[f"{S}_Goals"], ga=df[f"{O}_Goals"], ppda_own=df[f"{S}_PPDA"], ppda_opp=df[f"{O}_PPDA"], deep_own=df[f"{S}_Deep"], deep_opp=df[f"{O}_Deep"],
                             xg=df[f"{S}_Expected_Goals"], xga=df[f"{O}_Expected_Goals"]))
tmr = pd.concat([side(m, "h"), side(m, "a")], ignore_index=True)
tmr["pts"] = np.where(tmr.gf > tmr.ga, 3, np.where(tmr.gf == tmr.ga, 1, 0)).astype(float)
tmr["league_season"] = tmr.comp + "_" + tmr.season.astype(str)
n_miss_mgr = int(tmr.manager.isna().sum()); n_miss_style = int(tmr[["ppda_own", "ppda_opp", "deep_own", "deep_opp"]].isna().any(axis=1).sum())
log(f"\nTeam-match rows {len(tmr)}; manager missing {n_miss_mgr}, style fields missing {n_miss_style}")
for r in tmr[tmr.manager.isna()].itertuples(): log(f"  manager missing {r.league} {r.date.date()} {r.club}")
for c, sgn, raw in [("press", -1, "ppda_own"), ("conceded", -1, "deep_opp"), ("retention", 1, "ppda_opp"), ("progression", 1, "deep_own")]:
    gr = tmr.groupby("league_season")[raw]; tmr[c] = sgn * (tmr[raw] - gr.transform("mean")) / gr.transform("std")
log("Correlation of the four indicators (team-match level)"); log(tmr[DIMS].corr().round(2).to_string())
tmr = tmr[tmr.manager.notna()].copy()
tmr = tmr.sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)

# spells: within a club by date, a new spell starts whenever the manager name changes
sp_rows, sid_col = [], np.empty(len(tmr), dtype=object)
for cid, gg in tmr.groupby("club_id", sort=False):
    prev, k = None, 0
    for idx, mg in zip(gg.index, gg.manager):
        if mg != prev: k += 1; prev = mg
        sid_col[idx] = f"{cid}_{k}"
tmr["spell_id"] = sid_col
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
tmr["seq"] = tmr.groupby("spell_id").cumcount()
log(f"Spells {len(spells)}, coaches {spells.coach.nunique()}, clubs {spells.club_id.nunique()}; spells of at least 15 matches {(spells.n >= 15).sum()}")
tmr.to_csv(RES / "public_replication_panel.csv.gz", index=False)
by_spell = {s: gg.sort_values("seq") for s, gg in tmr.groupby("spell_id")}
def Z(s): return by_spell[s][DIMS].to_numpy(float)
def PT(s): return by_spell[s]["pts"].to_numpy(float)
sv = tmr.groupby("spell_id")[DIMS].mean()

# in-season changes (same rule as in the main analysis)
first_club_ls = tmr.groupby(["club_id", "league_season"]).date.min()
sp = spells.copy(); sp["care"] = sp.n <= 3; events = []; n_care = n_same = 0
for cid, gg in sp.groupby("club_id"):
    gg = gg.sort_values("first_date").reset_index(drop=True)
    for i in range(1, len(gg)):
        row = gg.loc[i]
        if not row.first_date > first_club_ls.get((cid, row.first_ls)): continue
        if row.care: n_care += 1; continue
        pred = next((gg.loc[j] for j in range(i - 1, -1, -1) if not gg.loc[j].care), None)
        if pred is None: continue
        if pred.coach == row.coach: n_same += 1; continue
        events.append(dict(club_id=cid, club=row.club, league_season=row.first_ls, new_spell=row.spell_id, new_coach=row.coach, new_n=int(row.n),
                           pred_spell=pred.spell_id, pred_coach=pred.coach, pred_n=int(pred.n), pred_last=pred.last_date))
ev = pd.DataFrame(events)
log(f"In-season changes {len(ev)} (caretaker spells skipped {n_care}, returns of the same coach {n_same}); predecessor at least 10 and new coach at least 15 matches {((ev.pred_n >= 10) & (ev.new_n >= 15)).sum()}")
OUT = dict(note="Analysis plan in plans/public_replication.md.", data=dict(understat_matches=int(len(u)), matched=int(len(m)), unmatched=int(len(unmatched)),
           score_agreement=float(gchk), team_matches=int(len(tmr)), missing_manager=n_miss_mgr, missing_style=n_miss_style, spells=int(len(spells)),
           coaches=int(spells.coach.nunique()), clubs=int(spells.club_id.nunique()), in_season_changes=int(len(ev)), dim_corr=tmr[DIMS].corr().round(3).to_dict()))

# ---------------- analysis 1, style travels with the coach ----------------
rng = np.random.default_rng(20261115)
big = spells[spells.n >= 15]; pairs = []
for coach, gg in big.groupby("coach"):
    gg = gg.sort_values("first_date").reset_index(drop=True)
    for i in range(len(gg) - 1):
        a, b = gg.iloc[i], gg.iloc[i + 1]
        if a.club_id != b.club_id: pairs.append(dict(coach=coach, sidA=a.spell_id, sidB=b.spell_id, clubA=a.club_id, clubB=b.club_id))
pairs = pd.DataFrame(pairs); A = sv.loc[pairs.sidA].to_numpy(); B = sv.loc[pairs.sidB].to_numpy()
cands = []
for p in pairs.itertuples():
    alts = [(0, s) for s in big[(big.club_id == p.clubA) & (big.coach != p.coach)].spell_id] + [(1, s) for s in big[(big.club_id == p.clubB) & (big.coach != p.coach)].spell_id]
    cands.append(alts)
obs_dim = np.abs(B - A).mean(0); N_PERM = 20000; perm = np.zeros((N_PERM, 4))
SVM = {s: sv.loc[s].to_numpy() for s in big.spell_id}
for it in range(N_PERM):
    Ap, Bp = A.copy(), B.copy()
    for i, alts in enumerate(cands):
        if alts:
            sd, s = alts[rng.integers(len(alts))]
            if sd == 0: Ap[i] = SVM[s]
            else: Bp[i] = SVM[s]
    perm[it] = np.abs(Bp - Ap).mean(0)
pl1 = perm.mean(1); obs_l1 = obs_dim.mean()
cons = []
for cid, gg in big.sort_values("first_date").groupby("club_id"):
    gg = gg.reset_index(drop=True)
    for i in range(len(gg) - 1):
        if gg.coach[i] != gg.coach[i + 1]: cons.append(np.abs(sv.loc[gg.spell_id[i]].to_numpy() - sv.loc[gg.spell_id[i + 1]].to_numpy()).mean())
A1 = dict(n_pairs=int(len(pairs)), n_coaches=int(pairs.coach.nunique()), n_pairs_with_alternatives=int(sum(bool(c) for c in cands)),
          obs_l1=float(obs_l1), null_l1=float(pl1.mean()), p_l1=float((np.sum(pl1 <= obs_l1) + 1) / (N_PERM + 1)),
          dims={d: dict(obs=float(obs_dim[j]), null=float(perm[:, j].mean()), ratio=float(obs_dim[j] / perm[:, j].mean()), p=float((np.sum(perm[:, j] <= obs_dim[j]) + 1) / (N_PERM + 1))) for j, d in enumerate(DIMS)},
          two_by_two=dict(same_coach_diff_club=float(obs_l1), consecutive_coaches_same_club=float(np.mean(cons)), n_consecutive=int(len(cons)), diff_coach_diff_club_null=float(pl1.mean())))
log(f"\n[1] Mover pairs {A1['n_pairs']} ({A1['n_coaches']} coaches, {A1['n_pairs_with_alternatives']} pairs with an alternative coach); mean absolute difference over four indicators, observed {obs_l1:.3f}, null {pl1.mean():.3f}, p = {A1['p_l1']:.5f}")
for d, v in A1["dims"].items(): log(f"    {d:12s} observed {v['obs']:.3f}  null {v['null']:.3f}  ratio {v['ratio']:.2f}  p = {v['p']:.5f}")
log(f"    two by two: same coach at different clubs {obs_l1:.3f}; consecutive coaches at the same club {np.mean(cons):.3f} ({len(cons)} pairs); different coach and club (null) {pl1.mean():.3f}")
OUT["portability"] = A1

# ---------------- analysis 2, results after a change ----------------
rng = np.random.default_rng(20261116)
cs = {k: gg.sort_values(["date", "game_id"]).reset_index(drop=True) for k, gg in tmr.groupby(["club_id", "league_season"])}
itt_t, skipped = [], 0
for r in ev.itertuples():
    found = False
    for (cid, ls), gg in cs.items():
        if cid != r.club_id: continue
        aft = np.where(gg.date > r.pred_last)[0]; bef = np.where(gg.date <= r.pred_last)[0]
        if len(bef) and len(aft) and gg.manager.iloc[bef[-1]] == r.pred_coach:
            c = int(aft[0]); pts = gg.pts.to_numpy()
            if c >= 5 and len(gg) - c >= 10:
                itt_t.append(dict(key=f"{cid}_{ls}", pre5=float(pts[c - 5:c].sum()), d10=float(pts[c:c + 10].mean() - pts[c - 5:c].mean()), post10=float(pts[c:c + 10].mean())))
            found = True; break
    if not found: skipped += 1
itt_c = []
for (cid, ls), gg in cs.items():
    mg = gg.manager.to_numpy(); pts = gg.pts.to_numpy()
    for c in range(5, len(gg) - 10 + 1):
        if np.all(mg[c - 5:c + 1] == mg[c]): itt_c.append((f"{cid}_{ls}", float(pts[c - 5:c].sum()), float(pts[c:c + 10].mean() - pts[c - 5:c].mean()), bool(np.any(mg[c:c + 10] != mg[c]))))
ck = np.array([x[0] for x in itt_c]); cp = np.array([x[1] for x in itt_c]); cd = np.array([x[2] for x in itt_c]); cch = np.array([x[3] for x in itt_c])
def matched_set(evs, pre_key, ck, cp, cd, extra=None):
    used, out, ch = set(), [], []
    for e in evs:
        pool = np.where(np.abs(cp - e[pre_key]) <= 1)[0]
        if not len(pool): pool = np.where(np.abs(cp - e[pre_key]) <= 2)[0]
        fresh = pool[~np.isin(ck[pool], list(used))]
        if len(fresh): pool = fresh
        k = pool[rng.integers(len(pool))]; used.add(ck[k]); out.append(cd[k])
        if extra is not None: ch.append(extra[k])
    return np.mean(out), (np.mean(ch) if extra is not None else None)
sets = [matched_set([itt_t[i] for i in rng.permutation(len(itt_t))], "pre5", ck, cp, cd, cch) for _ in range(1000)]
cv = np.array([s[0] for s in sets]); tv = float(np.mean([e["d10"] for e in itt_t]))
boot = []
for _ in range(2000):
    evs = [itt_t[i] for i in rng.integers(0, len(itt_t), len(itt_t))]; boot.append(np.mean([e["d10"] for e in evs]) - matched_set(evs, "pre5", ck, cp, cd)[0])
A2 = dict(itt=dict(n_treated=len(itt_t), n_events_skipped=skipped, n_candidates=int(len(itt_c)), treated_pre5_ppg=float(np.mean([e["pre5"] for e in itt_t]) / 5),
                   treated=tv, control_mean=float(cv.mean()), control_ci95=[float(np.percentile(cv, 2.5)), float(np.percentile(cv, 97.5))],
                   p_treated_greater=float((np.sum(cv >= tv) + 1) / (len(cv) + 1)), diff=float(tv - cv.mean()),
                   diff_ci95=[float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))], control_changed_within10=float(np.mean([s[1] for s in sets]))))
x = A2["itt"]
log(f"\n[2] Intention to treat: {x['n_treated']} changes ({len(ev) - x['n_treated']} skipped for a predecessor in another season or too few matches), {x['n_candidates']} control candidates; points per match over the five matches before {x['treated_pre5_ppg']:.2f}")
log(f"    change in points per match (10 after minus 5 before): changed {tv:+.3f}, control {cv.mean():+.3f} [{x['control_ci95'][0]:+.3f}, {x['control_ci95'][1]:+.3f}], one-sided p = {x['p_treated_greater']:.3f}; "
    f"difference {x['diff']:+.3f}, bootstrap 95% interval [{x['diff_ci95'][0]:+.3f}, {x['diff_ci95'][1]:+.3f}]; controls that changed coach within the next 10 matches {x['control_changed_within10']:.1%}")
# survivor version
sv_t = []
for r in ev[(ev.pred_n >= PRE + MINBASE) & (ev.new_n >= NEWMIN)].itertuples():
    Pp, Pn = PT(r.pred_spell), PT(r.new_spell); sv_t.append(dict(pre5=float(Pp[-5:].sum()), d=float(Pn[:10].mean() - Pp[-5:].mean())))
el = spells[spells.n >= PRE + MINBASE + NEWMIN]; sc = []
for s in el.spell_id:
    P = PT(s)
    for c in range(PRE + MINBASE, len(P) - NEWMIN + 1): sc.append((s, float(P[c - 5:c].sum()), float(P[c:c + 10].mean() - P[c - 5:c].mean())))
sk = np.array([x[0] for x in sc]); sp_ = np.array([x[1] for x in sc]); sd_ = np.array([x[2] for x in sc])
cv2 = np.array([matched_set([sv_t[i] for i in rng.permutation(len(sv_t))], "pre5", sk, sp_, sd_)[0] for _ in range(1000)]); tv2 = float(np.mean([e["d"] for e in sv_t]))
boot2 = []
for _ in range(2000):
    evs = [sv_t[i] for i in rng.integers(0, len(sv_t), len(sv_t))]; boot2.append(np.mean([e["d"] for e in evs]) - matched_set(evs, "pre5", sk, sp_, sd_)[0])
A2["survivor"] = dict(n_treated=len(sv_t), n_pool_spells=int(len(el)), n_candidates=int(len(sc)), treated=tv2, control_mean=float(cv2.mean()),
                      control_ci95=[float(np.percentile(cv2, 2.5)), float(np.percentile(cv2, 97.5))], p_treated_greater=float((np.sum(cv2 >= tv2) + 1) / (len(cv2) + 1)),
                      diff=float(tv2 - cv2.mean()), diff_ci95=[float(np.percentile(boot2, 2.5)), float(np.percentile(boot2, 97.5))])
y = A2["survivor"]
log(f"    survivor version: {y['n_treated']} changes, control pool {y['n_pool_spells']} spells and {y['n_candidates']} cut points; changed {tv2:+.3f}, control {cv2.mean():+.3f} [{y['control_ci95'][0]:+.3f}, {y['control_ci95'][1]:+.3f}], "
    f"one-sided p = {y['p_treated_greater']:.3f}; difference {y['diff']:+.3f} [{y['diff_ci95'][0]:+.3f}, {y['diff_ci95'][1]:+.3f}]")
OUT["results_after_change"] = A2

# ---------------- analysis 3, hiring expectation card ----------------
rng = np.random.default_rng(20261117)
sp_all = spells.copy(); sp_all["care"] = sp_all.n <= 3; appts = []
for r in sp_all[sp_all.n >= 10].itertuples():
    prior = sp_all[(sp_all.coach == r.coach) & (sp_all.club_id != r.club_id) & (sp_all.n >= 15) & (sp_all.last_date < r.first_date)].sort_values("last_date")
    preds = sp_all[(sp_all.club_id == r.club_id) & (sp_all.last_date < r.first_date) & (~sp_all.care)].sort_values("last_date")
    if not len(prior) or not len(preds): continue
    pr = preds.iloc[-1]
    if pr.coach == r.coach or pr.n < 10: continue
    appts.append(dict(coach=r.coach, club=r.club, new_spell=r.spell_id, prior_spell=prior.iloc[-1].spell_id, pred_spell=pr.spell_id, pred_coach=pr.coach,
                      a=sv.loc[prior.iloc[-1].spell_id].to_numpy(), p=sv.loc[pr.spell_id].to_numpy(), y=np.nanmean(Z(r.spell_id)[:10], axis=0)))
Aa = np.array([x["a"] for x in appts]); Pp = np.array([x["p"] for x in appts]); Yy = np.array([x["y"] for x in appts]); coaches = np.array([x["coach"] for x in appts])
mae = lambda pred: float(np.mean(np.abs(Yy - pred)))
real = mae(0.5 * Aa + 0.5 * Pp); n_ap = len(appts); pl = np.zeros(10000)
for it in range(10000):
    q = rng.permutation(n_ap)
    for _ in range(100):
        bad = np.where(coaches[q] == coaches)[0]
        if not len(bad): break
        for i in bad:
            j = rng.integers(n_ap); q[i], q[j] = q[j], q[i]
    pl[it] = mae(0.5 * Aa[q] + 0.5 * Pp)
dir_b = np.sign(Aa - Pp) == np.sign(Yy - Pp); dir_m = np.sign(-Pp) == np.sign(Yy - Pp)
A3 = dict(n_appointments=n_ap, n_coaches=int(len(set(coaches))), mae=dict(keep=mae(Pp), import_coach=mae(Aa), shrink_half=mae(0.5 * Pp), equal_blend=real),
          mae_by_dim={d: dict(keep=float(np.mean(np.abs(Yy[:, j] - Pp[:, j]))), import_coach=float(np.mean(np.abs(Yy[:, j] - Aa[:, j]))), shrink_half=float(np.mean(np.abs(Yy[:, j] - 0.5 * Pp[:, j]))),
                                  equal_blend=float(np.mean(np.abs(Yy[:, j] - 0.5 * Aa[:, j] - 0.5 * Pp[:, j])))) for j, d in enumerate(DIMS)},
          placebo=dict(n=10000, mean=float(pl.mean()), p2_5=float(np.percentile(pl, 2.5)), min=float(pl.min()), share_le_real=float(np.mean(pl <= real))),
          direction=dict(blend=int(dir_b.sum()), mean_reversion=int(dir_m.sum()), cells=int(dir_b.size)),
          blend_beats_shrink_share_appointments=float(np.mean(np.abs(Yy - 0.5 * Aa - 0.5 * Pp).mean(1) < np.abs(Yy - 0.5 * Pp).mean(1))))
log(f"\n[3] Appointments {n_ap} ({A3['n_coaches']} coaches); mean absolute error, keep predecessor {A3['mae']['keep']:.3f}, import coach {A3['mae']['import_coach']:.3f}, shrink halfway {A3['mae']['shrink_half']:.3f}, equal blend {real:.3f}")
for d, v in A3["mae_by_dim"].items(): log(f"    {d:12s} keep {v['keep']:.3f} import {v['import_coach']:.3f} shrink {v['shrink_half']:.3f} blend {v['equal_blend']:.3f}")
log(f"    reassigned-coach placebo, 10,000 draws, mean {pl.mean():.3f}, minimum {pl.min():.3f}, share at or below the real blend {A3['placebo']['share_le_real']:.4f}; direction, blend {dir_b.sum()}/{dir_b.size}, mean reversion {dir_m.sum()}/{dir_m.size}")
OUT["hiring_card"] = A3

# ---------------- analysis 4, how fast the new style arrives ----------------
rng = np.random.default_rng(20261118)
def terms(P, Mn):
    if len(P) < PRE + MINBASE or len(Mn) <= TARG: return None
    Pb, Mt = P[:-PRE], Mn[TARG:]; b = np.nanmean(Pb, 0); t = np.nanmean(Mt, 0); u_ = t - b; den = np.nansum(u_ ** 2)
    if not np.isfinite(den) or den <= 0: return None
    def noise(X):
        var = np.nanvar(X, axis=0, ddof=1); n = (~np.isnan(X)).sum(0); ok = n >= 2; return float(np.sum(var[ok] / n[ok]))
    return dict(den=den, pre=np.array([np.nansum((P[-PRE + j] - b) * u_) for j in range(PRE)]), post=np.array([np.nansum((Mn[k] - b) * u_) for k in range(min(len(Mn), 10))]),
                eb=noise(Pb), et=noise(Mt))
def pj(T):
    D = sum(t["den"] for t in T); return sum(t["post"][0] for t in T) / D - np.mean([sum(t["pre"][j] for t in T) / D for j in range(PRE)])
T = [t for t in (terms(Z(r.pred_spell), Z(r.new_spell)) for r in ev[(ev.pred_n >= PRE + MINBASE) & (ev.new_n >= NEWMIN)].itertuples()) if t]
jump = pj(T); D = sum(t["den"] for t in T); ceil = 1 - (sum(t["eb"] for t in T) + sum(t["et"] for t in T)) / D
s_post = [sum(t["post"][k] for t in T) / D for k in range(10)]; s_pre = np.mean([sum(t["pre"][j] for t in T) / D for j in range(PRE)])
bj = [pj([T[i] for i in rng.integers(0, len(T), len(T))]) for _ in range(2000)]
mats_el = {s: Z(s) for s in el.spell_id}; sids = list(mats_el); nulls = []
for _ in range(1000):
    ch = rng.choice(len(sids), size=min(len(T), len(sids)), replace=False); tt = []
    for i in ch:
        M = mats_el[sids[i]]; c = rng.integers(PRE + MINBASE, len(M) - NEWMIN + 1); t = terms(M[:c], M[c:])
        if t: tt.append(t)
    if len(tt) >= 8: nulls.append(pj(tt))
nulls = np.array(nulls)
A4 = dict(n_events=len(T), jump=float(jump), jump_ci95=[float(np.percentile(bj, 2.5)), float(np.percentile(bj, 97.5))], ceiling=float(ceil),
          ratio_to_ceiling=float(jump / ceil), mean_1_5_minus_pre=float(np.mean(s_post[:5]) - s_pre), mean_1_10_minus_pre=float(np.mean(s_post) - s_pre),
          slope_1_10=float(np.polyfit(np.arange(1, 11), s_post, 1)[0]), placebo=dict(n=int(len(nulls)), pseudo_per_draw=int(min(len(T), len(sids))), mean=float(nulls.mean()),
          ci95=[float(np.percentile(nulls, 2.5)), float(np.percentile(nulls, 97.5))], p_greater=float((np.sum(nulls >= jump) + 1) / (len(nulls) + 1))))
log(f"\n[4] Changes {len(T)}; first-match jump {jump:.3f} (bootstrap 95% [{A4['jump_ci95'][0]:.3f}, {A4['jump_ci95'][1]:.3f}]), ceiling {ceil:.3f}, ratio {jump / ceil:.2f}; "
    f"placebo {len(nulls)} draws of {A4['placebo']['pseudo_per_draw']} pseudo-events, mean {nulls.mean():.3f} [{A4['placebo']['ci95'][0]:.3f}, {A4['placebo']['ci95'][1]:.3f}], p = {A4['placebo']['p_greater']:.4f}")
log(f"    mean of matches 1 to 5 minus the level before {A4['mean_1_5_minus_pre']:.3f}, matches 1 to 10 {A4['mean_1_10_minus_pre']:.3f}, slope after the change {A4['slope_1_10']:+.4f}")
OUT["installation"] = A4

json.dump(OUT, open(RES / "public_replication.json", "w"), indent=2, ensure_ascii=False, default=float)
log(f"\nWritten {RES / 'public_replication.json'} in {time.time() - t0:.0f} s")
