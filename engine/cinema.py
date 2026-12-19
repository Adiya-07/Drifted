"""Project filmography questions from reusable film and credit records."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from .catalog import normalize, read_csv, require_id

FORMATS = {"feature", "short", "documentary", "series"}
CREDITS = {"acting", "cameo", "motion_capture", "song_appearance", "narration",
           "producer", "director", "voice_actor", "archive_footage",
           "composer", "score_composer", "song_composer", "playback_singer",
           "writer", "lyricist", "reused_music"}
ALIAS_BASES = {"curated_pending_native_speaker_review", "reviewed"}


def filmography_answers(data_dir: Path, questions: dict, source_ids: set[str]) -> dict[str, list[dict]]:
    """Build each filmography using the question's explicit date, language and role filters."""
    films = {}
    fingerprints = set()
    for row in read_csv(data_dir/"films.csv", {"film_id","title","release_year","languages","format"}):
        fid = row["film_id"]
        require_id(fid, "film ID")
        if fid in films:
            raise ValueError(f"Duplicate film ID: {fid}")
        year = int(row["release_year"])
        languages = sorted(row["languages"].split("|"))
        key = normalize(row["title"])
        if not key or not 1888 <= year <= 2100 or not all(languages) or len(languages) != len(set(languages)):
            raise ValueError(f"Invalid film metadata: {fid}")
        if row["format"] not in FORMATS:
            raise ValueError(f"Invalid film format: {fid}")
        fingerprint = (key, year, tuple(languages))
        if fingerprint in fingerprints:
            raise ValueError(f"Duplicate film metadata: {fid}")
        fingerprints.add(fingerprint)
        films[fid] = {"id":fid,"title":row["title"],"release_year":year,
                      "languages":languages,"format":row["format"]}

    credits = defaultdict(list)
    credit_keys = set()
    for row in read_csv(data_dir/"film_credits.csv", {"film_id","person_id","credit_kind","source_ids"}):
        fid, person, kind = (row[k] for k in ("film_id","person_id","credit_kind"))
        require_id(person, "person ID")
        refs = row["source_ids"].split("|")
        if fid not in films or kind not in CREDITS:
            raise ValueError(f"Invalid film credit: {fid}/{kind}")
        if len(refs) != len(set(refs)) or not set(refs) <= source_ids:
            raise ValueError(f"Unregistered film credit source: {fid}")
        key = (fid, person, kind)
        if key in credit_keys:
            raise ValueError(f"Duplicate film credit: {key}")
        credit_keys.add(key)
        credits[person].append({"film_id":fid,"kind":kind,"refs":refs})

    proposals = defaultdict(list)
    alias_keys = set()
    for row in read_csv(data_dir/"film_aliases.csv", {"film_id","alias","basis"}):
        fid, alias, basis = (row[k] for k in ("film_id","alias","basis"))
        if fid not in films or not normalize(alias) or basis not in ALIAS_BASES:
            raise ValueError(f"Invalid film alias: {fid}/{alias}")
        if (fid, alias) in alias_keys:
            raise ValueError(f"Duplicate film alias: {fid}/{alias}")
        alias_keys.add((fid,alias))
        proposals[fid].append({"text":alias,"basis":basis})

    result = {}
    for qid, question in questions.items():
        spec = question.get("filmography")
        if spec is None:
            continue
        person = spec["person_id"]
        if person not in credits:
            raise ValueError(f"No film credits for {person}")
        start, end = spec["start_year"], spec["end_year"]
        langs = spec["languages"]
        roles = spec["credit_kinds"]
        if type(start) is not int or type(end) is not int or not 1888 <= start <= end <= 2100:
            raise ValueError(f"Invalid year range: {qid}")
        if not isinstance(langs,list) or not all(isinstance(lang,str) and lang for lang in langs):
            raise ValueError(f"Invalid language filter: {qid}")
        if not isinstance(roles,list) or not roles or not set(roles) <= CREDITS:
            raise ValueError(f"Invalid credit filter: {qid}")

        eligible = defaultdict(list)
        for credit in credits[person]:
            film = films[credit["film_id"]]
            if (film["format"] == "feature"
                and start <= film["release_year"] <= end
                and (not langs or set(langs).intersection(film["languages"]))
                and credit["kind"] in roles):
                eligible[film["id"]].append(credit)

        by_title = Counter(normalize(films[fid]["title"]) for fid in eligible)
        by_title_year = Counter((normalize(films[fid]["title"]),films[fid]["release_year"]) for fid in eligible)
        answers = []
        for fid, approved_credits in sorted(eligible.items()):
            film = films[fid]
            title, year = film["title"], film["release_year"]
            title_key = normalize(title)
            # When two titles are identical, bare-title input prompts a selection.
            # A year-qualified label disambiguates; language is also shown when needed.
            year_label = f"{title} ({year})"
            collision = by_title[title_key] > 1
            same_year = by_title_year[(title_key,year)] > 1
            name = title if not collision else year_label
            if same_year:
                name = f"{title} ({year}, {' / '.join(film['languages'])})"
            aliases = dict((a["text"],a["basis"]) for a in proposals[fid])
            aliases[title] = "reviewed"
            aliases[year_label] = "reviewed"
            aliases.pop(name,None)
            refs = {ref for c in approved_credits for ref in c["refs"]}
            if not refs <= set(question["source_ids"]):
                raise ValueError(f"Film credit source outside question: {qid}/{fid}")
            answers.append({"id":f"{qid}-{fid}","name":name,"source_ids":sorted(refs),
                            "film_id":fid,"release_year":year,"languages":film["languages"],
                            "credit_kinds":sorted({c["kind"] for c in approved_credits}),
                            "aliases":[{"text":text,"basis":basis} for text,basis in sorted(aliases.items())]})
        result[qid] = answers
    return result
