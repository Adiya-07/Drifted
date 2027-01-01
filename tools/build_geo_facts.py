"""Extract versioned facts from two local reference snapshots. No network access."""
import argparse
from datetime import date
from html import unescape
import hashlib
import json
from pathlib import Path
import re

from tools.build_geography import PINS
from tools.global_geo_collect import ISO

MONTHS = 'January February March April May June July August September October November December'.split()
COLOURS = {'white','black','red','green','blue','orange','yellow','gold','copper'}
SHADES = {'maroon':'red', 'saffron':'orange', 'aquamarine':'blue', 'silver':'white'}
LANGUAGES = ('Portuguese', 'Arabic', 'French')


def extract(raw, factbook):
    if hashlib.sha256(raw.read_bytes()).hexdigest() != PINS['countries.json']:
        raise ValueError('Unexpected country snapshot')
    rows = {}
    for x in json.loads(raw.read_bytes()):
        code = x['cca2']
        if code not in ISO:
            continue
        rows[code] = dict(point=x['latlng'], eu=x['membership']['eu'], eea=x['membership']['eea'],
                          currencies={k:v['name'] for k,v in x['currencies'].items()})
    digest = hashlib.sha256()
    for path in sorted(factbook.glob('*/*.json')):
        payload = path.read_bytes()
        digest.update(path.relative_to(factbook).as_posix().encode() + b'\0' + hashlib.sha256(payload).digest())
        doc = json.loads(payload)
        code = doc.get('Communications', {}).get('Internet country code', {}).get('text','').lstrip('.').upper()
        ref = path.relative_to(factbook).as_posix()
        code = {'europe/fr.json':'FR', 'europe/uk.json':'GB'}.get(ref, code)
        if code not in ISO or code == 'PS':
            continue
        row = rows[code]
        if 'ref' in row:
            raise ValueError(f'Duplicate reference {code}')
        row['ref'] = ref
        gov = doc['Government']
        flag = gov['Flag']['text'].split('<br>')[0].lower()
        words = re.findall(r'[a-z]+', flag)
        row['colours'] = sorted(COLOURS.intersection(SHADES.get(w, w) for w in words))
        bands = re.search(r'^(?:<[^>]+>|description:|\s)*three (?:equal )?(horizontal|vertical) (?:bands|stripes)', flag)
        if bands:
            row['three_bands'] = bands.group(1)
        if 'uk flag' in flag.lower():
            row['colours'] = sorted(set(row['colours']) | {'red','white','blue'})
        row['star'] = bool(re.search(r'\b(stars?|pentagram|pentacle)\b', flag))
        # The Southern Cross constellation isn't a cross-shaped design.
        design = flag.replace('southern cross', '')
        row['symbols'] = [word for word in ('crescent', 'sun', 'cross')
                          if re.search(rf'\b{word}\b', design)
                          or (word == 'cross' and 'uk flag' in design)]
        lang = doc['People and Society']['Languages']
        text = unescape(lang.get('Languages',lang)['text'])
        if path.parent.name in ('north-america', 'central-america-n-caribbean', 'south-america'):
            row['first_language'] = re.split(r'[,; (]', text.strip(), maxsplit=1)[0]
            location = doc['Geography']['Location']['text']
            row['pacific'] = 'Pacific Ocean' in location
        if path.parent.name != 'africa':
            continue
        row['official'] = [s for s in LANGUAGES if re.search(
            rf'\b{s}\b(?:\s+[\d.]+%)?\s*\(official\b', text)]
        # Restrict the historical rules to African profiles with a dated event.
        event = gov['Independence']['text']
        match = re.match(r'^(\d+) (\w+) (\d{4})\b', event)
        if match:
            day, month, year = match.groups()
            row['event'] = date(int(year), MONTHS.index(month)+1, int(day)).isoformat()
    if digest.hexdigest() != '69906c059cc6ec0e46695585802c6264ddee0366f2114791df7d653dc3df89ac':
        raise ValueError('Unexpected World Factbook snapshot')
    if {k for k,v in rows.items() if 'ref' not in v} != {'PS'}:
        raise ValueError('Unexpected missing country profile')
    rows['PS'].update(symbols=[], three_bands='horizontal', colours=['black','green','red','white'], star=False, ref='Al-Quds University, 2023, p. 18')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('countries', type=Path)
    parser.add_argument('factbook', type=Path)
    parser.add_argument('--out', type=Path, default=Path('build/geography/facts.json'))
    args = parser.parse_args()
    result = extract(args.countries, args.factbook)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes((json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
    print(hashlib.sha256(args.out.read_bytes()).hexdigest())
