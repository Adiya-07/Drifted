"""Review-only Global Everyday Life repairs from Open English WordNet artifacts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools import global_wordnet_preview as common

ROOT = common.ROOT
PACK = ROOT / "docs/planning/global-wordnet/artifact.json"
SOURCE = "https://github.com/globalwordnet/english-wordnet/blob/main/src/yaml/noun.artifact.yaml"
BLOB = "3f4226e9ef38656f01a001a5340163d0b79eb802"
ROOTS = {
    "casual-clothing": {"03055525-n"},
    "casual-footwear-types": {"03385713-n", "03385972-n", "04261887-n"},
    "casual-kitchen": {"03625261-n", "03626258-n"},
    "p4-bags": {"02776042-n"},
    "p4-cleaning": {"03043932-n"},
    "p4-furniture": {"03410635-n"},
    "p4-hand-tools": {"03494245-n"},
    "p4-headwear": {"03507653-n"},
    "p4-jewellery": {"03602662-n"},
    "p5-trousers-shorts": {"04496264-n", "04212364-n"},
    "p6-containers": {"03099154-n"},
    "p6-household-appliances": {"03533443-n"},
    "p6-toys": {"03971038-n"},
    "p7-fabrics": {"03314753-n"},
    "p7-rooms": {"04112987-n"},
    "casual-stationery-items": {"04615925-n"},
}
SPEC = dict(source=SOURCE, blob=BLOB, schema="wordnet-artifact-review-v1", roots=ROOTS)

# Targeted regression probes, not a representative player accuracy survey.
PROBES = {
    "casual-clothing": (["ao dai", "tailcoat", "chador", "nightie", "kurta", "jumpsuit"], ["laundry", "blue", "coat hanger", "wardrobe"]),
    "casual-footwear-types": (["plimsoll", "baby shoe", "saddle shoe", "tennis shoe", "gum boot", "geta"], ["brake shoe", "Christmas stocking", "horseshoe", "hat"]),
    "casual-kitchen": (["stockpot", "chafing dish", "griddle", "stand mixer", "double boiler", "tandoor", "idli plate"], ["cloisonne", "feed steamer", "office chair", "soap"]),
    "p4-bags": (["book bag", "gunny sack", "kit bag", "wineskin", "grocery bag", "knapsack", "pannier"], ["air bag", "envelope", "gasbag", "sleeping bag"]),
    "p4-cleaning": (["besom", "whisk broom", "street broom", "swab", "dry mop", "squeegee"], ["soap", "detergent", "bleach", "washing powder"]),
    "p4-furniture": (["trundle bed", "china cabinet", "highchair", "fauteuil", "gateleg table", "filing cabinet", "bookshelf"], ["deathbed", "furniture style", "platen", "soda fountain"]),
    "p4-hand-tools": (["ball-peen hammer", "claw hammer", "Phillips screwdriver", "spade", "bradawl", "rat-tail file", "hex key"], ["sandblaster", "pestle", "nailfile", "powered drill"]),
    "p4-headwear": (["shower cap", "coronet", "yarmulke", "porkpie hat", "bicorn", "garrison cap", "kufi"], ["topknot", "wishing cap", "horse harness", "shoe"]),
    "p4-jewellery": (["sunburst", "wedding band", "drop earring", "breastpin", "ear wrap", "mangalsutra"], ["precious stone", "bugle", "metal", "shirt"]),
    "p5-trousers-shorts": (["bell-bottoms", "corduroys", "churidars", "toreador pants", "salopettes", "joggers"], ["underpants", "skirt", "denim", "Levi's"]),
    "p6-containers": (["matchbox", "pillbox", "shoebox", "hamper", "breadbox", "money box", "jar"], ["storage ring", "writing desk", "building", "automobile"]),
    "p6-household-appliances": (["garbage disposal", "cyclonic vacuum cleaner", "electric range", "rice steamer", "tumble dryer", "freezer", "water heater"], ["white goods", "buttonhole machine", "cookbook", "wood"]),
    "p6-toys": (["jumping jack", "stunt kite", "humming top", "seesaw", "glove puppet", "yo-yo"], ["Lego", "Meccano", "adult toy", "raw plastic"]),
    "p7-fabrics": (["damask", "cambric", "grosgrain", "moleskin", "worsted", "Jute", "mixed fabric"], ["yoke", "coat", "generic cloth", "olive drab"]),
    "p7-rooms": (["den", "boudoir", "furnace room", "morning room", "stockroom", "council chamber", "kitchen"], ["vehicle compartment", "cockpit", "elevator car", "entire hotel"]),
    "casual-stationery-items": (["ballpen", "quill pen", "red chalk", "fineliner", "paper clip", "notebook"], ["Sharpie", "computer", "sofa", "shirt"]),
}


def read_pack(pack=PACK):
    return common.read_pack(pack, **SPEC)


def verify_source(raw, pack=PACK):
    return common.verify_source(raw, pack, **SPEC)


def run(out, base=ROOT/"data"):
    return common.run(out, base, pack=PACK, probes=PROBES, **SPEC)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--base", type=Path, default=ROOT/"data")
    p.add_argument("--verify-source", type=Path)
    args = p.parse_args()
    if args.verify_source:
        print("Verified source records:", verify_source(args.verify_source))
    if args.out:
        print(json.dumps(run(args.out, args.base), indent=2))
    if not args.out and not args.verify_source:
        p.error("Specify --out or --verify-source")


if __name__ == "__main__":
    main()
