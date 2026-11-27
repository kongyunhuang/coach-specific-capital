"""
pressing_surfaces.py, pressing surfaces per spell and their similarity for the nine coaches who moved clubs
============================
Computes first, then draws. Each spell gets a pressing surface in Pressure events per match per 10 yd square, counted on
a 1 yd grid and smoothed with a Gaussian kernel (s.d. 5 yd, reflecting boundaries keep the total), minus the mean surface
of all teams in the same league season (weighted by matches when a spell spans seasons). The result shows where a team
presses more or less than the league average. For each of the nine mover coaches (at least 15 matches at each of two
clubs within the window, no qualifying predecessor required) two numbers are computed, the Pearson correlation of the
coach's two deviation maps, and the correlation of the new club under him with the new club under other coaches (spells
of at least 15 matches, or the longest spell when there is none, averaged over spells when there are several).
The nine are ranked by same-coach minus same-club correlation; the exemplar is the fifth (the median) and the coach with
the largest gap is drawn as well. The other coach drawn at each club is the qualifying spell with the most matches, so
the number beside a vertical bracket is the correlation of the two maps drawn (when the new club has several qualifying
coaches it is not the averaged same-club correlation of the results file).
The figure scripts import from this module. fig1_heldout_cards.py and figS1_nine_coaches.py use load_pressures,
build_surfaces and smooth, fig3_what_travels.py also uses corr and PER_SQ, fig6_card_accuracy.py uses load_pressures,
build_surfaces, smooth and corr (only with --write-similarity), fig2_design.py uses DATOS, and fig5_style_vs_points.py
uses DATOS and CACHE. fig2_design.py, fig3_what_travels.py, figS1_nine_coaches.py and fig6_card_accuracy.py use
tenure_labels to join the results file to the spells table.
Tenures are written to the results file as labels built from the spells table, "<coach> at <club> from <first match
date>" (for example "Andoni Iraola at AFC Bournemouth from 2023-08-12"), so that the file carries no StatsBomb team
identifier; tenure_labels checks that the label is unique for every tenure.

Pitches are mplsoccer Pitch(pitch_type='statsbomb'), StatsBomb coordinates of 120 by 80 yards, origin top left, y axis
downwards, every team half recorded attacking left to right (the extraction also records the mean shot x of each team
half and checks it before anything is computed). The surfaces illustrate, they are not used for inference.

Input   data/panel.parquet, data/spells.parquet (derived from licensed data, not shipped)
        StatsBomb event files <SSAC_EVENTS_DIR>/<league season folder>/<match_id>_events.json (licensed, not shipped;
        the folder defaults to data/statsbomb and is set with the environment variable SSAC_EVENTS_DIR)
Output  results/pressing_surface_similarity.json (tenure-level correlations, no match rows)
        figures/surfaces/pressing_surfaces_rule_median_<coach>.png and .pdf (the median coach chosen by the rule)
        figures/surfaces/pressing_surfaces_largest_gap_<coach>.png and .pdf (the coach with the largest gap)
        These two reference figures set the style of figstyle_f.py; they are not figures of the paper and are not shipped.
        cache <SSAC_CACHE>/pressures_all.parquet and attack_direction.parquet (default data/cache, rebuilt from the event
        files when absent; it holds pressure locations by match and team, so it stays out of the repository).

Usage
  python -u code/pressing_surfaces.py            compute, then draw both reference figures
  python -u code/pressing_surfaces.py compute    compute only and write the results file

Last modified 2026-11-27
"""
import json, os, re, sys, time
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, RES, FIG = ROOT / "data", ROOT / "results", ROOT / "figures" / "surfaces"
DATOS = Path(os.environ.get("SSAC_EVENTS_DIR") or ROOT / "data" / "statsbomb")      # folder of the StatsBomb event files
CACHE = Path(os.environ.get("SSAC_CACHE", ROOT / "data" / "cache"))
OUT_JSON = RES / "pressing_surface_similarity.json"
NX, NY = 120, 80                      # cells of 1 yd square
SIGMA = 5.0                           # s.d. of the Gaussian kernel in yards, fixed in advance
SIGMA_SENS = (3.0, 5.0, 8.0)          # sensitivity, reported in the results file only
PER_SQ = 100.0                        # per square yard to per 10 yd square
MIN_MATCHES = 15


# ---------- step 1, Pressure locations in all matches ----------
def _extract(args):
    match_id, path, team_ids = args
    ev = json.load(open(path)); rows = []; shots = {}
    for e in ev:
        t = e["type"]["name"]
        if t == "Pressure" and "location" in e and e["team"]["id"] in team_ids:
            rows.append((match_id, e["team"]["id"], e["location"][0], e["location"][1]))
        elif t == "Shot" and e["period"] in (1, 2):
            shots.setdefault((e["team"]["id"], e["period"]), []).append(e["location"][0])
    chk = [(match_id, tid, per, len(v), float(np.mean(v))) for (tid, per), v in shots.items()]
    return rows, chk

def load_pressures(pan):
    f, fd = CACHE / "pressures_all.parquet", CACHE / "attack_direction.parquet"
    if f.exists() and fd.exists(): return pd.read_parquet(f), pd.read_parquet(fd)
    rx = re.compile(r"^(\d+)_events\.json$"); idx = {}
    for p in DATOS.glob("*/*_events.json"):
        m = rx.match(p.name)
        if m: idx[int(m.group(1))] = p
    teams = pan.groupby("match_id").team_id.apply(set).to_dict()
    missing = [m for m in teams if m not in idx]; assert not missing, f"event files missing for {len(missing)} matches, for example {missing[:5]}"
    jobs = [(m, str(idx[m]), teams[m]) for m in sorted(teams)]; rows, chk = [], []; t0 = time.time()
    with get_context("fork").Pool(8) as pool:      # fork start method, so that a figure script without a __main__ guard can rebuild the cache in parallel
        for i, (r, c) in enumerate(pool.imap_unordered(_extract, jobs, chunksize=8)):
            rows.extend(r); chk.extend(c)
            if (i + 1) % 200 == 0 or i + 1 == len(jobs):
                el = time.time() - t0; print(f"reading events {i + 1}/{len(jobs)}  elapsed {el:.0f}s  eta {el / (i + 1) * (len(jobs) - i - 1):.0f}s", flush=True)
    P = pd.DataFrame(rows, columns=["match_id", "team_id", "x", "y"]).astype({"x": "float32", "y": "float32"})
    D = pd.DataFrame(chk, columns=["match_id", "team_id", "period", "n_shots", "mean_x"])
    CACHE.mkdir(parents=True, exist_ok=True); P.to_parquet(f); D.to_parquet(fd); print("cache written", f, len(P), "pressures", flush=True)
    return P, D


# ---------- step 2, surfaces and correlations ----------
def hist(x, y):
    """Counts on the 1 yd grid, returns shape (NY, NX), rows are y (downwards), columns are x (attacking direction)"""
    h, _, _ = np.histogram2d(np.clip(y, 0, 80 - 1e-6), np.clip(x, 0, 120 - 1e-6), bins=[NY, NX], range=[[0, 80], [0, 120]])
    return h

def build_surfaces(pan, P):
    """Returns raw_dev[spell_id] (unsmoothed deviation, per match per 10 yd square), raw_abs[spell_id], league[ls] and n[spell_id]"""
    key = pan[["match_id", "team_id", "league_season", "spell_id"]]
    P = P.merge(key, on=["match_id", "team_id"], how="inner", validate="many_to_one")
    league = {ls: hist(g.x.values, g.y.values) / (pan.league_season == ls).sum() * PER_SQ for ls, g in P.groupby("league_season")}
    raw_abs, raw_dev, n = {}, {}, {}
    cnt = pan.groupby(["spell_id", "league_season"]).size()
    for sid, g in P.groupby("spell_id"):
        nm = int((pan.spell_id == sid).sum()); n[sid] = nm
        raw_abs[sid] = hist(g.x.values, g.y.values) / nm * PER_SQ
        base = sum(league[ls] * c for ls, c in cnt.loc[sid].items()) / nm
        raw_dev[sid] = raw_abs[sid] - base
    return raw_dev, raw_abs, league, n

def smooth(z, sigma=SIGMA):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(z, sigma, mode="reflect")

def corr(a, b): return float(np.corrcoef(a.ravel(), b.ravel())[0, 1])

def tenure_labels(spells):
    """Label of every tenure, built from the spells table, "<coach> at <club> from <first match date>". Returns a dict from spell_id to label and checks that no two tenures share a label"""
    lab = {r.spell_id: f"{r.coach_name.strip()} at {r.club_name} from {pd.Timestamp(r.first_date):%Y-%m-%d}" for r in spells.itertuples()}
    assert len(set(lab.values())) == len(lab) == len(spells), "two tenures share a label"
    return lab

def movers(spells):
    sp = spells.sort_values(["club_id", "first_date"]).reset_index(drop=True); big = sp[sp.n_matches >= MIN_MATCHES]; out = []
    for cid, g in big.sort_values("first_date").groupby("coach_id"):
        g = g.sort_values("first_date").reset_index(drop=True)
        for i in range(len(g) - 1):
            a, b = g.iloc[i], g.iloc[i + 1]
            if a.club_id == b.club_id: continue
            out.append((a, b))
    return sp, out

def others(sp, club_id, coach_id):
    """Spells of other coaches at this club within the window, all of those with at least 15 matches, or else the single spell with the most matches. Returns the spell rows sorted by matches, most first"""
    o = sp[(sp.club_id == club_id) & (sp.coach_id != coach_id)].sort_values(["n_matches", "first_date"], ascending=[False, True])
    q = o[o.n_matches >= MIN_MATCHES]
    return (q if len(q) else o.iloc[:1]), bool(len(q))

def season_label(seasons):
    """'2_281,2_317' becomes '2023/24 to 2024/25'"""
    name = {"235": "2022/23", "281": "2023/24", "317": "2024/25"}
    s = sorted({name[x.split("_")[1]] for x in seasons.split(",")})
    return s[0] if len(s) == 1 else f"{s[0]} to {s[-1]}"

def compute():
    pan = pd.read_parquet(DATA / "panel.parquet"); spells = pd.read_parquet(DATA / "spells.parquet")
    P, D = load_pressures(pan)
    dchk = D[D.n_shots >= 3]; share = float((dchk.mean_x > 60).mean())
    print(f"direction check  team halves with at least 3 shots {len(dchk)}, share with mean shot x above 60 yd {share:.4f}, lowest mean x {dchk.mean_x.min():.1f}")
    assert share > 0.999, "some team halves have their shots away from the high x end, so the attacking direction assumption fails"
    tm = P.groupby(["match_id", "team_id"]).size(); chk = pan.set_index(["match_id", "team_id"]).team_match_pressures
    j = pd.concat([tm.rename("ev"), chk.rename("panel")], axis=1).dropna()
    print(f"pressure count check  team matches {len(j)}, events {int(j.ev.sum())}, correlation with panel team_match_pressures {j.ev.corr(j.panel):.4f}, mean ratio {j.ev.sum() / j.panel.sum():.4f}")
    raw_dev, raw_abs, league, n = build_surfaces(pan, P)
    sp, mv = movers(spells); assert len(mv) == 9, len(mv); LBL = tenure_labels(spells)
    S = {s: {sid: smooth(z, s) for sid, z in raw_dev.items()} for s in SIGMA_SENS}
    rows = []
    for a, b in mv:
        o_new, ok_new = others(sp, b.club_id, a.coach_id); o_old, ok_old = others(sp, a.club_id, a.coach_id)
        r = dict(coach=a.coach_name.strip(), old_club=a.club_name, new_club=b.club_name, old_spell=LBL[a.spell_id], new_spell=LBL[b.spell_id],
                 old_n=int(a.n_matches), new_n=int(b.n_matches), old_seasons=season_label(a.seasons), new_seasons=season_label(b.seasons),
                 new_club_others_meet_15=ok_new, old_club_others_meet_15=ok_old)
        for s in SIGMA_SENS:
            d = S[s]; tag = "" if s == SIGMA else f"_sigma{int(s)}"
            rc = corr(d[a.spell_id], d[b.spell_id]); each = [corr(d[o.spell_id], d[b.spell_id]) for o in o_new.itertuples()]
            r["r_same_coach" + tag] = rc; r["r_same_club" + tag] = float(np.mean(each)); r["gap" + tag] = rc - float(np.mean(each))
            if s == SIGMA:
                r["new_club_others"] = [dict(coach=o.coach_name.strip(), spell=LBL[o.spell_id], n=int(o.n_matches), seasons=season_label(o.seasons), r=e) for o, e in zip(o_new.itertuples(), each)]
                r["old_club_others"] = [dict(coach=o.coach_name.strip(), spell=LBL[o.spell_id], n=int(o.n_matches), seasons=season_label(o.seasons), r=corr(d[o.spell_id], d[a.spell_id])) for o in o_old.itertuples()]
                # the other coach drawn at each of the two clubs is the qualifying spell with the most matches
                r["drawn_new_other"], r["drawn_old_other"] = r["new_club_others"][0], r["old_club_others"][0]
                r["r_drawn_other_row"] = corr(d[o_old.iloc[0].spell_id], d[o_new.iloc[0].spell_id])
        rows.append(r)
    T = pd.DataFrame(rows).sort_values("gap").reset_index(drop=True); T["rank_by_gap"] = np.arange(1, len(T) + 1)
    med, top = T.iloc[4], T.iloc[-1]
    summary = dict(n_movers=len(T), n_gap_positive=int((T.gap > 0).sum()), median_r_same_coach=float(T.r_same_coach.median()), median_r_same_club=float(T.r_same_club.median()),
                   mean_r_same_coach=float(T.r_same_coach.mean()), mean_r_same_club=float(T.r_same_club.mean()),
                   rule_selected=med.coach, largest_gap=top.coach,
                   n_gap_positive_by_sigma={str(int(s)): int((T["gap" if s == SIGMA else f"gap_sigma{int(s)}"] > 0).sum()) for s in SIGMA_SENS})
    out = dict(description="Pressing surface similarity for nine mover coaches. Surfaces are pressures per match per 10 yd square on a 1 yd grid, Gaussian smoothed, "
                           "minus the league season mean surface. r_same_coach is the Pearson correlation of the coach's two deviation maps, r_same_club is the mean correlation of "
                           "the new club under him with the new club under each other coach with at least 15 matches (the longest spell if none).",
               sigma_yd=SIGMA, grid="120 by 80 cells of 1 yd", unit="pressures per match per 10 yd square, deviation from league season mean",
               selection_rule="rank nine movers by gap = r_same_coach minus r_same_club, take rank 5 as the exemplar, also draw rank 9",
               direction_check=dict(team_halves_with_3_shots=int(len(dchk)), share_mean_shot_x_above_60=share),
               summary=summary, movers=json.loads(T.to_json(orient="records")), last_modified="2026-11-27")
    OUT_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    pd.set_option("display.width", 220)
    print(T[["rank_by_gap", "coach", "old_club", "new_club", "old_n", "new_n", "r_same_coach", "r_same_club", "gap", "gap_sigma3", "gap_sigma8"]].round(3).to_string(index=False))
    print(json.dumps(summary, ensure_ascii=False)); print("saved", OUT_JSON)
    return T, {LBL[sid]: z for sid, z in S[SIGMA].items()}, n, pan      # the smoothed surfaces keyed by tenure label, as written in the results file


# ---------- step 3, drawing ----------
INK, GREY, LINE = "#1a1a1a", "#7d7d7d", "#2e2e2e"
COACH, CLUB = "#022D5E", "#640019"                  # dark blue for the coach side, claret for the club side
DIV = ["#640019", "#A62A33", "#D45B49", "#EDA98F", "#F9D8C5", "#FBFAF8", "#B0D3E4", "#6FA6CF", "#1D63AA", "#0F4583", "#022D5E"]
MM = 1 / 25.4

def draw(case, stem, DEV, vmax):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle
    from mplsoccer import Pitch
    from scipy.ndimage import zoom
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica Neue", "Helvetica"], "pdf.fonttype": 42, "ps.fonttype": 42,
                         "axes.unicode_minus": True, "savefig.bbox": None, "figure.facecolor": "white", "mathtext.fontset": "custom",
                         "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold"})
    cmap = LinearSegmentedColormap.from_list("claret_blue", DIV, N=512)
    W, H = 180.0, 151.0
    S_YD = 0.575; PW, PH = 120 * S_YD, 80 * S_YD                   # pitch of 69 by 46 mm
    PADX, PADY = 3.0, 0.8                                           # margin for the goals and the line width, yards
    X0 = [9.0, W - 9.0 - PW]; Y0 = [20.0, 20.0 + PH + 25.0]         # left edges of the two columns, top edges of the two rows
    fig = plt.figure(figsize=(W * MM, H * MM))
    cv = fig.add_axes([0, 0, 1, 1]); cv.set_xlim(0, W); cv.set_ylim(H, 0); cv.axis("off"); cv.set_zorder(5)
    rend = fig.canvas.get_renderer()
    def width_mm(t): return t.get_window_extent(rend).width / fig.dpi / MM

    cells = {(0, 0): dict(spell=case["old_spell"], coach=case["coach"], seasons=case["old_seasons"], mover=True),
             (0, 1): dict(spell=case["new_spell"], coach=case["coach"], seasons=case["new_seasons"], mover=True),
             (1, 0): dict(spell=case["drawn_old_other"]["spell"], coach=case["drawn_old_other"]["coach"], seasons=case["drawn_old_other"]["seasons"], mover=False),
             (1, 1): dict(spell=case["drawn_new_other"]["spell"], coach=case["drawn_new_other"]["coach"], seasons=case["drawn_new_other"]["seasons"], mover=False)}
    pitch = Pitch(pitch_type="statsbomb", line_color=LINE, linewidth=0.45, line_alpha=0.75, line_zorder=3, goal_type="box", goal_alpha=0.75,
                  pad_left=PADX, pad_right=PADX, pad_top=PADY, pad_bottom=PADY, spot_scale=0.004)
    im = None; GX, GY = (np.arange(NX * 4) + 0.5) / 4, (np.arange(NY * 4) + 0.5) / 4
    LEVELS = [v for v in np.round(np.arange(-2.0, 2.01, 0.2), 1) if abs(v) > 1e-9]
    for (r, c), d in cells.items():
        ax = fig.add_axes([(X0[c] - PADX * S_YD) / W, 1 - (Y0[r] + PH + PADY * S_YD) / H, (PW + 2 * PADX * S_YD) / W, (PH + 2 * PADY * S_YD) / H])
        pitch.draw(ax=ax)
        z = zoom(DEV[d["spell"]], 4, order=3)
        im = ax.imshow(z, extent=(0, 120, 80, 0), cmap=cmap, vmin=-vmax, vmax=vmax, interpolation="bilinear", zorder=1, aspect="auto")
        ax.contour(GX, GY, z, levels=LEVELS, colors="white", linewidths=0.3, linestyles="solid", alpha=0.55, zorder=2)   # thin contour lines, one every 0.2
        ax.set_xlim(-PADX, 120 + PADX); ax.set_ylim(80 + PADY, -PADY)
        # panel name, swatch with coach name and seasons
        yb = Y0[r] - 2.3
        cv.add_patch(Rectangle((X0[c], yb - 2.05), 1.9, 1.9, fc=COACH if d["mover"] else "#b9b9b9", ec="none"))
        t = cv.text(X0[c] + 3.1, yb, d["coach"], fontsize=8, fontweight="bold", color=INK, va="baseline", ha="left", gid="title")
        cv.text(X0[c] + 3.1 + width_mm(t) + 2.0, yb, d["seasons"], fontsize=6.5, color=GREY, va="baseline", ha="left", gid="direct_label")
    # column heads, club name over a thin claret rule
    for c, club in enumerate([case["old_club"], case["new_club"]]):
        cv.text(X0[c], 8.2, club, fontsize=9, fontweight="bold", color=INK, va="baseline", ha="left", gid="title")
        cv.plot([X0[c], X0[c] + PW], [10.8, 10.8], color=CLUB, lw=0.9, solid_capstyle="butt")
    # correlations, italic r and a bold number
    def num(v): return f"{v:.2f}".replace("-", "−")
    def stat(x, y, v, ha):
        a = cv.text(x, y, r"$\mathit{r}$ =", fontsize=9, color=INK, va="baseline", ha="left", gid="stat")
        b = cv.text(x, y, num(v), fontsize=11, fontweight="bold", color=INK, va="baseline", ha="left", gid="stat")
        wa, wb = width_mm(a), width_mm(b); x0 = x - (wa + 0.9 + wb) / 2 if ha == "center" else x
        a.set_x(x0); b.set_x(x0 + wa + 0.9)
    # horizontal pair, the same coach
    ym = Y0[0] + PH / 2; xa, xb = X0[0] + PW + 4.4, X0[1] - 4.4
    cv.plot([xa, xb], [ym, ym], color=COACH, lw=0.9, solid_capstyle="butt")
    for x in (xa, xb): cv.plot([x, x], [ym - 1.1, ym + 1.1], color=COACH, lw=0.9, solid_capstyle="butt")
    cv.text((xa + xb) / 2, ym - 2.2, "same coach", fontsize=6.5, color=GREY, va="baseline", ha="center", gid="direct_label")
    stat((xa + xb) / 2, ym + 5.6, case["r_same_coach"], "center")
    # two vertical pairs, the same club
    rv = [case["drawn_old_other"]["r"], case["drawn_new_other"]["r"]]
    for c in (0, 1):
        xm = X0[c] + PW / 2; ya, yb2 = Y0[0] + PH + 4.4, Y0[1] - 8.6; yc = (ya + yb2) / 2
        cv.plot([xm, xm], [ya, yb2], color=CLUB, lw=0.9, solid_capstyle="butt")
        for y in (ya, yb2): cv.plot([xm - 1.1, xm + 1.1], [y, y], color=CLUB, lw=0.9, solid_capstyle="butt")
        cv.text(xm - 2.6, yc + 0.85, "same club", fontsize=6.5, color=GREY, va="baseline", ha="right", gid="direct_label")
        stat(xm + 2.6, yc + 1.4, rv[c], "left")
    # footer, attack direction and color bar
    yf = Y0[1] + PH + 7.5; cw = 28.0; cx = X0[1] + PW - cw - 8.0
    cax = fig.add_axes([cx / W, 1 - (yf + 1.5) / H, cw / W, 1.5 / H]); cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.outline.set_visible(False); cb.set_ticks([]); cax.set_zorder(6)
    lo = cv.text(cx - 1.5, yf + 1.45, f"\u2212{vmax:.1f}", fontsize=6.5, color=GREY, va="baseline", ha="right", gid="direct_label")
    cv.text(cx + cw + 1.5, yf + 1.45, f"+{vmax:.1f}", fontsize=6.5, color=GREY, va="baseline", ha="left", gid="direct_label")
    cv.text(cx - 1.5 - width_mm(lo) - 3.0, yf + 1.45, "pressures per match per 10 yd square, against the league average", fontsize=6.5, color=GREY, va="baseline", ha="right", gid="direct_label")
    cv.text(X0[0], yf + 1.45, "attack", fontsize=6.5, color=GREY, va="baseline", ha="left", gid="direct_label")
    cv.annotate("", xy=(X0[0] + 15.5, yf + 0.7), xytext=(X0[0] + 8.4, yf + 0.7), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=0.6, mutation_scale=5, shrinkA=0, shrinkB=0))
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{stem}.png", dpi=300); fig.savefig(FIG / f"{stem}.pdf"); plt.close(fig)
    print("saved", FIG / f"{stem}.png"); print("saved", FIG / f"{stem}.pdf")


def last_name(coach):
    import unicodedata
    w = {"Julen Lopetegui": "Lopetegui", "Andoni Iraola": "Iraola"}.get(coach, coach.split()[-1])
    return "".join(ch for ch in unicodedata.normalize("NFKD", w) if ch.isascii() and ch.isalnum())


if __name__ == "__main__":
    T, DEV, N, pan = compute()
    if len(sys.argv) > 1 and sys.argv[1] == "compute": sys.exit(0)
    med, top = T.iloc[4].to_dict(), T.iloc[-1].to_dict()
    drawn = [c[k] for c in (med, top) for k in ("old_spell", "new_spell")] + [c[k]["spell"] for c in (med, top) for k in ("drawn_old_other", "drawn_new_other")]
    q = float(np.percentile(np.abs(np.concatenate([DEV[s].ravel() for s in drawn])), 99.5)); vmax = float(np.ceil(q * 10) / 10)
    print(f"color scale  99.5th percentile of absolute deviation over the eight drawn maps {q:.3f}, symmetric limit {vmax:.1f} pressures per match per 10 yd square")
    draw(med, f"pressing_surfaces_rule_median_{last_name(med['coach'])}", DEV, vmax)
    draw(top, f"pressing_surfaces_largest_gap_{last_name(top['coach'])}", DEV, vmax)
