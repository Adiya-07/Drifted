"""Reviewed relationships and composable predicates over the Geography snapshot."""
from collections import Counter
from dataclasses import dataclass
from typing import Callable

FACTBOOK = 'geo-profile-v1'
SOURCES = {
    'geo-euro-2026': dict(url='https://www.consilium.europa.eu/en/policies/the-euro-facts-and-figures/',
                          licence='Factual membership', attribution='Council of the European Union'),
    'geo-ps-flag': dict(url='https://www.alquds.edu/wp-content/uploads/2023/06/Why_Study_in_Palestine_Guide.pdf#page=18',
                        licence='Factual colour labels', attribution='Al-Quds University'),
    'geo-eu-languages': dict(url='https://european-union.europa.eu/principles-countries-history/languages_en',
                             licence='Factual names', attribution='European Union'),
    'geo-un-languages': dict(url='https://languages.un.org/en/six-official-un-languages',
                             licence='Factual names', attribution='United Nations'),
    FACTBOOK: dict(url='https://github.com/factbook/factbook.json/tree/144d6977b2b01ac1cbd220de754c0a005616760b',
                   licence='CC0-1.0', attribution='World Factbook archive via factbook.json, selected fields'),
}
# Relationships are sets of country IDs. Full banks and capital projections are
# resolved from the shared roster at startup.
RELATIONS = {
    'danube': ('river', 'the Danube flows through or along the border of',
               'DE AT SK HU HR RS BG RO MD UA',
               'https://www.icpdr.org/danube-basin/danube-river-basin/danube-river-basin-overview-map'),
    'mekong': ('river', 'the Mekong flows through or along the border of',
               'CN MM LA TH KH VN', 'https://www.mrcmekong.org/mekong-river-basin/'),
    'alps': ('mountains', 'that contains part of the Alps', 'AT FR DE IT LI MC SI CH',
             'https://www.alpconv.org/en/home/'),
    'andes': ('mountains', 'that contains part of the Andes', 'AR BO CL CO EC PE VE',
              'https://www.unep.org/es/events/evento-de-onu-medio-ambiente/avances-de-la-agenda-estrategica-sobre-adaptacion-al-cambio'),
    'baltic': ('sea', 'with a Baltic Sea coast', 'DK SE FI RU EE LV LT PL DE',
               'https://stateofthebalticsea.helcom.fi/findings/activities/economic-impacts/'),
    'black-sea': ('sea', 'with a Black Sea coast', 'BG GE RO RU TR UA',
                  'https://www.un.org/Depts/los/LEGISLATIONANDTREATIES/black_sea.htm'),
    'nato': ('membership', 'that was a NATO member at the end of 2024',
             'AL BE BG CA HR CZ DK EE FI FR DE GR HU IS IT LV LT LU ME NL MK NO PL PT RO SK SI ES SE TR GB US',
             'https://www.nato.int/en/about-us/organization/nato-member-countries'),
    'portuguese': ('official-language', 'where Portuguese is an official language',
                   'AO BR CV GQ GW MZ PT ST TL',
                   'https://dgeconomia.gov.pt/servicos/comercio-internacional-e-relacoes-internacionais/multilaterais/comunidade-dos-paises-de-lingua-portuguesa.aspx'),
}
for key, (_, label, _, url) in RELATIONS.items():
    SOURCES['geo-' + key + '-v1'] = dict(url=url, licence='Individual factual relationships',
                                         attribution='Reviewed country relationships from ' + url.split('/')[2])

LANGUAGES = {
    'eu-languages': ('Bulgarian Croatian Czech Danish Dutch English Estonian Finnish French German '
                     'Greek Hungarian Irish Italian Latvian Lithuanian Maltese Polish Portuguese '
                     'Romanian Slovak Slovenian Spanish Swedish').split(),
    'un-languages': 'Arabic Chinese English French Russian Spanish'.split(),
}
LANGUAGE_ALIASES = {'Irish':['Gaeilge','Irish Gaelic'], 'Slovenian':['Slovene'],
                    'Spanish':['Español','Espanol'], 'German':['Deutsch'], 'French':['Français','Francais'],
                    'Portuguese':['Português','Portugues'], 'Dutch':['Nederlands']}

OCEANS = {
    'indian': 'KE SO TZ MZ ZA MG KM MU SC',
    'atlantic': 'MA MR SN GM GN GW SL LR CI GH TG BJ NG CM GQ GA CG CD AO NA ZA CV ST',
}
FLAG_SCOPE = ('Archived flag descriptions, including the Afghan tricolour. Includes named emblem colours and Union Jack colours. '
              'Gold counts as yellow, silver as white, maroon as red, saffron as orange and aquamarine as blue.')
HISTORY = ('First dated independence entry in the archived World Factbook. '
           'Dates can refer to declarations, unions or independence under earlier names.')
POINT = ('Uses one representative coordinate per country. Crossing a boundary alone does not qualify.')
DENSITY = ('2024 residents divided by total area in km², including inland water. '
           'Uses unrounded values, with the Vatican resident count at year end.')
CURRENCY = 'Uses currency names in the pinned country table. Multiple currencies can be listed.'
BANDS = [(0,10),(10,25),(25,50),(50,100),(100,200),(200,500),(500,None)]


@dataclass(frozen=True)
class Condition:
    test: Callable[[dict], bool]
    evidence: tuple = ()
    population: bool = False

    def __and__(self, other):
        return Condition(lambda row: self.test(row) and other.test(row),
                         tuple(dict.fromkeys(self.evidence + other.evidence)),
                         self.population or other.population)


def density(lo, hi=None):
    return Condition(lambda r: lo*r['area'] <= r['population'] and
                     (hi is None or r['population'] < hi*r['area']), population=True)


def additional_rules(countries, Rule):
    def make(key, family, description, condition, scope, capital=False):
        output = 'capital' if capital else 'country'
        prefix = 'Name a capital or government seat of a country ' if capital else 'Name a country '
        return Rule(key, family, prefix + description + '.', scope, condition.test, output,
                    condition.evidence, condition.population)

    for key, organisation in [('eu-languages','European Union'), ('un-languages','United Nations')]:
        yield Rule(key, 'official-language', 'Name an official language of the ' + organisation + '.',
                   'Official languages of the organisation itself.', lambda _: True,
                   'language', ('geo-' + key,))
    regions = {v:Condition(lambda x,v=v: x['region'] == v) for v in {r['region'] for r in countries.values()}}
    africa, europe, asia = (regions[k] for k in ('Africa','Europe','Asia'))
    inland = Condition(lambda x: not x['coastal'])
    coast = Condition(lambda x: x['coastal'])
    small = Condition(lambda x: x['population'] < 10_000_000, population=True)
    large = Condition(lambda x: x['population'] >= 50_000_000, population=True)
    island = Condition(lambda x: x['island'])
    eu = Condition(lambda x: x['eu'])
    eea = Condition(lambda x: x['eea'])
    many = Condition(lambda x: len(x['borders']) >= 4)
    south = Condition(lambda x: x['point'][0] < 0)
    related = {}
    for key, (family, label, codes, _) in RELATIONS.items():
        group = frozenset(codes.split())
        if group - countries.keys() or len(group) != len(codes.split()):
            raise ValueError('Bad Geography relation: ' + key)
        cond = Condition(lambda x,g=group: x['code'] in g, ('geo-' + key + '-v1',))
        related[key] = cond
        scope = 'Main river course only. Tributaries and other drainage areas excluded.' if family == 'river' else 'Uses the listed states in the 195-country roster.'
        yield make(key, family, label, cond, scope)
        yield make('seats-' + key, 'seat-' + family, label, cond, scope + ' The seat itself can be elsewhere in the country.', True)
    yield make('portuguese-africa','official-language','in Africa where Portuguese is an official language',
               africa & related['portuguese'], 'Includes co-official languages.')
    for key, codes in OCEANS.items():
        group = frozenset(codes.split())
        if any(not countries[c]['coastal'] or not africa.test(countries[c]) for c in group):
            raise ValueError('Invalid ocean coast')
        cond = Condition(lambda x,g=group: x['code'] in g, (FACTBOOK,))
        label = f'in Africa on the {key.title()} Ocean'
        scope = 'Includes islands, the Mozambique Channel and Gulf of Guinea. Excludes Mediterranean, Red Sea and Gulf of Aden alone.'
        yield make(key + '-ocean','ocean',label,cond,scope)
        yield make(key + '-seats','seat-ocean',label,cond,scope,True)
    for k, label, cond in [('eu','European Union',eu), ('eea','European Economic Area',eea)]:
        yield make(k,'membership','in the ' + label,cond,'Membership in the pinned country snapshot.')
        yield make('seats-' + k,'seat-membership','in the ' + label,cond,'Listed national capitals and government seats.',True)
    for lo, hi in BANDS:
        desc = (f'under {hi}' if not lo else f'at least {lo}' if hi is None
                else f'at least {lo} but under {hi}')
        yield make('density-' + str(lo), 'density', 'with a 2024 density of ' + desc + ' people per km²', density(lo,hi),DENSITY)
    for key, label, pred in [
        ('south','south of the equator',south),
        ('north-50','north of 50° N',Condition(lambda x:x['point'][0] > 50)),
        ('equator','within 10° of the equator',Condition(lambda x:abs(x['point'][0]) <= 10)),
        ('west-60','west of 60° W',Condition(lambda x:x['point'][1] < -60)),
        ('east-100','east of 100° E',Condition(lambda x:x['point'][1] > 100)),
        ('meridian','within 10° longitude of the prime meridian',Condition(lambda x:abs(x['point'][1]) <= 10)),
        ('south-20','south of 20° S',Condition(lambda x:x['point'][0] < -20)),
    ]:
        yield make('point-' + key,'coordinates','whose reference point is ' + label,pred,POINT)
    for word in ('franc','dinar','peso','pound','rupee'):
        cond = Condition(lambda x,w=word: any(v.lower().endswith(' '+w) for v in x['currencies'].values()))
        yield make('money-' + word,'currencies',f'with a listed currency called a {word}',cond,CURRENCY)
    for code in ('XOF','XAF','XCD','USD'):
        cond = Condition(lambda x,c=code: c in x['currencies'])
        name = {'XOF':'West African CFA franc','XAF':'Central African CFA franc',
                'XCD':'East Caribbean dollar','USD':'US dollar'}[code]
        yield make('money-' + code.lower(),'currency-code',f'with the {name} ({code}) listed as a currency',cond,CURRENCY)
    for region in ('Africa','Europe','Asia','South America','North America','Oceania'):
        for colour in ('red','white','green','blue','yellow','black','star'):
            values = {colour} if colour != 'yellow' else {'yellow','gold'}
            pred = Condition(lambda x,v=values,c=colour: x['star'] if c=='star' else bool(v.intersection(x['colours'])), (FACTBOOK,))
            cond = regions[region] & pred
            if sum(cond.test(x) for x in countries.values()) < 6:
                continue
            label = 'a star' if colour == 'star' else colour
            yield make('flag-' + region.lower().replace(' ','-') + '-' + colour,'flags',
                       f'in {region} whose flag in the snapshot includes {label}',cond,FLAG_SCOPE)
    for start,end in [(1960,1961),(1961,1970),(1970,1981),(1950,1960)]:
        cond = africa & Condition(lambda x,a=start,b=end:a <= int(x.get('event','0000')[:4]) < b,(FACTBOOK,))
        label = str(start) if end == start+1 else f'{start} through {end-1}'
        yield make(f'independence-{start}','history','in Africa with an independence date in ' + label,cond,HISTORY)
    for key, desc, cond, scope in [
        ('inland-europe-small','in Europe that is landlocked and had under 10 million people in 2024',europe & inland & small,'Uses the assigned region and 2024 resident estimates.'),
        ('inland-africa-small','in Africa that is landlocked and had under 20 million people in 2024',africa & inland & Condition(lambda x: x['population'] < 20_000_000, population=True),'2024 resident estimates.'),
        ('asia-large-coast','in Asia with a sea coast and at least 50 million people in 2024',asia & coast & large,'Caspian Sea alone excluded.'),
        ('europe-many','in Europe with at least four land neighbours',europe & many,'Only neighbours in the 195-state roster count.'),
        ('island-south','entirely on islands whose reference point is south of the equator',island & south,POINT),
        ('island-dense','entirely on islands with at least 200 residents per km² in 2024',island & density(200),DENSITY),
        ('eu-small','in the EU with under 10 million residents in 2024',eu & small,'2024 population and pinned EU roster.'),
        ('eu-many','in the EU with at least four land neighbours',eu & many,'Only neighbours in the 195-state roster count.'),
        ('europe-small-coast','in Europe with a coastline and under 10 million people in 2024',europe & coast & small,'2024 resident estimates.'),
        ('island-small','entirely on islands with under 10 million people in 2024',island & small,'Excludes continental Australia.'),
        ('africa-large-coast','in Africa with a coastline and at least 50 million residents in 2024',africa & coast & large,'2024 resident estimates.'),
        ('asia-many','in Asia with at least four land neighbours',asia & many,'Only neighbours on the 195-state roster count.'),
        ('eu-dense','in the EU with at least 100 residents per km² in 2024',eu & density(100),DENSITY),
        ('europe-sparse','in Europe with under 50 residents per km² in 2024',europe & density(0,50),DENSITY),
        ('africa-dense','in Africa with at least 100 residents per km² in 2024',africa & density(100),DENSITY),
        ('eu-nato','in both the EU and NATO at the end of 2024',eu & related['nato'],'Membership of both organizations is required.'),
        ('nato-coast','in NATO at the end of 2024 with a coastline',related['nato'] & coast,'Includes islands and marginal seas.'),
        ('africa-south','in Africa whose reference point is south of the equator',africa & south,POINT),
        ('asia-dense','in Asia with at least 200 residents per km² in 2024',asia & density(200),DENSITY),
        ('inland-sparse','without a coastline and with fewer than 25 residents per km² in 2024',inland & density(0,25),DENSITY),
    ]:
        yield make(key,'compound',desc,cond,scope)

    for number in (2, 3, 4, 5):
        comparison = 'at least' if number == 5 else 'exactly'
        cond = Condition(lambda x,n=number: min(5, len(palette(x))) == n, (FACTBOOK,))
        yield make(f'flag-count-{number}', 'flags',
                   f'whose archived flag description names {comparison} {number} colours',
                   cond, FLAG_SCOPE)
    for direction in ('horizontal', 'vertical'):
        cond = Condition(lambda x,d=direction: x.get('three_bands') == d, (FACTBOOK,))
        yield make('flag-bands-' + direction, 'flags',
                   f'whose archived flag has three main {direction} bands',
                   cond, 'Repeated colours count as separate bands. Ignore emblems and narrow edging.')
    for colours in ('red white blue', 'red white green', 'red yellow green'):
        cond = Condition(lambda x,c=set(colours.split()): palette(x) == c, (FACTBOOK,))
        label = ', '.join(colours.split()[:2]) + ' and ' + colours.split()[2]
        yield make('flag-only-' + colours.replace(' ', '-'), 'flags',
                   'whose archived flag description lists only ' + label, cond, FLAG_SCOPE)

    euro = Condition(primary_euro, ('geo-euro-2026',))
    yield make('euro-area', 'currencies', 'in the EU that uses the euro', eu & euro, EURO_SCOPE)
    yield make('euro-seats', 'seat-currency', 'that uses the euro as its main currency',
               euro, EURO_SCOPE, True)
    yield make('eu-no-euro', 'currencies', 'in the EU that uses a national currency instead of the euro',
               eu & Condition(lambda x: not primary_euro(x), euro.evidence), EURO_SCOPE)
    for region in sorted(regions):
        yield Rule('currencies-' + region.lower().replace(' ', '-'), 'currency-names',
                   f'Name a currency listed for a country in {region} (full name or code).',
                   CURRENCY, regions[region].test, 'currency')
    for key, label, cond in [
        ('islands', 'an island country', island),
        ('landlocked', 'a landlocked country', inland),
        ('eu', 'an EU member country', eu),
        ('large', 'a country with at least 50 million residents in 2024', large),
    ]:
        yield Rule('currencies-' + key, 'currency-names',
                   f'Name a currency listed for {label} (full name or code).',
                   CURRENCY, cond.test, 'currency', cond.evidence, cond.population)

    for symbol in ('crescent', 'cross', 'sun', 'star'):
        cond = Condition(lambda x,s=symbol: x['star'] if s == 'star' else s in x['symbols'],
                         (FACTBOOK,))
        yield make('flag-symbol-' + symbol, 'flags',
                   f'whose archived flag description features a {symbol}', cond,
                   'Includes named emblem details and Union Jack crosses. The Southern Cross '
                   'constellation alone does not count as a cross. Uses the archived Afghan tricolour.')

    # Both land borders and currency listings use the same fixed roster.
    counts = Counter(c for x in countries.values() for c in x['currencies'].keys())
    shared = {c for c,n in counts.items() if n > 1}
    multiple = Condition(lambda x: len(x['currencies']) > 1)
    matching = Condition(lambda x: any(x['currencies'].keys() & countries[b]['currencies'].keys()
                                       for b in x['borders']))
    yield make('multiple-currencies', 'currencies', 'with several listed currencies', multiple, CURRENCY)
    yield make('currency-neighbour', 'currencies', 'sharing a listed currency with a land neighbour',
               matching, CURRENCY + ' Both countries must be in the 195-state roster.')
    yield make('currency-shared', 'currencies', 'with a currency listed for another country too',
               Condition(lambda x: bool(shared & x['currencies'].keys())), CURRENCY)
    yield Rule('currency-shared-names', 'currency-names',
               'Name a currency listed for at least two countries (full name or code).',
               CURRENCY, lambda _: True, 'currency', currency_codes=frozenset(shared))

    north_america = regions['North America'].test
    south_america = regions['South America'].test
    america = Condition(lambda x: north_america(x) or south_america(x), (FACTBOOK,))
    pacific = america & Condition(lambda x: x['pacific'])
    yield make('pacific-americas', 'ocean', 'in the Americas with a Pacific coast', pacific,
               'Includes the Gulf of Fonseca. Uses the archived location description.')
    yield make('pacific-americas-seats', 'seat-ocean', 'in the Americas with a Pacific coast', pacific,
               'The seat itself can be inland. Includes the Gulf of Fonseca.', True)
    for language in ('Spanish', 'English'):
        cond = america & Condition(lambda x,l=language: x['first_language'] == l)
        label = f'in the Americas where {language} is listed first in the World Factbook language entry'
        scope = 'Includes the Caribbean. Archive order is independent of legal status.'
        key = 'first-' + language.lower()
        yield make(key, 'languages', label, cond, scope)
        yield make('seats-' + key, 'seat-languages', label, cond, scope, True)
        if language == 'Spanish':
            yield make('pacific-spanish', 'languages', 'in the Americas with a Pacific coast and Spanish '
                       'listed first in the World Factbook language entry', cond & pacific, scope)
    for language in ('Arabic', 'French'):
        cond = africa & Condition(lambda x,l=language: l in x['official'], (FACTBOOK,))
        label = f'in Africa where the archived World Factbook lists {language} as official'
        scope = 'Uses explicit official labels in the archived profile. Language laws can change.'
        key = 'official-africa-' + language.lower()
        yield make(key, 'official-language', label, cond, scope)
        yield make('seats-' + key, 'seat-official-language', label, cond, scope, True)

    scope = 'Land neighbours in the 195-country roster. Overseas territories are separate.'
    for code in 'AF AT BF CD CF CM DZ ET GN HU IQ IR IT LY ML MZ NE PL RS SA SD SS TD TR TZ UA ZM'.split():
        name = countries[code]['name']
        if code in ('CD', 'CF'):
            name = 'the ' + name
        yield make('next-to-' + code.lower(), 'adjacent', 'sharing a land border with ' + name,
                   Condition(lambda x,c=code: c in x['borders']), scope)
    for codes in ('CN IN UZ', 'MZ NA ZM'):
        group = frozenset(codes.split())
        a,b,c = (countries[k]['name'] for k in codes.split())
        yield make('two-of-' + codes.lower().replace(' ', '-'), 'border-group',
                   f'bordering at least two of {a}, {b} and {c}',
                   Condition(lambda x,g=group: len(g.intersection(x['borders'])) >= 2), scope)
    for key, group, description in [
        ('eu', eu, 'the EU'), ('nato', related['nato'], 'NATO at the end of 2024'),
        ('inland', inland, 'the landlocked group'),
    ]:
        neighbours = {k for k,x in countries.items() if group.test(x)}
        cond = Condition(lambda x,g=neighbours: len(g.intersection(x['borders'])) >= 2,
                         group.evidence)
        label = ('with at least two landlocked neighbours' if key == 'inland'
                 else 'with at least two land neighbours in ' + description)
        yield make('neighbours-' + key, 'border-group', label, cond, scope)


def palette(row):
    return {'yellow' if c == 'gold' else c for c in row['colours']}


EURO_SCOPE = 'Uses the 195-country roster after Bulgaria adopted the euro in 2026. Includes only primary use.'


def primary_euro(row):
    # All primary users on this roster list EUR alone. Zimbabwe lists many currencies.
    return set(row['currencies']) == {'EUR'}


CURRENCY_ALIASES = {
    'EUR': ['Euros'], 'USD': ['US dollar', 'US dollars', 'American dollar', 'United States dollars'],
    'GBP': ['pound sterling', 'sterling', 'British pounds', 'UK pound'],
    'INR': ['Indian rupees'], 'JPY': ['yen'], 'CNY': ['yuan', 'renminbi', 'RMB', 'Chinese renminbi'],
    'CHF': ['Swiss francs'], 'XCD': ['East Caribbean dollar'],
    'BRL': ['Brazilian reais'], 'BDT': ['taka'], 'THB': ['baht'], 'VND': ['dong'],
    'MYR': ['ringgit'], 'IDR': ['rupiah'], 'PLN': ['zloty', 'Polish zloty'],
    'TRY': ['Turkish lire'], 'ZAR': ['rand'], 'NGN': ['naira'], 'ILS': ['Israeli shekel'],
    'RUB': ['Russian rouble'], 'AED': ['UAE dirham'],
}


def currency_choices(row):
    for code, name in row['currencies'].items():
        aliases = [code, *CURRENCY_ALIASES.get(code, ())]
        if name.endswith((' dollar', ' franc', ' peso', ' rupee', ' pound', ' dinar', ' shilling')):
            aliases.append(name + 's')
        yield code, name, aliases
