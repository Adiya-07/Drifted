"""Reviewed adjective groups for specific everyday answers in Global Explore."""

GROUPS = {
    "craft": "handmade homemade personalised personalized",
    "misplaced": "missing lost stray",
    "audio": "wireless wired bluetooth",
    "eyewear": "reading prescription",
    "multicolour": "colourful colorful multicoloured multicolored",
    "pen-type": "permanent washable whiteboard",
    "floral": "fresh dried artificial silk",
    "pack": "single spare extra",
    "material-wood": "wooden wood",
    "material-glass": "glass",
    "material-paper": "paper",
    "colour": "black white red blue green yellow grey gray brown orange purple pink golden",
    "size": "large big huge small little tiny long short",
    "age": "old new vintage antique",
    "condition": "used broken spare extra",
    "comfort": "comfortable comfy soft padded cushioned",
    "frame": "wooden plastic metal steel iron bamboo",
    "fabric": "leather velvet fabric cotton",
    "paper": "folded torn crumpled loose blank lined printed",
    "plant": "dry dried fresh fallen pressed",
    "linen": "clean fresh spare extra fluffy soft",
    "jewellery": "gold silver diamond platinum",
    "collectible": "rare unusual cool interesting pretty beautiful shiny colourful colorful",
    "device": "portable wireless bluetooth digital",
    "height": "high low tall",
}

# Each target is a canonical name. Its listed aliases share the same rules.
RULES = {
    "decoration": [("floral multicolour", "Flower"), ("multicolour", "Garland"), ("floral", "Rose"), ("craft", "Banner|Garland|Ribbon")],
    "souvenir": [("floral", "Flower")],
    "lost": [("pack", "Earbuds")],
    "under-bed": [("pack", "Earbuds"), ("misplaced", "Shoe|Socks|Slipper|Sandal")],
    "pocket": [("pack", "Earbuds")],
    "seat": [
        ("colour age size frame comfort", "Chair|Bench|Stool|Seat|Armchair|Office chair|Dining chair|Rocking chair|Folding chair|Bar stool|Deck chair"),
        ("colour age size fabric comfort", "Sofa|Bean bag|Recliner|Cushion|Pillow|Bed|Mattress|Ottoman|Armchair"),
        ("height", "Wall|Stool|Bench|Step"),
        ("size", "Rock|Log|Stump|Box|Suitcase|Bucket|Crate"),
    ],
    "school-bag": [
        ("colour age condition size", "Pen|Pencil|Marker|Highlighter|Crayon|Eraser|Ruler|Pencil case|Pencil sharpener|Water bottle|Lunch box"),
        ("colour age condition", "Book|Textbook|Notebook|Folder|Calculator|Charger|School diary"),
        ("paper colour", "Paper|Worksheet|Test paper"),
        ("age", "Bus pass|Bus card|School ID|Library book|Comic|Wrapper"),
    ],
    "collect": [
        ("age collectible", "Rock|Shell|Coin|Stamp|Card|Postcard|Ticket|Photo|Marble|Toy|Watch|Book|Crystal|Gem|Bottle cap|Keychain|Sticker|Comic book|Car|Model car|Vinyl record|Magazine|Button|Pen|Doll|Figure"),
    ],
    "hotel": [
        ("colour linen size", "Towel|Pillow|Blanket|Sheet|Duvet|Pillowcase|Bathrobe"),
        ("age size comfort", "Bed|Chair|Sofa|Mattress"),
        ("condition", "Key|Key card|Toothbrush|Slipper"),
    ],
    "gift": [
        ("jewellery", "Ring|Necklace|Earring|Bracelet|Watch"),
        ("colour age size", "Watch|Phone|Bag|Wallet|Dress|Shirt|Sari|Toy|Doll|Teddy bear|Bike|Laptop|Car|Book|Pen|Scarf|Mug"),
        ("colour plant", "Flower|Rose"),
        ("device", "Headphones|Speaker"),
    ],
    "bookmark": [
        ("plant colour", "Leaf|Flower"),
        ("age paper", "Paper|Receipt|Ticket|Note|Envelope|Card|Postcard|Photo|Train ticket"),
        ("age colour condition", "Pencil|Pen|Ribbon|Feather|Ruler"),
    ],
    "garden": [
        ("colour plant", "Leaf|Flower|Rose|Branch"),
        ("colour size", "Butterfly|Bird|Insect|Ant|Caterpillar|Worm|Plant|Pot|Flower|Tree|Bush|Rock|Bee|Spider|Snail"),
        ("height age", "Tree|Bush|Fence"),
        ("colour frame", "Chair|Bench|Table|Fence|Gate"),
    ],
    "play-music": [
        ("age", "Phone|Radio|Speaker|Computer|Laptop|TV|Tablet|CD player|Record player|Stereo|Mp3 player|Cassette player|Walkman|IPod|Game console"),
        ("device", "Speaker|Radio|Headphones|Earbuds|CD player|Stereo"),
    ],
}


def compile_modifiers(key, answers, shared):
    """Include the resolved policy in the question fingerprint for private studies."""
    names = {answer["name"] for answer in answers}
    policy = {}
    rules = list(RULES.get(key.removeprefix("everyday-"), ()))
    rules.extend((" ".join(groups), name) for name, groups in shared.items())
    for groups, targets in rules:
        for name in targets.split("|"):
            if name not in names:
                raise ValueError(f"Unknown modifier target in {key}: {name}")
            allowed = policy.setdefault(name, {})
            for group in groups.split():
                for word in GROUPS[group].split():
                    if allowed.setdefault(word, group) != group:
                        raise ValueError(f"Ambiguous modifier in {key}: {word} {name}")
    return policy


# A quantity must agree with a known plural, including any preceding
# reviewed modifiers. Do not interpret an arbitrary "X of Y" as Y.
COLLECTIONS = {
    "pair": ("shoes", "sneakers", "boots", "socks", "earbuds", "glasses", "spectacles",
             "slippers", "sandals", "earphones", "headphones", "earrings", "gloves",
             "scissors", "trousers", "jeans", "sunglasses", "flip flops"),
    "bunch": ("keys", "flowers", "roses", "balloons", "grapes"),
    "bouquet": ("flowers", "roses"),
    "stack": ("books", "magazines", "newspapers", "papers", "plates", "cards", "coins"),
    "pile": ("books", "magazines", "papers", "clothes", "shoes", "leaves", "coins"),
    "pack": ("cards", "stickers", "pencils", "pens", "tissues", "crayons"),
    "set": ("keys", "pens", "pencils", "markers", "cards", "tools"),
    "roll": ("paper", "wrapping paper", "tape", "ribbon", "toilet paper"),
    "sheet": ("paper", "wrapping paper", "cardboard", "glass"),
}


def compile_collections(answers):
    from .catalog import normalize
    labels = {normalize(text) for a in answers
              for text in [a["name"], *(alias["text"] for alias in a["aliases"])]}
    return {word: sorted(matches) for word, options in COLLECTIONS.items()
            if (matches := labels.intersection(map(normalize, options)))}
