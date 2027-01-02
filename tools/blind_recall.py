"""Build a standalone volunteer questionnaire. No answers, scoring or network."""
import argparse
import json
from pathlib import Path

from engine.catalog import question_fingerprint
from engine import casual_global
from tools.global_audit import runtime_catalog

FOCUS = ("global12-gaming-gaming-puzzle", "global12-gaming-gaming-racing",
         "global12-gaming-gaming-platform-android", "global12-gaming-gaming-role-playing",
         "global12-gaming-all-video-games", "bulk-world-films", "casual-vegetables",
         "casual-fruits", "everyday-under-bed", "everyday-decoration", "everyday-lost",
         "everyday-school-bag", "everyday-gift", "everyday-pocket")


def render(catalog):
    by_id = {q["id"]: q for q in catalog["questions"]}
    prompts = [dict(question_id=k, prompt=casual_global.MENU[k][2],
                    fingerprint=question_fingerprint(catalog, by_id[k])) for k in FOCUS]
    data = json.dumps(prompts, ensure_ascii=True).replace("<", "\\u003c")
    return Path(__file__).with_suffix(".html").read_text(encoding="utf8").replace("/*PROMPTS*/[]", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--beta-data", type=Path, default=Path("build/beta/data"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    catalog, _ = runtime_catalog(args.beta_data)
    with args.output.open("x", encoding="utf8") as f:
        f.write(render(catalog))


if __name__ == "__main__":
    main()
