"""
squad_value_coachpair_public.py, the test of style travelling with the coach in the public data (95 coaches), rerun on measures residualized on squad value
============================
A post hoc check, run after the results of code/public_replication.py and code/squad_value_strength_public.py were
known. Neither plans/public_replication.md nor plans/squad_value_strength.md includes it, so it is read as post hoc.
Step one reproduces the original permutation test on the four raw coarse measures word for word as analysis one of
code/public_replication.py (128 pairs, 95 coaches, 0.326 against 0.357). It goes on only if every number agrees;
otherwise the log says where they differ and the script stops without a residualized result.
Step two replaces the four measures by their residuals on the club-season's squad value S within each league-season
(residualize copied from code/squad_value_strength_public.py, not imported, because importing that script runs it and
overwrites its log), checks that the R² of the residuals agrees with the one that script saved, and reruns the test
with the same spells, coach pairs, candidates, permutation method and number (20,000) and the same seed (20261115).
It reports, for all four measures together and for each, the observed distance, the permuted distance, their ratio
and the one-sided p. With the same seed both runs draw exactly the same replacement spells, so the two tests are paired.

Input   results/public_replication_panel.csv.gz, data/squad_value_club_season.csv,
        results/public_replication.json, results/squad_value_strength_public.json
Output  results/squad_value_coachpair_public.json, results/squad_value_coachpair_public.log

Usage
  python -u code/squad_value_coachpair_public.py

Last modified 2026-11-23
"""
import json, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DIMS = ["press", "conceded", "retention", "progression"]
SEED, N_PERM = 20261115, 20000          # as in analysis one of public_replication.py
TOL = 1e-12
t0 = time.time()
LOG = open(RES / "squad_value_coachpair_public.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
REF = json.load(open(RES / "public_replication.json"))["portability"]
REF_R2 = json.load(open(RES / "squad_value_strength_public.json"))["variance_explained_by_S"]["seasons_2014_2018"]
log(f"squad_value_coachpair_public.py started at {time.strftime('%Y-%m-%d %H:%M:%S')}, a post hoc check that the plans did not include")

# ---------------- panel and squad value, as in load() of squad_value_strength_public.py ----------------
cs = pd.read_csv(ROOT / "data" / "squad_value_club_season.csv")
SKEY = {(r.competition_id, int(r.season), int(r.club_id)): r.S for r in cs.itertuples()}
tmr = pd.read_csv(RES / "public_replication_panel.csv.gz", parse_dates=["date"]).sort_values(["club_id", "date", "game_id"]).reset_index(drop=True)
tmr["S"] = [SKEY.get((c, int(y), int(k)), np.nan) for c, y, k in zip(tmr.comp, tmr.season, tmr.club_id)]
log(f"[stage 0] panel public_replication_panel.csv.gz, {len(tmr)} team-matches, {int(tmr.S.isna().sum())} without S, {int(tmr[DIMS].isna().any(axis=1).sum())} with a missing value among the four measures")

def residualize(d):
    """Copied from squad_value_strength_public.py. Least squares of each standardized measure on S (with an intercept), separately in each league-season; returns the residual matrix and the pooled R². Team-matches without S get missing residuals."""
    R = np.full((len(d), 4), np.nan); ssr = np.zeros(4); sst = np.zeros(4); slopes = {}
    for ls, ii in d.groupby("league_season").indices.items():
        x = d.S.to_numpy()[ii]
        for j, c in enumerate(DIMS):
            z = d[c].to_numpy(float)[ii]; ok = ~np.isnan(z) & ~np.isnan(x)
            X = np.column_stack([np.ones(ok.sum()), x[ok]]); beta, *_ = np.linalg.lstsq(X, z[ok], rcond=None)
            r = np.full(len(ii), np.nan); r[ok] = z[ok] - X @ beta; R[ii, j] = r
            ssr[j] += np.sum(r[ok] ** 2); sst[j] += np.sum((z[ok] - z[ok].mean()) ** 2); slopes.setdefault(c, {})[ls] = float(beta[1])
    return R, {c: float(1 - ssr[j] / sst[j]) for j, c in enumerate(DIMS)}, slopes

# ---------------- spells, as in public_replication.py ----------------
spells = tmr.groupby("spell_id").agg(coach=("manager", "first"), club_id=("club_id", "first"), club=("club", "first"), first_date=("date", "min"), last_date=("date", "max"),
                                    n=("date", "size"), first_ls=("league_season", "first")).reset_index().sort_values(["club_id", "first_date"]).reset_index(drop=True)
log(f"  {len(spells)} spells, {spells.coach.nunique()} coaches, {spells.club_id.nunique()} clubs; {(spells.n >= 15).sum()} spells of at least 15 matches")

# ---------------- analysis one, word for word as in public_replication.py, with the spell means sv passed in ----------------
def portability(sv, tag):
    rng = np.random.default_rng(SEED)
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
    obs_dim = np.abs(B - A).mean(0); perm = np.zeros((N_PERM, 4))
    SVM = {s: sv.loc[s].to_numpy() for s in big.spell_id}
    n_nan = int(sum(np.isnan(v).any() for v in SVM.values()))
    assert n_nan == 0, f"{tag}, {n_nan} spells of at least 15 matches have a missing value in their means"
    t1 = time.time()
    for it in range(N_PERM):
        Ap, Bp = A.copy(), B.copy()
        for i, alts in enumerate(cands):
            if alts:
                sd, s = alts[rng.integers(len(alts))]
                if sd == 0: Ap[i] = SVM[s]
                else: Bp[i] = SVM[s]
        perm[it] = np.abs(Bp - Ap).mean(0)
        if (it + 1) % 5000 == 0:
            el = time.time() - t1; log(f"    {tag} permutation {it + 1}/{N_PERM}, {el:.0f} s for this block, about {el / (it + 1) * (N_PERM - it - 1):.0f} s to go")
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
    return A1, pairs

def show(A1, tag):
    log(f"  {tag} {A1['n_pairs']} pairs of a coach's consecutive clubs ({A1['n_coaches']} coaches, {A1['n_pairs_with_alternatives']} pairs with a replacement available)")
    log(f"  {tag} all four measures, mean absolute difference between the spell means of a coach's two teams {A1['obs_l1']:.6f}, after permutation {A1['null_l1']:.6f}, ratio {A1['obs_l1'] / A1['null_l1']:.6f}, one-sided p {A1['p_l1']:.6f}")
    for d, v in A1["dims"].items():
        log(f"    {tag} {d:12s} same coach {v['obs']:.6f}, permuted {v['null']:.6f}, ratio {v['ratio']:.6f}, one-sided p {v['p']:.6f}")
    t = A1["two_by_two"]
    log(f"    {tag} two by two, same coach at different clubs {t['same_coach_diff_club']:.6f}; consecutive coaches at the same club {t['consecutive_coaches_same_club']:.6f} ({t['n_consecutive']} pairs); different coach and club (permuted) {t['diff_coach_diff_club_null']:.6f}")

def compare(a, b, path):
    """Compares the reproduced result a with the original b item by item and returns the items that disagree."""
    out = []
    if isinstance(b, dict):
        for k in b: out += compare(a.get(k) if isinstance(a, dict) else None, b[k], f"{path}.{k}")
    elif isinstance(b, bool) or isinstance(b, int):
        if a != b: out.append(f"{path} reproduced {a}, original {b}")
    else:
        if a is None or not abs(a - b) <= TOL: out.append(f"{path} reproduced {a}, original {b}, difference {None if a is None else a - b}")
    return out

OUT = dict(note="A post hoc check. The plans (plans/public_replication.md, plans/squad_value_strength.md) do not include it, and it was run after their results were known.",
           generated_by="code/squad_value_coachpair_public.py", seed=SEED, n_perm=N_PERM,
           method="As analysis one of public_replication.py. Spells of at least 15 matches; two spells of one coach that are consecutive by start date and at different clubs form a pair; each permutation replaces one side of every pair by a randomly chosen spell of at least 15 matches at the same club under another coach; the distance is the absolute difference of the spell means, averaged over pairs and, for all four measures together, then over the four; the one-sided p is the number of permutations whose distance is no larger than the observed one plus one, divided by the number of permutations plus one.",
           residualization="As in squad_value_strength_public.py. In each league-season and for each measure, the standardized match values are regressed by least squares with an intercept on the club-season's squad value S (column S of squad_value_club_season.csv) and replaced by the residuals, without standardizing again; spell means are taken over the residuals.")

# ---------------- step one, reproduction ----------------
log(f"\n[stage 1] reproducing the original test on the four raw measures, {time.time() - t0:.0f} s so far")
sv_raw = tmr.groupby("spell_id")[DIMS].mean()
A_raw, pairs_raw = portability(sv_raw, "raw")
show(A_raw, "raw")
diffs = compare(A_raw, REF, "portability")
OUT["reproduction"] = dict(passed=not diffs, tolerance=TOL, reference="portability in results/public_replication.json", differences=diffs)
def n_leaves(b): return sum(n_leaves(v) for v in b.values()) if isinstance(b, dict) else 1
log(f"  compared item by item with portability in public_replication.json, {n_leaves(REF)} numbers (integers equal, decimals within {TOL}), {'all agree' if not diffs else f'{len(diffs)} disagree'}")
log(f"  the original 0.326 against 0.357 is {REF['obs_l1']:.6f} against {REF['null_l1']:.6f}, p {REF['p_l1']:.6f}; reproduced {A_raw['obs_l1']:.6f} against {A_raw['null_l1']:.6f}, p {A_raw['p_l1']:.6f}")
if diffs:
    for x in diffs: log(f"    disagrees {x}")
    log("Reproduction disagrees, stopping without the residualized result")
    OUT["raw"] = A_raw
    json.dump(OUT, open(RES / "squad_value_coachpair_public.json", "w"), ensure_ascii=False, indent=1, default=str); LOG.close(); raise SystemExit(1)

# ---------------- step two, residuals on S ----------------
log(f"\n[stage 2] the four measures residualized on squad value S, {time.time() - t0:.0f} s so far")
R, r2, _ = residualize(tmr)
r2_diff = {c: r2[c] - REF_R2[c] for c in DIMS}
r2_ok = all(abs(v) <= TOL for v in r2_diff.values())
log("  share of match-level variance explained by S (this script) " + ", ".join(f"{c} {v:.6f}" for c, v in r2.items()))
log("  the same numbers in squad_value_strength_public.json " + ", ".join(f"{c} {v:.6f}" for c, v in REF_R2.items()) + f", {'agree' if r2_ok else 'disagree'}")
log(f"  team-matches with a missing residual {int(np.isnan(R).any(axis=1).sum())} (with a missing raw value {int(tmr[DIMS].isna().any(axis=1).sum())})")
OUT["residualization_check"] = dict(r2_this_script=r2, r2_squad_value_strength_public=REF_R2, passed=r2_ok)
if not r2_ok:
    log("The residuals do not agree with squad_value_strength_public.py, stopping without the residualized result")
    OUT["raw"] = A_raw
    json.dump(OUT, open(RES / "squad_value_coachpair_public.json", "w"), ensure_ascii=False, indent=1, default=str); LOG.close(); raise SystemExit(1)

log(f"\n[stage 3] the same test on the residuals, {time.time() - t0:.0f} s so far")
tres = tmr[["spell_id"]].copy()
for j, c in enumerate(DIMS): tres[c] = R[:, j]
sv_res = tres.groupby("spell_id")[DIMS].mean()
A_res, pairs_res = portability(sv_res, "residuals on S")
assert pairs_res[["coach", "sidA", "sidB"]].equals(pairs_raw[["coach", "sidA", "sidB"]]), "the coach pairs differ between the two runs"
show(A_res, "residuals on S")

# ---------------- side by side ----------------
def ratio(A1): return A1["obs_l1"] / A1["null_l1"]
cmp = dict(overall=dict(raw=dict(obs=A_raw["obs_l1"], null=A_raw["null_l1"], ratio=ratio(A_raw), p=A_raw["p_l1"]),
                        resid=dict(obs=A_res["obs_l1"], null=A_res["null_l1"], ratio=ratio(A_res), p=A_res["p_l1"]),
                        share_of_gap_below_1_remaining=(1 - ratio(A_res)) / (1 - ratio(A_raw))))
for d in DIMS:
    cmp[d] = dict(raw=A_raw["dims"][d], resid=A_res["dims"][d], share_of_gap_below_1_remaining=(1 - A_res["dims"][d]["ratio"]) / (1 - A_raw["dims"][d]["ratio"]))
log(f"\n[side by side] raw measures on the left, residuals on S on the right; the remaining share is 1 minus the ratio on the residuals, divided by 1 minus the ratio on the raw measures")
log(f"  all four measures, same coach {A_raw['obs_l1']:.6f} against {A_res['obs_l1']:.6f}, permuted {A_raw['null_l1']:.6f} against {A_res['null_l1']:.6f}, ratio {ratio(A_raw):.6f} against {ratio(A_res):.6f}, "
    f"one-sided p {A_raw['p_l1']:.6f} against {A_res['p_l1']:.6f}, remaining share {cmp['overall']['share_of_gap_below_1_remaining']:.3f}")
for d in DIMS:
    a, b = A_raw["dims"][d], A_res["dims"][d]
    log(f"  {d:12s} same coach {a['obs']:.6f} against {b['obs']:.6f}, permuted {a['null']:.6f} against {b['null']:.6f}, ratio {a['ratio']:.6f} against {b['ratio']:.6f}, "
        f"one-sided p {a['p']:.6f} against {b['p']:.6f}, remaining share {cmp[d]['share_of_gap_below_1_remaining']:.3f}")
OUT["raw"] = A_raw; OUT["residualized"] = A_res; OUT["side_by_side"] = cmp
OUT["remarks"] = ["Both runs use the same seed, so every pair draws exactly the same replacement spells in both, and the raw and residualized tests are a paired comparison.",
                  "Residualization pulls the spell means toward the league average, so both the same-coach and the permuted distances shrink; the two runs are compared by ratio and p, not by the distances themselves.",
                  f"The panel has {int(tmr.S.isna().sum())} team-matches without S; spells, coach pairs and candidates are the same as in public_replication.py, and no spell was dropped for missing S."]
json.dump(OUT, open(RES / "squad_value_coachpair_public.json", "w"), ensure_ascii=False, indent=1, default=str)
log(f"\nResults written to {(RES / 'squad_value_coachpair_public.json').relative_to(ROOT)} and {(RES / 'squad_value_coachpair_public.log').relative_to(ROOT)}, {time.time() - t0:.0f} s in all"); LOG.close()
