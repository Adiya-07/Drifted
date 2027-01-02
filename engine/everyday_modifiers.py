"""Reviewed adjective groups for specific everyday answers in Global Explore."""

GROUPS = {
    "cleanliness": "dirty clean muddy dusty smelly wet damp washed unwashed",
    "fill": "empty full unopened",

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
    "decoration": [("multicolour", "Ribbon"), ("floral multicolour", "Flower"), ("multicolour", "Garland"), ("floral", "Rose"), ("craft", "Banner|Garland|Ribbon")],
    "souvenir": [("floral", "Flower")],
    "lost": [("pack", "Earbuds")],
    "under-bed": [("cleanliness", "Socks|Shoe|Clothes|Slipper|Sandal|Shirt"), ("fill", "Bottle|Water bottle"), ("pack", "Earbuds"), ("misplaced", "Shoe|Socks|Slipper|Sandal")],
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
        ("size", "Marble|Coin|Rock|Book|Toy|Doll"),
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
    "#count": ("pens", "pencils", "books", "magazines", "crayons", "coins", "marbles", "tickets",
                "pillows", "towels", "bath towels", "blankets", "chairs", "stools", "roses",
                "flowers", "balloons", "socks", "keys", "car keys", "bottles", "water bottles"),

    "string": ("lights", "fairy lights", "christmas lights", "balloons", "beads", "pearls"),
    "strand": ("lights", "fairy lights", "christmas lights", "beads", "pearls"),
    "box": ("crayons", "pencils", "tissues", "chocolates", "toys", "marbles", "books", "matches"),
    "packet": ("tissues", "stickers", "crayons", "pencils", "biscuits", "chips", "sweets"),
    "strip": ("paper", "cardboard", "fabric", "tape", "ribbon"),
    "piece": ("paper", "cardboard", "fabric", "ribbon", "string", "chalk"),
    "pair": ("shoes", "sneakers", "boots", "socks", "earbuds", "glasses", "spectacles",
             "slippers", "sandals", "earphones", "headphones", "earrings", "gloves",
             "scissors", "trousers", "jeans", "sunglasses", "flip flops"),
    "bunch": ("keys", "flowers", "roses", "balloons", "grapes"),
    "bouquet": ("flowers", "roses"),
    "stack": ("books", "magazines", "newspapers", "papers", "plates", "cards", "coins"),
    "pile": ("laundry", "comics", "comic books", "books", "magazines", "papers", "clothes", "shoes", "leaves", "coins"),
    "pack": ("cards", "stickers", "pencils", "pens", "tissues", "crayons"),
    "set": ("car keys", "house keys", "bike keys", "room keys", "door keys", "keys", "pens", "pencils", "markers", "cards", "tools"),
    "roll": ("paper", "wrapping paper", "tape", "ribbon", "toilet paper"),
    "sheet": ("paper", "wrapping paper", "cardboard", "glass"),
}


def compile_collections(answers):
    from .catalog import normalize
    labels = {normalize(text) for a in answers
              for text in [a["name"], *(alias["text"] for alias in a["aliases"])]}
    return {word: sorted(matches) for word, options in COLLECTIONS.items()
            if (matches := labels.intersection(map(normalize, options)))}


# Reviewed subtypes may inherit a broad answer only in these contexts.
# A local name (e.g. Train ticket) always takes precedence over Ticket.
SUBTYPES = (
    ("school-bag gift pocket lost under-bed write bookmark library", "Pen",
     "ballpoint pen|ballpoint pens|ball pen|gel pen|gel pens|ink pen|fountain pen|fountain pens"),
    ("hotel", "Key", "room key|room keys|hotel key|hotel keys"),
    ("lost pocket under-bed school-bag", "Key",
     "car key|car keys|bike key|bike keys|door key|door keys|house key|house keys|front door key|front door keys|room key|room keys|hotel key|hotel keys"),
    ("pocket lost bookmark collect souvenir", "Ticket",
     "cinema ticket|cinema tickets|movie ticket|movie tickets|bus ticket|bus tickets|train ticket|train tickets|concert ticket|concert tickets|flight ticket|flight tickets"),
    ("gift school-bag pocket lost under-bed play-music", "Phone",
     "smartphone|smartphones|mobile phone|mobile phones|cell phone|cell phones|iphone|android phone"),
    ("gift school-bag pocket lost under-bed play-music", "Earbuds",
     "airpods|ear buds|in ear buds"),
    ("hotel lost under-bed", "Towel", "bath towel|bath towels|hand towel|hand towels|beach towel|beach towels"),
    ("hotel", "Sheet", "bed sheet|bed sheets|fitted sheet|fitted sheets"),
    ("seat garden", "Bench", "park bench|garden bench|bus stop bench"),
    ("seat hotel", "Sofa", "couch|settee|loveseat"),
    ("collect", "Stamp", "postage stamp|postage stamps|mail stamps"),
    ("collect", "Coin", "foreign coin|foreign coins|gold coins|silver coins"),
    ("collect", "Comic book", "comics|comic books"),
    ("gift collect", "Teddy bear", "stuffed teddy bear|plush teddy bear|teddy"),
    ("garden", "Pot", "flowerpot|plant pot|clay pot|clay flowerpot|terracotta pot"),
    ("garden bookmark", "Leaf", "maple leaf|oak leaf|maple leaves|oak leaves"),
    ("decoration wrap gift", "Ribbon", "satin ribbon|satin ribbons|paper ribbon|paper ribbons"),
    ("pocket lost school-bag under-bed", "USB drive", "thumb drive|flash drive|pen drive|usb stick"),
)


def add_subtypes(key, answers):
    from .catalog import normalize
    by_name = {a["name"]: a for a in answers}
    taken = {normalize(label) for a in answers
             for label in [a["name"], *(x["text"] for x in a["aliases"])]}
    pending = {}
    for scopes, name, variants in SUBTYPES:
        if key.removeprefix("everyday-") not in scopes.split() or name not in by_name:
            continue
        for variant in variants.split("|"):
            token = normalize(variant)
            if token in taken:
                continue
            if token in pending:
                if pending[token] != name:
                    raise ValueError(f"Conflicting subtype: {key} {variant}")
                continue
            pending[token] = name
            by_name[name]["aliases"].append(dict(text=variant, basis="reviewed"))
