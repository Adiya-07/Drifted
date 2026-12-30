"""Build an isolated geography-only review catalog (never ranked or live)."""
import argparse,json
from pathlib import Path
from tools.india_geo_preview import build_preview
from tools.india_food_shadow import build_shadow, draft_questions as food_drafts

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--include-food",action="store_true",help="Also include the 25 earlier Food review prompts")
    a=p.parse_args()
    drafts=build_preview()["questions"]
    if a.include_food:
        drafts += [dict(q,category="food") for q in food_drafts()]
    result=build_shadow(a.out,drafts=drafts,category="geography")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
