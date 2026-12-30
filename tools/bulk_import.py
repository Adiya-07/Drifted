"""Build a deterministic, evidence-backed, playtest-only bulk answer bank.

Adapters enforce question-specific scope. Never imports into production data.
Raw downloads are local inputs; no network requests during generation or tests.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
import tempfile
from time import perf_counter
import unicodedata
from zipfile import ZipFile

from engine.catalog import build_catalog, normalize, require_id
from engine.match import AnswerMatcher
from tools.india_food_shadow import build_shadow, DATA

ROOT = DATA.parent
GEONAMES_URL = "https://download.geonames.org/export/dump/cities15000.zip"
WORDNET_BASE = "https://github.com/globalwordnet/english-wordnet/blob/main/src/yaml/"
GEONAMES_CODES = frozenset({"PPL", "PPLC", "PPLA", "PPLA2", "PPLA3", "PPLA4", "PPLA5", "PPLF"})
MAX_RAW = 128 * 1024 * 1024
MAX_ROWS = 500_000
SCHEMA = "bulk-answer-preview-v1"


@dataclass(frozen=True)
class Source:
    key: str
    url: str
    publisher: str
    licence: str
    attribution: str
    sha256: str
    git_blob: str | None = None

    def metadata(self):
        return {
            "publisher": self.publisher,
            "licence_status": self.licence,
            "note": self.attribution + f" Source SHA-256: {self.sha256}. "
                    + (f"Git blob: {self.git_blob}. " if self.git_blob else "")
                    + "Filtered/formatted by Drifted; isolated review; not exhaustive.",
        }


@dataclass(frozen=True)
class Question:
    id: str
    prompt: str
    category: str
    accepted_scope: str


SETTLEMENTS = Question(
    "bulk-world-settlements", "Name a city, town or village anywhere in the world.",
    "geography",
    "Named inhabited settlements in the imported GeoNames snapshot. "
    "Administrative seats may be smaller than 15,000 people. "
    "Neighbourhoods, abandoned and historical sites are excluded. "
    "Places with identical normalized names count as one spelling.",
)
NOUNS = Question(
    "bulk-english-nouns", "Name a single-word English noun with at least six letters.",
    "lifestyle",
    "Lowercase English noun spellings (6–40 ASCII letters) from the selected "
    "Open English WordNet noun files. Each spelling counts once, regardless of "
    "meaning. This is a partial, unranked vocabulary bank.",
)


@dataclass(frozen=True)
class Candidate:
    source: str
    record: str
    label: str
    aliases: tuple[str, ...] = ()
    facts: dict | None = None


def valid_label(value):
    return (
        isinstance(value, str) and value == value.strip()
        and 1 <= len(value) <= 120 and len(normalize(value)) >= 2
        and any(c.isalpha() for c in value)
        and not any(unicodedata.category(c).startswith("C") for c in value)
        and "\ufffd" not in value
    )


def raw_bytes(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_RAW:
        raise ValueError(f"Invalid or oversized source file: {path}")
    return path.read_bytes()


def snapshot_bytes(path):
    import gzip
    import io
    data = raw_bytes(path)
    if Path(path).suffix == ".gz":
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            data = stream.read(MAX_RAW + 1)
        if len(data) > MAX_RAW:
            raise ValueError("Oversized snapshot")
    return data


def geonames(path):
    """Use only typed settlement rows and their source-provided ASCII names."""
    raw = raw_bytes(path)
    source = Source("geonames-cities15000", GEONAMES_URL, "GeoNames", "CC-BY-4.0",
                    "GeoNames, https://www.geonames.org/; "
                    "https://creativecommons.org/licenses/by/4.0/; export documentation: "
                    "https://download.geonames.org/export/dump/readme.txt.",
                    hashlib.sha256(raw).hexdigest())
    counts = Counter()
    rows = []
    seen = set()
    from io import BytesIO, TextIOWrapper
    with ZipFile(BytesIO(raw)) as archive:
        members = [i for i in archive.infolist() if i.filename == "cities15000.txt"]
        if len(members) != 1 or members[0].file_size > MAX_RAW:
            raise ValueError("Missing, duplicate or oversized cities15000.txt")
        with archive.open(members[0]) as stream, TextIOWrapper(stream, encoding="utf-8") as lines:
            for line in lines:
                counts["raw_rows"] += 1
                if counts["raw_rows"] > MAX_ROWS:
                    raise ValueError("GeoNames row limit exceeded")
                fields = line.rstrip("\r\n").split("\t")
                if len(fields) != 19:
                    raise ValueError(f"Malformed GeoNames row {counts['raw_rows']}")
                ident, name, ascii_name, alternates, lat, lon, klass, code, country = fields[:9]
                if not re.fullmatch(r"[1-9][0-9]*", ident) or ident in seen:
                    raise ValueError(f"Invalid/duplicate GeoNames ID: {ident}")
                seen.add(ident)
                if klass != "P" or code not in GEONAMES_CODES:
                    counts["out_of_scope"] += 1
                    continue
                if not valid_label(name) or not re.fullmatch(r"[A-Z]{2}", country):
                    counts["invalid_record"] += 1
                    continue
                try:
                    population = int(fields[14])
                    latitude, longitude = float(lat), float(lon)
                except ValueError as exc:
                    raise ValueError(f"Invalid location data: {ident}") from exc
                if population < 0 or not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                    raise ValueError(f"Invalid location data: {ident}")
                # The dump's comma-separated alternate-name field mixes historic,
                # untyped, shorthand and localized names. Preserve its evidence
                # but never activate it blindly.
                alternate_count = len(alternates.split(",")) if alternates else 0
                counts["unreviewed_alternate_names_held"] += alternate_count
                rows.append(Candidate(source.key, ident, name, (ascii_name,) if ascii_name else (),
                                      {"country": country, "feature_code": code, "population": population,
                                       "latitude": latitude, "longitude": longitude,
                                       "unreviewed_alternate_count": alternate_count}))
    counts["eligible_records"] = len(rows)
    return source, rows, dict(counts)


def wordnet_records(source, records):
    """Enumerate word spellings, not synonym identities or unverified taxonomy."""
    if not isinstance(records, dict) or len(records) > MAX_ROWS:
        raise ValueError("Invalid or oversized WordNet synset mapping")
    rows, counts = [], Counter()
    for synset, record in sorted(records.items()):
        counts["raw_synsets"] += 1
        if (not isinstance(synset, str) or not re.fullmatch(r"\d{8}-n", synset)
                or not isinstance(record, dict) or record.get("partOfSpeech") != "n"
                or not isinstance(record.get("members"), list)):
            raise ValueError(f"Invalid WordNet noun synset: {synset}")
        members = set()
        for word in record["members"]:
            counts["raw_members"] += 1
            if counts["raw_members"] > MAX_ROWS:
                raise ValueError("WordNet member limit exceeded")
            if not isinstance(word, str):
                raise ValueError(f"Invalid member: {synset}")
            if word in members:
                counts["duplicate_members"] += 1
                continue
            members.add(word)
            if not re.fullmatch(r"[a-z]{6,40}", word):
                counts["out_of_scope"] += 1
                continue
            rows.append(Candidate(source.key, f"{synset}/{word}", word, facts={"synset": synset}))
    counts["eligible_records"] = len(rows)
    return rows, dict(counts)


def read_wordnet(path):
    """Read a local Open English WordNet noun YAML source (optional PyYAML)."""
    path = Path(path)
    if not re.fullmatch(r"noun\.[a-z][a-z0-9_-]*\.yaml", path.name):
        raise ValueError("Expected an Open English WordNet noun.<domain>.yaml file")
    raw = raw_bytes(path)
    try:
        import yaml
    except ImportError as exc:
        raise ValueError("WordNet adapter requires: python -m pip install pyyaml") from exc
    # Safe loader: no object construction; reject duplicate mapping keys.
    class UniqueLoader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
        pass

    def unique_mapping(loader, node):
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node)
            if key in result:
                raise ValueError(f"Duplicate YAML key: {key}")
            result[key] = loader.construct_object(value_node, deep=True)
        return result

    UniqueLoader.add_constructor("tag:yaml.org,2002:map", unique_mapping)
    source = Source(
        "oewn-" + path.name.removesuffix(".yaml").replace(".", "-"),
        WORDNET_BASE + path.name, "Open English WordNet team; Princeton University WordNet",
        "CC-BY-4.0 + Princeton WordNet License",
        "Open English WordNet https://github.com/globalwordnet/english-wordnet/blob/main/LICENSE.md; "
        "https://creativecommons.org/licenses/by/4.0/; see bundled attribution and license notices "
        "in docs/licenses/open-english-wordnet-LICENSE.md and open-english-wordnet-WNDB_License.txt.",
        hashlib.sha256(raw).hexdigest(),
        hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
    )
    return source, yaml.load(raw, Loader=UniqueLoader)


def wordnet(path):
    source, records = read_wordnet(path)
    rows, counts = wordnet_records(source, records)
    return source, rows, counts


def compile_question(spec, candidates, sources):
    """Reusable source-neutral compilation; adapters supply scoped candidates.

    Source record IDs are not conflated with game answer IDs. Identical name
    keys form one spelling unit; every original record remains in the ledger.
    Aliases cannot shadow another canonical or be owned by multiple groups.
    """
    require_id(spec.id, "bulk question ID")
    groups = defaultdict(list)
    seen = set()
    for row in candidates:
        identity = (row.source, row.record)
        if row.source not in sources or not row.record or identity in seen:
            raise ValueError(f"Unknown or duplicate source record: {identity}")
        seen.add(identity)
        if len(seen) > MAX_ROWS or not valid_label(row.label):
            raise ValueError("Invalid candidate label or row limit exceeded")
        groups[normalize(row.label)].append(row)
    if not groups:
        raise ValueError(f"No eligible answers for {spec.id}")
    claims = defaultdict(set)
    variants = defaultdict(lambda: defaultdict(set))
    stats = Counter()
    for key, records in groups.items():
        for row in records:
            for alias in row.aliases:
                if not valid_label(alias):
                    stats["invalid_alias_assertions"] += 1
                    continue
                alias_key = normalize(alias)
                if alias_key != key:
                    claims[alias_key].add(key)
                    variants[key][alias_key].add(alias)
    answers, ledger = [], []
    for key, records in sorted(groups.items()):
        # Deterministic and independent of file order; prefer the larger
        # settlement for the display label, not its rarity.
        records.sort(key=lambda r: (-(r.facts or {}).get("population", 0), r.label, r.source, r.record))
        canonical = records[0].label
        aid = spec.id + "-" + hashlib.sha256(key.encode("utf-8")).hexdigest()
        kept, held = {}, {}
        for alias_key, spellings in sorted(variants[key].items()):
            if alias_key in groups:
                held[alias_key] = "canonical_collision"
            elif len(claims[alias_key]) != 1:
                held[alias_key] = "multiple_owners"
            else:
                kept[alias_key] = min(spellings)
        stats.update(held.values())
        answers.append({"id": aid, "name": canonical, "source_ids": sorted({sources[r.source].url for r in records}),
                        "aliases": [{"text": v, "basis": "reviewed"} for v in kept.values()]})
        for row in records:
            alias_decisions = []
            for alias in row.aliases:
                n = normalize(alias) if isinstance(alias, str) else ""
                decision = ("invalid" if not valid_label(alias) else "same_normalized_name" if n == key
                            else held[n] if n in held else "accepted")
                alias_decisions.append({"label": alias, "decision": decision})
            ledger.append({"question_id": spec.id, "answer_id": aid, "answer_name": canonical,
                           "normalized": key, **asdict(row), "alias_decisions": alias_decisions})
    stats.update({"eligible_records": len(seen), "canonical_answers": len(answers),
                  "duplicate_name_records": len(seen) - len(answers),
                  "accepted_aliases": sum(len(a["aliases"]) for a in answers)})
    return {**asdict(spec), "suffixes": [], "answers": answers}, ledger, dict(stats)



def reserve_existing(draft, ledger, counts, existing, reviewed_links=None):
    """Protect all baseline spellings, including pending aliases.

    Do not infer entity identity from a matching string. Existing canonical
    collisions are held for later linking; colliding aliases are removed.
    Only entirely new spelling units are added.
    """
    owners = defaultdict(set)
    for answer in existing["answers"]:
        for label in [answer["name"], *[a["text"] for a in answer["aliases"]]]:
            owners[normalize(label)].add(answer["id"])
    reviewed_links = reviewed_links or {}
    original = {a["id"]: a for a in existing["answers"]}
    ledger_by_answer = defaultdict(list)
    for row in ledger:
        ledger_by_answer[row["answer_id"]].append(row)
    kept, held, linked = [], {}, {}
    for a in draft["answers"]:
        collisions = owners.get(normalize(a["name"]))
        if collisions:
            rows = ledger_by_answer[a["id"]]
            link = (reviewed_links.get((rows[0]["source"], rows[0]["record"]))
                    if len(rows) == 1 else None)
            if link:
                qid, target, label = link
                if (qid != existing["id"] or collisions != {target}
                        or label != original[target]["name"] or normalize(label) != normalize(a["name"])):
                    raise ValueError(f"Reviewed identity link drift: {qid}/{target}")
                aliases = [v for v in a["aliases"] if normalize(v["text"]) not in owners]
                if aliases:
                    linked[a["id"]] = target
                    kept.append({**a, "id": target, "name": original[target]["name"], "aliases": aliases})
                    continue
            held[a["id"]] = sorted(collisions)
            continue
        a["aliases"] = [v for v in a["aliases"] if normalize(v["text"]) not in owners]
        kept.append(a)
    for row in ledger:
        if row["answer_id"] in held:
            row["import_status"] = "held_existing_name"
            row["existing_answer_ids"] = held[row["answer_id"]]
        elif row["answer_id"] in linked:
            row["candidate_answer_id"] = row["answer_id"]
            row["answer_id"] = linked[row["answer_id"]]
            row["import_status"] = "reviewed_existing_identity"
        else:
            row["import_status"] = "new_preview_answer"
        for decision in row["alias_decisions"]:
            if decision["decision"] == "accepted":
                if row["answer_id"] in held:
                    decision["decision"] = "held_existing_name"
                elif normalize(decision["label"]) in owners:
                    decision["decision"] = "existing_alias_collision"
    counts["candidate_canonical_answers"] = counts["canonical_answers"]
    counts["candidate_aliases"] = counts["accepted_aliases"]
    counts["held_existing_name"] = len(held)
    counts["linked_existing_identities"] = len(linked)
    counts["canonical_answers"] = len(kept) - len(linked)
    counts["accepted_aliases"] = sum(len(a["aliases"]) for a in kept)
    counts["existing_canonical_answers"] = len(existing["answers"])
    counts["preview_total_canonical_answers"] = len(existing["answers"]) + counts["canonical_answers"]
    draft["answers"] = kept
    return draft, ledger, counts


def verify_existing(old, new, qids):
    """Ensure no original accepted input (including regional aliases) changes."""
    old_matcher, new_matcher = AnswerMatcher(old), AnswerMatcher(new)
    checked = 0
    for question in old["questions"]:
        qid = question["id"]
        if qid not in qids:
            continue
        for answer in question["answers"]:
            for label in [answer["name"], *[a["text"] for a in answer["aliases"] if a["basis"] == "reviewed"]]:
                if old_matcher.validate(qid, label) != new_matcher.validate(qid, label):
                    raise ValueError(f"Existing answer recognition changed: {qid}/{label}")
                checked += 1
    return checked

def verify_matches(catalog, drafts):
    matcher = AnswerMatcher(catalog)
    result = {}
    for q in drafts:
        qid = q["id"]
        started = perf_counter()
        total = 0
        for answer in q["answers"]:
            for label in [answer["name"], *[a["text"] for a in answer["aliases"]]]:
                match = matcher.validate(qid, label)
                if match["status"] != "accepted" or match["answer"]["id"] != answer["id"]:
                    raise ValueError(f"Bulk answer round-trip failure: {qid}/{label}")
                total += 1
        elapsed = perf_counter() - started
        # A miss must never directly accept; timing includes the real fuzzy path.
        started = perf_counter()
        miss = matcher.validate(qid, "zzqxxnotanactualanswerzz")
        miss_elapsed = perf_counter() - started
        if miss["status"] == "accepted":
            raise ValueError("Unexpected direct acceptance of negative probe")
        result[qid] = {"exact_checks": total, "exact_elapsed_seconds": round(elapsed, 4),
                       "negative_probe_status": miss["status"], "negative_elapsed_seconds": round(miss_elapsed, 4)}
    return result


def run(out, base=DATA, *, geonames_path=None, wordnet_paths=(), mdd_path=None,
        wordnet_animals_path=None, cinema_paths=(), sports_paths=(), music_paths=(), expected=None):
    out, base = Path(out).resolve(), Path(base).resolve()
    live = DATA.resolve()
    if out.exists() or any(out == p or p in out.parents or out in p.parents for p in (base, live)):
        raise ValueError("Choose a fresh output directory outside production and base data")
    if not out.parent.is_dir():
        raise ValueError("Output parent must exist")
    sources, source_counts, by_question = {}, {}, defaultdict(list)
    expected = expected or {}
    old = build_catalog(base)
    existing = {q["id"]: q for q in old["questions"]}
    repair_ids = set()
    reviewed_links = {}

    def register(source, counts):
        if source.key in sources or source.url in {s.url for s in sources.values()}:
            raise ValueError(f"Duplicate source: {source.key}")
        if source.key in expected and source.sha256 != expected[source.key]:
            raise ValueError(f"Source digest mismatch: {source.key}")
        sources[source.key], source_counts[source.key] = source, counts

    def add(spec, fetched):
        source, candidates, counts = fetched
        register(source, counts)
        by_question[spec].extend(candidates)

    def repair(fetched):
        source, banks, counts = fetched
        register(source, counts)
        for qid, candidates in banks.items():
            q = existing[qid]
            from tools.bulk_animals import EXPECTED_SCOPES
            if (q["category"] != "nature" or q.get("suffixes")
                    or (q["prompt"], q["accepted_scope"]) != EXPECTED_SCOPES[qid]):
                raise ValueError(f"Unexpected animal question scope: {qid}")
            spec = Question(qid, q["prompt"], q["category"], q["accepted_scope"])
            repair_ids.add(qid)
            by_question[spec].extend(candidates)

    if geonames_path is not None:
        add(SETTLEMENTS, geonames(geonames_path))
    for path in sorted(map(Path, wordnet_paths)):
        add(NOUNS, wordnet(path))
    if mdd_path is not None or wordnet_animals_path is not None:
        from tools import bulk_animals
        if mdd_path is not None:
            repair(bulk_animals.mdd(mdd_path))
            reviewed_links.update(bulk_animals.REVIEWED_LINKS)
        if wordnet_animals_path is not None:
            repair(bulk_animals.wordnet_animals(wordnet_animals_path))
    if cinema_paths:
        from tools.bulk_cinema import read_snapshot
        cinema_names = {}
        for path in sorted(map(Path, cinema_paths)):
            source, banks, counts = read_snapshot(path)
            register(source, counts)
            for spec, candidates in banks.items():
                for row in candidates:
                    key = (spec.id, row.record)
                    if cinema_names.setdefault(key, row.label) != row.label:
                        raise ValueError(f"Conflicting cinema snapshot labels: {key}")
                by_question[spec].extend(candidates)
    if music_paths:
        from tools.bulk_music import read_snapshot as read_music
        music_names = {}
        for path in sorted(map(Path, music_paths)):
            source, banks, counts = read_music(path)
            register(source, counts)
            for spec, candidates in banks.items():
                for row in candidates:
                    key = (spec.id, row.record)
                    if music_names.setdefault(key, normalize(row.label)) != normalize(row.label):
                        raise ValueError(f"Conflicting music snapshot labels: {key}")
                by_question[spec].extend(candidates)
    if sports_paths:
        from tools.bulk_sports import read_snapshot as read_sports
        sports_names = {}
        for path in sorted(map(Path, sports_paths)):
            source, banks, counts = read_sports(path)
            register(source, counts)
            for spec, candidates in banks.items():
                for row in candidates:
                    key = (spec.id, row.record)
                    if sports_names.setdefault(key, normalize(row.label)) != normalize(row.label):
                        raise ValueError(f"Conflicting sports snapshot labels: {key}")
                by_question[spec].extend(candidates)
    if not sources or set(expected) - sources.keys():
        raise ValueError("Select at least one adapter; pins must name supplied sources")
    drafts, ledger, stats, repairs, repair_drafts = [], [], {}, {}, []
    for spec, records in sorted(by_question.items(), key=lambda t: t[0].id):
        draft, evidence, counts = compile_question(spec, records, sources)
        if spec.id in repair_ids:
            draft, evidence, counts = reserve_existing(draft, evidence, counts, existing[spec.id], reviewed_links)
            if draft["answers"]:
                repairs[spec.id] = draft["answers"]
                repair_drafts.append(draft)
        else:
            drafts.append(draft)
        ledger.extend(evidence)
        stats[spec.id] = counts
    urls = {s.url: s for s in sources.values()}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "preview"
        summary = build_shadow(staged, base, drafts=drafts, pool="global", source_prefix="bulk",
                               source_metadata_for=lambda url: urls[url].metadata(),
                               existing_repairs=repairs, repair_review_only=True)
        catalog = build_catalog(staged / "data")
        checks = verify_matches(catalog, drafts + repair_drafts)
        if repairs:
            summary["original_inputs_preserved"] = verify_existing(old, catalog, repairs)
        evidence_path = staged / "bulk-evidence.jsonl"
        with evidence_path.open("w", encoding="utf-8", newline="\n") as file:
            for row in ledger:
                file.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        report = {"schema": SCHEMA, "sources": {k: asdict(v) for k, v in sorted(sources.items())},
                  "source_counts": source_counts, "questions": stats, "verification": checks,
                  "evidence_sha256": hashlib.sha256(evidence_path.read_bytes()).hexdigest(),
                  "catalog": summary, "human_reviewed": False, "rarity_calibrated": False,
                  "active_import": False}
        (staged / "bulk-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        # Atomic publication only after all validation passes; no overwrite.
        if out.exists():
            raise ValueError("Output appeared during the build")
        staged.rename(out)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--base", type=Path, default=DATA)
    p.add_argument("--geonames", type=Path, help="Local cities15000.zip")
    p.add_argument("--wordnet", type=Path, action="append", default=[], help="Local noun.<domain>.yaml; repeatable")
    p.add_argument("--mdd", type=Path, help="Local pinned Mammal Diversity Database v2.5 CSV")
    p.add_argument("--wordnet-animals", type=Path, help="Local noun.animal.yaml; expands four existing prompts")
    p.add_argument("--wikidata-cinema", type=Path, action="append", default=[], help="Local fixed-query cinema CSV; repeatable")
    p.add_argument("--music-pack", action="store_true")
    p.add_argument("--cinema-pack", action="store_true")
    p.add_argument("--sports-pack", action="store_true", help="Use bundled checksum-pinned sports snapshots offline")
    p.add_argument("--wikidata-sports", type=Path, nargs="+", default=[], help="Wikidata sports CSV or CSV.GZ snapshots")
    p.add_argument("--expect-sha256", action="append", default=[], metavar="SOURCE=SHA256")
    args = p.parse_args()
    pins = {}
    for value in args.expect_sha256:
        key, sep, sha = value.partition("=")
        if not sep or not re.fullmatch(r"[a-f0-9]{64}", sha) or key in pins:
            p.error("Expected unique SOURCE=64-lowercase-hex-digit SHA256 pins")
        pins[key] = sha
    args.wikidata_music = []
    for kind in ("music", "cinema", "sports"):
        if not getattr(args, kind + "_pack"):
            continue
        paths = getattr(args, "wikidata_" + kind)
        if paths:
            p.error(f"Choose --{kind}-pack or individual snapshots")
        directory = ROOT / "docs/planning"
        manifest = json.loads((directory / f"bulk-{kind}-pilot.json").read_text(encoding="utf8"))
        for key, meta in manifest["sources"].items():
            recipe = key.removeprefix(f"wikidata-{kind}-")
            require_id(recipe, "recipe")
            digest = meta["sha256"]
            if pins.setdefault(key, digest) != digest:
                p.error(f"Conflicting {kind} pack pin for {key}")
            paths.append(directory / f"{kind}-snapshots" / (recipe + ".csv.gz"))
    print(json.dumps(run(args.out, args.base, geonames_path=args.geonames,
                         wordnet_paths=args.wordnet, mdd_path=args.mdd,
                         wordnet_animals_path=args.wordnet_animals, cinema_paths=args.wikidata_cinema,
                         sports_paths=args.wikidata_sports, music_paths=args.wikidata_music, expected=pins), indent=2))


if __name__ == "__main__":
    main()
