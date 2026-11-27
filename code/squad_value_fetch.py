"""
squad_value_fetch.py, download the valuations, appearances and players tables of transfermarkt-datasets and record checksums
============================
The analysis plan is plans/squad_value_strength.md, written on 2026-11-21 before any valuation was retrieved.
The three tables come from the same public file host as the games table that code/download_public_data.py fetches
(transfermarkt-datasets, CC0). Only the files are downloaded, nothing is cloned or installed. Files already present
are not downloaded again, only their checksums and row counts are recomputed.

Input   none (network access to the transfermarkt-datasets file host only)
Output  data/public/transfermarkt_values/, the three csv.gz files and manifest.json (size, MD5, download time, rows)

Usage
  python -u code/squad_value_fetch.py

Last modified 2026-11-23
"""
import gzip, hashlib, json, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "public" / "transfermarkt_values"; OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/"
FILES = ["player_valuations.csv.gz", "appearances.csv.gz", "players.csv.gz"]

def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

man_path = OUT / "manifest.json"
man = json.load(open(man_path)) if man_path.exists() else {}
for name in FILES:
    p = OUT / name
    if not p.exists():
        t0 = time.time(); print("downloading", BASE + name, flush=True)
        req = urllib.request.Request(BASE + name, headers={"User-Agent": "python-urllib"})
        with urllib.request.urlopen(req, timeout=300) as r, open(p, "wb") as out:
            n = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk: break
                out.write(chunk); n += len(chunk)
        man[name] = dict(url=BASE + name, downloaded_at=time.strftime("%Y-%m-%d %H:%M:%S"))
        print(f"  done, {n / 1e6:.1f} MB in {time.time() - t0:.0f} s", flush=True)
    with gzip.open(p, "rt", encoding="utf-8") as f:
        header = f.readline().strip(); rows = sum(1 for _ in f)
    man.setdefault(name, dict(url=BASE + name)).update(bytes=p.stat().st_size, md5=md5(p), rows=rows, columns=header.split(","))
    print(f"{name}  {p.stat().st_size / 1e6:.1f} MB  md5 {man[name]['md5']}  {rows} rows\n  columns {header}", flush=True)
json.dump(man, open(man_path, "w"), ensure_ascii=False, indent=1)
print("checksums written to", man_path.relative_to(ROOT))
