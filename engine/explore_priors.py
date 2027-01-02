"""Provisional Explore rewards. No player observations are created here."""
from collections import defaultdict
import unicodedata

from . import estimates, familiarity
from .catalog import normalize

# Internal keys common/familiar/rare/deep_cut/kodi display as
# Obvious/Familiar/Uncommon/Rare/Trench. Use the prompt, not a global fame score.
# Each row lists editorial adjustments. Unlisted answers retain their baseline.
COUNTRIES = {
    "coast": {
        "common": "IN US AU GB BR CA",
        "familiar": "CN JP ID LK PK MV NZ AE SG MY BD",
        "rare": "NG MM SD TZ KE DK FI NO IS IE BS HR QA CU MA JM",
        "deep_cut": "CD BJ GN CI SR BB BN SC MC WS BZ TO",
        "kodi": "ST TV KI NR FM KN KM",
    },
    "flag-count-3": {
        "common": "FR DE IT US GB",
        "familiar": "RU NL AU IE BE NZ MX AR NP",
        "deep_cut": "AM BA BJ BF BI BW CD CG CI DO EE GN LR LT LU ML MW NE RW SK SI SL TD TT YE",
        "kodi": "GD LI MH MR NR TM VC",
    },
    "flag-symbol-star": {
        "common": "US CN PK",
        "familiar": "AU NZ BR VN TR SG IL MY KP",
        "deep_cut": "AO AZ BA BF BI CD CF CV DJ DZ GQ HN JO LR LY MA MD MZ PG PY SN SR SS TJ TN UZ",
        "kodi": "DM FM GW KM KN MH NR SB ST TL TM TV",
    },
}

LABELS = {
    "geo-rule-capital-asia": {
        "common": "New Delhi|Tokyo|Beijing",
        "familiar": "Seoul|Bangkok|Singapore|Islamabad|Dhaka|Kathmandu|Abu Dhabi|Colombo|Kuala Lumpur|Jakarta",
        "deep_cut": "Baku|Bishkek|Manama|Naypyidaw|Phnom Penh|Ramallah|Tashkent|Tbilisi|Thimphu|Ulan Bator|Yerevan|Astana",
        "kodi": "Ashgabat|Bandar Seri Begawan|Dili|Dushanbe|Putrajaya|Sri Jayawardenepura Kotte|Vientiane",
    },
    "geo-rule-capital-europe": {
        "common": "London|Paris|Berlin|Rome",
        "familiar": "Madrid|Amsterdam|Moscow|Vienna|Lisbon|Athens|Dublin|Brussels",
        "deep_cut": "Belgrade|Bratislava|Bucharest|Minsk|Riga|Sarajevo|Sofia|Tallinn|Tirana|Valletta|Vilnius|Zagreb",
        "kodi": "Andorra la Vella|Chișinău|City of San Marino|Ljubljana|Podgorica|Skopje|Vaduz",
    },
    "geo-rule-currency-shared-names": {
        "common": "Euro|United States dollar",
        "familiar": "Indian rupee|British pound|Japanese yen",
        "deep_cut": "Central African CFA franc|West African CFA franc|Israeli new shekel|Jordanian dinar",
        "kodi": "Botswana pula|Eastern Caribbean dollar",
    },
    "geo-rule-places-in": {
        "common": "New Delhi|Delhi|Mumbai|Chennai|Bengaluru|Kolkata|Hyderabad|Pune",
        "familiar": ("Coimbatore|Ahmedabad|Jaipur|Ooty|Agra|Kochi|Mysuru|Madurai|Shimla|Guwahati|Puducherry|"
                     "Tirupati|Udaipur|Jodhpur|Gurugram|Noida|Nashik|Kozhikode|Ayodhya|Haridwar|Rishīkesh|"
                     "Bhubaneswar|Jammu|Salem|Vijayawada|Gangtok|Shillong|Naini Tāl|Ranchi|Gwalior"),
        "deep_cut": ("Achalpur|Abohar|Barāra|Khairtal|Kansāpur|Sisauli|Kherli|Asāra|Sārni|Vadgaon|Belpahar|"
                     "Bhauri|Mahna|Bhuwāna|Tapa|Siraspur|Kundli|Kādīpur|Burāri|Rāni Khera|Begampur|"
                     "Bāprola|Hashtsāl|Rijokri|Mukandpur|Tighri|Gokalpur|Mandoli|Bābarpur|Kondli|Tilpat|"
                     "Dasnapur|Quthbullapur|Adampur|Williamnagar|Sumerpur|Mehidpur|Bada Malhera|Jirapur"),
        "kodi": ("Abdu Rahiman Nagar|Abhayāpuri|Chāndāmeta|Wānādongri|Mūllānpur|Pehlādpur Bāngar|"
                 "Auhammadpur Mājri|Pūth Kalān|Kamaruddinnagar|Malakpur Kohi Rangpur|Kirāri Sulemānnagar|"
                 "Sāhibābād Daulotpur|Bhālswa Jahangirpur|Murādābād Pahāri|Jharoda Mazra Burāri"),
    },
    "global12-gaming-platforms": {
        "common": "PC|PlayStation|Xbox|PlayStation 5|Nintendo Switch",
        "familiar": "Android|PlayStation 4|PlayStation 3|PlayStation 2|Xbox 360|Microsoft Windows|Wii",
        "deep_cut": "Linux|PlayStation Vita|Wii U|Nintendo Entertainment System|Super Nintendo Entertainment System|Nintendo GameCube|arcade video game machine",
        "kodi": "Commodore 64|Sega Saturn|Dreamcast|Atari 2600",
    },
    "global12-nature-ant": {
        "common": "fire ant|little black ant",
        "familiar": "army ant|carpenter ant|bulldog ant",
        "deep_cut": "Argentine ant|southern fire ant|slave-making ant|pharaoh ant|odorous house ant",
        "kodi": "Formica fusca|sanguinary ant|velvety tree ant|native gray ant",
    },
}


# Adjust recognisable titles and selected catalogue shorts independently of
# missing sitelinks. Keep the evidence-backed baseline for all other titles.
ANIMATION = {
    "common": "Shrek|Frozen|Toy Story|Finding Nemo",
    "familiar": "Spirited Away|The Hunchback of Notre Dame|Sonic the Hedgehog 3",
    "deep_cut": ("A Greyhound of a Girl|Alien Xmas|Ana y Bruno|Blue Giant|Benny's Bathtub|Black Butterflies|"
                 "Charlie the Wonderdog|Cliffside|Ella Bella Bingo|Endless Cookie|I Am Frankelda|"
                 "Little Houdini|Magic Candies|Memory Hotel|Mind My Mind|Moonbound|No.7 Cherry Lane|"
                 "Odd is an Egg|The Flying Sailor|The Czech Year|The Impossible Voyage|The Legend of the Titanic"),
    "kodi": ("A Crab in the Pool|Atoms in search of immateriality|Auto Fairy Tales|Broken Branches|"
             "Castle of Otranto|Deus Ex Baryon|Fifteen Children Space Adventure|Grandpa Planted a Beet|"
             "Hiroku: Defenders of Gaia|Kiki of Montparnasse|Monkey plays chess|Oilspot and Lipstick|"
             "The Cybernetic Grandma|The Fight Between the Snipe and the Clam"),
}


def reviewed(answers, groups, baseline=None):
    """Bind editorial names to canonical IDs and fail on drift or duplicate edits."""
    remaining = {a["name"]: a["id"] for a in answers}
    tiers = {a["id"]: "rare" for a in answers} if baseline is None else baseline.copy()
    for tier, labels in groups.items():
        for name in labels.split("|"):
            if tier not in estimates.POINTS or name not in remaining:
                raise ValueError(f"Invalid or duplicate Explore estimate: {name} / {tier}")
            tiers[remaining.pop(name)] = tier
    return tiers


def _city_key(name):
    # Only for comparing editorial labels. Never add these spellings to matching.
    return normalize("".join(ch for ch in unicodedata.normalize("NFD", name)
                             if not unicodedata.combining(ch)))


def _city_baseline(answers, catalog):
    source = next((q for q in catalog["questions"] if q["id"] == "p41-india-cities"), None)
    if not source:
        return None
    prior = estimates.for_question(source)
    candidates = defaultdict(set)
    for a in source["answers"]:
        if a["id"] in prior:
            candidates[_city_key(a["name"])].add(prior[a["id"]])
    unambiguous = {key: next(iter(values)) for key, values in candidates.items()
                   if len(values) == 1}
    return {a["id"]: unambiguous.get(_city_key(a["name"]), "rare") for a in answers}


def geography(key, answers, countries, catalog):
    qid = "geo-rule-" + key
    if key in COUNTRIES:
        edits = {tier: "|".join(countries[c]["name"] for c in codes.split())
                 for tier, codes in COUNTRIES[key].items()}
        baseline = None
        if key == "coast":
            # A population proxy helps for general country recall, not for flag designs.
            population = {r["name"]: r["population"] for r in countries.values()}
            ranks = familiarity.rank([population[a["name"]] for a in answers])
            baseline = {a["id"]: tier for a, tier in zip(answers, ranks)}
        return reviewed(answers, edits, baseline)
    if qid in LABELS:
        baseline = _city_baseline(answers, catalog) if key == "places-in" else None
        return reviewed(answers, LABELS[qid], baseline)
    # Historical rules outside the casual menu keep their original estimates.
    return {a["id"]: "rare" for a in answers}


# Only use these modifiers for reviewed source additions. Short generic answers
# keep the original estimates. Specificity never earns Trench on its own.
SUBTYPES = {
    "p4-birds": {"warbler", "sparrow", "shrike", "owl", "grouse", "wren", "sandpiper",
                 "oriole", "quail", "hawk", "thrush", "heron", "petrel", "gull", "grebe",
                 "swallow", "pigeon", "kingbird", "gallinule", "duck", "finch"},
    "p4-insects": {"beetle", "moth", "aphid", "louse", "weevil", "mealybug", "botfly",
                   "spittlebug", "whitefly", "lacewing", "grasshopper", "hornet"},
    "p4-wild-mammals": {"bat", "shrew", "myotis", "vole", "deermouse", "opossum",
                        "mole", "lemur", "mouse", "rat", "squirrel"},
    "global12-nature-bat": {"bat", "myotis"},
    "global12-nature-rodent": {"vole", "deermouse", "mouse", "rat", "squirrel"},
    "global12-nature-marsupial": {"opossum", "kangaroo", "wallaby", "bandicoot"},
}
GENERAL_NAMES = {"house sparrow", "barn owl", "snowy owl", "mallard duck",
                 "wood pigeon", "dung beetle", "lady beetle", "fruit bat",
                 "vampire bat", "house mouse", "black rat", "brown rat",
                 "red squirrel", "gray squirrel", "ring-tailed lemur"}


def expansion_tier(qid, name, source, transferred=None):
    if qid == "global-culture-languages" and source == "@global-culture-sign-languages":
        # Keep the sign language bank's independent ranking as a conservative
        # starting point. General language recall differs from specialist recall.
        return {"common": "rare", "familiar": "rare", "rare": "deep_cut",
                "deep_cut": "deep_cut", "kodi": "kodi"}.get(transferred, "rare")
    if source in {"expand-oewn-noun-animal", "expand-mdd-v2-5"}:
        label = name.casefold()
        words = label.split()
        if len(words) > 1 and words[-1] in SUBTYPES.get(qid, ()) and label not in GENERAL_NAMES:
            return "deep_cut"
    return "rare"
