"""
open_event_replication.py, the first-match shift and the form-matched control redone on StatsBomb Open Data
============================
Replication on the event data of the five largest European leagues in 2015/16, following the dated analysis plan of
2026-11-17 (written before any style measure was computed on these data) without changing any of its rules. The
style measures are recomputed from the open event files, the head coach of each team-match is checked against
Transfermarkt, spells and in-season changes are built, and two analyses follow the estimators of the main analysis.
Analysis one is the first-match shift with its placebo and ceiling; analysis two compares the changes with teams
matched on points over the previous five matches that kept their coach. The measure sets are fixed by the
per-measure calibration in results/event_indicator_calibration.csv. The step of the plan that runs on the licensed
main sample (the bridge to the paper's first-match shift) and the estimate pooled over both samples read licensed
data and are not part of this script; their aggregate results are kept in the shipped
results/open_event_replication.json under step0_bridge and pooled_two_samples.

Input   data/public/statsbomb_open_2015_16/matches/<competition_id>_27.json and events/<match_id>.json.gz
        (fetch with code/download_statsbomb_open.py), data/public/transfermarkt_games/games.csv.gz (fetch with
        code/download_public_data.py), results/event_indicator_calibration.csv
Output  data/event_indicators_open_2015_16.parquet (recomputed measures per team and match, with date, head coach,
        spell id and points), data/open_2015_16_spells.csv (the spells), results/open_event_replication.json and
        results/open_event_replication.log

Usage
  python code/open_event_replication.py
  python code/open_event_replication.py --reuse-indicators    (skip the event files when the measure file exists)
  option  --workers <n> (parallel processes for reading the event files, default the number of CPUs up to 8)

Last modified 2026-11-27
"""
import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"          # no new cache files in the code folder, also in child processes
sys.dont_write_bytecode = True

import argparse
import difflib
import json
import re
import time
import unicodedata
from glob import glob
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import event_indicators as EI                        # noqa E402  only its run() and measure functions are used
from style_taxonomy import FAMILY                    # noqa E402

DATA, RES = ROOT / "data", ROOT / "results"
OPEN = DATA / "public" / "statsbomb_open_2015_16"
TM_GAMES = DATA / "public" / "transfermarkt_games" / "games.csv.gz"
OUT_IND = DATA / "event_indicators_open_2015_16.parquet"
OUT_SPELLS = DATA / "open_2015_16_spells.csv"
OUT_JSON = RES / "open_event_replication.json"
OUT_LOG = RES / "open_event_replication.log"

COMP = {2: "GB1", 11: "ES1", 12: "IT1", 7: "FR1", 9: "L1"}
COMP_NAME = {2: "Premier League", 11: "LaLiga", 12: "Serie A", 7: "Ligue 1", 9: "Bundesliga"}
EXPECTED_MATCHES = {2: 380, 11: 380, 12: 380, 7: 377, 9: 306}

# Window parameters. strict is the rule of the main analysis, relaxed the looser rule written in the plan
STRICT = dict(name="strict", PRE=5, MINBASE=5, NEWMIN=15, TARG=10)      # predecessor at least 10 matches, new coach at least 15, settled style from match 11
RELAXED = dict(name="relaxed", PRE=5, MINBASE=3, NEWMIN=10, TARG=5)     # predecessor at least 8 matches, new coach at least 10, settled style from match 6
CARE_MAX = 3                                                            # spells of three matches or fewer are caretakers
N_PLACEBO, N_BOOT, N_REP, POST = 1000, 4000, 1000, 10
SEEDS = dict(
    bootstrap_open=20261118,
    placebo_main_strict=20261119, placebo_main_relaxed=20261120,
    placebo_sens_strict=20261121, placebo_sens_relaxed=20261122,
    paired_main=20261123, paired_sens=20261124)

T0 = time.time()
_fh = None


def log(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(line, flush=True)
    if _fh is not None:
        _fh.write(line + "\n")
        _fh.flush()


def stage(title):
    log("")
    log(f"======== {title} ({time.time() - T0:.0f} s elapsed) ========")


# ------------------------------- estimators (as in the main analysis) -------------------------------
def event_terms(P, Mn, par):
    """P is the predecessor's spell matrix, Mn the new coach's. The baseline is the mean of the predecessor's spell
    without its last PRE matches, the settled style the mean of the new coach's matches from match TARG+1 on."""
    PRE, MINBASE, TARG = par["PRE"], par["MINBASE"], par["TARG"]
    if len(P) < PRE + MINBASE or len(Mn) <= TARG:
        return None
    Pb, Mt = P[:-PRE], Mn[TARG:]
    base = np.nanmean(Pb, axis=0)
    targ = np.nanmean(Mt, axis=0)
    u = targ - base
    den = np.nansum(u ** 2)
    if not np.isfinite(den) or den <= 0:
        return None
    proj_pre = np.array([np.nansum((P[-PRE + j] - base) * u) for j in range(PRE)])
    kmax = min(len(Mn), 20)
    proj_post = np.array([np.nansum((Mn[k] - base) * u) for k in range(kmax)])

    def noise(X):
        var = np.nanvar(X, axis=0, ddof=1)
        n = (~np.isnan(X)).sum(0)
        ok = n >= 2
        return float(np.sum(var[ok] / n[ok]))
    return dict(den=float(den), pre=proj_pre, post=proj_post, eb=noise(Pb), et=noise(Mt), n_b=len(Pb), n_t=len(Mt))


def pooled(terms, PRE=5):
    """Pooled curve and shift. The shift is s(1) minus the mean of s over the PRE matches before the change; the
    denominator is the sum of squared axis lengths over all events."""
    D = sum(t["den"] for t in terms)
    s_pre = [sum(t["pre"][j] for t in terms) / D for j in range(PRE)]
    kmax = max(len(t["post"]) for t in terms)
    s_post = [sum(t["post"][k] for t in terms if len(t["post"]) > k) / D for k in range(min(kmax, 20))]
    jump = s_post[0] - float(np.mean(s_pre))
    return s_pre, s_post, float(jump), float(D)


def boot_ci(terms, seed, PRE=5):
    """Bootstrap over events, written as in the main analysis."""
    rng = np.random.default_rng(seed)
    den = np.array([t["den"] for t in terms])
    post1 = np.array([t["post"][0] for t in terms])
    pre = np.array([np.sum(t["pre"]) for t in terms]) / PRE
    n = len(terms)
    b = []
    for _ in range(N_BOOT):
        i = rng.integers(0, n, n)
        d2 = den[i].sum()
        b.append(post1[i].sum() / d2 - pre[i].sum() / d2)
    lo, hi = np.percentile(b, [2.5, 97.5])
    return [float(lo), float(hi)]


def ceiling_of(terms):
    """The ceiling is 1 minus the share of the denominator taken by sampling noise at the baseline and at the settled
    style (term a of the main analysis)."""
    D = sum(t["den"] for t in terms)
    EB = sum(t["eb"] for t in terms)
    ET = sum(t["et"] for t in terms)
    return dict(D_sum_u2=float(D), EB=float(EB), ET=float(ET), noise_share_of_D=float((EB + ET) / D),
                ceiling=float(1 - (EB + ET) / D), predicted_s_pre=float(EB / D))


def placebo(mats, n_pseudo, obs_jump, par, seed, label):
    """Pseudo-changes placed at random inside spells without a change, the same estimator, N_PLACEBO draws, as in
    the placebo of the main analysis."""
    PRE, MINBASE, NEWMIN = par["PRE"], par["MINBASE"], par["NEWMIN"]
    sids = sorted(mats)
    rng = np.random.default_rng(seed)
    k = min(n_pseudo, len(sids))
    min_valid = min(8, k)                             # the main analysis requires at least 8 valid pseudo-events per draw; with fewer real events, their number
    null = np.full(N_PLACEBO, np.nan)
    for it in range(N_PLACEBO):
        chosen = rng.choice(len(sids), size=k, replace=False)
        tt = []
        for ci_ in chosen:
            M = mats[sids[ci_]]
            c = rng.integers(PRE + MINBASE, len(M) - NEWMIN + 1)
            t = event_terms(M[:c], M[c:], par)
            if t:
                tt.append(t)
        if len(tt) >= min_valid:
            null[it] = pooled(tt, PRE)[2]
        if (it + 1) % 250 == 0:
            log(f"  [placebo {label}] {it + 1}/{N_PLACEBO} draws, {time.time() - T0:.0f} s elapsed")
    null = null[np.isfinite(null)]
    p = (np.sum(null >= obs_jump) + 1) / (len(null) + 1)
    return dict(n_draws=int(len(null)), n_pseudo_per_draw=int(k), pool_spells=int(len(sids)), min_valid_per_draw=int(min_valid),
                null_mean=float(null.mean()), null_sd=float(null.std()),
                null_ci95=[float(np.percentile(null, 2.5)), float(np.percentile(null, 97.5))],
                null_max=float(null.max()), observed_jump=float(obs_jump), p_greater=float(p), seed=int(seed))


def zscore(df, metrics):
    """Each measure standardized within league-season, as in the main analysis."""
    out = df.copy()
    for c in metrics:
        g = out.groupby("league_season")[c]
        out["z_" + c] = (out[c] - g.transform("mean")) / g.transform("std")
    return out


def spell_mats(df, metrics):
    zc = ["z_" + c for c in metrics]
    d = df.dropna(subset=["spell_id"])
    return {sid: g.sort_values("seq")[zc].to_numpy(float) for sid, g in d.groupby("spell_id")}


# ------------------------------- open data, panel and head coaches -------------------------------
def _tokens(s):
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return [t for t in re.split(r"[^a-z0-9]+", s) if t]


def same_person(sb_names, tm_name):
    """Whether the two names are the same person. After removing accents and lower-casing, the words of one name are
    all in the other, or the string similarity of the whole names is at least 0.8."""
    t = _tokens(tm_name)
    for nm in sb_names:
        s = _tokens(nm)
        if not s or not t:
            continue
        if set(s) <= set(t) or set(t) <= set(s):
            return True
        if difflib.SequenceMatcher(None, " ".join(s), " ".join(t)).ratio() >= 0.8:
            return True
    return False


def build_open_panel():
    stage("Open data, match lists and the two sources of the head coach")
    rows = []
    n_by = {}
    for c in COMP:
        ms = json.load(open(OPEN / "matches" / f"{c}_27.json"))
        n_by[c] = len(ms)
        for m in ms:
            for side in ("home", "away"):
                t = m[f"{side}_team"]
                mans = t.get("managers") or []
                gf = m["home_score"] if side == "home" else m["away_score"]
                ga = m["away_score"] if side == "home" else m["home_score"]
                rows.append(dict(
                    match_id=m["match_id"], match_date=m["match_date"], competition_id=c, league_season=f"{c}_27",
                    tm_comp=COMP[c], team_id=t[f"{side}_team_id"], team_name=t[f"{side}_team_name"],
                    home=int(side == "home"), gf=gf, ga=ga,
                    sb_coach_id=mans[0]["id"] if mans else None,
                    sb_coach=((mans[0].get("nickname") or mans[0]["name"]).strip() if mans else None),
                    sb_coach_full=(mans[0]["name"].strip() if mans else None),
                    sb_n_managers=len(mans),
                    sb_all_managers="|".join((x.get("nickname") or x["name"]).strip() for x in mans)))
    p = pd.DataFrame(rows)
    p["pts"] = np.where(p.gf > p.ga, 3, np.where(p.gf == p.ga, 1, 0)).astype(float)
    log("Matches per match list, " + ", ".join(f"{COMP_NAME[c]} {n_by[c]}" for c in COMP) + f", {sum(n_by.values())} in total, {len(p)} team-match rows")
    counts_ok = bool(n_by == EXPECTED_MATCHES and p.match_id.nunique() == 1823 and len(p) == 3646
                     and (p.groupby("match_id").team_id.nunique() == 2).all())
    log(f"  check, match counts against the plan (380, 380, 380, 377, 306, 1,823 matches in total, two teams each) {'agree' if counts_ok else 'disagree'}")

    # Transfermarkt games table; team names are matched by co-occurrence in the same league, on the same day and side
    g = pd.read_csv(TM_GAMES)
    g = g[g.competition_id.isin(COMP.values()) & (g.season == 2015)].copy()
    log(f"Transfermarkt 2015 season, five leagues, {len(g)} matches, home coach missing {int(g.home_club_manager_name.isna().sum())}, away coach missing {int(g.away_club_manager_name.isna().sum())}")
    cnt = {}
    for side in ("home", "away"):
        a = p[p.home == int(side == "home")][["tm_comp", "match_date", "team_id"]]
        b = g[["competition_id", "date", f"{side}_club_id"]].rename(columns={"competition_id": "tm_comp", "date": "match_date", f"{side}_club_id": "club"})
        for (tid, club), n in a.merge(b, on=["tm_comp", "match_date"]).groupby(["team_id", "club"]).size().items():
            cnt[(tid, club)] = cnt.get((tid, club), 0) + n
    tm_name = pd.concat([g[["home_club_id", "home_club_name"]].set_axis(["id", "n"], axis=1),
                         g[["away_club_id", "away_club_name"]].set_axis(["id", "n"], axis=1)]).drop_duplicates("id").set_index("id").n
    sb_name = p.drop_duplicates("team_id").set_index("team_id").team_name
    n_team = p.groupby("team_id").size()
    MAP, weak = {}, 0
    log("Team-name mapping (open-data name, Transfermarkt name, open-data matches, co-occurrences, runner-up)")
    for tid in sorted(sb_name.index):
        cand = sorted([(n, club) for (t_, club), n in cnt.items() if t_ == tid], reverse=True)
        MAP[tid] = cand[0][1]
        second = cand[1][0] if len(cand) > 1 else 0
        flag = "" if cand[0][0] == n_team[tid] else "  <- fewer co-occurrences than matches"
        weak += cand[0][0] != n_team[tid]
        log(f"  {sb_name[tid]:28s} -> {tm_name[cand[0][1]]:36s} {n_team[tid]:3d} {cand[0][0]:3d} {second:3d}{flag}")
    assert len(set(MAP.values())) == len(MAP), "the team-name mapping is not one to one"
    log(f"  {len(MAP)} teams mapped one to one, {weak} with fewer co-occurrences than matches")

    hm = p[p.home == 1][["match_id", "team_id"]].rename(columns={"team_id": "h"})
    aw = p[p.home == 0][["match_id", "team_id"]].rename(columns={"team_id": "a"})
    mm = hm.merge(aw, on="match_id").merge(p.drop_duplicates("match_id")[["match_id", "tm_comp", "match_date"]], on="match_id")
    mm["h_tm"], mm["a_tm"] = mm.h.map(MAP), mm.a.map(MAP)
    mm = mm.merge(g[["competition_id", "home_club_id", "away_club_id", "date", "home_club_goals", "away_club_goals",
                     "home_club_manager_name", "away_club_manager_name", "game_id"]],
                  left_on=["tm_comp", "h_tm", "a_tm"], right_on=["competition_id", "home_club_id", "away_club_id"], how="left")
    n_unmatched = int(mm.game_id.isna().sum())
    gap = (pd.to_datetime(mm.match_date) - pd.to_datetime(mm.date)).dt.days.abs()
    log(f"Merge on league, home and away club, {int(mm.game_id.notna().sum())} of {len(mm)} matches found, {n_unmatched} not found, {int((gap == 0).sum())} on the same date, {int((gap >= 1).sum())} one day or more apart")
    tmh = mm.set_index("match_id")
    p["tm_coach"] = [tmh.loc[r.match_id, "home_club_manager_name" if r.home else "away_club_manager_name"] for r in p.itertuples()]
    p["tm_gf"] = [tmh.loc[r.match_id, "home_club_goals" if r.home else "away_club_goals"] for r in p.itertuples()]
    p["tm_ga"] = [tmh.loc[r.match_id, "away_club_goals" if r.home else "home_club_goals"] for r in p.itertuples()]
    score_agree = float(((p.gf == p.tm_gf) & (p.ga == p.tm_ga)).mean())
    log(f"Share of matches with the same score in both sources {score_agree:.4f}")
    p["tm_coach"] = p["tm_coach"].where(p["tm_coach"].notna(), None)

    # The two sources checked against each other. The open data give the first person of the managers field, as in the main panel
    src, coach, conflicts, fills = [], [], [], []
    pair_seen = {}
    for r in p.itertuples():
        has_sb, has_tm = r.sb_coach is not None, r.tm_coach is not None
        if has_sb and has_tm:
            same = same_person([r.sb_coach, r.sb_coach_full], r.tm_coach)
            pair_seen[(r.sb_coach, r.tm_coach, same)] = pair_seen.get((r.sb_coach, r.tm_coach, same), 0) + 1
            if same:
                src.append("sb_agree")
                coach.append(r.tm_coach)                  # same person, written in the Transfermarkt spelling as the spell key
            else:
                src.append("tm_override_conflict")
                coach.append(r.tm_coach)
                others = [x for x in r.sb_all_managers.split("|")[1:] if x]
                conflicts.append(dict(league=COMP_NAME[r.competition_id], match_date=r.match_date, match_id=int(r.match_id), club=r.team_name,
                                      statsbomb_first=r.sb_coach, statsbomb_all=r.sb_all_managers, transfermarkt=r.tm_coach,
                                      tm_coach_listed_second_in_statsbomb=bool(same_person(others, r.tm_coach)) if others else False))
        elif has_tm:
            src.append("tm_fill_empty")
            coach.append(r.tm_coach)
            fills.append(dict(league=COMP_NAME[r.competition_id], match_date=r.match_date, match_id=int(r.match_id), club=r.team_name, transfermarkt=r.tm_coach))
        elif has_sb:
            src.append("sb_only")
            coach.append(r.sb_coach)
        else:
            src.append("none")
            coach.append(None)
    p["coach_source"], p["coach"] = src, coach
    vc = p.coach_source.value_counts().to_dict()
    log(f"Head coach source, both agree {vc.get('sb_agree', 0)} rows, open data empty and filled from Transfermarkt {vc.get('tm_fill_empty', 0)} rows, "
        f"sources disagree and Transfermarkt is used {vc.get('tm_override_conflict', 0)} rows, open data only {vc.get('sb_only', 0)} rows, both empty {vc.get('none', 0)} rows")
    log(f"  rows whose managers field lists two people {int((p.sb_n_managers >= 2).sum())} (the first is used, as in the main panel)")
    log("Name pairs judged to be different people (open-data first person, Transfermarkt, rows)")
    for (a, b, same), n in sorted(pair_seen.items(), key=lambda kv: str(kv[0])):
        if not same:
            log(f"  {a}  against  {b}  {n} rows")
    spell_var = [(a, b, n) for (a, b, same), n in pair_seen.items() if same and " ".join(_tokens(a)) != " ".join(_tokens(b))]
    log(f"Pairs judged to be the same person but spelled differently {len(spell_var)}, " + "; ".join(f"{a} and {b}" for a, b, _ in sorted(spell_var)))
    conflicts.sort(key=lambda d: (d["league"], d["club"], d["match_date"]))
    log(f"Disagreements between the two sources, {len(conflicts)} in all, listed below (Transfermarkt is used for all)")
    for d in conflicts:
        log(f"  {d['league']} {d['match_date']} {d['club']}, open data {d['statsbomb_all']}, Transfermarkt {d['transfermarkt']}"
            + (", the Transfermarkt coach is listed second in the open data" if d["tm_coach_listed_second_in_statsbomb"] else ""))
    fb = pd.DataFrame(fills)
    if len(fb):
        log(f"Rows with an empty head coach in the open data {len(fb)}, by league " + ", ".join(f"{k} {v}" for k, v in fb.groupby("league").size().items()))
    info = dict(matches_by_league={COMP_NAME[c]: n_by[c] for c in COMP}, matches=int(p.match_id.nunique()), team_rows=int(len(p)),
                counts_match_plan=counts_ok, tm_unmatched=n_unmatched, score_agreement=score_agree,
                coach_source_rows={k: int(v) for k, v in vc.items()}, n_two_manager_rows=int((p.sb_n_managers >= 2).sum()),
                n_conflicts=len(conflicts), conflicts=conflicts, n_filled_from_transfermarkt=len(fills), fills=fills,
                same_person_spelling_variants=[dict(statsbomb=a, transfermarkt=b, rows=int(n)) for a, b, n in sorted(spell_var)])
    return p, info


def build_spells(p):
    """Spells, as in the main panel. Within each club the matches are ordered by date and a spell ends when the head
    coach changes."""
    q = p.dropna(subset=["coach"]).sort_values(["team_id", "match_date", "match_id"]).copy()
    sid = {}
    for tid, g in q.groupby("team_id"):
        prev, k = None, 0
        for idx, c in zip(g.index, g.coach):
            if c != prev:
                k += 1
                prev = c
            sid[idx] = f"{tid}_{k}"
    q["spell_id"] = pd.Series(sid)
    q["seq"] = q.groupby("spell_id").cumcount()
    sp = q.groupby("spell_id").agg(
        club_id=("team_id", "first"), club=("team_name", "first"), competition_id=("competition_id", "first"),
        league_season=("league_season", "first"), coach=("coach", "first"), first_date=("match_date", "min"),
        last_date=("match_date", "max"), n_matches=("match_id", "size"),
        n_sb_agree=("coach_source", lambda s: int((s == "sb_agree").sum())),
        n_tm_fill_empty=("coach_source", lambda s: int((s == "tm_fill_empty").sum())),
        n_tm_override_conflict=("coach_source", lambda s: int((s == "tm_override_conflict").sum()))).reset_index()
    sp = sp.sort_values(["club_id", "first_date"]).reset_index(drop=True)
    p = p.merge(q[["match_id", "team_id", "spell_id", "seq"]], on=["match_id", "team_id"], how="left")
    return p, sp


def find_changes(p, sp):
    """In-season changes, as in the main analysis. Caretaker spells of three matches or fewer and returns of the same
    coach are removed; the predecessor is the nearest earlier spell that is not a caretaker's."""
    first_date = p.groupby("team_id").match_date.min()
    out, n_care, n_same = [], 0, 0
    for club, g in sp.groupby("club_id"):
        g = g.sort_values("first_date").reset_index(drop=True)
        for i in range(1, len(g)):
            row = g.loc[i]
            if not row.first_date > first_date[club]:
                continue
            if row.n_matches <= CARE_MAX:
                n_care += 1
                continue
            pred = next((g.loc[j] for j in range(i - 1, -1, -1) if g.loc[j].n_matches > CARE_MAX), None)
            if pred is None:
                continue
            if pred.coach == row.coach:
                n_same += 1
                continue
            between = [f"{g.loc[j].coach} (matches {int(g.loc[j].n_matches)})" for j in range(i - 1, -1, -1) if g.loc[j].spell_id != pred.spell_id
                       and g.loc[j].first_date > pred.last_date]
            out.append(dict(league=COMP_NAME[int(row.competition_id)], club_id=int(club), club=row.club, new_spell=row.spell_id, new_coach=row.coach,
                            new_n=int(row.n_matches), new_first_date=row.first_date, pred_spell=pred.spell_id, pred_coach=pred.coach,
                            pred_n=int(pred.n_matches), pred_last_date=pred.last_date, caretakers_between="; ".join(between)))
    return pd.DataFrame(out), n_care, n_same


# ------------------------------- analysis one -------------------------------
def analysis1(dfz, sp, changes, metrics, par, seed_placebo, label):
    PRE, MINBASE, NEWMIN = par["PRE"], par["MINBASE"], par["NEWMIN"]
    mats = spell_mats(dfz, metrics)
    sel = changes[(changes.new_n >= NEWMIN) & (changes.pred_n >= PRE + MINBASE)]
    terms, evs = [], []
    for r in sel.itertuples():
        t = event_terms(mats[r.pred_spell], mats[r.new_spell], par)
        if t is None:
            log(f"  {label}, {r.club} {r.new_coach} passes the match thresholds but the estimator cannot be computed, left out")
            continue
        terms.append(t)
        evs.append(r)
    if not terms:
        log(f"[{label}] no change selected")
        return dict(n_events=0), []
    s_pre, s_post, jump, D = pooled(terms, PRE)
    ci = boot_ci(terms, SEEDS["bootstrap_open"], PRE)
    ceil = ceiling_of(terms)
    w = np.array([t["den"] for t in terms])
    ev_out = []
    for r, t in zip(evs, terms):
        ev_out.append(dict(league=r.league, club=r.club, pred_coach=r.pred_coach, pred_n=int(r.pred_n), new_coach=r.new_coach, new_n=int(r.new_n),
                           new_first_date=r.new_first_date, caretakers_between=r.caretakers_between, pred_spell=r.pred_spell, new_spell=r.new_spell,
                           weight=float(t["den"] / D), s1=float(t["post"][0] / t["den"]),
                           event_jump=float(t["post"][0] / t["den"] - t["pre"].mean() / t["den"])))
    log(f"[{label}] {len(metrics)} measures, {len(terms)} changes selected, pooled first-match shift {jump:.4f} (bootstrap 95% [{ci[0]:.3f}, {ci[1]:.3f}]), "
        f"s(1) {s_post[0]:.4f}, mean before the change {np.mean(s_pre):.4f}, effective number of events {w.sum() ** 2 / (w ** 2).sum():.1f}")
    pool = {s: mats[s] for s in sp[sp.n_matches >= PRE + MINBASE + NEWMIN].spell_id}
    pl = placebo(pool, len(terms), jump, par, seed_placebo, label)
    log(f"  placebo pool {pl['pool_spells']} spells of at least {PRE + MINBASE + NEWMIN} matches, {pl['n_pseudo_per_draw']} pseudo-events per draw, {pl['n_draws']} valid draws, "
        f"mean {pl['null_mean']:.4f}, SD {pl['null_sd']:.4f}, 95% [{pl['null_ci95'][0]:.3f}, {pl['null_ci95'][1]:.3f}], maximum {pl['null_max']:.3f}, one-sided p = {pl['p_greater']:.4f}")
    log(f"  ceiling {ceil['ceiling']:.4f} (noise share of the denominator {ceil['noise_share_of_D']:.3f}), shift over ceiling {jump / ceil['ceiling']:.4f}")
    res = dict(label=label, n_metrics=len(metrics), params={k: v for k, v in par.items() if k != "name"}, n_events=len(terms),
               jump=jump, jump_ci95=ci, s_pre=[float(x) for x in s_pre], s_post=[float(x) for x in s_post], D=D,
               effective_n=float(w.sum() ** 2 / (w ** 2).sum()), top1_weight_share=float(w.max() / w.sum()),
               placebo=pl, ceiling=ceil, jump_over_ceiling=float(jump / ceil["ceiling"]), events=ev_out)
    return res, terms


# ------------------------------- analysis two -------------------------------
def analysis2(dfz, sp, events, metrics, seed, label):
    """Teams that kept their coach, matched on points over the previous five matches, as in the main analysis (within
    1 point)."""
    par = STRICT
    PRE, MINBASE, NEWMIN = par["PRE"], par["MINBASE"], par["NEWMIN"]
    zc = ["z_" + c for c in metrics]
    d = dfz.dropna(subset=["spell_id"])
    by = {sid: g.sort_values("seq") for sid, g in d.groupby("spell_id")}

    def mats(sid):
        g = by[sid]
        return g[zc].to_numpy(float), g["pts"].to_numpy(float)

    def outcome(pre_y, post_y, pre_n, post_n):
        return float(np.mean(post_y[:post_n]) - np.mean(pre_y[-pre_n:]))

    def pooled_jump(tt):
        return pooled(tt, PRE)[2]

    treated = []
    for e in events:
        Zp, Pp = mats(e["pred_spell"])
        Zn, Pn = mats(e["new_spell"])
        t = event_terms(Zp, Zn, par)
        if t is None:
            continue
        treated.append(dict(club=e["club"], new_coach=e["new_coach"], terms=t, pre5_pts=float(Pp[-5:].sum()),
                            d_ppg_5_10=outcome(Pp, Pn, 5, 10), pre5_ppg=float(Pp[-5:].mean()), post10_ppg=float(Pn[:10].mean())))
    if not treated:
        return dict(n_treated=0)
    jump_obs = pooled_jump([e["terms"] for e in treated])
    elig = sp[sp.n_matches >= PRE + MINBASE + NEWMIN]
    cands = []
    for sid in elig.spell_id:
        Z, Pt = mats(sid)
        for c in range(PRE + MINBASE, len(Z) - NEWMIN + 1):
            cands.append(dict(sid=sid, c=c, pre5_pts=float(Pt[c - 5:c].sum())))
    cand = pd.DataFrame(cands)
    log(f"[{label}] {len(treated)} changes, control pool {len(elig)} spells, {len(cand)} candidate cut points (at least 10 matches before and 15 after)")

    def cut_event(sid, c):
        Z, Pt = mats(sid)
        t = event_terms(Z[:c], Z[c:], par)
        if t is None:
            return None
        return dict(terms=t, pre5_pts=float(Pt[c - 5:c].sum()), d_ppg_5_10=outcome(Pt[:c], Pt[c:], 5, 10),
                    pre5_ppg=float(Pt[c - 5:c].mean()), post10_ppg=float(Pt[c:c + 10].mean()))

    KEYS = ["d_ppg_5_10", "pre5_ppg", "post10_ppg"]
    rng = np.random.default_rng(seed)
    out = {k: [] for k in KEYS}
    jumps, widened, reused, mq = [], 0, 0, []
    min_valid = min(8, len(treated))
    for it in range(N_REP):
        used, picks = set(), []
        for i in rng.permutation(len(treated)):
            e = treated[i]
            pool = cand[(cand.pre5_pts - e["pre5_pts"]).abs() <= 1]
            if not len(pool):
                pool = cand[(cand.pre5_pts - e["pre5_pts"]).abs() <= 2]
                widened += 1
            fresh = pool[~pool.sid.isin(used)]
            if len(fresh):
                pool = fresh
            else:
                reused += 1
            if not len(pool):
                continue
            r = pool.iloc[rng.integers(len(pool))]
            ce = cut_event(r.sid, int(r.c))
            if ce is None:
                continue
            used.add(r.sid)
            picks.append(ce)
        if len(picks) < min_valid:
            continue
        jumps.append(pooled_jump([q["terms"] for q in picks]))
        mq.append(np.mean([q["pre5_pts"] for q in picks]))
        for k in KEYS:
            out[k].append(float(np.mean([q[k] for q in picks])))
        if (it + 1) % 250 == 0:
            log(f"  [matched control {label}] {it + 1}/{N_REP} sets, {time.time() - T0:.0f} s elapsed")
    jumps = np.array(jumps)
    res = dict(label=label, n_treated=len(treated), pool_spells=int(len(elig)), n_candidate_cuts=int(len(cand)), n_rep=int(len(jumps)),
               caliper_widened=int(widened), spell_reused=int(reused), seed=int(seed),
               treated_pre5_pts_mean=float(np.mean([e["pre5_pts"] for e in treated])), control_pre5_pts_mean=float(np.mean(mq)),
               style_jump=dict(treated=float(jump_obs), control_mean=float(jumps.mean()), control_sd=float(jumps.std()),
                               control_ci95=[float(np.percentile(jumps, 2.5)), float(np.percentile(jumps, 97.5))],
                               control_max=float(jumps.max()), diff=float(jump_obs - jumps.mean()),
                               p_treated_greater=float((np.sum(jumps >= jump_obs) + 1) / (len(jumps) + 1))),
               outcomes={},
               treated_events=[{k: v for k, v in e.items() if k != "terms"} for e in treated])
    for k in KEYS:
        tv = float(np.mean([e[k] for e in treated]))
        cv = np.array(out[k])
        res["outcomes"][k] = dict(treated=tv, control_mean=float(cv.mean()),
                                  control_ci95=[float(np.percentile(cv, 2.5)), float(np.percentile(cv, 97.5))],
                                  diff=float(tv - cv.mean()), p_treated_greater=float((np.sum(cv >= tv) + 1) / (len(cv) + 1)))
    # Interval of the difference in points with the changes resampled as well (as the bootstrap of public_replication.py, with its own seed; no result above is affected)
    rng_b = np.random.default_rng(seed + 1); bd = []
    for _ in range(2000):
        evs = [treated[i] for i in rng_b.integers(0, len(treated), len(treated))]; used, cvals = set(), []
        for e in evs:
            pool = cand[(cand.pre5_pts - e["pre5_pts"]).abs() <= 1]
            if not len(pool): pool = cand[(cand.pre5_pts - e["pre5_pts"]).abs() <= 2]
            fresh = pool[~pool.sid.isin(used)]
            if len(fresh): pool = fresh
            if not len(pool): continue
            r = pool.iloc[rng_b.integers(len(pool))]; ce = cut_event(r.sid, int(r.c))
            if ce is None: continue
            used.add(r.sid); cvals.append(ce["d_ppg_5_10"])
        if len(cvals) >= min_valid: bd.append(float(np.mean([e["d_ppg_5_10"] for e in evs]) - np.mean(cvals)))
    res["outcomes"]["d_ppg_5_10"]["diff_ci95_resample_changes"] = [float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))]
    res["outcomes"]["d_ppg_5_10"]["n_boot_resample_changes"] = len(bd)
    sj, o = res["style_jump"], res["outcomes"]["d_ppg_5_10"]
    log(f"  95% interval of the difference in points with the changes resampled as well [{o['diff_ci95_resample_changes'][0]:+.3f}, {o['diff_ci95_resample_changes'][1]:+.3f}] ({len(bd)} draws)")
    log(f"  match quality, points over the previous 5 matches, changed {res['treated_pre5_pts_mean']:.2f}, control {res['control_pre5_pts_mean']:.2f}; widened to 2 points {widened} times, spell reused {reused} times, {len(jumps)} valid sets")
    log(f"  style shift, changed {sj['treated']:.4f}, control mean {sj['control_mean']:.4f}, 95% [{sj['control_ci95'][0]:.3f}, {sj['control_ci95'][1]:.3f}], one-sided p = {sj['p_treated_greater']:.4f}")
    log(f"  change in points per match (next ten minus previous five), changed {o['treated']:+.4f}, control mean {o['control_mean']:+.4f}, 95% [{o['control_ci95'][0]:+.3f}, {o['control_ci95'][1]:+.3f}], "
        f"difference {o['diff']:+.4f}, one-sided p for a higher value after a change = {o['p_treated_greater']:.4f}")
    log(f"  levels, points per match over the previous 5, changed {res['outcomes']['pre5_ppg']['treated']:.3f} control {res['outcomes']['pre5_ppg']['control_mean']:.3f}; "
        f"over the next 10, changed {res['outcomes']['post10_ppg']['treated']:.3f} control {res['outcomes']['post10_ppg']['control_mean']:.3f}")
    return res


# ------------------------------- main -------------------------------
def main():
    global _fh
    ap = argparse.ArgumentParser(description="First-match shift and form-matched control redone on StatsBomb Open Data")
    ap.add_argument("--reuse-indicators", action="store_true", help="skip the event files when the measure file exists")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1))
    a = ap.parse_args()
    _fh = open(OUT_LOG, "w")
    log("open_event_replication.py started, dated analysis plan of 2026-11-17 15:48")
    log("random seeds " + json.dumps(SEEDS))

    # Measure sets, selected mechanically from the numbers in the calibration table
    cal = pd.read_csv(RES / "event_indicator_calibration.csv")
    c33 = cal[cal.in_33]
    MAIN = c33[c33.pearson >= 0.95].metric.tolist()
    SENS = c33[c33.pearson_2022_24 >= 0.90].metric.tolist()
    assert all(m in FAMILY for m in MAIN + SENS)
    fam = lambda ms: {f: int(sum(FAMILY[m] == f for m in ms)) for f in ["OUT", "CONCEDED", "POSS", "PROG"]}
    stage("Measure sets")
    log(f"Main set, the {len(MAIN)} measures that correlate at 0.95 or more with the supplied values over all 2,280 licensed matches (23 at calibration), by family {fam(MAIN)}")
    for m in MAIN:
        log(f"  {m}  {FAMILY[m]}  r = {float(c33[c33.metric == m].pearson.iloc[0]):.4f}")
    log(f"Sensitivity set, the {len(SENS)} measures that correlate at 0.90 or more over 2022/23 and 2023/24, by family {fam(SENS)}")
    log("  added to the main set " + ", ".join(m for m in SENS if m not in MAIN))
    log("  of the 33, in neither set " + ", ".join(m for m in c33.metric if m not in MAIN and m not in SENS))
    log("  families from style_taxonomy.py. The estimator does not change when a measure is negated (axis and projection change sign together), so no sign rule is needed")

    OUT = dict(note="Dated analysis plan written on 2026-11-17 at 15:48, before any result was computed.", generated_by="code/open_event_replication.py",
               generated_on=time.strftime("%Y-%m-%d %H:%M"), seeds=SEEDS,
               params=dict(strict={k: v for k, v in STRICT.items() if k != "name"}, relaxed={k: v for k, v in RELAXED.items() if k != "name"},
                           caretaker_max_matches=CARE_MAX, n_placebo=N_PLACEBO, n_boot=N_BOOT, n_paired_sets=N_REP),
               indicator_sets=dict(main=MAIN, sensitivity=SENS, family_counts_main=fam(MAIN), family_counts_sensitivity=fam(SENS)))

    # ---------------- measures recomputed from the open event files ----------------
    stage("Open data, measures recomputed from the event files")
    files = sorted(glob(str(OPEN / "events" / "*.json.gz")))
    if a.reuse_indicators and OUT_IND.exists():
        ind = pd.read_parquet(OUT_IND)
        log(f"reusing {OUT_IND}, {len(ind)} rows")
        ind = ind[["match_id", "team_id", "opposition_id"] + [c for c in ind.columns if c.startswith("team_match_") or c == "pass_completion"]]
    else:
        ind = EI.run(files, str(OUT_IND), a.workers, log)
    log(f"{len(files)} event files, {len(ind)} rows of recomputed measures, {ind.match_id.nunique()} matches")

    p, info = build_open_panel()
    p, sp = build_spells(p)
    full = p.merge(ind, on=["match_id", "team_id"], how="left", validate="one_to_one")
    n_miss_ind = int(full[MAIN[0]].isna().sum())
    rows_ok = bool(len(full) == 3646 and full.match_id.nunique() == 1823 and (full.groupby("match_id").size() == 2).all() and n_miss_ind == 0)
    log(f"panel {len(full)} rows, {full.match_id.nunique()} matches, two teams per match {'yes' if (full.groupby('match_id').size() == 2).all() else 'no'}, {n_miss_ind} rows without recomputed measures, check {'agrees' if rows_ok else 'disagrees'}")
    nan_main = {m: int(full[m].isna().sum()) for m in SENS if full[m].isna().any()}
    log(f"missing values per measure (only measures with any) {nan_main}")
    full = full.sort_values(["team_id", "match_date", "match_id"]).reset_index(drop=True)
    meta = ["match_id", "team_id", "opposition_id", "match_date", "competition_id", "league_season", "team_name", "home", "gf", "ga", "pts",
            "coach", "coach_source", "sb_coach", "sb_all_managers", "tm_coach", "spell_id", "seq"]
    full[meta + [c for c in ind.columns if c not in meta]].to_parquet(OUT_IND, index=False)
    sp.to_csv(OUT_SPELLS, index=False)
    log(f"saved {OUT_IND} ({len(full)} rows) and {OUT_SPELLS} ({len(sp)} spells)")
    info.update(indicator_rows=int(len(ind)), panel_rows_check=rows_ok, indicator_nan_rows=nan_main)
    OUT["open_data"] = info

    stage("Spells and in-season changes")
    changes, n_care, n_same = find_changes(full, sp)
    log(f"{len(sp)} spells, {sp.coach.nunique()} coaches, {sp.club_id.nunique()} clubs; {int((sp.n_matches >= 25).sum())} spells of at least 25 matches, {int((sp.n_matches >= 18).sum())} of at least 18")
    log(f"{len(changes)} in-season changes ({n_care} caretaker spells and {n_same} returns of the same coach removed)")
    changes["strict"] = (changes.new_n >= 15) & (changes.pred_n >= 10)
    changes["relaxed"] = (changes.new_n >= 10) & (changes.pred_n >= 8)
    for r in changes.sort_values(["league", "club", "new_first_date"]).itertuples():
        tag = "in the strict and the relaxed selection" if r.strict else ("in the relaxed selection only" if r.relaxed else "not selected")
        log(f"  {r.league} {r.club}, predecessor {r.pred_coach} {r.pred_n} matches, new coach {r.new_coach} {r.new_n} matches (from {r.new_first_date})"
            + (f", caretakers in between {r.caretakers_between}" if r.caretakers_between else "") + f", {tag}")
    log(f"strict selection (new coach at least 15 matches, predecessor at least 10) {int(changes.strict.sum())} changes, relaxed selection (new coach at least 10, predecessor at least 8) {int(changes.relaxed.sum())}; "
        f"the plan's prior count from the Transfermarkt coach table was 17 and 27")
    OUT["spells"] = dict(n_spells=int(len(sp)), n_coaches=int(sp.coach.nunique()), n_ge25=int((sp.n_matches >= 25).sum()), n_ge18=int((sp.n_matches >= 18).sum()))
    OUT["in_season_changes"] = dict(n=int(len(changes)), caretaker_spells_skipped=int(n_care), same_coach_returns_skipped=int(n_same),
                                    n_strict=int(changes.strict.sum()), n_relaxed=int(changes.relaxed.sum()),
                                    plan_prior_counts=dict(strict=17, relaxed=27), all=changes.to_dict("records"))

    # Selection conditions checked one by one, with the matches recounted from the panel
    stage("Check, match conditions of the changes in the strict selection")
    first_club = full.groupby("team_id").match_date.min()
    checks, all_ok = [], True
    for r in changes[changes.strict].itertuples():
        gn = full[(full.team_id == r.club_id) & (full.spell_id == r.new_spell)]
        gp = full[(full.team_id == r.club_id) & (full.spell_id == r.pred_spell)]
        c = dict(club=r.club, new_coach=r.new_coach,
                 new_n_recount=int(len(gn)), pred_n_recount=int(len(gp)),
                 new_ge15=bool(len(gn) >= 15 and len(gn) == r.new_n), pred_ge10=bool(len(gp) >= 10 and len(gp) == r.pred_n),
                 single_coach_each=bool(gn.coach.nunique() == 1 and gp.coach.nunique() == 1 and gn.coach.iloc[0] == r.new_coach and gp.coach.iloc[0] == r.pred_coach),
                 different_coach=bool(r.pred_coach != r.new_coach), in_season=bool(gn.match_date.min() > first_club[r.club_id]),
                 pred_before_new=bool(gp.match_date.max() < gn.match_date.min()),
                 consecutive_within_spell=bool(not full[(full.team_id == r.club_id) & (full.match_date > gn.match_date.min()) & (full.match_date < gn.match_date.max())
                                                        & (full.spell_id != r.new_spell)].shape[0]),
                 single_season=bool(gn.league_season.nunique() == 1 and gp.league_season.nunique() == 1))
        c["all_ok"] = bool(all(v for k, v in c.items() if isinstance(v, bool)))
        all_ok &= c["all_ok"]
        checks.append(c)
        log(f"  {r.club} / {r.new_coach}, new coach {len(gn)} matches, predecessor {r.pred_coach} {len(gp)} matches, appointed during the season {'yes' if c['in_season'] else 'no'}, conditions {'all met' if c['all_ok'] else 'not all met'}")
    log(f"selection conditions of the {len(checks)} changes in the strict selection {'all met' if all_ok else 'not all met'}")

    # ---------------- analysis one ----------------
    stage("Analysis one, first-match shift")
    A1, T = {}, {}
    for mname, metrics in (("main", MAIN), ("sens", SENS)):
        dfz = zscore(full, metrics)
        for par in (STRICT, RELAXED):
            key = f"{mname}_{par['name']}"
            A1[key], T[key] = analysis1(dfz, sp, changes, metrics, par, SEEDS[f"placebo_{key}"],
                                        f"{'main measure set' if mname == 'main' else 'sensitivity measure set'}, {'strict selection' if par['name'] == 'strict' else 'relaxed selection'}")
    OUT["analysis1"] = A1
    log("Changes in the strict selection with the main set (club, predecessor and matches, new coach and matches, weight, own first-match shift)")
    for e in A1["main_strict"].get("events", []):
        log(f"  {e['league']} {e['club']}, predecessor {e['pred_coach']} {e['pred_n']} matches, new coach {e['new_coach']} {e['new_n']} matches, weight {e['weight']:.3f}, first-match shift {e['event_jump']:+.3f}")
    log("Changes in the relaxed selection only, main set")
    strict_keys = {(e["club"], e["new_coach"]) for e in A1["main_strict"].get("events", [])}
    for e in A1["main_relaxed"].get("events", []):
        if (e["club"], e["new_coach"]) not in strict_keys:
            log(f"  {e['league']} {e['club']}, predecessor {e['pred_coach']} {e['pred_n']} matches, new coach {e['new_coach']} {e['new_n']} matches, weight {e['weight']:.3f}, first-match shift {e['event_jump']:+.3f}")

    # ---------------- analysis two ----------------
    stage("Analysis two, control matched on form")
    A2 = {}
    for mname, metrics in (("main", MAIN), ("sens", SENS)):
        evs = A1[f"{mname}_strict"].get("events", [])
        A2[mname] = analysis2(zscore(full, metrics), sp, evs, metrics, SEEDS[f"paired_{mname}"], "main measure set" if mname == "main" else "sensitivity measure set")
    OUT["analysis2"] = A2

    # ---------------- readings ----------------
    stage("Readings fixed in the plan")

    def read1(r):
        if not r.get("n_events"):
            return "no_events", "no change selected, no reading possible"
        if r["jump"] > 0 and r["placebo"]["p_greater"] < 0.05:
            return "replicated", "the shift is positive and the one-sided placebo p is below 0.05, read as replicated"
        if r["jump"] > 0:
            return "same_direction_insufficient", "the shift is positive but p is not below 0.05, read as the same direction with insufficient evidence"
        return "not_replicated", "the shift is not positive, read as not replicated; the first-match shift then holds only in two leagues over three seasons"

    def read2(r):
        if not r.get("n_treated"):
            return "no_events", "no changed team, no reading possible"
        sj, o = r["style_jump"], r["outcomes"]["d_ppg_5_10"]
        style_higher, pts_not_higher = sj["treated"] > sj["control_mean"], o["treated"] <= o["control_mean"]
        style_sig, pts_sig = sj["p_treated_greater"] < 0.05, o["p_treated_greater"] < 0.05
        if style_higher and pts_not_higher:
            code = "contrast_replicated_point" + ("_and_significant" if style_sig else "_style_not_significant")
            txt = "by point estimates the style shift is above the control and the change in points is not, the contrast replicates" + (", with a one-sided p of the style shift against the matched null below 0.05" if style_sig else ", but the one-sided p of the style shift against the matched null is not below 0.05")
        else:
            code = "other"
            txt = (f"other case, the style shift is {'above' if style_higher else 'not above'} the control (one-sided p {sj['p_treated_greater']:.3f}), "
                   f"the change in points is {'not above' if pts_not_higher else 'above'} the control (one-sided p for a higher value after a change {o['p_treated_greater']:.3f})")
        return code, txt

    R = dict()
    for k in A1:
        c, t = read1(A1[k])
        R["analysis1_" + k] = dict(code=c, text=t)
    for k in A2:
        c, t = read2(A2[k])
        R["analysis2_" + k] = dict(code=c, text=t)
    for k, v in R.items():
        log(f"  {k}, {v['text']}")
    OUT["readings"] = R

    OUT["self_checks"] = dict(open_matches_1823_two_teams_each=bool(info["counts_match_plan"] and rows_ok),
                              strict_event_conditions_all_ok=bool(all_ok), strict_event_conditions=checks)
    json.dump(OUT, open(OUT_JSON, "w"), indent=2, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    log("")
    log(f"saved {OUT_JSON}, log {OUT_LOG}, {time.time() - T0:.0f} s in total")
    _fh.close()


if __name__ == "__main__":
    main()
