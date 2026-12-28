"""Build a fresh isolated Geography catalog for unranked local practice."""
import argparse
import json
from pathlib import Path

from tools.india_food_shadow import build_shadow as export_shadow, draft_questions as food_drafts
from tools.india_geography_preview import build_drafts, DATA
from engine.catalog import build_catalog


def build_shadow(out, base=DATA, *, include_food=False):
    drafts = build_drafts(build_catalog(base))["questions"]
    if include_food:
        drafts += [dict(q, category="food") for q in food_drafts()]
    return export_shadow(out, base, drafts=drafts, category="geography")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--include-food", action="store_true", help="Also include the earlier Food review banks")
    args = parser.parse_args()
    print(json.dumps(build_shadow(args.out, include_food=args.include_food), indent=2))


if __name__ == "__main__":
    main()
