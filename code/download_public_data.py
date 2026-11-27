"""
download_public_data.py, fetch the two openly licensed files used by the public replication
============================
Downloads the Understat match statistics (OpenML data set 43655, licence CC0) and the games table of
transfermarkt-datasets (licence CC0) into data/public/, and checks each file against the checksum of the copy the
paper was computed from. The games table is a maintained file, so a different checksum there is reported as a
warning and the replication can still be run; the merged panel the paper used is shipped as
results/public_replication_panel.csv.gz.

Input   none (network access to openml.org and to the transfermarkt-datasets file host)
Output  data/public/openml_43655/football_xg_match_stats.arff, data/public/transfermarkt_games/games.csv.gz

Usage
  python code/download_public_data.py

Last modified 2026-11-17
"""
import hashlib, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    dict(url="https://openml.org/data/v1/download/22102480/Football---Expected-Goals-Match-Statistics.arff",
         path=ROOT / "data" / "public" / "openml_43655" / "football_xg_match_stats.arff",
         md5="737a65e312af792124afef3bb2babaa7", strict=True),
    dict(url="https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/games.csv.gz",
         path=ROOT / "data" / "public" / "transfermarkt_games" / "games.csv.gz",
         md5="9d56854283f5d47601688ffbd3baaedd", strict=False),
]

def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

ok = True
for f in FILES:
    f["path"].parent.mkdir(parents=True, exist_ok=True)
    if not f["path"].exists():
        print("downloading", f["url"])
        req = urllib.request.Request(f["url"], headers={"User-Agent": "python-urllib"})
        with urllib.request.urlopen(req, timeout=120) as r, open(f["path"], "wb") as out:
            out.write(r.read())
    got = md5(f["path"])
    if got == f["md5"]:
        print("ok     ", f["path"].relative_to(ROOT), got)
    elif f["strict"]:
        print("MISMATCH", f["path"].relative_to(ROOT), got, "expected", f["md5"]); ok = False
    else:
        print("warning", f["path"].relative_to(ROOT), got, "differs from the copy used in the paper", f["md5"],
              "(the file is maintained upstream; numbers may differ slightly)")
sys.exit(0 if ok else 1)
