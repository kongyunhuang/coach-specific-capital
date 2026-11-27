"""
download_statsbomb_open.py, fetch the 2015/16 match lists and event files of the five leagues in StatsBomb Open Data
============================
Downloads the match lists and the event file of every match of the Premier League, LaLiga, Serie A, Ligue 1 and the
Bundesliga in 2015/16 from the public StatsBomb open-data repository. Match lists come from master, except the
Bundesliga list, which on master keeps only Bayer Leverkusen and is taken from commit b878744 of 2023-08-18 (306
matches; its event files are still on master). Event files are stored gzip-compressed; files already present are
skipped, so an interrupted run can simply be restarted. The files stay on your machine and are not part of this
repository.

Input   https://raw.githubusercontent.com/statsbomb/open-data/ (data/matches and data/events)
Output  data/public/statsbomb_open_2015_16/matches/<competition_id>_27.json, events/<match_id>.json.gz, download.log

Usage
  python code/download_statsbomb_open.py

Last modified 2026-11-20
"""
import gzip, json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/public/statsbomb_open_2015_16"; (OUT / "matches").mkdir(parents=True, exist_ok=True); (OUT / "events").mkdir(exist_ok=True)
BASE = "https://raw.githubusercontent.com/statsbomb/open-data/{ref}/data/{path}"
COMPS = {2: ("Premier League", "master"), 11: ("La Liga", "master"), 12: ("Serie A", "master"), 7: ("Ligue 1", "master"), 9: ("Bundesliga", "b878744c829ac326f4560fbab37e084b03abe44d")}
LOG = open(OUT / "download.log", "a")
def log(s):
    line = time.strftime("%H:%M:%S ") + s; print(line, flush=True); LOG.write(line + "\n"); LOG.flush()
def fetch(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "python-urllib", "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read(); return gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
        except Exception as e:
            if k == tries - 1: raise
            time.sleep(2 * (k + 1))
ids = []
for cid, (name, ref) in COMPS.items():
    f = OUT / "matches" / f"{cid}_27.json"
    if not f.exists(): f.write_bytes(fetch(BASE.format(ref=ref, path=f"matches/{cid}/27.json")))
    m = json.load(open(f)); ids += [x["match_id"] for x in m]; log(f"{name} 2015/16 match list, {len(m)} matches")
todo = [i for i in ids if not (OUT / "events" / f"{i}.json.gz").exists()]
log(f"{len(ids)} matches in total, {len(ids) - len(todo)} already present, {len(todo)} to download")
t0 = time.time(); done = [0]; fail = []
def one(i):
    try:
        b = fetch(BASE.format(ref="master", path=f"events/{i}.json")); assert b[:1] == b"[" and len(b) > 100000, "does not look like an event file"
        tmp = OUT / "events" / f"{i}.json.gz.part"
        with gzip.open(tmp, "wb", compresslevel=6) as g: g.write(b)
        tmp.rename(OUT / "events" / f"{i}.json.gz")
    except Exception as e:
        fail.append((i, repr(e)[:80]))
    done[0] += 1
    if done[0] % 50 == 0 or done[0] == len(todo):
        el = time.time() - t0; log(f"done {done[0]}/{len(todo)}, failed {len(fail)}, {el/60:.1f} min elapsed, about {el/done[0]*(len(todo)-done[0])/60:.1f} min to go")
with ThreadPoolExecutor(4) as ex: list(ex.map(one, todo))
n = len(list((OUT / "events").glob("*.json.gz"))); size = sum(p.stat().st_size for p in (OUT / "events").glob("*.json.gz")) / 1e9
log(f"Finished. The events folder holds {n} matches, {size:.2f} GB; {len(fail)} failed {fail[:5]}")
log(f"Folder {OUT}")
