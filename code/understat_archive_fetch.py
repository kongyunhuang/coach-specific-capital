"""
understat_archive_fetch.py, fetch the team-match data of Understat for each league-season from Internet Archive copies (seasons 2019 to 2025, plus the 2018 Premier League for a field check)
============================
The analysis plan, written on 2026-11-21 at 15:02 before any data were fetched, is plans/understat_later_appointments.md.
Only web.archive.org is accessed, never understat.com itself. By default the script takes, for each league-season,
the snapshot listed in results/understat_archive_snapshots.json, which are the snapshots the paper used, so that a
new fetch reads the same archives. With --rediscover it picks the snapshots again by the original rules. The CDX
interface then lists the archives after the end of the season and the earliest one is taken. The 2019 to 2024 seasons
use the league page (which embeds teamsData); when that fails, and for the 2025 season, the archive of the
getLeagueData interface is used. When there is no archive after the end of the season, the latest one is taken and
its coverage is recorded as it is. Raw files are saved unchanged and then parsed into one long table with a row per
team and match. Requests are 4 seconds apart and are retried three times on failure. Gzip-compressed archives are
decompressed before parsing.

A raw archive already in the output folder is read from disk and not downloaded again. Files already in the output
folder are never replaced by default; when the new content differs, it is written beside the old file with .new
before the extension. --overwrite replaces them, and --rediscover --overwrite repeats how the snapshots used for
the paper were first picked and written. The archived pages and the parsed table are written under data/, which is not
shipped.

Input   results/understat_archive_snapshots.json (not with --rediscover); network access to web.archive.org for any
        raw archive not yet in the output folder
Output  raw archives under data/public/understat_archive/raw/, data/public/understat_archive/team_match.csv,
        data/public/understat_archive/manifest.json, data/public/understat_archive/fetch.log

Usage
  python -u code/understat_archive_fetch.py                  # the listed snapshots
  python -u code/understat_archive_fetch.py --rediscover     # snapshots picked again by the original rules
  options  --overwrite (replace existing files), --out <folder> (another output folder)

Last modified 2026-11-27
"""
import argparse, gzip, io, json, re, time, urllib.parse, urllib.request, csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(description="Fetch the team-match data of Understat from Internet Archive copies.")
ap.add_argument("--rediscover", action="store_true", help="pick the snapshots again by the original rules through the CDX interface instead of taking those in results/understat_archive_snapshots.json")
ap.add_argument("--overwrite", action="store_true", help="replace files that already exist in the output folder (by default they are kept)")
ap.add_argument("--out", default=str(ROOT / "data" / "public" / "understat_archive"), help="output folder, data/public/understat_archive by default")
ARGS = ap.parse_args()
SNAPSHOTS = ROOT / "results" / "understat_archive_snapshots.json"
OUT = Path(ARGS.out); RAW = OUT / "raw"; RAW.mkdir(parents=True, exist_ok=True)
LEAGUES = {"EPL": "EPL", "La_liga": "La liga", "Bundesliga": "Bundesliga", "Serie_A": "Serie A", "Ligue_1": "Ligue 1", "RFPL": "RFPL"}   # name in the page path -> league name in the interface
SEASONS = list(range(2019, 2026))
JOBS = [("EPL", 2018)] + [(L, y) for y in SEASONS for L in LEAGUES]          # the first job is only for the field check
PAGE_LAST = "20251130"                                                       # league pages embed the data only until the redesign of December 2025
UA = {"User-Agent": "Mozilla/5.0 (academic research script)"}
PAUSE = 4.0
t0 = time.time(); LOG = open(OUT / "fetch.log", "a", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

def get(url, tries=3):
    for k in range(tries):
        try:
            time.sleep(PAUSE)
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:                                               # network errors are recorded as they are and retried
            log(f"    request failed (attempt {k + 1}) {type(e).__name__} {str(e)[:120]}")
            time.sleep(10 * (k + 1))
    return None

def cutoff(year):
    """A conservative date after the end of the season. The 2019 season ran into early August 2020 because of the pandemic; all other seasons had ended before mid-June."""
    return "20200810" if year == 2019 else f"{year + 1}0620"

def cdx(url, frm, to=None, last=False):
    q = dict(url=url, output="json", fl="timestamp,original,statuscode", filter="statuscode:200", limit="-3" if last else "3")
    if frm: q["from"] = frm
    if to: q["to"] = to
    b = get("http://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(q))
    if not b: return []
    try: rows = json.loads(b.decode("utf-8"))
    except Exception: return []
    return [r for r in rows[1:]] if rows else []

def parse_teams(raw, kind):
    if raw[:2] == b"\x1f\x8b":                                               # the archive returns the gzip-compressed content as it was stored
        try: raw = gzip.decompress(raw)
        except Exception: return None
    txt = raw.decode("utf-8", errors="replace")
    if kind == "page":
        m = re.search(r"teamsData\s*=\s*JSON\.parse\('(.+?)'\)", txt)
        if not m: return None
        return json.loads(m.group(1).encode("utf-8").decode("unicode_escape"))
    try: d = json.loads(txt)
    except Exception: return None
    return d.get("teams") if isinstance(d, dict) else None

def archived_url(L, y, kind):
    """Address of a page as the CDX interface of the Internet Archive returns it (the original field), rebuilt from the league, season and kind"""
    return f"https://understat.com/league/{L}/{y}" if kind == "page" else f"https://understat.com/getLeagueData/{urllib.parse.quote(LEAGUES[L])}/{y}"

def save(path, data):
    """Write bytes to path. An existing file with the same content is left alone; one with other content is kept unless --overwrite, and the new content goes beside it with .new before the extension"""
    if path.exists():
        if path.read_bytes() == data: return "unchanged"
        if not ARGS.overwrite:
            alt = path.with_name(path.stem + ".new" + path.suffix); alt.write_bytes(data)
            log(f"    {path.name} already exists with other content and is kept; the new content is in {alt.name} (--overwrite replaces it)")
            return "kept"
    path.write_bytes(data)
    return "written"

def manifest_bytes(manifest): return json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8")
OUT_SHOWN = OUT.relative_to(ROOT) if OUT.is_relative_to(ROOT) else OUT

if ARGS.rediscover:
    manifest = json.load(open(OUT / "manifest.json")) if (OUT / "manifest.json").exists() else {}
    log(f"Snapshots picked again by the original rules, output folder {OUT_SHOWN}")
else:
    manifest = {}                                                            # rebuilt entirely from the list and the raw archives
    SNAP = {f"{s['league']}_{s['season']}": s for s in json.load(open(SNAPSHOTS))["snapshots"]}
    log(f"Snapshots taken from {SNAPSHOTS.relative_to(ROOT)} ({len(SNAP)} league-seasons), output folder {OUT_SHOWN}")
rows_out = []
for n, (L, y) in enumerate(JOBS, 1):
    key = f"{L}_{y}"; cut = cutoff(y)
    page_url = f"understat.com/league/{L}/{y}"; api_url = f"understat.com/getLeagueData/{LEAGUES[L]}/{y}"
    choice = None
    if not ARGS.rediscover:
        log(f"[{n}/{len(JOBS)}] {key}, listed snapshot, {time.time() - t0:.0f} s so far")
        s = SNAP.get(key)
        if s is None or s["timestamp"] is None:
            log("    no snapshot listed for this league-season")
        else:
            kind, ts = s["kind"], s["timestamp"]; orig = archived_url(L, y, kind)
            fn = f"{key}_{ts}.{'html' if kind == 'page' else 'json'}"
            if (RAW / fn).exists():
                raw = (RAW / fn).read_bytes(); log("    raw archive already present, read from disk")
            else:
                raw = get(f"https://web.archive.org/web/{ts}id_/{orig}")
            if raw and parse_teams(raw, kind):
                choice = (kind, ts, orig, raw, ts >= cut)                      # after the end of the season exactly when the snapshot is not earlier than the cutoff, as with the from= of the CDX query
            else:
                log(f"    no team data could be parsed from the listed {kind} archive {ts}")
    else:
        log(f"[{n}/{len(JOBS)}] {key}, archives taken from {cut} after the end of the season, {time.time() - t0:.0f} s so far")
        done = manifest.get(key)
        if done and not done.get("missing") and done.get("after_season_end") and (RAW / done["file"]).exists():   # only a complete archive after the end of the season counts as done; all others are fetched again
            choice = (done["kind"], done["timestamp"], done["original"], (RAW / done["file"]).read_bytes(), done.get("after_season_end", True))
            log("    already present, download skipped")
        else:
            for kind, url, to in (("page", page_url, PAGE_LAST), ("api", api_url, None)):       # league page first, then the interface
                for ts, orig, _ in cdx(url, cut, to):
                    raw = get(f"https://web.archive.org/web/{ts}id_/{orig}")
                    if raw and parse_teams(raw, kind):
                        choice = (kind, ts, orig, raw, True); break
                    log(f"    no team data could be parsed from the {kind} archive {ts}, trying the next one")
                if choice: break
            if not choice:                                                                      # no archive after the end of the season, so the latest one is taken
                for kind, url, to in (("page", page_url, PAGE_LAST), ("api", api_url, None)):
                    for ts, orig, _ in reversed(cdx(url, None, to, last=True)):
                        raw = get(f"https://web.archive.org/web/{ts}id_/{orig}")
                        if raw and parse_teams(raw, kind):
                            choice = (kind, ts, orig, raw, False); break
                    if choice: break
    if not choice:
        log("    no usable archive, this league-season is missing"); manifest[key] = dict(missing=True); continue
    kind, ts, orig, raw, after = choice
    fn = f"{key}_{ts}.{'html' if kind == 'page' else 'json'}"
    save(RAW / fn, raw)
    teams = parse_teams(raw, kind); n_rows = 0; last_date = ""
    for tid, t in teams.items():
        for h in t["history"]:
            rows_out.append(dict(league=L, season=y, team_id=t["id"], team=t["title"], date=h["date"], h_a=h["h_a"],
                                 ppda_att=h["ppda"]["att"], ppda_def=h["ppda"]["def"], ppda_allowed_att=h["ppda_allowed"]["att"], ppda_allowed_def=h["ppda_allowed"]["def"],
                                 deep=h["deep"], deep_allowed=h["deep_allowed"], xG=h["xG"], xGA=h["xGA"], scored=h["scored"], missed=h["missed"], pts=h["pts"]))
            n_rows += 1; last_date = max(last_date, h["date"])
    per_team = sorted(len(t["history"]) for t in teams.values())
    manifest[key] = dict(kind=kind, timestamp=ts, original=orig, file=fn, after_season_end=after, n_teams=len(teams), n_team_matches=n_rows,
                         matches_per_team_min=per_team[0], matches_per_team_max=per_team[-1], last_match_date=last_date)
    log(f"    took the {kind} archive {ts}{'' if after else ' (not after the end of the season)'}, {len(teams)} teams, {n_rows} team-matches, {per_team[0]} to {per_team[-1]} matches per team, last match {last_date[:10]}")
    if not ARGS.rediscover and n_rows != SNAP[key]["n_team_matches"]:
        log(f"    the list records {SNAP[key]['n_team_matches']} team-matches for this snapshot, not {n_rows}")
    if ARGS.rediscover: save(OUT / "manifest.json", manifest_bytes(manifest))

save(OUT / "manifest.json", manifest_bytes(manifest))
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=list(rows_out[0].keys())); w.writeheader(); w.writerows(rows_out)
state = save(OUT / "team_match.csv", buf.getvalue().encode("utf-8"))
miss = [k for k, v in manifest.items() if v.get("missing")]
log(f"\nDone, {len(rows_out)} team-matches for team_match.csv ({state}), missing league-seasons {miss if miss else 'none'}, {time.time() - t0:.0f} s in all")
LOG.close()
