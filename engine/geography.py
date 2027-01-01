"""Compile Global Explore answer banks from pinned country facts and place IDs."""
import csv
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable
import hashlib
import io
import json
from pathlib import Path
import unicodedata

from .catalog import normalize, require_id
from . import geo_relations, explore_priors

ROOT = Path(__file__).resolve().parents[1] / 'data/geography'
HASHES = {
    'facts.json': '975fa72c4918ca9bff839193d679974d6fbf4fcb8e70bd37e20a9d092af386e7',
    'countries.json': '8fbdf09e331c0d32ce0f93ffe5b04591f649da3a47ce8e7433bbafd6c8934a71',
    'cities.csv': 'dc9b3c019c6fad8bb9944c788fece3ada7ce9e139d01761c61645046fa931bd7',
}
SOURCES = {
    **geo_relations.SOURCES,
    'geo-country-v1': dict(url='https://github.com/mledoze/countries/tree/881564c02938cf1fcd91bc427726c33879013391',
                           licence='ODbL-1.0', attribution='mledoze/countries contributors, filtered and adapted by Drifted'),
    'geo-population-v1': dict(url='https://github.com/datasets/population/tree/e610dd48ca1c9eed941e0d5da3cb2fc284545449',
                              licence='CC BY 4.0', attribution='World Bank WDI SP.POP.TOTL, 2024 via DataHub'),
    'geo-vatican-v1': dict(url='https://www.vaticanstate.va/en/state-and-government/general-informations/population.html',
                           licence='Individual factual count', attribution='Vatican City State Governorate, 31 December 2024'),
    'geo-places-v1': dict(url='https://github.com/datasets/world-cities/tree/9e0e56d9ee26f21ff46684f87061b82ee9b2a68c',
                          licence='CC BY 4.0', attribution='GeoNames via DataHub world-cities, selected names and IDs'),
}
BORDER = 'Counts distinct land neighbours on the 195-state roster. Separately listed territories and maritime boundaries excluded.'
POP = '2024 World Bank estimates, with the Vatican resident count at year end.'
CAP = 'Listed capitals and seats of government, including multiple seats. Uses the country’s assigned region.'
CITY = 'GeoNames snapshot of larger populated places and government seats, including districts. Smaller places may be missing.'
REGIONS = ['Africa', 'Asia', 'Europe', 'North America', 'South America', 'Oceania']
CITY_CODES = 'IN RU PH TR IR UA PK PL MY TH CO VN NG NL EG ET PT BD KR CL PE GR NZ KE'.split()
ALIASES = {
    'Washington D.C.': ['Washington DC', 'Washington'], 'Ulan Bator': ['Ulaanbaatar'],
    'Sri Jayawardenepura Kotte': ['Sri Jayewardenepura Kotte', 'Kotte'],
    'Kyiv': ['Kiev'], 'Naypyidaw': ['Nay Pyi Taw'], 'Prague': ['Praha'],
    'Beijing': ['Peking'], 'Copenhagen': ['København'], 'Vienna': ['Wien'],
    'City of San Marino': ['San Marino'], "Saint John's": ['St Johns'],
    "St. George's": ["Saint George's"], 'Rome': ['Roma'], 'Lisbon': ['Lisboa'], 'Warsaw': ['Warszawa'],
}
CITY_ALIASES = {'1277333':['Bangalore'], '1264527':['Madras'], '1275339':['Bombay'],
                '1275004':['Calcutta'], '1261481':['New Delhi'], '1273865':['Kovai']}


def read_tables(root=ROOT):
    raw = {}
    for name, digest in HASHES.items():
        payload = (root / name).read_bytes()
        if hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError('Geography snapshot mismatch: ' + name)
        raw[name] = payload.decode('utf8')
    countries = json.loads(raw['countries.json'])
    facts = json.loads(raw['facts.json'])
    if set(facts) != set(countries) or len(countries) != 195:
        raise ValueError('Incomplete country roster')
    for code, row in countries.items():
        if facts[code].keys() & row.keys():
            raise ValueError('Conflicting country fields')
        row.update(facts[code])
        row['code'] = code
        borders = row['borders']
        if (code in borders or len(set(borders)) != len(borders)
                or any(code not in countries[n]['borders'] for n in borders)
                or row['population'] <= 0 or row['area'] <= 0 or row['region'] not in REGIONS):
            raise ValueError('Invalid country facts: ' + code)
    places, seen = defaultdict(list), set()
    for r in csv.DictReader(io.StringIO(raw['cities.csv'])):
        code, gid, name = r['country'], r['geonameid'], r['name']
        if code not in countries or gid in seen or not gid.isdigit() or not normalize(name):
            raise ValueError('Invalid GeoNames record')
        places[code].append((gid, name))
        seen.add(gid)
    return countries, places


@dataclass(frozen=True)
class Rule:
    key: str
    family: str
    prompt: str
    scope: str
    select: Callable[[dict], bool]
    output: str = 'country'
    sources: tuple = ()
    population: bool = False
    initial: str = ''
    currency_codes: frozenset[str] | None = None


def rules(countries):
    def add(key, family, text, scope, predicate, output='country'):
        return Rule(key, family, 'Name ' + text + '.', scope, predicate, output)

    yield add('coast', 'coast', 'a country with an ocean or sea coastline',
              'Open-ocean access through seas counts. Inland lakes including the Caspian Sea do not.',
              lambda x: x['coastal'])
    for n in (0, 2, 3, 4, 5, 6):
        yield add(f'borders-{n}', 'borders', f'a country with exactly {n} land neighbours',
                  BORDER, lambda x,n=n: len(x['borders']) == n)
    yield add('many-borders', 'borders', 'a country with more than five land neighbours',
              BORDER, lambda x: len(x['borders']) > 5)
    for code in 'CN RU BR DE FR IN ZA'.split():
        yield add('next-to-' + code.lower(), 'adjacent', 'a country sharing a land border with ' +
                  countries[code]['name'], BORDER, lambda x,c=code: c in x['borders'])
    for lo, hi in [(0,100000),(100000,1000000),(1000000,5000000),(5000000,10000000),
                   (10000000,25000000),(25000000,50000000),(50000000,100000000),(100000000,None)]:
        phrase = (f'under {hi:,}' if not lo else f'at least {lo:,}' if hi is None
                  else f'at least {lo:,} but under {hi:,}')
        yield add('population-' + str(lo), 'population', 'a country whose 2024 population was ' + phrase,
                  POP, lambda x,l=lo,h=hi: x['population'] >= l and (h is None or x['population'] < h))
    for lo, hi in [(0,1000),(1000,10000),(10000,50000),(50000,100000),(100000,500000),
                   (500000,1000000),(1000000,None)]:
        phrase = (f'under {hi:,}' if not lo else f'at least {lo:,}' if hi is None
                  else f'at least {lo:,} but under {hi:,}')
        yield add('area-' + str(lo), 'area', f'a country with a total area of {phrase} km²',
                  'Uses total area in the pinned country dataset.',
                  lambda x,l=lo,h=hi: x['area'] >= l and (h is None or x['area'] < h))
    for region in REGIONS:
        slug = region.lower().replace(' ', '-')
        yield add('capital-' + slug, 'capitals', f'a capital or government seat of a country in {region}',
                  CAP, lambda x,r=region: x['region'] == r, 'capital')
        if region in ('Africa','Europe','Asia'):
            yield add('inland-' + slug, 'inland', f'a landlocked country in {region}',
                      'Uses the assigned region. Caspian Sea access alone does not count as an ocean outlet.',
                      lambda x,r=region: x['region'] == r and not x['coastal'])
            yield add('coast-' + slug, 'coast', f'a country in {region} with a sea or ocean coastline',
                      'Uses the assigned region. Inland lakes excluded.',
                      lambda x,r=region: x['region'] == r and x['coastal'])
    yield add('capital-inland', 'capital-location', 'a capital or government seat of a landlocked country',
              CAP, lambda x: not x['coastal'], 'capital')
    yield add('capital-island', 'capital-location', 'a capital or government seat of an island country',
              CAP + ' Entirely on islands, excluding Australia.', lambda x: x['island'], 'capital')
    yield add('capital-large', 'capital-size', 'a capital of a country with at least 100 million people in 2024',
              CAP + ' ' + POP, lambda x: x['population'] >= 100000000, 'capital')
    yield add('capital-small', 'capital-size', 'a capital of a country with under a million people in 2024',
              CAP + ' ' + POP, lambda x: x['population'] < 1000000, 'capital')
    for code in CITY_CODES:
        label = countries[code]['name']
        if code in ('PH','NL'):
            label = 'the ' + label
        yield add('places-' + code.lower(), 'cities', 'a city, town or urban district in ' + label,
                  CITY, lambda x,c=code: x['code'] == c, 'place')

    for letter in 'ABCDKLMNPRSTV':
        yield Rule('seat-start-' + letter.lower(), 'seat-initial',
                   f'Name a capital or government seat starting with {letter}.',
                   CAP + ' The submitted spelling must start with the indicated letter.',
                   lambda _: True, 'capital', initial=letter)

    yield from geo_relations.additional_rules(countries, Rule)


def compile_bank(rule, countries, places):
    """Collapse homonyms only within this prompt. Reserve all canonical keys first."""
    records = {}
    claims = defaultdict(set)
    inputs = [(None, {})] if rule.output == 'language' else countries.items()
    for code, row in inputs:
        if not rule.select(row):
            continue
        if rule.output == 'country':
            choices = [(code, row['name'], row['aliases'])]
        elif rule.output == 'capital':
            choices = [(code + '-' + normalize(n), n, ALIASES.get(n, [])) for n in row['capitals']]
        elif rule.output == 'currency':
            choices = geo_relations.currency_choices(row)
        elif rule.output == 'language':
            choices = [(n, n, geo_relations.LANGUAGE_ALIASES.get(n, []))
                       for n in geo_relations.LANGUAGES[rule.key]]
        elif rule.output == 'place':
            choices = [(gid, n, CITY_ALIASES.get(gid, [])) for gid,n in places[code]]
        else:
            raise ValueError('Unsupported Geography output')
        for identity, name, aliases in choices:
            if rule.currency_codes is not None and identity not in rule.currency_codes:
                continue
            if rule.initial:
                # Filter individual spellings, including aliases, not whole countries.
                spellings = [s for s in [name, *aliases] if s.upper().startswith(rule.initial)]
                if not spellings:
                    continue
                name, *aliases = spellings
            key = normalize(name)
            if not key or len(name) > 120:
                raise ValueError('Invalid geography name')
            records.setdefault(key, (identity, name, code))
            plain = ''.join(c for c in unicodedata.normalize('NFD', name) if not unicodedata.combining(c))
            for alt in [*aliases, plain]:
                if normalize(alt) != key and normalize(alt):
                    claims[normalize(alt)].add((key, alt))
    aliases = defaultdict(list)
    for k, owners in sorted(claims.items()):
        if k not in records and len({key for key,_ in owners}) == 1:
            key, label = min(owners)
            aliases[key].append(dict(text=label, basis='reviewed'))
    answers = []
    for key, (identity, name, code) in sorted(records.items()):
        evidence = list(rule.sources) if rule.output == 'language' else ['geo-country-v1', *rule.sources]
        if rule.family == 'flags' and code == 'PS':
            evidence.remove(geo_relations.FACTBOOK)
            evidence.append('geo-ps-flag')
        if rule.output == 'place':
            evidence.append('geo-places-v1')
        if rule.population or rule.family in ('population','capital-size'):
            evidence.append('geo-vatican-v1' if code == 'VA' else 'geo-population-v1')
        aid = 'geo-rule-' + rule.key + '-' + hashlib.sha256(identity.encode()).hexdigest()[:24]
        answers.append(dict(id=aid, name=name, aliases=aliases[key], source_ids=evidence))
    return answers


def extend(catalog, mapping):
    countries, places = read_tables()
    ids = {q['id'] for q in catalog['questions']}
    prompts = {q['prompt'] for q in catalog['questions']}
    signatures = set()
    fresh = []
    for rule in rules(countries):
        qid = 'geo-rule-' + rule.key
        require_id(qid, 'geography question')
        answers = compile_bank(rule, countries, places)
        signature = frozenset(normalize(a['name']) for a in answers)
        if len(answers) < 6 or signature in signatures or qid in ids or rule.prompt in prompts:
            raise ValueError('Thin or duplicate Geography rule: ' + qid)
        signatures.add(signature)
        ids.add(qid)
        prompts.add(rule.prompt)
        # Regional colour rules predate the expanded vocabulary in facts.json.
        region_flag = rule.family == 'flags' and rule.key.split('-')[1] in {
            r.lower().split()[0] for r in REGIONS}
        fresh.append(dict(id=qid, category='geography', scope='global', prompt=rule.prompt,
                          geo_family=rule.family, accepted_scope=rule.scope, version=2 if region_flag else 1,
                          as_of=catalog['snapshot_date'], expected_answers=len(answers), answers=answers,
                          source_ids=sorted({s for a in answers for s in a['source_ids']}),
                          review_only=True, expanded_beta=True,
                          explore_tiers=explore_priors.geography(rule.key, answers, countries, catalog)))
    if any(catalog['sources'][s] != SOURCES[s] for s in SOURCES.keys() & catalog['sources'].keys()):
        raise ValueError('Geography source conflict')
    catalog['sources'].update(SOURCES)
    catalog['questions'].extend(fresh)
    mapping.update({q['id']:'global' for q in fresh})


def align_legacy(catalog):
    """Align border and euro rosters before assembling derived Explore challenges."""
    from .estimates import for_question
    countries, _ = read_tables()
    predicates = {'global-geo-euro-countries': geo_relations.primary_euro,
                  'global-geo-one-neighbour': lambda x: len(x['borders']) == 1,
                  'global-geo-four-neighbours': lambda x: len(x['borders']) >= 4}
    catalog['sources']['geo-country-v1'] = SOURCES['geo-country-v1']
    catalog['sources']['geo-euro-2026'] = SOURCES['geo-euro-2026']
    for q in catalog['questions']:
        if q['id'] not in predicates and q['id'] != 'global-geo-capitals':
            continue
        tiers = for_question(q)
        if q['id'] in predicates:
            euro = q['id'] == 'global-geo-euro-countries'
            rule = Rule(q['id'], 'currencies' if euro else 'borders', q['prompt'],
                        geo_relations.EURO_SCOPE if euro else BORDER, predicates[q['id']],
                        sources=('geo-euro-2026',) if euro else ())
            original = {normalize(a['name']): a for a in q['answers']}
            answers = []
            for a in compile_bank(rule, countries, {}):
                previous = original.get(normalize(a['name']))
                if previous:
                    a = {**previous, 'source_ids': sorted(set(previous['source_ids'] + a['source_ids']))}
                answers.append(a)
            q.update(accepted_scope=rule.scope, geo_family=rule.family)
        else:
            answers = []
            for a in q['answers']:
                if a['name'] == 'Nur-Sultan':
                    a = {**a, 'name':'Astana', 'source_ids':['geo-country-v1'],
                         'aliases':[v for v in a['aliases'] if normalize(v['text']) != 'astana']}
                answers.append(a)
        q.update(version=q['version'] + 1, answers=answers, expected_answers=len(answers),
                 expanded_beta=True, review_only=True,
                 source_ids=sorted({s for a in answers for s in a['source_ids']}),
                 explore_tiers={a['id']:tiers.get(a['id'], 'rare') for a in answers})
