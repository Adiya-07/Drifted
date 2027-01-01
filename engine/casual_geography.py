"""Player-facing Global Geography selection. The full catalog stays available for QA."""

# Add prompts deliberately. Compiling a new rule never opts it into play.
# Families keep similar prompts apart across seven-question dives.
GROUPS = {
    'regions': {
        'casual-asia': 'Name a country in Asia.',
        'casual-europe': 'Name a country in Europe.',
        'p4-africa': 'Name a country in Africa.',
        'global-geo-south-america': 'Name a country in South America.',
    },
    'cities': {
        'geo-rule-places-in': 'Name a city or town in India.',
        'global-geo-cities-us': 'Name a city or town in the US.',
        'global-geo-cities-jp': 'Name a city or town in Japan.',
        'global12-geography-cities-fr': 'Name a city or town in France.',
    },
    'water': {
        'global-geo-rivers': 'Name a river.',
        'global-geo-lakes': 'Name a natural lake.',
        'global-geo-seas': 'Name a sea.',
        'geo-rule-coast': 'Name a country with a coastline.',
    },
    'land': {
        'global-geo-mountains': 'Name a mountain.',
        'global-geo-deserts': 'Name a desert.',
        'global-geo-islands': 'Name an island.',
    },
    'flags': {
        'geo-rule-flag-count-3': 'Name a country with exactly three colours on its flag.',
        'geo-rule-flag-symbol-star': 'Name a country with a star on its flag.',
    },
    'money': {
        'geo-rule-currency-shared-names': 'Name a currency used in more than one country.',
        'global-geo-euro-countries': 'Name a country that uses the euro as its main currency.',
        'global-geo-dollar-countries': 'Name a country whose main currency is a dollar.',
    },
    'capitals': {
        'global-geo-capitals': 'Name a capital city.',
        'geo-rule-capital-asia': 'Name a capital city in Asia.',
        'geo-rule-capital-europe': 'Name a capital city in Europe.',
    },
    'names': {
        'global-geo-s-names': 'Name a country starting with S.',
        'global-geo-land-names': 'Name a country with “land” in its name.',
        'global-geo-ia-names': 'Name a country ending in “ia”.',
    },
    'places': {
        'global-geo-us-states': 'Name a US state.',
        'global-geo-island-countries': 'Name an island country.',
    },
}

PROMPTS = {qid: text for group in GROUPS.values() for qid, text in group.items()}
FAMILIES = {qid: family for family, group in GROUPS.items() for qid in group}


def playable(questions, mapping):
    """Filter offers only, preserving existing answer IDs and in-flight checks."""
    for q in questions:
        key = q['id']
        if q['category'] != 'geography' or mapping[key] != 'global':
            yield q
        elif key in PROMPTS:
            yield dict(q, practice_prompt=PROMPTS[key], geo_family=FAMILIES[key])
