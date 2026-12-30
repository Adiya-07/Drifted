"""Original Explore prompts derived from explicitly scoped catalog memberships.

The source catalogs are unchanged. The derived prompts exist only in the
unranked beta and use the parent familiarity tier as a provisional estimate.
"""
from hashlib import sha256
import re

from . import estimates
from .catalog import normalize


def words(name):
    return re.findall(r"[A-Za-z]+", name)


def one_word(name):
    return re.fullmatch(r"[A-Za-z]+", name) is not None


def several_words(name):
    return len(name.split()) >= 2


# Scope wording describes the actual operation; aliases identify the same
# entity without independently having to satisfy the canonical spelling rule.
# Country intersections use unique common English country names. We do not
# intersect people or film records on names alone.
RULES = (
    ("africa-neighbours", "p4-africa", "global-geo-four-neighbours", None,
     "You're planning an African road trip. Name a country with at least four land neighbours."),
    ("europe-euro", "casual-europe", "global-geo-euro-countries", None,
     "You've got euros in your wallet. Name a European country where the euro is the listed primary currency."),
    ("capital-multiword", "global-geo-capitals", None, several_words,
     "Your passport needs a stamp. Name a national capital whose common name has two or more words."),
    ("one-word-film", "bulk-world-films", None, one_word,
     "One word on the marquee. Name a film with a single-word title using English letters."),
    ("one-word-tamil-film", "india-films-tamil", None, one_word,
     "Name a Tamil-language film whose listed Roman-letter title is one word."),
    ("the-horror-film", "bulk-world-film-horror", None, lambda n:n.lower().startswith("the "),
     "Something spooky is on tonight. Name a horror film whose title begins with 'The'."),
    ("elements-ium", "p5-elements", None, lambda n:n.lower().endswith("ium"),
     "Find an element on the periodic table whose English name ends in 'ium'."),
    ("job-ending", "p6-jobs", None, lambda n:n.lower().endswith(("er","or","ist")),
     "Fill in the occupation field. Name a job that ends in 'er', 'or' or 'ist'."),
    ("multiword-kitchen", "casual-kitchen", None, several_words,
     "There's space for one more utensil or appliance. Give one with a name of two or more words."),
    ("multiword-dog", "p4-dog-breeds", None, several_words,
     "At the dog show, name a breed whose common English name has at least two words."),
    ("long-fabric", "p7-fabrics", None, lambda n:one_word(n) and len(n)>=6,
     "Check the tailor's label. Name a fabric with a one-word English name of at least six letters."),
    ("dosa-variety", "p4-dosa-types", None, lambda n:several_words(n) and n.lower().endswith("dosa"),
     "At the tiffin shop, order a variety with at least two words ending in 'dosa'."),
    ("one-word-dance", "p4-indian-dances", None, lambda n:len(n.split()) == 1,
     "The cultural programme has a one-word slot. Name an Indian dance form with a one-word listed name."),
    ("multiword-saree", "p41-south-sarees", None, several_words,
     "Choose a South Indian saree variety whose listed name has two or more words."),
    ("bank-name", "india-lifestyle-bank", None, lambda n:"bank" in n.lower().split(),
     "Name a bank based in India with 'Bank' as a separate word in its name."),
    ("united-club", "bulk-sports-clubs", None, lambda n:"united" in words(n.lower()),
     "Name a soccer club or team with “United” as a separate word in its name."),
    ("multiword-street-food", "india-street-food", None, several_words,
     "Order an Indian street food with two or more words in its listed name."),
    ("band-the", "bulk-music-groups", None, lambda n:n.lower().startswith("the "),
     "The concert poster begins with 'The'. Name a musical group whose name starts that way."),
    ("single-singer-name", "bulk-music-singers", None, one_word,
     "Name a singer whose listed performing name is one word using English letters."),
)

# Alternate presentation of the same broad scope. Keep the persisted prompt
# unchanged so daily history, study fingerprints and estimates stay stable.
SCENARIOS = {
    "casual-fruits": "You're filling a fruit basket. Which fruit goes in it?",
    "casual-vegetables": "The market is closing. Pick a vegetable for dinner.",
    "casual-kitchen": "Look around the kitchen. Name a utensil or appliance.",
    "p4-pulses": "The pressure cooker is ready. Name a pulse or legume used in cooking.",
    "p4-sauces": "A dish needs something on the side. Name a sauce or chutney.",
    "p4-breads": "There's room in the bread basket. Name a type of bread.",
    "p4-dairy": "Open the fridge. Name a dairy product.",
    "p4-ice-cream": "The ice cream counter has one empty slot. Pick a flavour.",
    "p42-south-payasam": "Dessert at a South Indian feast. Name a type of payasam.",
    "p42-biryani": "Pick a regional style of Indian biryani for the menu.",
    "india-tamil-food": "You're planning a Tamil Nadu feast. Name a dish from Tamil Nadu.",
    "india-kerala-food": "You're putting together a Kerala menu. Name a dish from Kerala.",
    "india-traditional-drinks": "Something to sip. Name a traditional Indian drink.",
    "p4-breakfast-india": "It's breakfast time. Name a dish commonly eaten for breakfast in India.",
    "casual-stationery-items": "Pack a pencil case or desk drawer. Name a stationery item.",
    "p4-cleaning": "Time for a clean-up. Name a cleaning tool or appliance.",
    "p4-bags": "You're packing up. Name a type of bag used to carry things.",
    "p4-grooming": "You're getting ready. Name a grooming tool or product.",
    "p4-headwear": "Finish an outfit. Name something designed to be worn on the head.",
    "p6-jobs": "What could someone put in the occupation field of a form?",
    "p6-household-appliances": "Walk through a house. Name a household appliance.",
    "p7-rooms": "Draw the floor plan of a building. Name a type of room.",
    "p4-board-games": "It's game night. Name a game played on a board.",
    "p4-card-games": "Someone has a deck of cards. Name a card game.",
    "p6-sports-equipment": "Pack a sports bag. Name a piece of sports equipment.",
    "p4-dog-breeds": "You're at a dog show. Name a breed of dog.",
    "p4-birds": "Look up from the birdwatching hide. Name a bird.",
    "p4-marine-animals": "Dive below the waves. Name an animal that lives in the sea.",
    "p4-reptiles": "Visit the reptile house. Name a reptile.",
    "p4-fish": "What fish might you find in water?",
    "p4-trees": "Walk through a forest or garden. Name a type of tree.",
    "p41-south-temples": "Plan a pilgrimage in South India. Name a Hindu temple there.",
    "religion-tamil-temples": "Plan a temple visit in Tamil Nadu. Which Hindu temple would you visit?",
    "p41-south-festivals": "Mark the calendar. Name a festival celebrated in South India.",
    "p41-south-dances": "You're arranging a cultural programme. Name a dance form from South India.",
    "p41-south-sarees": "Choose a traditional saree variety from South India for an exhibition.",
    "p42-south-crafts": "Browse a craft fair. Name a traditional craft from South India.",
    "p42-south-forts": "Plan a trip through South India. Name a fort there.",
    "p42-south-airports": "Book a flight in South India. Name an airport there.",
    "p41-south-singers": "Pick a voice for your playlist. Name someone who has sung in South Indian films.",
    "p41-south-composers": "Your South Indian film needs music. Name a composer who's worked in South Indian films.",
    "india-films-tamil": "The cinema is showing Tamil originals tonight. Name a film originally made in Tamil.",
    "india-films-telugu": "Pick something for a Telugu film night. Name a film originally made in Telugu.",
    "india-films-malayalam": "Pick a Malayalam original for movie night.",
    "india-films-kannada": "Pick a Kannada original for movie night.",
    "bulk-world-film-director": "Who's behind the camera? Name someone credited as a film director.",
    "bulk-world-film-actor": "You're making a cast list. Name an actor credited in a film.",
    "bulk-world-film-horror": "It's midnight at the cinema. Name a horror film.",
    "bulk-world-film-comedy": "Movie night needs a laugh. Name a comedy film.",
    "bulk-sports-cricketers": "Pick a player for your dream cricket XI. Name a cricketer from any country.",
    "bulk-sports-footballers": "Pick a player for a dream team. Name a footballer who plays or played soccer.",
    "bulk-sports-basketball": "You're building a basketball roster. Name a basketball player.",
    "bulk-sports-tennis": "The tennis draw is open. Name a tennis player.",
    "global-geo-capitals": "Pick a destination for a capital-city tour. Name a national capital.",
    "global-geo-rivers": "Follow a river on the map. Name a river anywhere in the world.",
    "global-geo-island-countries": "You'll arrive by sea or air. Name an island country.",
    "global-culture-mythical-creatures": "A mythical creature steps out of a story. Which one?",
    "global-culture-fairy-tales": "Open a book of fairy tales. Name a fairy tale.",
    "global-culture-paintings": "Hang a named painting in your imaginary gallery.",
    "global-culture-architecture": "Design a city skyline. Name an architectural style.",
}


def extend(catalog, mapping):
    """Return a new mapping, mutating only the separate beta catalog."""
    by_id = {q["id"]: q for q in catalog["questions"]}
    if any(qid.startswith("challenge-") for qid in by_id):
        raise ValueError("Challenges already attached")
    mapping = dict(mapping)
    for key, parent_id, other_id, predicate, prompt in RULES:
        if parent_id not in by_id or (other_id and other_id not in by_id):
            continue
        parent = by_id[parent_id]
        other = by_id.get(other_id)
        inherited = estimates.for_question(parent)
        other_names = {normalize(a["name"]): a for a in other["answers"]} if other else {}
        members, tiers, eligible = [], {}, set()
        for answer in parent["answers"]:
            name = answer["name"]
            if predicate and not predicate(name):
                continue
            if other and normalize(name) not in other_names:
                continue
            if answer["id"] not in inherited:
                continue
            aid = "challenge-" + key + "-" + sha256(answer["id"].encode()).hexdigest()
            refs = set(answer["source_ids"])
            if other:
                refs.update(other_names[normalize(name)]["source_ids"])
            members.append({**answer, "id": aid, "source_ids": sorted(refs)})
            tiers[aid] = inherited[answer["id"]]
            eligible.add(answer["id"])
        if len(members) < 20 or set(tiers.values()) != set(estimates.POINTS):
            continue
        blocked_keys = {normalize(a["name"]) for a in parent["answers"] if a["id"] not in eligible}
        blocked_keys.update(normalize(alias["text"]) for a in parent["answers"] if a["id"] not in eligible
                            for alias in a["aliases"] if alias["basis"] == "reviewed")
        for answer in members:
            answer["aliases"] = [alias for alias in answer["aliases"] if normalize(alias["text"]) not in blocked_keys]
        qid = "challenge-" + key
        scope = parent.get("accepted_scope", "") + " The additional condition must hold for the listed canonical name."
        if other:
            scope = parent.get("accepted_scope", "") + " Both geographic conditions must hold in the source rosters."
        question = {
            "id": qid, "version": 1, "prompt": prompt, "category": parent["category"],
            "scope": parent["scope"], "as_of": parent.get("as_of", catalog["snapshot_date"]),
            "accepted_scope": scope.strip(), "expected_answers": len(members), "review_only": True,
            "source_ids": sorted({s for a in members for s in a["source_ids"]}),
            "answers": sorted(members, key=lambda a:a["id"]), "explore_tiers": tiers,
            "parent_questions": [parent_id] + ([other_id] if other_id else []),
            "suffixes": parent.get("suffixes", []),
        }
        catalog["questions"].append(question)
        mapping[qid] = mapping[parent_id]
    return mapping
