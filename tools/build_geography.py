"""Build the versioned geography tables from pinned local source exports."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from tools.global_geo_collect import ISO, COUNTRY_NAMES, ISLAND

PINS = {
    'countries.json': '4c986eb85d414980caeaf36cb5bfb0e391715effd28f2f59b949bbcc848af63c',
    'population.csv': 'a244485d7ee4dfcb29cc90b6d0575a9b4f23587bf3e67e9975e56d237d8ac3bd',
    'world-cities.csv': 'c6bcb156ee41f8a3b513edc041b6a11b7a57e38bc318ab6f70dbcb23db7df914',
}
# GeoNames labels which differ from the supplier's common names.
NAMES = dict(zip('BO BN CI CD CV FM IR KR LA MD KP PS RU ST SY TZ VA VE VN'.split(), [
    'Bolivia, Plurinational State of', 'Brunei Darussalam', "Côte d'Ivoire",
    'Congo, The Democratic Republic of the', 'Cabo Verde', 'Micronesia, Federated States of',
    'Iran, Islamic Republic of', 'Korea, Republic of', "Lao People's Democratic Republic",
    'Moldova, Republic of', "Korea, Democratic People's Republic of", 'Palestine, State of',
    'Russian Federation', 'Sao Tome and Principe', 'Syrian Arab Republic',
    'Tanzania, United Republic of', 'Holy See (Vatican City State)',
    'Venezuela, Bolivarian Republic of', 'Viet Nam'], strict=True))


def build(raw, out):
    for filename, pin in PINS.items():
        if hashlib.sha256((raw / filename).read_bytes()).hexdigest() != pin:
            raise ValueError(f'Unexpected snapshot for {filename}')
    data = json.loads((raw / 'countries.json').read_bytes())
    roster = {x['cca3']: x['cca2'] for x in data if x['cca2'] in ISO}
    if set(roster.values()) != ISO or len(roster) != 195:
        raise ValueError('Country roster changed')
    with (raw / 'population.csv').open(encoding='utf8', newline='') as f:
        population = {r['Country Code']: int(r['Value']) for r in csv.DictReader(f)
                      if r['Year'] == '2024' and r['Country Code'] in roster}
    if set(roster) - population.keys() != {'VAT'}:
        raise ValueError('Missing or changed population coverage')
    population['VAT'] = 882  # Governorate resident count, 31 December 2024
    countries, labels = {}, {}
    for x in data:
        if x['cca3'] not in roster:
            continue
        code, common = x['cca2'], x['name']['common']
        labels[NAMES.get(code, common)] = code
        names = COUNTRY_NAMES.get(code, (common,))
        region = x['region']
        if region == 'Americas':
            region = 'South America' if x['subregion'] == 'South America' else 'North America'
        caps = list(x['capital'])
        caps.extend({'BO':['La Paz'], 'SZ':['Mbabane'], 'LK':['Sri Jayawardenepura Kotte'],
                     'MY':['Putrajaya'], 'PS':['East Jerusalem']}.get(code, []))
        countries[code] = dict(name=names[0], aliases=sorted(set((*names[1:], common)) - {names[0]}),
            region=region, subregion=x['subregion'], capitals=caps, island=code in ISLAND,
            borders=sorted(roster[v] for v in x['borders'] if v in roster),
            coastal=not x['landlocked'], population=population[x['cca3']], area=x['area'])
    out.mkdir(parents=True, exist_ok=True)
    (out / 'countries.json').write_text(json.dumps(countries, ensure_ascii=False, indent=2,
                                                  sort_keys=True) + '\n', encoding='utf8')
    with (raw / 'world-cities.csv').open(encoding='utf8', newline='') as f:
        rows = sorted((labels[r['country']], r['geonameid'], r['name']) for r in csv.DictReader(f)
                      if r['country'] in labels)
    if {c for c, _, _ in rows} != ISO:
        raise ValueError('City coverage missing for ' + str(ISO - {c for c, _, _ in rows}))
    with (out / 'cities.csv').open('w', encoding='utf8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['country', 'geonameid', 'name'])
        writer.writerows(rows)
    for name in ['cities.csv', 'countries.json']:
        print(name, hashlib.sha256((out / name).read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('--out', type=Path, default=Path('build/geography'))
    args = parser.parse_args()
    build(args.raw, args.out)
