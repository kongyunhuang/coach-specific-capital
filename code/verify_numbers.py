"""
verify_numbers.py, check the numbers printed in the paper and its supplement against the result files shipped here
============================
Reads only files in results/ and the family assignment in code/style_taxonomy.py, rounds each value as the paper
prints it and compares it with the printed value. It covers every cell of Tables 1, 2, 3, B1, C1, S2 and S4, the rows
of Table S3 whose results are shipped, and the numbers of the abstract, Sections 3 to 7, Appendices A and B, the
supplement section on shape and the figure captions for which a shipped file holds the value. Two results are
recomputed rather than read, the family test from the 20,000 stored permutations and the 1,854 reassignments of the
card from the seven cards. The first column says where a number is printed, Abs for the abstract, T1 for Table 1, a
section or appendix number, Table or Fig for a table or a figure caption, and S3 for the supplement section on shape.
Prints one line per number, a count per place and a summary, and exits with status 1 if any number differs.

Input   results/*.json, results/*.csv, results/*.npz, code/style_taxonomy.py
Output  a table on standard output

Usage
  python code/verify_numbers.py

Last modified 2026-11-27
"""
import collections, itertools, json, re, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
sys.path.insert(0, str(ROOT / "code"))
from style_taxonomy import FAMILY, FAMILY_ORDER

_cache = {}
def J(name):
    if name not in _cache: _cache[name] = json.load(open(RES / f"{name}.json", encoding="utf-8"))
    return _cache[name]

def get(name, path):
    x = J(name)
    for k in path.split("/"):
        x = x[int(k)] if isinstance(x, list) else x[k]
    return x

rows = []
def check(where, label, got, stated, nd=2, scale=1.0):
    """Round got*scale to nd decimals and compare with the printed value."""
    v = float(got) * scale
    rows.append((where, label, v, f"{stated:.{nd}f}", abs(round(v, nd) - stated) < 1e-9))

def below(where, label, got, bound):
    """For values printed as p < bound."""
    rows.append((where, label, float(got), f"< {bound}", float(got) < bound))

def atmost(where, label, got, bound):
    """For values printed as at most bound."""
    rows.append((where, label, float(got), f"<= {bound}", float(got) <= bound + 1e-12))

def above(where, label, got, bound):
    """For values printed as above bound."""
    rows.append((where, label, float(got), f"> {bound}", float(got) > bound))

def zero(where, label, got):
    """For shares printed as none (no reassignment as high)."""
    rows.append((where, label, float(got), "none", float(got) == 0.0))

def num(s):
    s = s.strip().replace("−", "-").replace("+", "")
    return float(s), (len(s.split(".")[1]) if "." in s else 0)

def chk(where, label, got, printed, scale=1.0):
    """Compare with a number as printed, sign and decimals taken from the printed string; "< x" for bounds."""
    if printed.startswith("<"): below(where, label, float(got) * scale, float(printed[1:])); return
    v, nd = num(printed)
    check(where, label, got, v, nd, scale)

def s4cell(where, label, cell, value, ci, mean, share):
    """A cell of Table S4, value (lo to hi); reassignment mean, percent as high or none."""
    m = re.fullmatch(r"(\S+) \((\S+) to (\S+)\); (\S+), (\S+)", cell)
    v, lo, hi, mu, pc = m.groups()
    chk(where, f"{label}, value", value, v); chk(where, f"{label}, lower", ci[0], lo); chk(where, f"{label}, upper", ci[1], hi)
    chk(where, f"{label}, reassignment mean", mean, mu)
    if pc == "none": zero(where, f"{label}, reassignments as high", share)
    else: chk(where, f"{label}, reassignments as high, percent", share, pc.rstrip("%"), 100)

# ------------------------------------------------------------ abstract, Table 1 and Section 4.1, style travels
vec = get("portability_rewire_vector", "variants/main_z33_ge15")
check("T1 4.1", "same coach at two clubs, mean distance", vec["obs_l1"], 0.307, 3)
check("T1 4.1", "same clubs with the coach swapped", vec["null_l1"], 0.391, 3)
check("T1 4.1", "portability p", vec["p_l1"], 0.001, 3)
check("4.1", "coaches closer than with the coach swapped (of 9)", get("coach_level_checks", "n_closer_than_mean"), 8, 0)
cons = get("inference_addenda", "two_by_two/consecutive_coaches_same_club")
check("Abs T1 4.1 7", "share removed by keeping the coach, percent", 1 - vec["obs_l1"] / vec["null_l1"], 22, 0, 100)
check("Abs 4.1", "share removed by keeping the club, percent", 1 - cons / vec["null_l1"], 24, 0, 100)
nc = get("checks_coarse_summer_points_shares", "4_noise_corrected_shares")
for k, v in [("coach", (51, 35, 66)), ("club", (54, 23, 72))]:
    check("A", f"squared share net of noise, {k}, percent", nc[f"{k}_share"], v[0], 0, 100)
    check("A", f"squared share net of noise, {k}, lower", nc[f"{k}_share_ci95"][0], v[1], 0, 100)
    check("A", f"squared share net of noise, {k}, upper", nc[f"{k}_share_ci95"][1], v[2], 0, 100)
cb_ = J("repeat_clubs")["club_bootstrap"]
check("4.1", "ratio of the two distances", cb_["ratio"]["point"], 0.78)
check("4.1", "ratio, clubs resampled, lower", cb_["ratio"]["two_way_by_club"]["ci95"][0], 0.64)
check("4.1", "ratio, clubs resampled, upper", cb_["ratio"]["two_way_by_club"]["ci95"][1], 0.91)

# family test, recomputed from the stored permutations and compared with the stored result
null = np.load(RES / "portability_rewire_null_main.npz")
perm, obs = null["perm_dim"].astype(float), null["obs_dim"]
ratio_obs, ratio_perm = obs / perm.mean(0), perm / perm.mean(0)
fam = get("inference_addenda", "offball_permutation/families")
for key, name, ratio, p, nd in [("CONCEDED", "restricting the opponent", 0.61, None, 3), ("OUT", "pressing", 0.77, 0.002, 3),
                                ("POSS", "build-up", 0.81, 0.0495, 4), ("PROG", "chance creation", 0.89, 0.105, 3)]:
    sel = np.array([FAMILY[m] == key for m in null["metrics"]])
    r_obs, r_perm = ratio_obs[sel].mean(), ratio_perm[:, sel].mean(1)
    p_re = (np.sum(r_perm <= r_obs) + 1) / (len(r_perm) + 1)
    check("4.1 Fig 3", f"ratio to a swapped coach, {name}", r_obs, ratio)
    check("4.1 Fig 3", f"ratio to a swapped coach, {name}, stored", fam[key]["ratio"], ratio)
    if p is None:
        below("4.1", f"family p, {name}, recomputed", p_re, 0.001)
    else:
        check("4.1", f"family p, {name}, recomputed", p_re, p, nd)
check("4.1", "without against with the ball, p", get("inference_addenda", "offball_permutation/p_one_sided"), 0.11)
check("4.1", "possession against opponent passes, correlation", get("inference_addenda", "offball_permutation/corr_possession_vs_op_passes_conceded_spells_ge10/r"), -0.92)
surf = J("pressing_surface_similarity")
iraola = [m for m in surf["movers"] if m["coach"] == "Andoni Iraola"][0]
check("4.1 Fig 3", "Iraola, pressing maps of his two teams, correlation", iraola["r_same_coach"], 0.59)
check("4.1", "Iraola's map correlation is the highest of the nine (rank from top)", sorted([m["r_same_coach"] for m in surf["movers"]], reverse=True).index(iraola["r_same_coach"]) + 1, 1, 0)
check("4.1", "pressing maps, same coach, mean correlation", surf["summary"]["mean_r_same_coach"], 0.18)
check("4.1", "pressing maps, same club, mean correlation", surf["summary"]["mean_r_same_club"], 0.20)
shp = J("shape_360")
dm = shp["supplement"]["density_maps"]
check("4.1", "position maps, same coach, mean correlation", dm["share_per_match"]["mean_r_same_coach"], 0.55)
check("4.1", "position maps, same club, mean correlation", dm["share_per_match"]["mean_r_same_club"], 0.34)
check("4.1", "position maps, coaches whose pair is more alike (of 9)", dm["share_per_match"]["n_gap_positive"], 7, 0)
check("4.1 Table S2", "shape without the ball, ratio", shp["portability"]["families"]["OFF"]["ratio"], 0.71)
below("4.1 Table S2", "shape without the ball, p", shp["portability"]["families"]["OFF"]["p_one_sided"], 0.001)
check("4.1 Table S2", "shape with the ball, ratio", shp["portability"]["families"]["ON"]["ratio"], 0.84)
check("4.1 Table S2", "shape with the ball, p", shp["portability"]["families"]["ON"]["p_one_sided"], 0.072, 3)
pub = J("public_replication")
check("T1 4.1", "Understat, same coach", pub["portability"]["obs_l1"], 0.326, 3)
check("T1 4.1", "Understat, coach swapped", pub["portability"]["null_l1"], 0.357, 3)
below("T1", "Understat, portability p", pub["portability"]["p_l1"], 0.001)
pp2 = pub["portability"]["two_by_two"]
check("Abs T1 4.1 7", "Understat, share removed by keeping the coach, percent", 1 - pp2["same_coach_diff_club"] / pp2["diff_coach_diff_club_null"], 9, 0, 100)
check("Abs 4.1", "Understat, share removed by keeping the club, percent", 1 - pp2["consecutive_coaches_same_club"] / pp2["diff_coach_diff_club_null"], 29, 0, 100)
for k, nm, r, p in [("conceded", "restricting the opponent", "0.91", "0.019"), ("press", "pressing", "0.85", "0.001"),
                    ("retention", "build-up", "0.94", "0.12"), ("progression", "chance creation", "0.94", "0.074")]:
    chk("B", f"Understat, {nm} ratio", pub["portability"]["dims"][k]["ratio"], r)
    chk("B", f"Understat, {nm} p", pub["portability"]["dims"][k]["p"], p)
check("Abs 3.1", "Understat, coaches with two clubs", pub["portability"]["n_coaches"], 95, 0)

# team strength and squad value taken out (Section 4.1, Table S3)
ts = J("team_strength")["residualized"]
chk("4.1 Table S3", "points per match taken out, ratio", ts["points"]["portability"]["ratio"], "0.82")
chk("4.1 Table S3", "points per match taken out, p", ts["points"]["portability"]["p_l1"], "0.025")
chk("4.1 Table S3", "npxG difference taken out, ratio", ts["npxgd"]["portability"]["ratio"], "0.87")
chk("4.1 Table S3", "npxG difference taken out, p", ts["npxgd"]["portability"]["p_l1"], "0.09")
chk("Table S3", "team strength taken out, pressing (points)", ts["points"]["portability"]["families"]["OUT"]["ratio"], "0.84")
chk("Table S3", "team strength taken out, pressing (npxG)", ts["npxgd"]["portability"]["families"]["OUT"]["ratio"], "0.83")
chk("Table S3", "team strength taken out, restricting (points)", ts["points"]["portability"]["families"]["CONCEDED"]["ratio"], "0.59")
chk("Table S3", "team strength taken out, restricting (npxG)", ts["npxgd"]["portability"]["families"]["CONCEDED"]["ratio"], "0.71")
atmost("Table S3", "team strength taken out, pressing and restricting, largest p", max(ts[s]["portability"]["families"][f]["p_one_sided"] for s in ("points", "npxgd") for f in ("OUT", "CONCEDED")), 0.047)
chk("Table S3", "team strength taken out, build-up p (points)", ts["points"]["portability"]["families"]["POSS"]["p_one_sided"], "0.085")
chk("Table S3", "team strength taken out, build-up p (npxG)", ts["npxgd"]["portability"]["families"]["POSS"]["p_one_sided"], "0.27")
chk("Table S3", "team strength taken out, share of the way (points)", ts["points"]["appointments"]["lam"], "0.48")
chk("Table S3", "team strength taken out, share of the way (npxG)", ts["npxgd"]["appointments"]["lam"], "0.45")
chk("Table S3", "team strength taken out, card error (points)", ts["points"]["appointments"]["card_error"], "0.118")
chk("Table S3", "team strength taken out, card error (npxG)", ts["npxgd"]["appointments"]["card_error"], "0.123")
for s in ("points", "npxgd"):
    zero("Table S3", f"team strength taken out ({s}), reassignments with a share as high", ts[s]["appointments"]["lam_share_null_at_or_above_own"])
    zero("Table S3", f"team strength taken out ({s}), reassignments with an error as small", ts[s]["appointments"]["card_share_null_at_or_below_own"])
pa = ts["possession_axis"]["portability"]
for printed, got, lab in [("0.86", pa["ratio"], "ratio"), ("0.035", pa["p_l1"], "p"),
                          ("0.77", pa["families"]["CONCEDED"]["ratio"], "restricting ratio"), ("0.12", pa["families"]["CONCEDED"]["p_one_sided"], "restricting p"),
                          ("0.86", pa["families"]["OUT"]["ratio"], "pressing ratio"), ("0.10", pa["families"]["OUT"]["p_one_sided"], "pressing p"),
                          ("0.77", pa["families"]["POSS"]["ratio"], "build-up ratio"), ("0.013", pa["families"]["POSS"]["p_one_sided"], "build-up p")]:
    chk("4.1 Table S3", f"possession taken out, {lab}", got, printed)
chk("Table S3", "possession taken out, chance creation ratio", pa["families"]["PROG"]["ratio"], "0.93")
chk("Table S3", "possession taken out, chance creation p", pa["families"]["PROG"]["p_one_sided"], "0.23")
sg = J("team_strength")["strength_gaps"]
chk("Table S3", "standing, gap in points per match", sg["points"]["obs_mean_gap"], "0.15")
chk("Table S3", "standing, points gap with one spell replaced", sg["points"]["within_club_replacement"]["expected_mean_gap"], "0.24")
chk("Table S3", "standing, points gap p", sg["points"]["within_club_replacement"]["p_one_sided"], "0.011")
chk("Table S3", "standing, points gap between random clubs", sg["points"]["random_club_pairs"]["rand_mean_gap"], "0.51")
chk("Table S3", "standing, gap in npxG difference", sg["npxgd"]["obs_mean_gap"], "0.24")
chk("Table S3", "standing, npxG gap with one spell replaced", sg["npxgd"]["within_club_replacement"]["expected_mean_gap"], "0.29")
chk("Table S3", "standing, npxG gap p", sg["npxgd"]["within_club_replacement"]["p_one_sided"], "0.09")
chk("Table S3", "standing, npxG gap between random clubs", sg["npxgd"]["random_club_pairs"]["rand_mean_gap"], "0.51")

svm = J("squad_value_strength_main")
svr = svm["residualized"]["main"]
chk("4.1 Table S3", "squad value taken out, ratio", svr["portability"]["ratio"], "0.84")
chk("4.1 Table S3", "squad value taken out, p", svr["portability"]["p_l1"], "0.092")
chk("Table S3", "squad value taken out, original ratio", svm["side_by_side"]["original"]["ratio"], "0.78")
for f, nm, r, p, w in [("CONCEDED", "restricting the opponent", "0.64", "0.009", "4.1 Table S3"), ("OUT", "pressing", "0.82", "0.039", "4.1 Table S3"),
                       ("POSS", "build-up", "0.87", "0.22", "Table S3"), ("PROG", "chance creation", "0.94", "0.29", "Table S3")]:
    chk(w, f"squad value taken out, {nm} ratio", svr["portability"]["families"][f]["ratio"], r)
    chk(w, f"squad value taken out, {nm} p", svr["portability"]["families"][f]["p_one_sided"], p)
chk("Table S3", "squad value taken out, unweighted mean of values, ratio", svm["residualized"]["alt"]["ratio"], "0.82")
chk("Table S3", "squad value taken out, unweighted mean of values, p", svm["residualized"]["alt"]["p_l1"], "0.059")
sva = svr["appointments"]
chk("Table S3", "squad value taken out, share of the way", sva["lam"], "0.42")
chk("Table S3", "squad value taken out, share, lower", sva["lam_ci95"][0], "0.38")
chk("Table S3", "squad value taken out, share, upper", sva["lam_ci95"][1], "0.50")
chk("Table S3", "squad value taken out, card error", sva["card_error"], "0.122")
chk("Table S3", "squad value taken out, reassignments", sva["n_derangements"], "1854")
zero("Table S3", "squad value taken out, reassignments with a share as high", sva["lam_share_null_at_or_above_own"])
zero("Table S3", "squad value taken out, reassignments with an error as small", sva["card_share_null_at_or_below_own"])
chk("Table S3", "squad value against points per match across spells, main data", svm["descriptives"]["spell_level_strength_vs_results_ge15"]["pearson_S_vs_points_per_match"], "0.79")
rx = svm["relaxed_min_new_term_matches"]["by_rule"]["latest_ge15"]
chk("Table S3", "main data, appointments added with shorter new spells", rx["min_5"]["n_added_vs_min_15"], "1")
chk("Table S3", "main data, share of the way over the eight", rx["min_5"]["pooled_lam"], "0.46")
svs = J("squad_value_strength_sensitivity")["main_data"]
chk("Table S3", "values not in logs, ratio", svs["item1_value_no_log"]["portability"]["ratio"], "0.81")
chk("Table S3", "values not in logs, p", svs["item1_value_no_log"]["portability"]["p_l1"], "0.018")
chk("Table S3", "slopes without the nine coaches' spells, ratio", svs["item2_slopes_without_pair_terms"]["portability"]["ratio"], "0.87")
chk("Table S3", "slopes without the nine coaches' spells, p", svs["item2_slopes_without_pair_terms"]["portability"]["p_l1"], "0.14")
chk("Table S3", "20 further permutation seeds, number", len(svs["item3_permutation_seeds"]["seeds"]), "20")
chk("Table S3", "20 further permutation seeds, lowest p", svs["item3_permutation_seeds"]["p_min"], "0.087")
chk("Table S3", "20 further permutation seeds, highest p", svs["item3_permutation_seeds"]["p_max"], "0.097")
lop = svs["item4_leave_one_pair_out"]
chk("Table S3", "one coach left out, lowest ratio", lop["residual_ratio_range"][0], "0.82")
chk("Table S3", "one coach left out, highest ratio", lop["residual_ratio_range"][1], "0.88")
lp_p = sorted((r["residual"]["p_l1"], r["dropped"]) for r in lop["leave_one_pair_out"])
chk("Table S3", "one coach left out, the only p below 0.05", lp_p[0][0], "0.015")
check("Table S3", "one coach left out, number of p below 0.05", sum(p < 0.05 for p, _ in lp_p), 1, 0)
chk("Table S3", "one coach left out, other p, lowest", lp_p[1][0], "0.095")
chk("Table S3", "one coach left out, other p, highest", lp_p[-1][0], "0.17")
gap_dropped = max(svm["descriptives"]["strength_gap_nine_pairs"]["per_pair"].items(), key=lambda kv: kv[1]["gap"])[0]
check("Table S3", "the p below 0.05 is the move between the clubs furthest apart in squad value", float(gap_dropped == lp_p[0][1]), 1, 0)
g5 = svs["item5_S_gap_vs_replacement_and_random_pairs"]
chk("Table S3", "nine coaches, squad value gap of their two clubs", g5["obs_mean_gap"], "0.64")
chk("Table S3", "nine coaches, gap with one club's coach replaced", g5["within_club_replacement"]["expected_mean_gap"], "0.68")
chk("Table S3", "nine coaches, gap against replacement, p", g5["within_club_replacement"]["p_one_sided"], "0.33")
chk("Table S3", "nine coaches, gap between randomly paired clubs", g5["random_club_pairs"]["rand_mean_gap"], "1.08")
chk("Table S3", "nine coaches, gap against random pairs, p", g5["random_club_pairs"]["p_one_sided"], "0.036")
chk("Table S3", "squad value explains the 33 measures across spells, median percent", svs["item6_term_level_r2"]["spell_level"]["median"], "20", 100)
i8 = J("squad_value_strength_sensitivity")["public_data"]["item8_value_no_log"]
chk("Table S3", "Understat, values not in logs, coach term earlier", i8["coach_term_10"]["earlier_121"]["beta_coach"], "0.13")
chk("Table S3", "Understat, values not in logs, coach term earlier, lower", i8["coach_term_10"]["earlier_121"]["ci95"][0], "-0.00")
chk("Table S3", "Understat, values not in logs, coach term earlier, upper", i8["coach_term_10"]["earlier_121"]["ci95"][1], "0.27")
chk("Table S3", "Understat, values not in logs, coach term later", i8["coach_term_10"]["later_196"]["beta_coach"], "0.22")
chk("Table S3", "Understat, values not in logs, coach term later, lower", i8["coach_term_10"]["later_196"]["ci95"][0], "0.12")
chk("Table S3", "Understat, values not in logs, coach term later, upper", i8["coach_term_10"]["later_196"]["ci95"][1], "0.32")
chk("Table S3", "Understat, values not in logs, fitted forecast with the last team", i8["forecast_later_196"]["mae"]["two_term"], "0.274")
chk("Table S3", "Understat, values not in logs, fitted forecast without it", i8["forecast_later_196"]["mae"]["regression_only"], "0.278")
chk("Table S3", "Understat, values not in logs, fitted forecast p", i8["forecast_later_196"]["tests"]["two_term_vs_regression_only"]["p_one_sided"], "<0.001")

svp = J("squad_value_strength_public")
vs = svp["validity_of_S"]
chk("Table S3", "squad value against points per match across spells, Understat", vs["corr_points_per_match"], "0.81")
chk("Table S3", "four coarse measures against squad value, lowest correlation", min(vs["corr_spell_style_with_S"].values()), "0.50")
chk("Table S3", "four coarse measures against squad value, highest correlation", max(vs["corr_spell_style_with_S"].values()), "0.78")
for nm, printed in [("earlier_121", ("0.82", "1.02")), ("later_196", ("0.78", "1.10"))]:
    g = svp["share_and_coach_term"][nm]["S_gap_prior_vs_new_club"]
    chk("Table S3", f"Understat {nm}, squad value gap of last team and hiring club", g["mean_abs_gap"], printed[0])
    chk("Table S3", f"Understat {nm}, the same gap under reassignment", g["swap_mean"], printed[1])
cp = J("squad_value_coachpair_public")["side_by_side"]["overall"]
chk("4.1 Table S3", "Understat, squad value taken out, ratio", cp["resid"]["ratio"], "0.90")
chk("4.1 Table S3", "Understat, squad value taken out, p", cp["resid"]["p"], "<0.001")
chk("Table S3", "Understat, ratio without the removal", cp["raw"]["ratio"], "0.91")
for nm, printed, w in [("earlier_121", ("0.20", "0.09", "0.32", "0.06"), "4.3 Table S3"), ("later_196", ("0.23", "0.13", "0.32", None), "4.3 Table S3")]:
    c = svp["share_and_coach_term"][nm]["resid"]["coach_term_10"]
    chk(w, f"Understat {nm}, squad value taken out, coach term", c["beta_coach"], printed[0])
    chk("Table S3", f"Understat {nm}, squad value taken out, coach term, lower", c["ci95"][0], printed[1])
    chk("Table S3", f"Understat {nm}, squad value taken out, coach term, upper", c["ci95"][1], printed[2])
    if printed[3] is None: zero("Table S3", f"Understat {nm}, squad value taken out, reassignments as high", c["share_ge_real"])
    else: chk("Table S3", f"Understat {nm}, squad value taken out, reassignments as high, percent", c["share_ge_real"], printed[3], 100)
fr = svp["forecast"]["later_resid_refit_coefficients"]
chk("4.3 Table S3", "squad value taken out, fitted forecast with the last team", fr["mae"]["two_term"], "0.280")
chk("4.3 Table S3", "squad value taken out, fitted forecast without it", fr["mae"]["regression_only"], "0.287")
chk("4.3 Table S3", "squad value taken out, fitted forecast p", fr["tests"]["two_term_vs_regression_only"]["p_one_sided"], "<0.001")
chk("4.3 Table S3", "squad value taken out, shrinking halfway", fr["mae"]["shrink_half"], "0.288")
chk("4.3 Table S3", "squad value taken out, fitted forecast against shrinking, p", fr["tests"]["two_term_vs_shrink_half"]["p_one_sided"], "<0.001")
chk("Table S3", "squad value taken out, card", fr["mae"]["midpoint"], "0.286")
chk("Table S3", "squad value taken out, card against shrinking, p", fr["tests"]["midpoint_vs_shrink_half"]["p_one_sided"], "0.36")
chk("Table S3", "squad value taken out, copying", fr["mae"]["copy"], "0.342")
chk("Table S3", "squad value taken out, card against copying, p", fr["tests"]["midpoint_vs_copy"]["p_one_sided"], "<0.001")
chk("T1 4.3", "squad value taken out, card margin over shrinking", fr["tests"]["midpoint_vs_shrink_half"]["mean_diff"], "0.002")
fo_ = svp["forecast"]["later_resid_original_coefficients"]
chk("Table S3", "squad value taken out, earlier weights, with the last team", fo_["mae"]["two_term"], "0.2855")
chk("Table S3", "squad value taken out, earlier weights, without it", fo_["mae"]["regression_only"], "0.2947")
chk("Table S3", "squad value taken out, earlier weights, p", fo_["tests"]["two_term_vs_regression_only"]["p_one_sided"], "<0.001")
chk("Table S3", "squad value taken out, earlier weights, shrinking", fo_["mae"]["shrink_half"], "0.2882")
chk("4.3 Table S3", "squad value taken out, earlier weights against shrinking, p", fo_["tests"]["two_term_vs_shrink_half"]["p_one_sided"], "0.16")
fe = svp["forecast"]["earlier_resid"]
chk("Table S3", "squad value taken out, earlier appointments, card", fe["mae"]["midpoint"], "0.280")
chk("Table S3", "squad value taken out, earlier appointments, shrinking", fe["mae"]["shrink_half"], "0.274")
chk("Table S3", "squad value taken out, earlier appointments, copying", fe["mae"]["copy"], "0.334")
sc = svp["survival_condition"]
for nm, mn, n, lam, ct in [("later", 5, "221", "0.34", "0.27"), ("later", 3, "224", "0.34", "0.28"), ("earlier", 5, "127", "0.33", "0.24"), ("earlier", 3, "130", "0.32", "0.22")]:
    r = sc[nm][f"min_{mn}"]
    chk("Table S3", f"shorter new spells, {nm}, at least {mn}, appointments", r["n"], n)
    chk("Table S3", f"shorter new spells, {nm}, at least {mn}, share", r["lambda_first_up_to_10"]["real"], lam)
    chk("Table S3", f"shorter new spells, {nm}, at least {mn}, coach term", r["coach_term"]["beta_coach"], ct)
chk("Table S3", "shorter new spells, later, at least 5, card against shrinking, p", sc["later"]["min_5"]["midpoint_vs_shrink_half"]["p_one_sided"], "0.007")
chk("Table S3", "shorter new spells, later, at least 3, card against shrinking, p", sc["later"]["min_3"]["midpoint_vs_shrink_half"]["p_one_sided"], "0.004")
for mn in (5, 3):
    chk("Table S3", f"shorter new spells, later, at least {mn}, fitted forecast p", sc["later"][f"min_{mn}"]["two_term_vs_regression_only"]["p_one_sided"], "<0.001")

# ------------------------------------------------------------ Section 4.2, first-match shift and points
adopt, plc, rig = J("adoption_index"), J("install_jump_placebo"), J("inference_addenda")
check("4.2", "position over the predecessor's last five", np.mean(adopt["s_pre"]), 0.28)
check("4.2", "position expected for a match in the predecessor's style", get("install_curve_diagnostics", "ceiling/predicted_s_pre"), 0.26)
check("A", "position expected for a match in the predecessor's style", get("install_curve_diagnostics", "ceiling/predicted_s_pre"), 0.26)
check("4.2", "position in the new coach's first match", adopt["s_post"][0], 0.77)
check("4.2", "first-match shift", adopt["jump"], 0.49)
check("Table B1", "first-match shift, three decimals", adopt["jump"], 0.490, 3)
check("4.2", "ceiling", rig["ceiling_ratio"]["ceiling"], 0.49)
check("A", "ceiling, three decimals", get("install_curve_diagnostics", "ceiling/ceiling_jump"), 0.487, 3)
check("4.2", "shift, bootstrap lower", adopt["jump_ci95"][0], 0.19)
check("4.2", "shift, bootstrap upper", adopt["jump_ci95"][1], 0.73)
gkp = get("gk_pass_distance_by_period", "changes/0")
check("4.2 Fig 5", "Valencia, goalkeeper pass length under the predecessor, yards", gkp["base"]["mean_yd"], 33, 0)
check("4.2 Fig 5", "Valencia, goalkeeper pass length in the first five matches, yards", gkp["first"]["mean_yd"], 57, 0)
r10 = J("text_numbers_drift_auc_distance")
check("4.2", "early style against later points, Spearman", r10["spearman_early_vs_later"]["rho"], 0.16)
check("4.2", "early style against later points, p", get("board_baseline", "early_vs_later/early5_vs_ppg11_20_minus_pre5/p_two_sided"), 0.54)
check("4.2", "new coaches with at least 20 matches", r10["spearman_early_vs_later"]["n"], 18, 0)
check("Table S3", "trend per match over ten matches", rig["ceiling_ratio"]["slope_k1_10"]["value"], 0.009, 3)
check("4.2 Table S3", "shift over ceiling, lower", rig["ceiling_ratio"]["jump1"]["ratio_ci95"][0], 0.45)
check("4.2 Table S3", "shift over ceiling, upper", rig["ceiling_ratio"]["jump1"]["ratio_ci95"][1], 1.45)
check("Table S3", "leave one change out, lowest", rig["loo_unweighted"]["loo_min"], 0.43)
check("Table S3", "leave one change out, highest", rig["loo_unweighted"]["loo_max"], 0.56)
bv = get("bounce_vs_style", "results")
check("4.2 Table B1", "matched teams, shift", bv["matched_pre5_points"]["jump_null"]["mean"], 0.08)
check("Table B1 Table S3", "matched teams, p", bv["matched_pre5_points"]["jump_null"]["p_greater"], 0.007, 3)
r16 = J("checks_goalkeeper_threshold_pooled")
check("Table S3", "shift without the goalkeeper measures", r16["1_firstmatch_without_gk"]["without_gk31"]["jump"], 0.42)
check("Table S3", "ceiling without the goalkeeper measures", r16["1_firstmatch_without_gk"]["without_gk31"]["ceiling"], 0.46)
check("Table S3", "ratio without the goalkeeper measures", r16["1_firstmatch_without_gk"]["without_gk31"]["jump_over_ceiling"], 0.91)
check("Table S3", "single shifts positive without the goalkeeper measures", r16["1_firstmatch_without_gk"]["without_gk31"]["n_event_jump_positive"], 13, 0)
fb = J("checks_signflip_shares_thresholds")["2_firstmatch_by_family"]
for key, step, axis in [("POSS", 54, 31), ("PROG", 30, 23), ("OUT", 14, 39), ("CONCEDED", 2, 7)]:
    check("Table S3", f"share of the first-match shift, {key}, percent", fb[key]["step_share"], step, 0, 100)
    check("Table S3", f"share of the squared distance, {key}, percent", fb[key]["axis_share"], axis, 0, 100)
check("4.2", "Understat, first-match shift", pub["installation"]["jump"], -0.01)
check("4.2", "Understat, p", pub["installation"]["placebo"]["p_greater"], 0.59)
check("B", "Understat, ceiling", pub["installation"]["ceiling"], 0.31)
check("B", "Understat, changes meeting the first-match rules", pub["installation"]["n_events"], 140, 0)
r7c = J("checks_coarse_summer_points_shares")["1_coarse_first_match"]["coarse_4"]
check("B", "four coarse measures on the main data, shift", r7c["jump"], 0.35)
check("B", "four coarse measures on the main data, p", r7c["placebo"]["p_greater"], 0.086, 3)
oe = J("open_event_replication")
check("B", "open data, first-match shift", oe["analysis1"]["main_strict"]["jump"], 0.20)
check("B Fig S3", "open data, p", oe["analysis1"]["main_strict"]["placebo"]["p_greater"], 0.17)
check("3.1 T1 4.2", "open data, changes", oe["analysis1"]["main_strict"]["n_events"], 17, 0)
check("B", "open data measure set on the main data, shift", oe["step0_bridge"]["jump_event_main"], 0.55)
check("B", "both datasets pooled, changes", oe["pooled_two_samples"]["n_events"], 38, 0)
check("B", "both datasets pooled, shift", oe["pooled_two_samples"]["jump"], 0.39)
check("B", "both datasets pooled, lower", oe["pooled_two_samples"]["jump_ci95"][0], 0.15)
check("B", "both datasets pooled, upper", oe["pooled_two_samples"]["jump_ci95"][1], 0.62)
check("B", "open data, coaches filled from Transfermarkt", oe["open_data"]["n_filled_from_transfermarkt"], 58, 0)
check("B", "open data, coaches replaced by Transfermarkt", oe["open_data"]["coach_source_rows"]["tm_override_conflict"], 12, 0)
o = bv["matched_pre5_points"]["outcomes"]["d_ppg_5_10"]
check("4.2 Table B1", "rise in points per match, changed coach", o["treated"], 0.58)
check("4.2 Table B1", "rise in points per match, kept coach", o["control_mean"], 0.64)
check("T1", "p of the difference in points", o["p_treated_greater"], 0.71)
pp = r16["4_points_pooled"]
check("T1 4.2", "difference in points", pp["samples"]["main"]["diff"], -0.06)
check("T1 4.2", "difference in points, lower", pp["samples"]["main"]["ci95"][0], -0.33)
check("T1 4.2", "difference in points, upper", pp["samples"]["main"]["ci95"][1], 0.21)
check("T1 4.2", "Understat gain", pp["samples"]["public"]["diff"], 0.07)
check("T1 Fig S3", "Understat gain, lower", pp["samples"]["public"]["ci95"][0], -0.01)
check("T1 Fig S3", "Understat gain, upper", pp["samples"]["public"]["ci95"][1], 0.16)
check("T1 4.2", "open data gain", pp["samples"]["open"]["diff"], 0.18)
check("T1 Fig S3", "open data gain, lower", pp["samples"]["open"]["ci95"][0], -0.12)
check("T1 Fig S3", "open data gain, upper", pp["samples"]["open"]["ci95"][1], 0.48)
check("4.2 Table S3", "pooled gain over three samples", pp["pooled"], 0.07)
check("4.2 Table S3", "pooled gain, lower", pp["ci95"][0], -0.01)
check("4.2 Table S3", "pooled gain, upper", pp["ci95"][1], 0.15)
check("Table S3", "weight of the Understat data, percent", pp["weights_share"]["public"], 85, 0, 100)
check("T1 4.2", "Understat gain from its own file", pub["results_after_change"]["itt"]["diff"], 0.07)
check("T1 4.2 Fig S3", "Understat gain, p against the control sets", pub["results_after_change"]["itt"]["p_treated_greater"], 0.009, 3)
check("T1", "Understat, changes in the points row", pub["results_after_change"]["itt"]["n_treated"], 208, 0)
check("T1 4.2 Fig S3", "open data gain, p against the control sets", oe["analysis2"]["main"]["outcomes"]["d_ppg_5_10"]["p_treated_greater"], 0.038, 3)
check("T1 4.2", "open data gain from its own file", oe["analysis2"]["main"]["outcomes"]["d_ppg_5_10"]["diff"], 0.18)
itt = J("board_baseline")["itt"]
check("3.4 4.2 A Table 3", "changes timed at the departure", itt["n_treated"], 46, 0)
check("Table S3", "rise timed at the departure, changed coach", itt["d10"]["treated"], 0.36)
check("Table S3", "rise timed at the departure, kept coach", itt["d10"]["control_mean"], 0.49)
check("A", "controls changing coach within ten matches, percent", itt["control_changed_within10_share"], 23.5, 1, 100)
r7p = J("checks_coarse_summer_points_shares")["3_points_matching"]
check("Table S3", "earlier-season form, teams that changed coach", r7p["reproduction_pre5_only"]["treated_std_ppg_mean"], 0.92)
check("Table S3", "earlier-season form, matched teams that kept their coach", r7p["reproduction_pre5_only"]["control_std_ppg_mean"], 1.12)
check("Table S3", "matched also on season form, rise of the teams that kept their coach", r7p["with_season_ppg"]["control_mean"], 0.56)
check("Table S3", "matched also on season form, p", r7p["with_season_ppg"]["p_treated_greater"], 0.41)
evl = J("understat_early_vs_later")
check("4.2 Table S3", "Understat, new coaches with at least 20 matches", evl["main_test"]["n"], 102, 0)
check("4.2 Table S3", "Understat, early style against later points, Spearman", evl["main_test"]["rho"], 0.02)
check("4.2 Table S3", "Understat, early style against later points, p", evl["main_test"]["p_two_sided"], 0.88)
check("Table S3", "Understat, early style against later points, lower", evl["main_test"]["ci95"][0], -0.17)
check("Table S3", "Understat, early style against later points, upper", evl["main_test"]["ci95"][1], 0.20)
check("Table S3", "Understat, against teams in the same form, Spearman", evl["control_test"]["rho"], 0.06)
check("Table S3", "Understat, against teams in the same form, p", evl["control_test"]["p_two_sided"], 0.57)
check("B", "Understat, changes during a season", evl["sample"]["in_season_changes"], 261, 0)
sgp = J("style_gap_and_points")
check("Table S3", "style gap and early points, appointments", sgp["step1_main_test"]["n"], 121, 0)
check("Table S3", "style gap and early points, Spearman", sgp["step1_main_test"]["rho"], 0.18)
check("Table S3", "style gap and early points, p", sgp["step1_main_test"]["p_two_sided"], 0.049, 3)
check("Table S3", "style gap and early points, lower", sgp["step1_main_test"]["ci95"][0], 0.00)
check("Table S3", "style gap and early points, upper", sgp["step1_main_test"]["ci95"][1], 0.35)
check("Table S3", "style gap, against the predecessor's last five, Spearman", sgp["step2_no_expectation"]["rho"], 0.01)
check("Table S3", "style gap, against the predecessor's last five, p", sgp["step2_no_expectation"]["p_two_sided"], 0.87)
check("Table S3", "style gap, during a season, Spearman", sgp["step4_subsamples"]["midseason"]["rho"], 0.17)
check("Table S3", "style gap, during a season, p", sgp["step4_subsamples"]["midseason"]["p_two_sided"], 0.20)
check("Table S3", "style gap, at the start of a season, Spearman", sgp["step4_subsamples"]["season_start"]["rho"], 0.24)
check("Table S3", "style gap, at the start of a season, p", sgp["step4_subsamples"]["season_start"]["p_two_sided"], 0.063, 3)
check("Table S3", "style gap, smallest correlation detectable at power 0.8", sgp["step5_mde"]["r_mde"], 0.26)

# ------------------------------------------------------------ Section 4.3, the card
hb = J("halfway_by_match")["by_k"]
check("Abs T1 4.3", "share of the way after ten matches", hb["10"]["own"], 0.47)
check("T1 Table S4", "share after ten, lower", hb["10"]["own_ci95"][0], 0.36)
check("T1 Table S4", "share after ten, upper", hb["10"]["own_ci95"][1], 0.55)
check("Abs T1 4.3", "reassignments after ten, mean", hb["10"]["null_mean"], 0.29)
check("4.4 Table S4", "share of the way after three matches", hb["3"]["own"], 0.53)
check("4.4", "reassignments after three, mean", hb["3"]["null_mean"], 0.30)
check("4.4", "reassignments below the own record after three, percent", 1 - hb["3"]["share_at_or_above_own"], 98.9, 1, 100)
hn = J("halfway_noise")
check("A Table S4", "share of the way net of noise", hn["corrected"]["lam"], 0.46)
check("A Table S4", "net of noise, lower", hn["corrected"]["ci95"][0], 0.35)
check("A Table S4", "net of noise, upper", hn["corrected"]["ci95"][1], 0.55)
check("A", "noise share of the squared distance, percent", hn["noise_share_of_denominator"], 16, 0, 100)
check("A Table S4", "reassignments net of noise, mean", hn["derangements"]["corrected_mean"], 0.25)
check("A", "reassignments net of noise, highest", hn["derangements"]["corrected_max"], 0.41)
cb = get("early_read_and_card_baselines", "card_baselines/study_window")
# the 1,854 reassignments, recomputed from the seven cards
cards = [c for c in J("hiring_cards")["cards"] if c["predecessor"]]
A = np.array([[c["families"][f]["coach_prior"] for f in FAMILY_ORDER] for c in cards])
P = np.array([[c["families"][f]["predecessor"] for f in FAMILY_ORDER] for c in cards])
Y = np.array([[c["families"][f]["actual_first10"] for f in FAMILY_ORDER] for c in cards])
der = [q for q in itertools.permutations(range(7)) if all(q[i] != i for i in range(7))]
pl = np.array([np.abs(Y - 0.5 * A[list(q)] - 0.5 * P).mean() for q in der])
check("3.5 4.3", "reassignments, recomputed count", len(pl), 1854, 0)
check("T1 4.3", "card error, recomputed from the cards", np.abs(Y - 0.5 * A - 0.5 * P).mean(), 0.121, 3)
check("4.3", "reassignments at or below the card, recomputed", int(np.sum(pl <= np.abs(Y - 0.5 * A - 0.5 * P).mean())), 0, 0)
pw = J("checks_signflip_shares_thresholds")["1_pairwise"]
check("4.3", "card beats copying, appointments", pw["card_vs_copy"]["wins"], 5, 0)
check("T1 4.3", "card against copying, sign-flip p", pw["card_vs_copy"]["p_one_sided"], 0.031, 3)
check("4.3", "card beats shrinking, appointments", pw["card_vs_shrink"]["wins"], 4, 0)
check("T1 4.3", "card against shrinking, sign-flip p", pw["card_vs_shrink"]["p_one_sided"], 0.094, 3)
check("4.3", "card beats keeping, appointments", pw["card_vs_keep"]["wins"], 4, 0)
check("4.3", "card against keeping, sign-flip p", pw["card_vs_keep"]["p_one_sided"], 0.094, 3)
cr = get("card_candidate_ranking", "main")
check("A Table S3", "hired coach ahead of candidates, percent", 1 - cr["mean_percentile"], 77, 0, 100)
check("A Table S3", "ranking test, p", cr["p_one_sided"], 0.007, 3)
# n_candidates counts the hired coach too, since percentile = (rank - 1) / (n_candidates - 1)
assert all(abs(r["percentile"] - (r["rank"] - 1) / (r["n_candidates"] - 1)) < 1e-12 for r in cr["rows"])
ns = [r["n_candidates"] - 1 for r in cr["rows"]]
check("A Table S3", "fewest other coaches per appointment", min(ns), 15, 0)
check("A Table S3", "most other coaches per appointment", max(ns), 42, 0)
de = J("derangement_exclusion")
check("Table S3", "reassignments kept", de["n_kept"], 880, 0)
check("Table S3", "kept reassignments, highest share", de["lam"]["10"]["kept_max"], 0.41)
check("Table S3", "kept reassignments, lowest error", de["card"]["kept_min"], 0.140, 3)
check("Table S3", "also without same-club records, kept", get("checks_goalkeeper_threshold_pooled", "3_exclude_same_club/n_kept"), 685, 0)
er = get("heldout_card_units", "early_reading")
for k in ("3", "5", "10"):
    check("4.4", f"appointments above the 90th percentile after {k} (Bournemouth and Sevilla)", er["n_above_90"][k], 2, 0)
for k, x in J("checks_signflip_shares_thresholds")["3_mismatched_direction"].items():
    check("4.4", f"other coaches' cards, readings past the 90th percentile after {k}, about one in five", x["mismatched_share_above_90"], 0.2, 1)
check("4.4", "kept-coach teams passing at least once in three readings, percent", get("early_read_extras", "multi_look_summary/mean_any"), 18, 0, 100)
check("T1 5 7", "Tottenham percentile after seven matches", get("early_read_extras", "tottenham_7/pct_in_season"), 57, 0, 100)
check("Table S3", "Tottenham against the summer reference", get("early_read_extras", "tottenham_7/pct_summer"), 43, 0, 100)
cdir = {c["coach"]: c for c in J("early_read_and_card_baselines")["card_direction"]}
check("T1 5 7", "Forest percentile after four matches", cdir["Angelos Postecoglou"]["null_percentile"]["4"], 97, 0, 100)
check("T1", "West Ham percentile after two matches", cdir["Nuno Herlander Simões Espírito Santo"]["null_percentile"]["2"], 92, 0, 100)
check("T1", "Forest, matches read", cdir["Angelos Postecoglou"]["n_new"], 4, 0)
check("T1", "West Ham, matches read", cdir["Nuno Herlander Simões Espírito Santo"]["n_new"], 2, 0)
check("T1", "Tottenham, matches read", cdir["Thomas Frank"]["n_new"], 7, 0)
ho = get("heldout_2025_26", "primary/summary")
a3 = J("coach_term_and_pretrend")["analysis_3"]
check("Table S3", "band of 0.15, held-out family forecasts within it", a3["primary_within_0_15"]["n_within"], 3, 0)
check("Table S3", "band of 0.15, held-out family forecasts", a3["primary_within_0_15"]["n_cells"], 12, 0)
for k, v in [("equal", "0.312"), ("keep", "0.326"), ("imp", "0.352"), ("shrink", "0.337")]:
    chk("Table S3", f"2024/25 standardization, held out, {k}", a3["summary"]["mae"][k], v)
chk("Table S3", "2024/25 standardization, held out, fitted family weights", get("heldout_2025_26", "sens_z_prev_season/summary/mae/fitted"), "0.303")
chk("Table S3", "2024/25 standardization, directions called by the card", a3["summary"]["dir_card"], "6")
chk("Table S3", "2024/25 standardization, directions called by shrinking", a3["summary"]["dir_shrink"], "4")
check("T1", "Understat, card error", pub["hiring_card"]["mae"]["equal_blend"], 0.299, 3)
check("T1", "Understat, copying error", pub["hiring_card"]["mae"]["import_coach"], 0.389, 3)
check("T1", "Understat, shrinking error", pub["hiring_card"]["mae"]["shrink_half"], 0.301, 3)
check("Table S3", "four coarse measures, Understat card", pub["hiring_card"]["mae"]["equal_blend"], 0.299, 3)
check("Table S3", "four coarse measures, Understat shrinking", pub["hiring_card"]["mae"]["shrink_half"], 0.301, 3)
check("Abs 3.1", "Understat, appointments", pub["hiring_card"]["n_appointments"], 121, 0)
below("T1", "Understat, card against copying, p", get("squad_value_strength_public", "forecast/earlier_raw/tests/midpoint_vs_copy/p_one_sided"), 0.001)

# share of the way and coach term in the Understat match data (Table 1, Sections 4.3 and 4.4, Table S4)
usw = J("understat_share_of_way")
oot = J("understat_out_of_time")
ctu = J("coach_term_and_pretrend_understat")["analysis_1"]["understat"]
ctm = J("coach_term_and_pretrend")["analysis_1"]["main"]
check("T1 4.3 4.4", "Understat earlier, share after ten", usw["full"]["lambda"]["10"]["real"], 0.32)
check("T1", "Understat earlier, share after ten, lower", usw["full"]["lambda"]["10"]["coach_bootstrap_ci95"][0], 0.23)
check("T1", "Understat earlier, share after ten, upper", usw["full"]["lambda"]["10"]["coach_bootstrap_ci95"][1], 0.41)
check("T1", "Understat earlier, other coaches' last teams", usw["full"]["lambda"]["10"]["shuffle"]["mean"], 0.18)
zero("4.3", "Understat earlier, reassignments as high after ten", usw["full"]["lambda"]["10"]["shuffle"]["share_ge_real"])
check("Abs 3.1 4.3", "Understat later, appointments", oot["appointments"]["n_out_of_time"], 196, 0)
check("3.1", "Understat later, coaches", oot["appointments"]["n_coaches"], 142, 0)
check("4.4 B", "Understat later, appointments during a season", oot["appointments"]["n_midseason"], 111, 0)
check("B", "Understat later, appointments at the start of a season", oot["appointments"]["n_season_start"], 85, 0)
check("B", "Understat later, appointments dropped for missing matches", oot["appointments"]["n_dropped_for_gaps"], 21, 0)
check("T1 4.3 4.4", "Understat later, share after ten", oot["full"]["lambda_10"]["real"], 0.34)
check("T1", "Understat later, share after ten, lower", oot["full"]["lambda_10"]["ci95"][0], 0.26)
check("T1", "Understat later, share after ten, upper", oot["full"]["lambda_10"]["ci95"][1], 0.42)
check("T1", "Understat later, other coaches' last teams", oot["full"]["lambda_10"]["swap_mean"], 0.15)
zero("4.3", "Understat later, reassignments as high after ten", oot["full"]["lambda_10"]["share_ge_real"])
check("4.4", "Understat later, share after three", oot["full"]["lambda_3"]["real"], 0.34)
check("4.4", "Understat earlier, share after three", usw["full"]["lambda"]["3"]["real"], 0.27)
zero("4.4", "Understat later, reassignments as high after three", oot["full"]["lambda_3"]["share_ge_real"])
zero("4.4", "Understat earlier, reassignments as high after three", usw["full"]["lambda"]["3"]["shuffle"]["share_ge_real"])
above("4.4", "Understat earlier during a season, after three, share of reassignments as high (not below 2.5%)", usw["midseason"]["lambda"]["3"]["shuffle"]["share_ge_real"], 0.025)
below("4.4", "Understat earlier during a season, after five, share of reassignments as high", usw["midseason"]["lambda"]["5"]["shuffle"]["share_ge_real"], 0.025)
for k, excl in [("3", 0), ("5", 0), ("10", 1)]:
    x = usw["midseason"]["lambda"][k]
    check("4.4", f"Understat earlier during a season, after {k}, interval excludes the reassignment mean", float(x["coach_bootstrap_ci95"][0] > x["shuffle"]["mean"]), excl, 0)
for k in ("3", "5", "10"):
    x = oot["midseason"][f"lambda_{k}"]
    check("4.4", f"Understat later during a season, after {k}, interval excludes the reassignment mean", float(x["ci95"][0] > x["swap_mean"]), 1, 0)
    zero("4.4", f"Understat later during a season, after {k}, reassignments as high", x["share_ge_real"])
for nm, x in [("earlier", usw["full"]["lambda"]["3"]), ("later", oot["full"]["lambda_3"])]:
    lo_, mu_ = (x["coach_bootstrap_ci95"][0], x["shuffle"]["mean"]) if nm == "earlier" else (x["ci95"][0], x["swap_mean"])
    check("4.4", f"Understat {nm}, after three, interval excludes the reassignment mean", float(lo_ > mu_), 1, 0)
check("4.4", "main data, after three, interval still includes the reassignment mean", float(hb["3"]["own_ci95"][0] <= hb["3"]["null_mean"]), 1, 0)
check("4.4 B", "Understat earlier, appointments during a season", usw["midseason"]["n_appointments"], 59, 0)
check("B", "Understat earlier, appointments at the start of a season", usw["season_start"]["n_appointments"], 62, 0)
check("T1 4.3", "main data, coach term after ten", ctm["by_k"]["10"]["beta_coach"], 0.32)
check("T1", "main data, coach term, lower", ctm["by_k"]["10"]["intervals"]["appointment_bootstrap"]["beta_coach_ci95"][0], 0.11)
check("T1", "main data, coach term, upper", ctm["by_k"]["10"]["intervals"]["appointment_bootstrap"]["beta_coach_ci95"][1], 0.47)
check("T1 4.3", "Understat earlier, coach term after ten", ctu["full"]["by_k"]["10"]["beta_coach"], 0.22)
check("T1", "Understat earlier, coach term, lower", ctu["full"]["by_k"]["10"]["intervals"]["coach_bootstrap"]["beta_coach_ci95"][0], 0.12)
check("T1", "Understat earlier, coach term, upper", ctu["full"]["by_k"]["10"]["intervals"]["coach_bootstrap"]["beta_coach_ci95"][1], 0.31)
check("T1 4.3", "Understat later, coach term after ten", oot["full"]["coach_term_10"]["beta_coach"], 0.28)
check("T1", "Understat later, coach term, lower", oot["full"]["coach_term_10"]["ci95"][0], 0.20)
check("T1", "Understat later, coach term, upper", oot["full"]["coach_term_10"]["ci95"][1], 0.37)
zero("4.3", "main data, reassignments with a coach term as high", ctm["by_k"]["10"]["swap"]["share_ge_real"])
zero("4.3", "Understat earlier, reassignments with a coach term as high", ctu["full"]["by_k"]["10"]["swap"]["share_ge_real"])
zero("4.3", "Understat later, reassignments with a coach term as high", oot["full"]["coach_term_10"]["share_ge_real"])
ff = oot["frozen_forecast"]
check("3.5 6", "fitted weight on the coach's last team", ff["coefficients"]["b_c"], 0.22)
check("3.5", "fitted weight on the league average", ff["coefficients"]["b_m"], 0.17)
check("3.5", "fitted weight on the coach's last team, from the earlier appointments", get("two_term_forecast", "full_sample_coefficients/b_c"), 0.22)
chk("Abs T1 4.3 7 Table S3", "Understat later, card error", ff["mae"]["midpoint"], "0.291")
chk("Abs T1 4.3 7 Table S3", "Understat later, copying error", ff["mae"]["copy"], "0.368")
chk("T1 4.3 Table S3", "Understat later, card against copying, p", ff["tests"]["midpoint_vs_copy"]["p_one_sided"], "<0.001")
chk("T1 4.3 Table S3", "Understat later, shrinking error", ff["mae"]["shrink_half"], "0.312")
chk("T1 4.3 Table S3", "Understat later, card against shrinking, p", ff["tests"]["midpoint_vs_shrink_half"]["p_one_sided"], "0.005")
chk("Abs 4.3", "Understat later, card margin over shrinking", ff["tests"]["midpoint_vs_shrink_half"]["mean_diff"], "0.02")
chk("Table S3", "Understat later, margin interval, lower", ff["tests"]["midpoint_vs_shrink_half"]["ci95"][0], "0.006")
chk("Table S3", "Understat later, margin interval, upper", ff["tests"]["midpoint_vs_shrink_half"]["ci95"][1], "0.037")
chk("Table S3", "Understat later, keeping error", ff["mae"]["keep"], "0.314")
chk("Abs T1 4.3 Table S3", "Understat later, fitted forecast with the last team", ff["mae"]["two_term"], "0.287")
chk("Abs T1 4.3 Table S3", "Understat later, fitted forecast without it", ff["mae"]["regression_only"], "0.302")
chk("T1 4.3 Table S3", "Understat later, fitted forecast p", ff["tests"]["two_term_vs_regression_only"]["p_one_sided"], "<0.001")
chk("Table S3", "Understat later, fitted forecast margin, lower", ff["tests"]["two_term_vs_regression_only"]["ci95"][0], "0.008")
chk("Table S3", "Understat later, fitted forecast margin, upper", ff["tests"]["two_term_vs_regression_only"]["ci95"][1], "0.022")
chk("4.3", "Understat later, fitted forecast against shrinking, p", ff["tests"]["two_term_vs_shrink_half"]["p_one_sided"], "<0.001")
oos = J("understat_out_of_time_sensitivity")
sp_ = oos["size_and_periods"]["midpoint_vs_shrink_half"]
chk("T1", "Understat earlier, card against shrinking, p", sp_["earlier_121"]["p_one_sided"], "0.45")
chk("Table S3", "margin over shrinking, later", sp_["later_196"]["mean_diff"], "0.021")
chk("Table S3", "margin over shrinking, later, closer in percent", sp_["later_196"]["share_better"], "58", 100)
chk("Table S3", "margin over shrinking, earlier", sp_["earlier_121"]["mean_diff"], "0.001")
chk("Table S3", "margin, later minus earlier", sp_["later_minus_earlier"]["diff"], "0.020")
chk("Table S3", "margin, later minus earlier, lower", sp_["later_minus_earlier"]["ci95"][0], "-0.001")
chk("Table S3", "margin, later minus earlier, upper", sp_["later_minus_earlier"]["ci95"][1], "0.041")
chk("Table S3", "margin, later minus earlier, resamples at or below 0, percent", sp_["later_minus_earlier"]["share_le_0"], "3.3", 100)
chk("Table S3", "margin over all 317 appointments, number", sp_["pooled_317"]["n"], "317")
chk("Table S3", "margin over all 317 appointments", sp_["pooled_317"]["mean_diff"], "0.014")
chk("Table S3", "margin over all 317 appointments, p", sp_["pooled_317"]["p_one_sided"], "0.013")
chk("Table S3", "margin over all 317 appointments, lower", sp_["pooled_317"]["ci95"][0], "0.002")
chk("Table S3", "margin over all 317 appointments, upper", sp_["pooled_317"]["ci95"][1], "0.026")
st_ = oos["standardization"]
chk("Table S3", "scored matches standardized by the previous season, margin", st_["y_prev"]["midpoint_vs_shrink_half"]["mean_diff"], "0.018")
chk("Table S3", "scored matches standardized by the previous season, p", st_["y_prev"]["midpoint_vs_shrink_half"]["p_one_sided"], "0.014")
chk("Table S3", "scored matches standardized by the previous season, lower", st_["y_prev"]["midpoint_vs_shrink_half"]["ci95"][0], "0.003")
chk("Table S3", "scored matches standardized by the previous season, upper", st_["y_prev"]["midpoint_vs_shrink_half"]["ci95"][1], "0.033")
chk("T1 Table S3", "every match standardized by the previous season, margin", st_["all_prev"]["midpoint_vs_shrink_half"]["mean_diff"], "0.013")
chk("T1 Table S3", "every match standardized by the previous season, p", st_["all_prev"]["midpoint_vs_shrink_half"]["p_one_sided"], "0.059")
chk("Table S3", "every match standardized by the previous season, lower", st_["all_prev"]["midpoint_vs_shrink_half"]["ci95"][0], "-0.002")
chk("Table S3", "every match standardized by the previous season, upper", st_["all_prev"]["midpoint_vs_shrink_half"]["ci95"][1], "0.028")
chk("Table S3", "fitted forecast margin, scored matches standardized by the previous season", st_["y_prev"]["two_term_vs_regression_only"]["mean_diff"], "0.013")
chk("Table S3", "fitted forecast margin, every match standardized by the previous season", st_["all_prev"]["two_term_vs_regression_only"]["mean_diff"], "0.012")
atmost("4.3 Table S3", "fitted forecast under previous-season standardization, largest p", max(st_[k]["two_term_vs_regression_only"]["p_one_sided"] for k in ("y_prev", "all_prev")), 0.001)
ex_ = oos["exclusion_rules"]
for k, n, m in [("none", "217", "0.022"), ("literal", "192", "0.025"), ("strict", "187", "0.024")]:
    chk("Table S3", f"exclusion rule {k}, appointments", ex_[k]["n"], n)
    chk("Table S3", f"exclusion rule {k}, margin over shrinking", ex_[k]["midpoint_vs_shrink_half"]["mean_diff"], m)
atmost("Table S3", "exclusion rules, largest p", max(ex_[k]["midpoint_vs_shrink_half"]["p_one_sided"] for k in ("none", "literal", "strict")), 0.004)
ov = J("understat_out_of_time_overlap")
sa = ov["sample_a_without_main_leagues_and_seasons"]
chk("3.1", "Understat later, appointments in the leagues and seasons of the main data", ov["overlap"]["n_in_main_leagues_and_seasons"], "44")
chk("3.1", "Understat later, of them the seven appointments", ov["overlap"]["n_seven_in_196"], "7")
chk("3.1", "Understat later, of them held-out appointments", ov["overlap"]["n_three_in_196"], "2")
for printed, got, lab in [("152", sa["n"], "appointments"), ("0.35", sa["lambda_10"]["real"], "share after ten"), ("0.26", sa["lambda_10"]["ci95"][0], "share, lower"),
                          ("0.44", sa["lambda_10"]["ci95"][1], "share, upper"), ("0.36", sa["lambda_3"]["real"], "share after three"),
                          ("0.30", sa["coach_term_10"]["beta_coach"], "coach term"), ("0.20", sa["coach_term_10"]["ci95"][0], "coach term, lower"),
                          ("0.40", sa["coach_term_10"]["ci95"][1], "coach term, upper"), ("0.295", sa["mae"]["midpoint"], "card"),
                          ("0.320", sa["mae"]["shrink_half"], "shrinking"), ("0.373", sa["mae"]["copy"], "copying"),
                          ("0.004", sa["tests"]["midpoint_vs_shrink_half"]["p_one_sided"], "card against shrinking, p")]:
    chk("B Table S3", f"without the 44 overlapping appointments, {lab}", got, printed)
chk("Table S3", "without the 44 overlapping appointments, other coaches' last teams", sa["lambda_10"]["swap_mean"], "0.15")
cov = oot["coverage"]
chk("B", "Understat later, league-seasons archived", sum(1 for k in cov if int(k.rsplit("_", 1)[1]) >= 2019), "42")
chk("B", "Understat later, league-seasons used", sum(1 for k, v in cov.items() if int(k.rsplit("_", 1)[1]) >= 2019 and v.get("used")), "37")
chk("B", "Understat later, field check, team-matches", oot["field_check"]["n_matched"], "760")
check("B", "Understat later, field check, agreement of the four measures", min(oot["field_check"]["agreement"].values()), 1, 0)
chk("B", "Understat later, matches set aside by the score check", oot["merge"]["n_unmerged"] / 2, "4")
h3 = {h["coach"]: h for h in oot["heldout_three"]}
for k, printed in [("3", "1.16"), ("5", "0.21"), ("10", "0.86")]:
    chk("B", f"Frank's Tottenham on four coarse measures, share after {k}", h3["Thomas Frank"]["readings"][k]["share_of_way"], printed)
tt = J("two_term_forecast")
lo1 = tt["leave_one_league_out"]
for printed, got, lab in [("0.292", lo1["mae"]["two_term"], "with the last team"), ("0.295", lo1["mae"]["regression_only"], "without it"),
                          ("0.24", lo1["tests"]["two_term_vs_regression_only"]["p_one_sided"], "p")]:
    chk("4.3 Table S3", f"one league left out, fitted forecast {lab}", got, printed)
chk("Table S3", "one league left out, interval of the difference, lower", lo1["tests"]["two_term_vs_regression_only"]["ci95"][0], "-0.006")
chk("Table S3", "one league left out, interval of the difference, upper", lo1["tests"]["two_term_vs_regression_only"]["ci95"][1], "0.012")
chk("Table S3", "one league left out, card", lo1["mae"]["midpoint"], "0.299")
chk("Table S3", "one league left out, shrinking", lo1["mae"]["shrink_half"], "0.301")
chk("Table S3", "one league left out, keeping", lo1["mae"]["keep"], "0.312")
chk("Table S3", "one league left out, reassigned last teams, mean", tt["placebo_reassigned_last_teams"]["mean"], "0.296")
chk("Table S3", "one league left out, reassignments as good, percent", tt["placebo_reassigned_last_teams"]["share_le_real"], "0.45", 100)
chk("Table S3", "one league left out, reassignments", tt["placebo_reassigned_last_teams"]["n"], "2000")
tm7 = tt["transfer_to_main_data"]["seven_appointments"]
chk("4.3", "fitted forecast on the main data, error", tm7["mae"]["two_term"], "0.136")
chk("4.3", "fitted forecast on the main data, card", tm7["mae"]["midpoint"], "0.121")
chk("4.3", "fitted forecast on the main data, shrinking", tm7["mae"]["shrink_half"], "0.157")
chk("4.3", "fitted forecast on the main data, appointments below shrinking", tm7["two_term_vs_shrink_half"]["wins"], "5")
chk("4.3", "fitted forecast on the main data, p", tm7["two_term_vs_shrink_half"]["p_one_sided_exact"], "0.078")
th3 = tt["transfer_to_main_data"]["heldout_three"]
chk("4.3", "fitted forecast on the held-out appointments", th3["mae"]["two_term"], "0.263")
chk("4.3 Table C1", "held out, card", th3["mae"]["midpoint"], "0.229")
chk("4.3 Table C1", "held out, shrinking", th3["mae"]["shrink_half"], "0.294")

# timing of the move before and after the appointment (Section 4.4, Appendix A, Table S3)
c2m = J("coach_term_and_pretrend")["analysis_2"]["main"]
c2u = J("coach_term_and_pretrend_understat")["analysis_2"]["understat"]
ptl = J("pretrend_later_understat")
chk("A", "test before the appointment, main data, appointments kept", c2m["n_appointments"], "7")
chk("Table S3", "before the appointment, main data, share over the last ten", c2m["lambda_pre_10"]["real"], "0.32")
chk("Table S3", "before the appointment, main data, central 95% lower", c2m["lambda_pre_10"]["swap"]["p2_5"], "0.16")
chk("Table S3", "before the appointment, main data, central 95% upper", c2m["lambda_pre_10"]["swap"]["p97_5"], "0.38")
chk("Table S3", "before the appointment, main data, reassignment mean", c2m["lambda_pre_10"]["swap"]["mean"], "0.28")
chk("Table S3", "before the appointment, main data, last three", c2m["lambda_pre_3"]["real"], "0.27")
chk("Table S3", "before the appointment, main data, last five", c2m["lambda_pre_5"]["real"], "0.29")
for m in ("3", "5", "10"):
    x = c2m[f"lambda_pre_{m}"]
    check("4.4 Table S3", f"before the appointment, main data, last {m} inside the central 95%", float(x["swap"]["p2_5"] <= x["real"] <= x["swap"]["p97_5"]), 1, 0)
chk("Table S3", "after the appointment, main data, share", c2m["lambda_post"]["real"], "0.55")
chk("Table S3", "after the appointment, main data, reassignment mean", c2m["lambda_post"]["swap"]["mean"], "0.40")
chk("Table S3", "after minus before, main data", c2m["post_minus_pre_10"]["real"], "0.22")
chk("Table S3", "after minus before, main data, lower", c2m["post_minus_pre_10"]["ci95"][0], "0.02")
chk("Table S3", "after minus before, main data, upper", c2m["post_minus_pre_10"]["ci95"][1], "0.41")
for src, nm, w in [(c2u, "earlier", "A Table S3"), (ptl["earlier_121"], "earlier, recomputed in the later-set script", "A")]:
    chk(w, f"test before the appointment, Understat {nm}, appointments kept", src["n_appointments"], "104")
chk("4.4 Table S3", "before the appointment, Understat earlier, share", c2u["lambda_pre_10"]["real"], "0.21")
chk("Table S3", "before the appointment, Understat earlier, share, three decimals", c2u["lambda_pre_10"]["real"], "0.215")
chk("Table S3", "before the appointment, Understat earlier, central 95% lower", c2u["lambda_pre_10"]["swap"]["p2_5"], "0.128")
chk("Table S3", "before the appointment, Understat earlier, central 95% upper", c2u["lambda_pre_10"]["swap"]["p97_5"], "0.207")
chk("4.4 Table S3", "before the appointment, Understat earlier, reassignment mean", c2u["lambda_pre_10"]["swap"]["mean"], "0.17")
chk("Table S3", "before the appointment, Understat earlier, reassignment mean, three decimals", c2u["lambda_pre_10"]["swap"]["mean"], "0.166")
chk("Table S3", "before the appointment, Understat earlier, reassignments as high, percent", c2u["lambda_pre_10"]["swap"]["share_ge_real"], "1.1", 100)
chk("Table S3", "after the appointment, Understat earlier, share", c2u["lambda_post"]["real"], "0.34")
chk("Table S3", "after the appointment, Understat earlier, reassignment mean", c2u["lambda_post"]["swap"]["mean"], "0.20")
chk("Table S3", "after minus before, Understat earlier", c2u["post_minus_pre_10"]["real"], "0.13")
chk("Table S3", "after minus before, Understat earlier, lower", c2u["post_minus_pre_10"]["ci95"][0], "0.03")
chk("Table S3", "after minus before, Understat earlier, upper", c2u["post_minus_pre_10"]["ci95"][1], "0.24")
chk("Table S3", "before the appointment, Understat earlier, last three", c2u["lambda_pre_3"]["real"], "0.19")
chk("Table S3", "before the appointment, Understat earlier, last five", c2u["lambda_pre_5"]["real"], "0.14")
for m in ("3", "5"):
    x = c2u[f"lambda_pre_{m}"]
    check("4.4 Table S3", f"before the appointment, Understat earlier, last {m} inside the central 95%", float(x["swap"]["p2_5"] <= x["real"] <= x["swap"]["p97_5"]), 1, 0)
pl_ = ptl["later_196"]
chk("A Table S3", "test before the appointment, Understat later, appointments kept", pl_["n_appointments"], "175")
chk("4.4", "before the appointment, Understat later, share", pl_["lambda_pre_10"]["real"], "0.24")
chk("Table S3", "before the appointment, Understat later, share, three decimals", pl_["lambda_pre_10"]["real"], "0.236")
zero("Table S3", "before the appointment, Understat later, reassignments as high", pl_["lambda_pre_10"]["swap"]["share_ge_real"])
chk("Table S3", "before the appointment, Understat later, central 95% lower", pl_["lambda_pre_10"]["swap"]["p2_5"], "0.115")
chk("Table S3", "before the appointment, Understat later, central 95% upper", pl_["lambda_pre_10"]["swap"]["p97_5"], "0.184")
chk("4.4", "before the appointment, Understat later, reassignment mean", pl_["lambda_pre_10"]["swap"]["mean"], "0.15")
chk("Table S3", "before the appointment, Understat later, reassignment mean, three decimals", pl_["lambda_pre_10"]["swap"]["mean"], "0.148")
chk("Table S3", "after the appointment, Understat later, share", pl_["lambda_post"]["real"], "0.37")
chk("Table S3", "after the appointment, Understat later, reassignment mean", pl_["lambda_post"]["swap"]["mean"], "0.17")
chk("Table S3", "after minus before, Understat later", pl_["post_minus_pre_10"]["real"], "0.13")
chk("Table S3", "after minus before, Understat later, lower", pl_["post_minus_pre_10"]["ci95"][0], "0.05")
chk("Table S3", "after minus before, Understat later, upper", pl_["post_minus_pre_10"]["ci95"][1], "0.22")
chk("Table S3", "before the appointment, Understat later, last three", pl_["lambda_pre_3"]["real"], "0.27")
chk("Table S3", "before the appointment, Understat later, last five", pl_["lambda_pre_5"]["real"], "0.27")
for m in ("3", "5"):
    below("Table S3", f"before the appointment, Understat later, last {m}, share of reassignments as high", pl_[f"lambda_pre_{m}"]["swap"]["share_ge_real"], 0.005)

# ------------------------------------------------------------ Table S4, share of the way and coach term by matches played
S4 = {
    ("main", "share"): ["0.66 (0.22 to 1.13); 0.56, 32%", "0.53 (0.23 to 0.72); 0.30, 1.1%", "0.45 (0.26 to 0.60); 0.29, 0.32%", "0.47 (0.36 to 0.55); 0.29, none"],
    ("main", "coach"): ["0.32 (−0.18 to 1.01); 0.12, 31%", "0.52 (0.17 to 0.86); 0.06, 0.11%", "0.35 (0.06 to 0.61); 0.03, 0.054%", "0.32 (0.11 to 0.47); −0.03, none"],
    ("full", "share"): ["0.28 (0.04 to 0.49); 0.14, 0.69%", "0.27 (0.16 to 0.39); 0.15, none", "0.31 (0.21 to 0.41); 0.17, none", "0.32 (0.23 to 0.41); 0.18, none"],
    ("full", "coach"): ["0.23 (−0.02 to 0.48); 0.00, 3.5%", "0.20 (0.05 to 0.34); 0.00, 0.12%", "0.22 (0.11 to 0.34); 0.00, none", "0.22 (0.12 to 0.31); 0.00, none"],
    ("midseason", "share"): ["0.44 (0.25 to 0.62); 0.40, 31%", "0.37 (0.22 to 0.50); 0.29, 5.5%", "0.36 (0.23 to 0.49); 0.26, 0.74%", "0.37 (0.26 to 0.50); 0.26, 0.17%"],
    ("midseason", "coach"): [None, "0.20 (−0.01 to 0.41); 0.05, 5.9%", "0.26 (0.06 to 0.46); 0.06, 0.77%", "0.26 (0.12 to 0.43); 0.03, 0.15%"],
    ("season_start", "share"): ["0.14 (−0.31 to 0.50); 0.01, 4.4%", "0.19 (0.03 to 0.36); 0.09, 0.55%", "0.27 (0.11 to 0.42); 0.15, 0.06%", "0.26 (0.13 to 0.39); 0.15, 0.03%"],
    ("season_start", "coach"): [None, "0.15 (−0.04 to 0.37); 0.01, 3.6%", "0.18 (0.03 to 0.34); 0.01, 1.1%", "0.16 (0.03 to 0.29); 0.01, 0.47%"],
    ("later_full", "share"): ["0.27 (0.12 to 0.42); 0.08, 0.01%", "0.34 (0.23 to 0.44); 0.11, none", "0.33 (0.25 to 0.42); 0.15, none", "0.34 (0.26 to 0.42); 0.15, none"],
    ("later_full", "coach"): [None, "0.34 (0.22 to 0.46); 0.00, none", None, "0.28 (0.20 to 0.37); 0.00, none"],
    ("later_midseason", "share"): ["0.35 (0.15 to 0.57); 0.18, 0.46%", "0.35 (0.21 to 0.49); 0.14, none", "0.33 (0.23 to 0.44); 0.15, none", "0.36 (0.27 to 0.47); 0.17, none"],
    ("later_season_start", "share"): ["0.14 (−0.09 to 0.37); −0.05, 0.16%", "0.31 (0.16 to 0.45); 0.09, none", "0.33 (0.19 to 0.47); 0.14, none", "0.31 (0.18 to 0.43); 0.13, none"],
}
for (smp, q), cells in S4.items():
    for k, cell in zip(("1", "3", "5", "10"), cells):
        if cell is None: continue
        lab = f"{smp}, {'share of the way' if q == 'share' else 'coach term'}, after {k}"
        if smp == "main" and q == "share":
            x = hb[k]; s4cell("Table S4", lab, cell, x["own"], x["own_ci95"], x["null_mean"], x["share_at_or_above_own"])
        elif smp == "main":
            x = ctm["by_k"][k]; s4cell("Table S4", lab, cell, x["beta_coach"], x["intervals"]["appointment_bootstrap"]["beta_coach_ci95"], x["swap"]["mean"], x["swap"]["share_ge_real"])
        elif smp.startswith("later"):
            part = smp.split("_", 1)[1]; x = oot[part][f"lambda_{k}" if q == "share" else f"coach_term_{k}"]
            s4cell("Table S4", lab, cell, x["real"] if q == "share" else x["beta_coach"], x["ci95"], x["swap_mean"], x["share_ge_real"])
        elif q == "share":
            x = usw[smp]["lambda"][k]; s4cell("Table S4", lab, cell, x["real"], x["coach_bootstrap_ci95"], x["shuffle"]["mean"], x["shuffle"]["share_ge_real"])
        else:
            x = ctu[smp]["by_k"][k]; s4cell("Table S4", lab, cell, x["beta_coach"], x["intervals"]["coach_bootstrap"]["beta_coach_ci95"], x["swap"]["mean"], x["swap"]["share_ge_real"])
check("Table S4", "main data, move toward the league average after ten", ctm["by_k"]["10"]["beta_mean"], 0.29)
check("Table S4", "Understat earlier, move toward the league average after ten", ctu["full"]["by_k"]["10"]["beta_mean"], 0.17)
check("Table S4", "Understat later, move toward the league average after ten", oot["full"]["coach_term_10"]["beta_mean"], 0.11)
check("Table S4", "Understat later, coach term at the start of a season", oot["season_start"]["coach_term_10"]["beta_coach"], 0.26)
check("Table S4", "Understat later, coach term at the start of a season, lower", oot["season_start"]["coach_term_10"]["ci95"][0], 0.12)
check("Table S4", "Understat later, coach term at the start of a season, upper", oot["season_start"]["coach_term_10"]["ci95"][1], 0.39)
check("Table S4", "main data, coach term, six hiring clubs resampled, lower", ctm["by_k"]["10"]["intervals"]["hiring_club_bootstrap"]["beta_coach_ci95"][0], 0.10)
check("Table S4", "main data, coach term, six hiring clubs resampled, upper", ctm["by_k"]["10"]["intervals"]["hiring_club_bootstrap"]["beta_coach_ci95"][1], 0.51)
check("Table S4", "Understat earlier, share, appointments resampled, lower", usw["full"]["lambda"]["10"]["appointment_bootstrap_ci95"][0], 0.24)
check("Table S4", "Understat earlier, share, appointments resampled, upper", usw["full"]["lambda"]["10"]["appointment_bootstrap_ci95"][1], 0.39)
uc = usw["full"]["corrected_k10"]
check("Table S4", "Understat earlier, share net of noise", uc["real"], 0.24)
check("Table S4", "Understat earlier, share net of noise, lower", uc["coach_bootstrap_ci95"][0], 0.14)
check("Table S4", "Understat earlier, share net of noise, upper", uc["coach_bootstrap_ci95"][1], 0.35)
check("Table S4", "Understat earlier, reassignments net of noise, mean", uc["shuffle"]["mean"], 0.11)
for src, ci, vals in [(ctm["corrected_k10"], "appointment_bootstrap", (0.38, 0.14, 0.55, -0.04)), (ctu["full"]["corrected_k10"], "coach_bootstrap", (0.20, 0.08, 0.32, 0.00))]:
    check("Table S4", f"coach term net of noise ({ci})", src["beta_coach"], vals[0])
    check("Table S4", f"coach term net of noise ({ci}), lower", src["intervals"][ci]["beta_coach_ci95"][0], vals[1])
    check("Table S4", f"coach term net of noise ({ci}), upper", src["intervals"][ci]["beta_coach_ci95"][1], vals[2])
    check("Table S4", f"coach term net of noise ({ci}), reassignment mean", src["swap"]["mean"], vals[3])
for smp, vals in [("season_start", (0.13, -0.03, 0.29)), ("midseason", (0.30, 0.13, 0.50))]:
    src = ctu[smp]["corrected_k10"]
    check("Table S4", f"Understat earlier {smp}, coach term net of noise", src["beta_coach"], vals[0])
    check("Table S4", f"Understat earlier {smp}, coach term net of noise, lower", src["intervals"]["coach_bootstrap"]["beta_coach_ci95"][0], vals[1])
    check("Table S4", f"Understat earlier {smp}, coach term net of noise, upper", src["intervals"]["coach_bootstrap"]["beta_coach_ci95"][1], vals[2])
check("Table S4", "Understat earlier at the start of a season, net of noise, reassignments as high, percent", ctu["season_start"]["corrected_k10"]["swap"]["share_ge_real"], 2.8, 1, 100)

# ------------------------------------------------------------ Table S3, other rows from the shipped files
rc = J("repeat_clubs")
lp = rc["loco_portability"]
check("Table S3", "each club left out, lowest ratio", min(v["ratio"] for v in lp.values()), 0.75)
check("Table S3", "each club left out, highest ratio", max(v["ratio"] for v in lp.values()), 0.81)
below("Table S3", "each club left out, largest p", max(v["p_l1"] for v in lp.values()), 0.012)
check("Table S3", "without West Ham's three pairs, same coach", lp["West Ham United"]["obs_l1"], 0.305, 3)
check("Table S3", "without West Ham's three pairs, coach swapped", lp["West Ham United"]["null_l1"], 0.399, 3)
check("Table S3", "without West Ham's three pairs, p", lp["West Ham United"]["p_l1"], 0.008, 3)
below("Table S3", "each club left out, restricting and pressing, largest p", max(v["families"][f]["p_one_sided"] for v in lp.values() for f in ("OUT", "CONCEDED")), 0.02)
check("Table S3", "each club left out, build-up above 0.05 (clubs)", sum(v["families"]["POSS"]["p_one_sided"] > 0.05 for v in lp.values()), 9, 0)
check("Table S3", "each club left out, clubs", len(lp), 12, 0)
check("Table S3", "coach pairs resampled, ratio", cb_["ratio"]["point"], 0.78)
check("A Table S3", "coach pairs resampled, lower", cb_["ratio"]["by_pair"]["ci95"][0], 0.70)
check("A Table S3", "coach pairs resampled, upper", cb_["ratio"]["by_pair"]["ci95"][1], 0.87)
check("A", "clubs of the nine pairs", cb_["ratio"]["two_way_by_club"]["n_clubs"], 12, 0)
la = rc["loco_appointments"]
check("Table S3", "each club left out, lowest share", min(v["lam"] for v in la.values()), 0.43)
check("Table S3", "each club left out, highest share", max(v["lam"] for v in la.values()), 0.55)
check("Table S3", "each club left out, lowest card error", min(v["card_error"] for v in la.values()), 0.11)
check("Table S3", "each club left out, highest card error", max(v["card_error"] for v in la.values()), 0.13)
check("Table S3", "each club left out, own last teams first everywhere", float(rc["loco_appointments_summary"]["own_first_on_lam_everywhere"] and rc["loco_appointments_summary"]["own_first_on_card_error_everywhere"]), 1, 0)
check("Table S3", "clubs resampled, share", cb_["lam"]["point"], 0.47)
check("Table S3", "clubs resampled, share, lower", cb_["lam"]["two_way_by_club"]["ci95"][0], 0.32)
check("Table S3", "clubs resampled, share, upper", cb_["lam"]["two_way_by_club"]["ci95"][1], 0.63)
gs = J("gk_sign_sensitivity")["results"]
ga = gs["A_flip_gk_distance"]
chk("Table S3", "goalkeeper pass length reversed, card error", ga["study_window"]["mae"]["card"], "0.118")
check("Table S3", "goalkeeper pass length reversed, reassignments as small", ga["study_window"]["derangements"]["n_at_or_below_own"], 0, 0)
chk("Table S3", "goalkeeper pass length reversed, held out card error", ga["held_out"]["primary"]["summary"]["mae"]["equal"], "0.254")
check("Table S3", "goalkeeper pass length reversed, card lowest of the four, study window", float(ga["study_window"]["mae"]["card"] < min(ga["study_window"]["mae"][k] for k in ("keep", "copy", "shrink"))), 1, 0)
check("Table S3", "goalkeeper pass length reversed, card lowest of the four, held out", float(ga["held_out"]["primary"]["summary"]["mae"]["equal"] < min(ga["held_out"]["primary"]["summary"]["mae"][k] for k in ("keep", "imp", "shrink"))), 1, 0)
chk("Table S3", "goalkeeper pass length reversed, against keeping, p", ga["study_window"]["pairwise"]["card_vs_keep"]["p_one_sided"], "0.070")
chk("Table S3", "goalkeeper pass length reversed, against copying, p", ga["study_window"]["pairwise"]["card_vs_copy"]["p_one_sided"], "0.016")
chk("Table S3", "goalkeeper pass length reversed, against shrinking, p", ga["study_window"]["pairwise"]["card_vs_shrink"]["p_one_sided"], "0.148")
chk("Table S3", "goalkeeper pass length reversed, directions called, study window", ga["study_window"]["direction_card"], "25")
chk("Table S3", "goalkeeper pass length reversed, directions called, held out", ga["held_out"]["primary"]["summary"]["dir_blend"], "7")
fcard = ga["held_out"]["primary"]["cards"]["Thomas Frank"]
chk("Table S3", "goalkeeper pass length reversed, Frank's first seven, build-up change", fcard["actual"]["POSS"] - fcard["predecessor"]["POSS"], "-0.14")
gc, gb = gs["C_buildup_without_gk"], gs["B_gk_both_with_family"]
chk("Table S3", "goalkeeper measures dropped from build-up, card", gc["study_window"]["mae"]["card"], "0.117")
chk("Table S3", "goalkeeper measures dropped from build-up, shrinking", gc["study_window"]["mae"]["shrink"], "0.150")
chk("Table S3", "goalkeeper measures aligned, card", gb["study_window"]["mae"]["card"], "0.127")
chk("Table S3", "goalkeeper measures aligned, shrinking", gb["study_window"]["mae"]["shrink"], "0.137")
check("Table S3", "goalkeeper measures aligned, card still lowest overall", float(gb["study_window"]["mae"]["card"] < min(gb["study_window"]["mae"][k] for k in ("keep", "copy", "shrink"))), 1, 0)
chk("Table S3", "goalkeeper measures aligned, build-up card", gb["study_window"]["mae_by_family"]["POSS"]["card"], "0.145")
chk("Table S3", "goalkeeper measures aligned, build-up shrinking", gb["study_window"]["mae_by_family"]["POSS"]["shrink"], "0.078")
chk("Table S3", "goalkeeper measures aligned, against shrinking, p", gb["study_window"]["pairwise"]["card_vs_shrink"]["p_one_sided"], "0.422")

# ------------------------------------------------------------ Table 2 and Section 5, Tottenham's vacancy
tot = J("tottenham_candidates")
F4 = ["CONCEDED", "OUT", "POSS", "PROG"]
SC = {"CONCEDED": 1, "OUT": 100, "POSS": 1, "PROG": 1}
cand = {c["coach"]: c for c in tot["candidates"]}
T2_units = {"Tottenham under Postecoglou": (tot["club_now"]["units"], ("365", "25.4", "568", "4.6")),
            "Emery": (cand["Unai Emery"]["units_card"], ("389", "22.9", "521", "4.0")), "Iraola": (cand["Andoni Iraola"]["units_card"], ("404", "25.2", "498", "4.0")),
            "Frank": (cand["Thomas Frank"]["units_card"], ("417", "22.2", "497", "3.9")), "Hürzeler": (cand["Fabian Hürzeler"]["units_card"], ("390", "27.0", "536", "4.4")),
            "Nuno": (cand["Nuno Espírito Santo"]["units_card"], ("435", "22.3", "478", "3.6")), "Frank's first seven, observed": (tot["frank_first7"]["units"], ("357", "27.0", "504", "3.9"))}
for col, (u, vals) in T2_units.items():
    for f, v in zip(F4, vals):
        chk("Table 2 5", f"{col}, {f} measure per match", u[f], v, SC[f])
fam_frank7 = {f: tot["frank_first7"]["family"][f] - tot["club_now"]["family"][f] for f in F4}
T2_change = {"Emery": (cand["Unai Emery"]["family_change"], ("−0.18", "−0.20", "−0.17", "−0.11")),
             "Iraola": (cand["Andoni Iraola"]["family_change"], ("−0.13", "+0.13", "−0.16", "−0.04")),
             "Frank": (cand["Thomas Frank"]["family_change"], ("−0.35", "−0.14", "−0.27", "−0.03")),
             "Hürzeler": (cand["Fabian Hürzeler"]["family_change"], ("−0.08", "+0.22", "−0.08", "−0.07")),
             "Nuno": (cand["Nuno Espírito Santo"]["family_change"], ("−0.45", "−0.25", "−0.29", "−0.12")),
             "Frank's first seven, observed": (fam_frank7, ("+0.04", "+0.06", "−0.19", "+0.19"))}
for col, (u, vals) in T2_change.items():
    for f, v in zip(F4, vals):
        chk("Table 2", f"{col}, change in the {f} family", u[f], v)
chk("Table 2", "Tottenham under Postecoglou, matches", tot["club_now"]["n"], "76")
sel = [c for c in tot["candidates"] if c["selected"]]
chk("Table 2 5", "candidates selected", len(sel), "5")
chk("Table 2", "candidates' spells, fewest matches", min(c["n"] for c in sel), "38")
chk("Table 2", "candidates' spells, most matches", max(c["n"] for c in sel), "114")
for coach, pos in [("Unai Emery", "6"), ("Andoni Iraola", "9"), ("Thomas Frank", "10"), ("Fabian Hürzeler", "8"), ("Nuno Espírito Santo", "7")]:
    chk("Table 2", f"{coach}, league position in 2024/25", cand[coach]["pos"], pos)
chk("Table 2", "spells of at least ten matches", tot["n_spells_ge10"], "102")
chk("Table 2", "half-width of the band", tot["rule"]["band"], "0.15")
chk("5", "Tottenham's early reading after seven matches, percentile", tot["frank_first7"]["null_percentile"], "57", 100)
# the same Tottenham column and Nuno card, as stored for the Forest appointment of 2025/26
fo = get("heldout_card_units", "cards/Angelos Postecoglou/rows")
for fam_, sc, nd, last_team, card in [("CONCEDED", 1, 0, 365, 435), ("OUT", 100, 1, 25.4, 22.3), ("POSS", 1, 0, 568, 478), ("PROG", 1, 1, 4.6, 3.6)]:
    check("Table 2", f"{fam_}, Tottenham under Postecoglou column, from the Forest card", fo[fam_]["coach_last_team"], last_team, nd, sc)
    check("Table 2", f"{fam_}, Nuno column, from the Forest card", fo[fam_]["card"], card, nd, sc)
hb_ = J("heldout_baseline")
check("5", "Forest, points baseline for its form", hb_["Angelos Postecoglou"]["baseline_mean"], 1.40)
check("5", "Tottenham, points baseline for its form", hb_["Thomas Frank"]["baseline_mean"], 1.03)
check("5", "Tottenham, points per match in Frank's first seven", hb_["Thomas Frank"]["new_ppm"], 2.00)
check("5 7", "Tottenham, points in Frank's first seven", hb_["Thomas Frank"]["new_points"], 14, 0)
check("5", "Tottenham, points in Postecoglou's last five", hb_["Thomas Frank"]["last5_points"], 1, 0)
check("5", "Forest, points per match in Postecoglou's first four", hb_["Angelos Postecoglou"]["new_ppm"], 0.25)
check("5 7", "Forest, points in Postecoglou's first four", hb_["Angelos Postecoglou"]["new_points"], 1, 0)
check("5", "Forest, points in the five matches before", hb_["Angelos Postecoglou"]["last5_points"], 7, 0)

# ------------------------------------------------------------ Appendix A, squad value
svb = J("squad_value_build")
check("A", "player-seasons with a valuation before the season, percent", svb["player_seasons"]["share_with_valuation_before_season_start"], 95, 0, 100)
check("A", "median days from valuation to season start", svb["player_seasons"]["days_from_valuation_to_season_start_median"], 60, 0)

# ------------------------------------------------------------ Table 3, points by form
bt = {r["pre5_points"]: r for r in J("board_baseline")["baseline_table"]}
for band, n, m, lo, hi, nt, mt_ in [("0-2", 189, 1.03, 0.50, 1.62, 18, 0.94), ("3-4", 470, 1.15, 0.50, 1.80, 15, 1.09),
                                    ("5-6", 515, 1.35, 0.70, 2.00, 8, 1.23), ("7-9", 783, 1.40, 0.70, 2.10, 4, 1.05),
                                    ("10-15", 682, 1.76, 1.00, 2.50, 1, None)]:
    r = bt[band]
    check("Table 3", f"{band} points, candidate matches", r["n_cuts"], n, 0)
    check("Table 3", f"{band} points, next ten", r["next10_ppg_mean"], m)
    check("Table 3", f"{band} points, P10", r["next10_ppg_p10"], lo)
    check("Table 3", f"{band} points, P90", r["next10_ppg_p90"], hi)
    check("Table 3", f"{band} points, changes", r["n_treated"], nt, 0)
    if mt_ is not None: check("Table 3", f"{band} points, changed coach next ten", r["treated_next10_ppg"], mt_)

# ------------------------------------------------------------ Table S2 and supplement S3, shape measures
rel, pm = shp["reliability"]["metrics"], shp["portability"]["per_metric"]
for m, r_, ratio, p in [("shp_def_line_height", 0.88, 0.63, 0.034), ("shp_def_depth", 0.77, 0.85, 0.070), ("shp_def_width", 0.86, 0.89, 0.245),
                        ("shp_def_goal_side", 0.80, 0.62, None), ("shp_def_tightness", 0.86, 0.62, 0.021), ("shp_def_not_broken", 0.75, 0.77, 0.119),
                        ("shp_def_no_space_receipt", 0.74, 0.62, 0.004), ("shp_att_height", 0.79, 0.50, None), ("shp_att_width", 0.90, 1.00, 0.516),
                        ("shp_att_line_breaking", 0.91, 0.81, 0.090), ("shp_att_space_receipt", 0.91, 0.93, 0.350), ("shp_att_receipt_distance", 0.85, 0.97, 0.455)]:
    check("Table S2", f"{m} reliability", rel[m]["r_SB"], r_)
    check("Table S2", f"{m} ratio", pm[m]["ratio"], ratio)
    if p is None: below("Table S2", f"{m} p", pm[m]["p"], 0.001)
    else: check("Table S2", f"{m} p", pm[m]["p"], p, 3)
check("S3", "shape reliability, lowest", min(rel[m]["r_SB"] for m in pm), 0.74)
check("S3", "shape reliability, highest", max(rel[m]["r_SB"] for m in pm), 0.91)
check("S3", "shape, height with the ball, ratio", pm["shp_att_height"]["ratio"], 0.50)
check("S3", "shape, width with the ball, ratio", pm["shp_att_width"]["ratio"], 1.00)
check("S3", "shape, same coach over 12 measures", shp["portability"]["vector"]["obs_l1"], 0.40)
check("S3", "shape, coach swapped over 12 measures", shp["portability"]["vector"]["null_l1"], 0.51)
below("S3", "shape, p over 12 measures", shp["portability"]["vector"]["p_l1"], 0.001)
dl = shp["supplement"]["drop_line_height"]
check("S3", "shape without block height, same coach", dl["vector_11"]["obs_l1"], 0.41)
check("S3", "shape without block height, coach swapped", dl["vector_11"]["null_l1"], 0.52)
below("S3", "shape without block height, p", dl["vector_11"]["p_l1"], 0.001)
check("S3", "height with the ball against block height across spells, correlation", dl["corr_item8_item1"]["spell_ge10"], 0.76)
sf = [r for r in dm["per_match"]["rows"] if r["coach"] == "Quique Sánchez Flores"][0]
check("S3", "Sánchez Flores, counts, same coach", sf["r_same_coach"], 0.91)
check("S3", "Sánchez Flores, counts, first club", sf["r_same_club_old"], 0.01)
check("S3", "Sánchez Flores, counts, second club", sf["r_same_club_new"], -0.66)
check("S3", "position maps from counts, same coach", dm["per_match"]["mean_r_same_coach"], 0.59)
check("S3", "position maps from counts, same club", dm["per_match"]["mean_r_same_club"], 0.36)
fms = shp["first_match"]["shape"]
check("4.2 S3 Fig S2", "shape, first-match shift", fms["jump"], 0.45)
check("S3", "shape, pseudo-changes, mean shift", fms["placebo"]["null_mean"], 0.07)
check("S3 Fig S2", "shape, pseudo-changes, p", fms["placebo"]["p_greater"], 0.022, 3)
check("S3", "shape, matched teams, shift", fms["matched_pre5_points"]["null_mean"], 0.10)
check("4.2 S3 Fig S2", "shape, matched teams, p", fms["matched_pre5_points"]["p_greater"], 0.059, 3)
check("S3", "shape, single shifts positive (of 21)", shp["supplement"]["first_match_ceiling"]["shape"]["n_event_jump_positive"], 14, 0)
check("Fig S2", "shape, ceiling", shp["supplement"]["first_match_ceiling"]["shape"]["ceiling"], 0.59)
csf = shp["card"]["shape_families"]
check("Fig S2", "shape, card error", csf["equal_blend"], 0.115, 3)
check("4.3 Fig S2", "shape, reassignments as good as the card", csf["n_placebo_le_real"], 262, 0)
check("Fig S2", "shape, keeping", csf["keep"], 0.138, 3)
check("Fig S2", "shape, shrinking", csf["shrink_half"], 0.119, 3)
check("Fig S2", "shape, copying", csf["import_coach"], 0.225, 3)

# ------------------------------------------------------------ Table B1, four controls
for key, sh, lo, hi, p in [("matched_pre5_points", 0.08, -0.23, 0.40, 0.007), ("matched_pre10_points", 0.06, -0.23, 0.37, 0.004),
                           ("matched_pre5_npxgd", 0.05, -0.27, 0.34, 0.002), ("unmatched", 0.06, -0.30, 0.41, 0.010)]:
    j = bv[key]["jump_null"]
    check("Table B1", f"{key}, shift of kept-coach teams", j["mean"], sh)
    check("Table B1", f"{key}, lower", j["ci95"][0], lo)
    check("Table B1", f"{key}, upper", j["ci95"][1], hi)
    check("Table B1 Table S3" if key != "unmatched" else "Table B1", f"{key}, p", j["p_greater"], p, 3)
for key, out, tr, cm, lo, hi, p in [("matched_pre5_points", "d_ppg_5_10", 0.58, 0.64, 0.43, 0.83, 0.711), ("matched_pre5_points", "d_xgd_5_10", 0.30, 0.19, -0.01, 0.39, 0.143),
                                    ("matched_pre10_points", "d_ppg_10_10", 0.38, 0.37, 0.19, 0.54, 0.443), ("matched_pre10_points", "d_xgd_10_10", 0.25, 0.11, -0.05, 0.27, 0.045),
                                    ("matched_pre5_npxgd", "d_xgd_5_10", 0.30, 0.29, 0.09, 0.46, 0.445), ("unmatched", "d_ppg_5_10", 0.58, -0.02, -0.31, 0.26, 0.001)]:
    o = bv[key]["outcomes"][out]
    check("Table B1", f"{key} {out}, changed", o["treated"], tr)
    check("Table B1", f"{key} {out}, kept", o["control_mean"], cm)
    check("Table B1", f"{key} {out}, lower", o["control_ci95"][0], lo)
    check("Table B1", f"{key} {out}, upper", o["control_ci95"][1], hi)
    check("Table B1", f"{key} {out}, p", o["p_treated_greater"], p, 3)
for key, out, d, p in [("matched_pre5_points", "d_xgd_5_10", 0.11, None), ("matched_pre10_points", "d_xgd_10_10", 0.14, 0.045), ("matched_pre5_npxgd", "d_xgd_5_10", 0.01, None)]:
    o = bv[key]["outcomes"][out]
    check("Table S3", f"{key} {out}, more after a change", o["treated"] - o["control_mean"], d)
    if p is not None: check("Table S3", f"{key} {out}, p", o["p_treated_greater"], p, 3)
check("Table B1", "points 10 vs 5 against teams matched on npxG, p", bv["matched_pre5_npxgd"]["outcomes"]["d_ppg_5_10"]["p_treated_greater"], 0.002, 3)
check("Table B1", "points 10 vs 5 against teams matched on points over ten, p", bv["matched_pre10_points"]["outcomes"]["d_ppg_5_10"]["p_treated_greater"], 0.030, 3)

# ------------------------------------------------------------ Table C1, forecast error by family
hcs = J("hiring_cards")["summary"]; cbf = cb["by_family"]; hof = ho["mae_by_family"]
C1 = {"CONCEDED": ((0.298, 0.318, 0.207, 0.157), (0.399, 0.454, 0.415, 0.305)), "OUT": ((0.144, 0.187, 0.129, 0.098), (0.297, 0.193, 0.301, 0.245)),
      "POSS": ((0.170, 0.164, 0.159, 0.123), (0.398, 0.161, 0.275, 0.186)), "PROG": ((0.161, 0.137, 0.136, 0.106), (0.123, 0.239, 0.186, 0.181))}
hof_shrink = get("early_read_and_card_baselines", "card_baselines/held_out/by_family")
for f, (sw, hd) in C1.items():
    check("Table C1", f"{f} study window, keep", hcs[f]["mae_first10"]["keep_predecessor"], sw[0], 3)
    check("Table C1", f"{f} study window, copy", hcs[f]["mae_first10"]["import_coach"], sw[1], 3)
    check("Table C1", f"{f} study window, shrink", cbf[f]["shrink_half"], sw[2], 3)
    check("Table C1", f"{f} study window, card", cbf[f]["equal_blend"], sw[3], 3)
    check("Table C1", f"{f} held out, keep", hof[f]["keep"], hd[0], 3)
    check("Table C1", f"{f} held out, copy", hof[f]["imp"], hd[1], 3)
    check("Table C1", f"{f} held out, shrink", hof_shrink[f]["shrink_half"], hd[2], 3)
    check("Table C1", f"{f} held out, card", hof[f]["equal"], hd[3], 3)
for k, w, sw, hd in [("keep", "Table C1", 0.193, 0.304), ("import_coach", "T1 Table C1", 0.201, 0.262), ("shrink_half", "T1 4.3 Table C1", 0.157, 0.294),
                     ("equal_blend", "T1 4.3 Table C1", 0.121, 0.229)]:
    check(w, f"all families, study window, {k}", cb[k], sw, 3)
    check("Table C1" if k != "equal_blend" else "4.3 Table C1", f"all families, held out, {k}", get("early_read_and_card_baselines", f"card_baselines/held_out/{k}"), hd, 3)
v33 = shp["verification_33"]["card"]
check("Table C1 Table S3", "directions called, study window, card", v33["direction_correct"], 25, 0)
check("Table C1", "directions called, study window, toward the average", v33["direction_mean_reversion"], 20, 0)
check("Table C1 Table S3", "directions called, held out, card", ho["dir_blend"], 7, 0)
check("Table C1", "directions called, held out, toward the average", ho["dir_meanrev"], 5, 0)
check("4.3 Table C1", "held out, equal weights", ho["mae"]["equal"], 0.229, 3)

# ------------------------------------------------------------ report
w = max(len(r[1]) for r in rows)
bad = 0
for where, label, v, stated, ok in rows:
    bad += not ok
    print(f"{'ok  ' if ok else 'DIFF'} {where:24s} {label:{w}s}  file {v:12.5f}  paper {stated}")
per = collections.Counter(tag for where, *_ in rows for tag in re.findall(r"Table [A-Z]?\d+|Fig [A-Z]?\d+|\S+", where.replace("Table ", "Table_").replace("Fig ", "Fig_")))
print("\nnumbers per place " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in sorted(per.items())))
print(f"\n{len(rows) - bad} of {len(rows)} numbers agree with the paper")
sys.exit(1 if bad else 0)
