"""Build or reopen an isolated local Explore beta with the bundled packs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil

import uvicorn

from tools.bulk_import import ROOT


def build(out):
    from tools import india_review, global_geo_preview, global_culture_preview
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp).resolve()
        print("Preparing Regional Explore…", flush=True)
        india_review.run(work / "regional")
        print("Preparing Global Geography and World Culture…", flush=True)
        global_geo_preview.run(work / "geo", work / "regional/data")
        global_culture_preview.run(work / "world", work / "geo/data")
        print("Checking cinema, sports and music answers…", flush=True)
        staged = work / "beta"
        subprocess.run([sys.executable, "-m", "tools.bulk_import", "--sports-pack",
                        "--music-pack", "--cinema-pack", "--base", str(work / "world/data"),
                        "--out", str(staged)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        for source in ("regional/review.json", "geo/global-geography-review.json",
                       "world/world-culture-review.json"):
            shutil.copy(work / source, staged)
        if out.exists():
            raise FileExistsError(out)
        staged.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/beta")
    parser.add_argument("--study", type=Path, help="Optional directory of private blind recall responses")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.exists():
        out.parent.mkdir(exist_ok=True, parents=True)
        build(out)
    report = json.loads((out / "bulk-report.json").read_text(encoding="utf8"))
    if not (out / "world-culture-review.json").exists():
        parser.error("Incomplete beta. Choose a fresh --out directory.")
    for kind in ("sports", "cinema", "music"):
        pins = ROOT / "docs/planning" / f"bulk-{kind}-pilot.json"
        for key, meta in json.loads(pins.read_text(encoding="utf8"))["sources"].items():
            if report["sources"].get(key, {}).get("sha256") != meta["sha256"]:
                parser.error("Pack mismatch. Choose a fresh --out directory.")
    from engine.api import create_app
    loader = None
    if args.study:
        from functools import partial
        from tools.culture_playtest import beta_samples
        loader = partial(beta_samples, directory=args.study)
    db = out / "build"
    app = create_app(practice_expansion=True, practice_study_loader=loader, data_dir=ROOT / "data", practice_data_dir=out / "data", rarity_db=db / "rarity.sqlite3",
                     reviews_db=db / "reviews.sqlite3", sessions_db=db / "sessions.sqlite3")
    uvicorn.run(app, host=args.host, port=args.port, proxy_headers=False)


if __name__ == "__main__":
    main()
