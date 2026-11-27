"""
squad_value_build.py, the squad value of every club in every league-season
============================
Follows the section on computing squad value in plans/squad_value_strength.md. The players counted are those who
played more than 0 minutes for the club in that league that season; each is valued at his last Transfermarkt valuation
dated on or before the season's first match. A club-season's squad value is the mean of these values weighted by
league minutes, and its logarithm standardized within the league-season is the strength S. The unweighted mean gives
the alternative S_alt. A club-season with less than half of its recorded minutes valued gets no S.
results/squad_value_build.json is a summary of the numbers printed to the log; it holds the share of player-seasons with
a valuation and how many days before the season it was dated.

Input   data/public/transfermarkt_values/{player_valuations,appearances}.csv.gz, data/public/transfermarkt_games/games.csv.gz
Output  data/squad_value_club_season.csv (one row per club and league-season, not shipped), results/squad_value_build.json,
        results/squad_value_build.log

Usage
  python -u code/squad_value_build.py

Last modified 2026-11-27
"""
import json, time
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB, RES = ROOT / "data" / "public", ROOT / "results"
COMPS = ["GB1", "ES1", "L1", "IT1", "FR1", "RU1"]
t0 = time.time(); LOG = open(RES / "squad_value_build.log", "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

g = pd.read_csv(PUB / "transfermarkt_games" / "games.csv.gz")
g = g[g.competition_id.isin(COMPS) & g.season.between(2014, 2025)].copy(); g["date"] = pd.to_datetime(g["date"])
start = g.groupby(["competition_id", "season"]).date.min().rename("season_start").reset_index()
names = pd.concat([g[["home_club_id", "home_club_name"]].set_axis(["club_id", "club"], axis=1), g[["away_club_id", "away_club_name"]].set_axis(["club_id", "club"], axis=1)]).dropna().drop_duplicates("club_id").set_index("club_id").club
log(f"[stage 0] games table, six leagues, seasons 2014 to 2025, {len(g)} matches in {len(start)} league-seasons")

ap = pd.read_csv(PUB / "transfermarkt_values" / "appearances.csv.gz", usecols=["game_id", "player_id", "player_club_id", "minutes_played"])
n_ap = len(ap)
ap = ap.merge(g[["game_id", "competition_id", "season"]], on="game_id", how="inner")
n_in_games, n_games_ap = len(ap), ap.game_id.nunique()                # kept for results/squad_value_build.json
log(f"[stage 1] appearances table {n_ap} rows, {len(ap)} of them in these matches; matches with appearance records {ap.game_id.nunique()}, a share of {ap.game_id.nunique() / len(g):.3f}")
cov_games = ap.groupby(["competition_id", "season"]).game_id.nunique().rename("games_with_appearances").to_frame().join(g.groupby(["competition_id", "season"]).size().rename("games"))
cov_games["share"] = cov_games.games_with_appearances / cov_games.games
log("  the five league-seasons with the lowest share of matches with appearance records " + ", ".join(f"{c}_{y} {r.share:.3f}" for (c, y), r in cov_games.sort_values("share").head(5).iterrows()))
ap = ap[ap.minutes_played > 0]
pm = ap.groupby(["competition_id", "season", "player_club_id", "player_id"]).minutes_played.sum().rename("minutes").reset_index().rename(columns={"player_club_id": "club_id"})
pm = pm.merge(start, on=["competition_id", "season"])

val = pd.read_csv(PUB / "transfermarkt_values" / "player_valuations.csv.gz", usecols=["player_id", "date", "market_value_in_eur"])
val["date"] = pd.to_datetime(val["date"]); val = val.dropna(subset=["market_value_in_eur"]); val = val[val.market_value_in_eur > 0].sort_values("date")
pm = pd.merge_asof(pm.sort_values("season_start"), val.rename(columns={"date": "val_date", "market_value_in_eur": "value"}), left_on="season_start", right_on="val_date", by="player_id", direction="backward")
pm["has"] = pm.value.notna(); pm["age_days"] = (pm.season_start - pm.val_date).dt.days
log(f"[stage 2] {len(pm)} player-seasons, share with a valuation before the season start {pm.has.mean():.3f}; days from that valuation to the season start, median {pm.age_days.median():.0f}, 90th percentile {pm.age_days.quantile(0.9):.0f}")

def agg(d):
    h = d[d.has]
    return pd.Series(dict(n_players=len(d), n_valued=len(h), minutes=d.minutes.sum(), coverage=h.minutes.sum() / d.minutes.sum(),
                          value_w=(h.minutes * h.value).sum() / h.minutes.sum() if len(h) else np.nan, value_u=h.value.mean() if len(h) else np.nan))
cs = pm.groupby(["competition_id", "season", "club_id"]).apply(agg).reset_index()
cs["club"] = cs.club_id.map(names); cs["league_season"] = cs.competition_id + "_" + cs.season.astype(str)
cs["ok"] = cs.coverage >= 0.5
for col, out in (("value_w", "S"), ("value_u", "S_alt")):
    lv = np.log(cs[col].where(cs.ok)); gr = lv.groupby(cs.league_season)
    cs[out] = (lv - gr.transform("mean")) / gr.transform("std")
n_clubs = g.groupby(["competition_id", "season"]).home_club_id.nunique()
cs["n_clubs_league"] = [n_clubs[(c, y)] for c, y in zip(cs.competition_id, cs.season)]
per_ls = cs.groupby("league_season").agg(n=("club_id", "size"), n_ok=("ok", "sum"), cov_min=("coverage", "min"), cov_med=("coverage", "median"), n_league=("n_clubs_league", "first"))
log(f"[stage 3] {len(cs)} club-seasons, {int(cs.ok.sum())} with coverage of at least 0.5; coverage median {cs.coverage.median():.3f}, minimum {cs.coverage.min():.3f}")
log("  league-seasons whose number of clubs differs from the games table or has gaps " + (per_ls[(per_ls.n != per_ls.n_league) | (per_ls.n_ok != per_ls.n)].to_string() if len(per_ls[(per_ls.n != per_ls.n_league) | (per_ls.n_ok != per_ls.n)]) else "none"))
log(f"  correlation of the two versions of S over club-seasons {cs[['S', 'S_alt']].corr().iloc[0, 1]:.3f}")
for ls in ("GB1_2024", "ES1_2024", "RU1_2016"):
    d = cs[cs.league_season == ls].sort_values("value_w", ascending=False)
    log(f"  {ls} highest three " + ", ".join(f"{r.club} {r.value_w / 1e6:.1f}M" for r in d.head(3).itertuples()) + "; lowest three " + ", ".join(f"{r.club} {r.value_w / 1e6:.1f}M" for r in d.tail(3).itertuples()))
cs.to_csv(ROOT / "data" / "squad_value_club_season.csv", index=False)
# summary file, the numbers of the log at full precision
mism = per_ls[(per_ls.n != per_ls.n_league) | (per_ls.n_ok != per_ls.n)]
json.dump(dict(note="Summary of the squad-value build, the numbers printed to results/squad_value_build.log at full precision. A player-season is a player who played for a club in a league-season; its valuation is the last one dated on or before the season's first match.",
               generated_by="code/squad_value_build.py", competitions=COMPS, seasons=[2014, 2025],
               games=dict(n_matches=int(len(g)), n_league_seasons=int(len(start))),
               appearances=dict(n_rows=int(n_ap), n_rows_in_these_matches=int(n_in_games), n_matches_with_appearance_records=int(n_games_ap), share_of_matches_with_appearance_records=float(n_games_ap / len(g)),
                                lowest_five_league_season_shares={f"{c}_{y}": float(r.share) for (c, y), r in cov_games.sort_values("share").head(5).iterrows()}),
               player_seasons=dict(n=int(len(pm)), share_with_valuation_before_season_start=float(pm.has.mean()),
                                   days_from_valuation_to_season_start_median=float(pm.age_days.median()), days_from_valuation_to_season_start_p90=float(pm.age_days.quantile(0.9))),
               club_seasons=dict(n=int(len(cs)), n_coverage_at_least_0_5=int(cs.ok.sum()), coverage_median=float(cs.coverage.median()), coverage_min=float(cs.coverage.min()),
                                 n_league_seasons_with_club_count_mismatch_or_gaps=int(len(mism)), corr_S_S_alt=float(cs[["S", "S_alt"]].corr().iloc[0, 1]))),
          open(RES / "squad_value_build.json", "w"), ensure_ascii=False, indent=1)
log(f"Results written to {(ROOT / 'data' / 'squad_value_club_season.csv').relative_to(ROOT)} and {(RES / 'squad_value_build.json').relative_to(ROOT)}, {time.time() - t0:.0f} s"); LOG.close()
