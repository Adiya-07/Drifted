"""Selected Global prompts. Original catalog records remain intact for scoring and review."""

from . import casual_geography, everyday, explore_review

# Each group is a rotation family. The menu category can differ from the source.
GROUPS = {
    "food": {
        "produce": {
            "casual-fruits": "Name a fruit.",
            "casual-vegetables": "Name a vegetable.",
            "p4-nuts-seeds": "Name an edible nut or seed.",
        },
        "kitchen": {
            "casual-spices-herbs": "Name a spice or herb used in cooking.",
            "p4-dairy": "Name a dairy product.",
            "p4-sauces": "Name a sauce or chutney.",
            "p6-cheeses": "Name a type of cheese.",
            "global12-food-cooking-method": "Name a method of cooking food.",
        },
        "meal": {
            "p4-breads": "Name a type of bread.",
            "p4-egg-dishes": "Name a dish made mainly with eggs.",
            "p4-rice-dishes": "Name a dish made with rice as a main ingredient.",
            "p6-pasta-shapes": "Name a shape or type of pasta.",
            "global12-food-seafood": "Name a type of seafood.",
            "global12-food-soup": "Name a soup.",
        },
        "sweet": {
            "p4-ice-cream": "Name an ice cream flavour.",
            "p7-cakes": "Name a type of cake.",
            "global12-food-candy": "Name a kind of candy or confection.",
            "global12-food-dessert": "Name a type of dessert.",
            "global12-food-cookie": "Name a type of cookie or biscuit.",
        },
        "drink": {
            "casual-drinks": "Name a non-alcoholic drink.",
            "global12-food-coffee": "Name a type of coffee drink.",
            "global12-food-soft-drink": "Name a kind of soft drink.",
        },
    },
    "cinema": {
        "genre": {
            "bulk-world-film-action": "Name an action film.",
            "bulk-world-film-comedy": "Name a comedy film.",
            "bulk-world-film-drama": "Name a drama film.",
            "bulk-world-film-horror": "Name a horror film.",
            "bulk-world-film-science-fiction": "Name a science fiction film.",
            "global12-cinema-cinema-animation": "Name an animated movie.",
            "global12-cinema-cinema-adventure": "Name an adventure movie.",
            "global12-cinema-cinema-crime": "Name a crime movie.",
        },
        "people": {
            "bulk-world-film-actor": "Name a movie actor.",
            "bulk-world-film-director": "Name a movie director.",
            "casual-film-crew": "Name a job involved in making a movie.",
        },
        "screen": {
            "bulk-world-films": "Name a film.",
            "casual-film-genres": "Name a movie genre.",
            "p4-tv-genres": "Name a type of television programme.",
        },
    },
    "music": {
        "performer": {
            "bulk-music-rappers": "Name a rapper.",
            "bulk-music-singers": "Name a singer.",
            "bulk-music-groups": "Name a band or music group.",
            "global12-music-music-dj": "Name a DJ.",
        },
        "instrument": {
            "bulk-music-guitarists": "Name a guitarist.",
            "bulk-music-pianists": "Name a pianist.",
            "bulk-music-drummers": "Name a drummer.",
        },
        "sound": {
            "casual-instruments": "Name a musical instrument.",
            "bulk-music-genres": "Name a music genre.",
            "bulk-music-composers": "Name a composer.",
        },
    },
    "nature": {
        "garden": {
            "casual-flowers": "Name a flower.",
            "p4-trees": "Name a type of tree.",
            "p4-insects": "Name an insect.",
        },
        "animals": {
            "casual-pets": "Name an animal people keep as a pet.",
            "p4-dog-breeds": "Name a breed of dog.",
            "p4-wild-mammals": "Name a wild mammal.",
            "p4-reptiles": "Name a reptile.",
            "global12-nature-feline": "Name a member of the cat family.",
            "global12-nature-snake": "Name a kind of snake.",
        },
        "sea": {
            "p4-fish": "Name a fish.",
            "p4-marine-animals": "Name an animal that lives in the sea.",
            "global12-nature-shark": "Name a kind of shark.",
        },
        "sky": {
            "p4-birds": "Name a bird.",
            "global12-nature-bird-of-prey": "Name a bird of prey.",
        },
    },
    "sports": {
        "players": {
            "bulk-sports-baseball": "Name a baseball player.",
            "bulk-sports-basketball": "Name a basketball player.",
            "bulk-sports-cricketers": "Name a cricketer from any country.",
            "bulk-sports-footballers": "Name a footballer who plays or played soccer.",
            "bulk-sports-tennis": "Name a tennis player.",
            "global12-sports-sports-boxing": "Name a boxer.",
        },
        "teams": {
            "bulk-sports-basketball-teams": "Name a basketball team.",
            "bulk-sports-clubs": "Name a soccer club or one of its teams.",
            "bulk-sports-cricket-teams": "Name a cricket team.",
        },
        "competition": {
            "bulk-sports-events": "Name a recurring sporting event.",
            "bulk-sports-leagues": "Name a sports league.",
        },
        "general": {
            "casual-sports": "Name a sport.",
            "p6-sports-equipment": "Name a piece of equipment used in sports.",
            "global12-sports-ball-game": "Name a sport played with a ball.",
        },
    },
    "science": {
        "body": {
            "p6-human-bones": "Name a bone in the human body.",
            "global12-science-organ": "Name a body organ.",
            "global12-science-vitamin": "Name a vitamin or form of a vitamin.",
            "global12-science-muscle": "Name a muscle or type of muscle.",
        },
        "world": {
            "p5-elements": "Name a chemical element.",
            "global12-science-mineral": "Name a mineral.",
            "global12-science-rock": "Name a type of rock.",
            "global12-science-storm": "Name a type of storm.",
            "global12-science-star": "Name a star or a type of star.",
        },
        "measure": {
            "global12-science-length-unit": "Name a unit of length.",
            "global12-science-time-unit": "Name a unit of time.",
            "global12-science-measuring-instrument": "Name an instrument used to measure something.",
            "global12-science-mass-unit": "Name a unit of mass or weight.",
        },
        "shapes": {
            "global12-science-polygon": "Name a polygon or a type of polygon.",
        },
    },
    "lifestyle": {
        "outfit": {
            "casual-clothing": "Name a piece of clothing.",
            "casual-footwear-types": "Name a type of footwear.",
            "p4-headwear": "Name something designed to be worn on the head.",
            "p4-jewellery": "Name an item of jewellery.",
            "p4-bags": "Name a type of bag used to carry things.",
        },
        "home": {
            "casual-kitchen": "Name a kitchen utensil or appliance.",
            "p4-furniture": "Name a piece of furniture.",
            "p6-household-appliances": "Name a household appliance.",
            "p7-rooms": "Name a type of room in a building.",
            "p4-cleaning": "Name a tool or appliance used for cleaning.",
        },
        "things": {
            "casual-stationery-items": "Name a stationery item.",
            "p4-hand-tools": "Name a hand tool used to repair or build things.",
            "p4-grooming": "Name a tool or product used for personal grooming.",
            "p6-containers": "Name a type of container used to store things.",
            "p7-fabrics": "Name a type of fabric.",
        },
        "daily": {
            "casual-vehicles": "Name a type of vehicle used on roads.",
            "p6-jobs": "Name a job or profession.",
            "global12-lifestyle-shop": "Name a type of shop.",
            "global12-lifestyle-structure": "Name a type of building.",
        },
    },
    "culture": {
        "arts": {
            "global-culture-painters": "Name a painter.",
            "global-culture-paintings": "Name a painting.",
            "global-culture-crafts": "Name a traditional handicraft or craft technique.",
            "global12-culture-art-form": "Name a form of artistic expression.",
            "global12-culture-performing-art": "Name a form of performing art.",
        },
        "world": {
            "global-culture-religions": "Name a religion.",
            "global-culture-religious-holidays": "Name a religious holiday or festival.",
            "global-culture-languages": "Name a language people speak.",
            "global-culture-costumes": "Name a traditional costume or garment.",
        },
    },
    "language": {
        "double": {
            "global12-language-double-ee": "Name an English word containing 'ee'.",
            "global12-language-double-ll": "Name an English word containing 'll'.",
            "global12-language-double-oo": "Name an English word containing 'oo'.",
            "global12-language-double-ss": "Name an English word containing 'ss'.",
            "global12-language-double-tt": "Name an English word containing 'tt'.",
        },
        "letter": {
            "global12-language-letter-j": "Name an English word containing the letter J.",
            "global12-language-letter-x": "Name an English word containing the letter X.",
            "global12-language-letter-z": "Name an English word containing the letter Z.",
            "global12-language-letter-q": "Name an English word containing the letter Q.",
        },
        "length": {
            "global12-language-length-4": "Name an English word with exactly 4 letters.",
            "global12-language-length-5": "Name an English word with exactly 5 letters.",
            "global12-language-length-7": "Name an English word with exactly 7 letters.",
        },
        "start": {
            "global12-language-prefix-re": "Name an English word beginning with 're'.",
            "global12-language-prefix-un": "Name an English word beginning with 'un'.",
            "global12-language-prefix-pre": "Name an English word beginning with 'pre'.",
            "global12-language-prefix-mis": "Name an English word beginning with 'mis'.",
        },
        "end": {
            "global12-language-suffix-ful": "Name an English word ending in 'ful'.",
            "global12-language-suffix-less": "Name an English word ending in 'less'.",
            "global12-language-suffix-able": "Name an English word ending in 'able'.",
            "global12-language-suffix-ness": "Name an English word ending in 'ness'.",
        },
        "other": {
            "global12-language-punctuation": "Name a punctuation mark.",
            "global12-language-palindrome": "Name an English word that reads the same forwards and backwards.",
        },
    },
    "gaming": {
        "general": {
            "p4-board-games": "Name a game played on a board.",
            "p4-card-games": "Name a card game.",
            "p4-game-genres": "Name a genre of video game.",
            "global12-gaming-all-video-games": "Name a video game.",
            "global12-gaming-platforms": "Name a gaming platform or console.",
        },
        "competition": {
            "global12-gaming-gaming-fighting": "Name a fighting game.",
            "global12-gaming-gaming-sports": "Name a sports video game.",
            "global12-gaming-gaming-racing": "Name a racing game.",
            "global12-gaming-gaming-first-person-shooter": "Name a first-person shooter.",
        },
        "genre": {
            "global12-gaming-gaming-role-playing": "Name a role-playing video game.",
            "global12-gaming-gaming-puzzle": "Name a puzzle video game.",
            "global12-gaming-gaming-adventure": "Name an action-adventure game.",
            "global12-gaming-gaming-platform-android": "Name a game you can play on Android.",
        },
    },
    "literature": {
        "story": {
            "global-culture-fairy-tales": "Name a fairy tale.",
            "global-culture-mythical-creatures": "Name a mythical creature.",
            "global-culture-epics": "Name an epic poem.",
        },
        "myth": {
            "global-culture-greek-myth": "Name a figure from Greek mythology.",
            "global-culture-norse-myth": "Name a Norse deity.",
        },
        "books": {
            "global12-literature-author": "Name a writer.",
            "global12-literature-fiction": "Name a type of fiction.",
            "global12-literature-poem": "Name a form of poem.",
        },
    },
    "geography": casual_geography.GROUPS,
}

for key, bank in everyday.banks().items():
    GROUPS[bank["category"]].setdefault(bank["family"], {})[key] = bank["prompt"]


# Preserve the curated labels for future reinstatement. Only expose active rows.
GROUPS = {theme: {family: {key: prompt for key, prompt in rows.items()
                           if key not in explore_review.PAUSED}
                  for family, rows in families.items()}
          for theme, families in GROUPS.items()}


MENU = {key: (theme, family, prompt)
        for theme, groups in GROUPS.items()
        for family, rows in groups.items()
        for key, prompt in rows.items()}


def playable(questions, mapping):
    """Use shallow presentation copies. Keep answers and stable question IDs."""
    for q in questions:
        key = q['id']
        if mapping[key] == 'regional':
            yield q
        elif key in MENU:
            theme, family, prompt = MENU[key]
            yield dict(q, category=theme, practice_prompt=prompt,
                       practice_family=theme + '-' + family)
