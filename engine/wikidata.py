"""Discover film-credit candidates from Wikidata; never publish them automatically."""
from __future__ import annotations

import json
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = "https://query.wikidata.org/sparql"
MAX_BYTES = 8 * 1024 * 1024
ENTITY_URL = re.compile(r"https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)\Z")
QID = re.compile(r"Q[1-9][0-9]*\Z")


def cast_query(person_qid: str) -> str:
    if not QID.fullmatch(person_qid):
        raise ValueError("Invalid Wikidata person ID")
    # Discover potential cast credits, including missing year or language fields.
    # Wikidata's classification and cast coverage are incomplete, so these are
    # candidates for human/source review, not automatically valid game answers.
    return f"""PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX bd: <http://www.bigdata.com/rdf#>
SELECT DISTINCT ?film ?filmLabel ?release ?languageLabel WHERE {{
  ?film wdt:P161 wd:{person_qid};
        wdt:P31/wdt:P279* wd:Q11424.
  OPTIONAL {{ ?film wdt:P577 ?release. }}
  OPTIONAL {{ ?film wdt:P364 ?language. }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,ta,ml,kn,te". }}
}}
ORDER BY ?film
"""


def discover(person_qid: str, timeout: float = 30) -> dict:
    query = cast_query(person_qid)
    url = ENDPOINT + "?" + urlencode({"query":query,"format":"json"})
    request = Request(url, headers={
        "Accept":"application/sparql-results+json",
        "User-Agent":"TeaKadai/0.1 (film candidate discovery; https://github.com/Adiya-07/tea-kadai)",
    })
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise ValueError(f"Wikidata response status: {response.status}")
        raw = response.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Wikidata response exceeded the size limit")
    return json.loads(raw)


def candidate_report(payload: dict, question: dict) -> dict:
    """Group result rows by QID without guessing missing dates or merging homonyms."""
    spec = question["filmography"]
    # Validate even when processing a downloaded offline payload.
    cast_query(spec["wikidata_person_id"])
    if not isinstance(payload,dict) or not isinstance(payload.get("results"),dict):
        raise ValueError("Invalid SPARQL JSON result")
    bindings = payload["results"].get("bindings")
    if not isinstance(bindings,list):
        raise ValueError("Invalid SPARQL JSON result")

    def value(row, field):
        item = row.get(field)
        if item is None:
            return None
        if not isinstance(item,dict) or not isinstance(item.get("value"),str):
            raise ValueError(f"Malformed SPARQL binding: {field}")
        return item["value"]

    films = {}
    for row in bindings:
        if not isinstance(row,dict):
            raise ValueError("Malformed SPARQL result row")
        uri = value(row,"film") or ""
        match = ENTITY_URL.fullmatch(uri)
        if not match:
            raise ValueError(f"Unexpected Wikidata film identifier: {uri}")
        qid = match.group(1)
        film = films.setdefault(qid,{"wikidata_id":qid,"source_url":f"https://www.wikidata.org/wiki/{qid}",
                                     "titles":set(),"release_years":set(),"languages":set()})
        label = value(row,"filmLabel")
        if label and label != qid:
            film["titles"].add(label)
        release = value(row,"release")
        if release:
            year = re.match(r"^\+?([0-9]{4})-",release)
            if year:
                film["release_years"].add(int(year.group(1)))
        lang = value(row,"languageLabel")
        if lang and not QID.fullmatch(lang):
            film["languages"].add(lang)

    from .catalog import normalize
    known = {}
    for answer in question.get("answers",[]):
        # Published titles and verified/provisional alternate labels help find
        # existing candidates. Exact title overlap is a hint, not identity proof.
        title = answer["name"]
        for label in [title]+[a["text"] for a in answer["aliases"]]:
            known.setdefault(normalize(label),set()).add(answer["film_id"])

    candidates = []
    for qid,film in sorted(films.items(),key=lambda pair:int(pair[0][1:])):
        titles,years,langs = (film[k] for k in ("titles","release_years","languages"))
        overlaps = set().union(*(known.get(normalize(t),set()) for t in titles))
        year_in_scope = bool(years) and any(spec["start_year"] <= year <= spec["end_year"] for year in years)
        lang_in_scope = not spec["languages"] or bool(set(spec["languages"]) & langs)
        status = "needs_review"
        if (years and not year_in_scope) or (spec["languages"] and langs and not lang_in_scope):
            status = "possibly_out_of_scope"
        candidates.append({**film,"titles":sorted(titles),"release_years":sorted(years),"languages":sorted(langs),
                           "review_status":status,"possible_existing_film_ids":sorted(overlaps)})
    return {"question_id":question["id"],"person_id":spec["wikidata_person_id"],
            "source_endpoint":ENDPOINT,"license":"CC0","candidate_count":len(candidates),"candidates":candidates}
