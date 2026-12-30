"""Scope adapters for expanding existing Animals & Nature banks.

Only names and structural evidence are projected. Source descriptions, ranges,
images and rarity statistics are not copied. Every addition is review-only.
"""
from collections import Counter, defaultdict, deque
import csv
import hashlib
from io import StringIO
import re

from engine.catalog import normalize
from tools.bulk_import import Candidate, Source, MAX_ROWS, raw_bytes, read_wordnet, valid_label

MDD_URL = "https://zenodo.org/records/21654811"
MDD_SHA256 = "0d07a7e9409712fa86c1e3afadcf4c67bf4f9e16d5693a878e11ec1bf6860493"
MDD_BLOB = "28c52ee773c2f2a33036721598bd313493b316e1"
MDD_FIELDS = {"sciName", "id", "mainCommonName", "otherCommonNames", "genus", "order",
              "family", "extinct", "domestic", "flagged"}

# Root ID and verified member label. These are lexical hypernym relationships,
# not a modern biological taxonomic checklist. Known obsolete classes/roles
# are deliberately withheld. Full source remains available for future review.
ANIMAL_ROOTS = {
    "p4-birds": ("01505702-n", "bird", {
        "01506617-n", "01517309-n", "01517500-n", "01517567-n", "01517719-n", "01517944-n",
    }),
    "p4-fish": ("02514684-n", "fish", {
        "01319070-n", "01319329-n", "02515383-n", "02515461-n", "02515569-n",
        "02515879-n", "02516191-n", "02516436-n", "02516570-n",
    }),
    "p4-insects": ("02162607-n", "insect", {
        "02163599-n", "02163730-n", "02163990-n", "02164109-n",
        "02165949-n", "02166415-n",  # springtails and proturans are not true insects
    }),
    "p4-reptiles": ("01663732-n", "reptile", {
        "01702472-n", "01722044-n", "01725639-n",  # dinosaurs, synapsids, pterosaurs
    }),
}
EXPECTED_SCOPES = {
    "p4-birds": ("Name a bird.", "Common names and established regional equivalents count; the starter list is not exhaustive."),
    "p4-fish": ("Name a fish.", "Common fish names and named species count, including freshwater and marine fish; shellfish and marine mammals do not."),
    "p4-insects": ("Name an insect.", "Insects count; spiders, centipedes, worms and scorpions do not."),
    "p4-reptiles": ("Name a reptile.", "Common reptile types and named species count; amphibians do not."),
    "p4-wild-mammals": ("Name a wild mammal.", "Wild species and common groups count; birds, reptiles and domesticated animals do not."),
}
# Explicitly checked, not inferred during import. The source's primary and
# alternate common name match the existing Platypus record, which already
# accepts Duck-billed Platypus. The binomial is an additional spelling.
REVIEWED_LINKS = {("mdd-v2-5", "1000001"): ("p4-wild-mammals", "p4-wild-mammals-wd-q15343", "Platypus")}

SYNSET_ID = re.compile(r"\d{8}-n\Z")
PLACEHOLDERS = {"na", "unknown", "unnamed", "none", "notavailable", "notapplicable"}
CLASS_PREFIX = re.compile(r"^(?:genus|family|order|suborder|class|subclass|superfamily|phylum)\s+", re.I)
FOSSIL_MARKER = re.compile(r"\b(?:extinct|fossil|prehistoric)\b", re.I)


def animal_label(value):
    return valid_label(value) and normalize(value) not in PLACEHOLDERS and not CLASS_PREFIX.match(value)


def mdd_records(source, rows):
    """Filter one verified MDD release. Names from excluded records still block
    ambiguous aliases, so domestic/extinct/flagged names cannot leak back in.
    """
    records, owners, seen, counters = [], defaultdict(set), set(), Counter()
    for row in rows:
        counters["raw_rows"] += 1
        if counters["raw_rows"] > MAX_ROWS or not MDD_FIELDS <= row.keys():
            raise ValueError("Invalid MDD row or row limit exceeded")
        if None in row or any(not isinstance(row.get(field), str) for field in MDD_FIELDS):
            raise ValueError("Malformed MDD CSV record")
        ident = row["id"]
        flags = [row[k] for k in ("extinct", "domestic", "flagged")]
        if not re.fullmatch(r"[1-9]\d*", ident) or ident in seen or any(v not in {"0", "1"} for v in flags):
            raise ValueError(f"Invalid/duplicate MDD record: {ident}")
        seen.add(ident)
        scientific = row["sciName"].replace("_", " ")
        if not re.fullmatch(r"[A-Z][a-z]+ [a-z-]+", scientific) or row["genus"] != scientific.split()[0]:
            raise ValueError(f"Invalid binomial: {ident}")
        name = row["mainCommonName"].strip()
        aliases = tuple(v.strip() for v in row["otherCommonNames"].split("|") if v.strip())
        if not animal_label(name):
            raise ValueError(f"Invalid primary common name: {ident}")
        for label in (name, scientific, *aliases):
            if animal_label(label):
                owners[normalize(label)].add(ident)
        records.append((row, name, scientific, aliases))
    result = []
    for row, name, scientific, aliases in records:
        reason = next((flag for flag in ("extinct", "domestic", "flagged") if row[flag] == "1"), None)
        if reason is None and row["genus"] == "Homo":
            reason = "human"
        if reason:
            counters[f"held_{reason}"] += 1
            continue
        if len(owners[normalize(name)]) != 1:
            counters["held_ambiguous_canonical"] += 1
            continue
        kept, held = [], []
        for label in (scientific, *aliases):
            if not animal_label(label):
                counters["held_invalid_alias"] += 1
            elif owners[normalize(label)] != {row["id"]}:
                counters["held_shared_alias"] += 1
                held.append(label)
            else:
                kept.append(label)
        result.append(Candidate(source.key, row["id"], name, tuple(kept), {
            "scientific_name": scientific, "order": row["order"], "family": row["family"],
            "extinct": False, "domestic": False, "flagged": False, "shared_aliases_held": held,
        }))
    counters["eligible_records"] = len(result)
    return result, dict(counters)


def mdd(path):
    raw = raw_bytes(path)
    digest = hashlib.sha256(raw).hexdigest()
    # A release pin is required here because the licence citation identifies
    # v2.5 specifically. Another release requires explicit scope/licence review.
    if digest != MDD_SHA256:
        raise ValueError("MDD v2.5 source digest mismatch; download the documented release")
    source = Source("mdd-v2-5", MDD_URL, "Mammal Diversity Database, American Society of Mammalogists",
                    "CC-BY-4.0", "Mammal Diversity Database (2026), version 2.5, "
                    "doi:10.5281/zenodo.21654811; https://creativecommons.org/licenses/by/4.0/. "
                    "The official GitHub mirror's CSV matches the released file MD5. "
                    "Common/scientific names and taxonomic fields selected by Drifted.",
                    digest, MDD_BLOB)
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if not MDD_FIELDS <= set(reader.fieldnames or ()) or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("Unexpected MDD columns")
    rows, counts = mdd_records(source, reader)
    return source, {"p4-wild-mammals": rows}, counts


def taxonomy_records(source, records, roots=ANIMAL_ROOTS):
    if not isinstance(records, dict) or not records or len(records) > MAX_ROWS:
        raise ValueError("Invalid WordNet animal mapping")
    children = defaultdict(set)
    for ident, record in records.items():
        if (not isinstance(ident, str) or not SYNSET_ID.fullmatch(ident) or not isinstance(record, dict)
                or record.get("partOfSpeech") != "n" or not isinstance(record.get("members"), list)
                or not all(isinstance(v, str) for v in record["members"])
                or not isinstance(record.get("definition", []), list)
                or not all(isinstance(v, str) for v in record.get("definition", []))
                or not isinstance(record.get("hypernym"), list)
                or not all(isinstance(v, str) and SYNSET_ID.fullmatch(v) for v in record["hypernym"])):
            raise ValueError(f"Invalid animal synset: {ident}")
        for parent in record["hypernym"]:
            children[parent].add(ident)

    def descendants(root):
        paths = {root: [root]}
        queue = deque([root])
        while queue:
            parent = queue.popleft()
            for child in sorted(children[parent]):
                if child not in paths:
                    paths[child] = [child, *paths[parent]]
                    queue.append(child)
        return paths

    # Exclude ambiguous terms used by out-of-scope synsets as well as aliases
    # claimed by more than one selected concept. This also rejects older
    # lexical overlaps such as "bottom-feeder" or "water bug" for another type.
    member_owners = defaultdict(set)
    for ident, r in records.items():
        for word in r["members"]:
            if animal_label(word):
                member_owners[normalize(word)].add(ident)

    output, stats = {}, {"raw_synsets": len(records), "by_question": {}}
    for qid, (root, label, excluded) in roots.items():
        if root not in records or label not in records[root]["members"] or not excluded <= records.keys():
            raise ValueError(f"WordNet root or exclusion audit failed: {qid}")
        paths = descendants(root)
        blocked = set().union(*(descendants(r).keys() for r in excluded)) if excluded else set()
        rows, counts = [], Counter()
        counts["reachable_synsets"] = len(paths) - 1
        for ident, path in sorted(paths.items()):
            if ident == root:
                continue
            if ident in blocked:
                counts["held_excluded_subtree"] += 1
                continue
            record = records[ident]
            definitions = record.get("definition", [])
            # Conservative omission of explicitly extinct/fossil descriptions.
            # Definitions remain solely in the raw source, not the game.
            if any(FOSSIL_MARKER.search(d) for d in definitions):
                counts["held_fossil_descriptions"] += 1
                continue
            members = [v for v in record["members"] if animal_label(v)]
            if not members or not animal_label(record["members"][0]):
                counts["held_invalid_primary"] += 1
                continue
            # Keep the source's primary name. Do not reinterpret a remaining
            # synonym as the primary identity when that label is ambiguous.
            primary = members[0]
            if member_owners[normalize(primary)] != {ident}:
                counts["held_ambiguous_primary"] += 1
                continue
            aliases = tuple(v for v in members[1:] if member_owners[normalize(v)] == {ident})
            held = [v for v in members[1:] if member_owners[normalize(v)] != {ident}]
            counts["held_shared_alias"] += len(held)
            rows.append(Candidate(source.key, ident, primary, aliases,
                                  {"synset": ident, "hypernym_path": path, "shared_aliases_held": held}))
        counts["eligible_records"] = len(rows)
        output[qid], stats["by_question"][qid] = rows, dict(counts)
    return output, stats


def wordnet_animals(path):
    source, records = read_wordnet(path)
    if source.key != "oewn-noun-animal":
        raise ValueError("Expected noun.animal.yaml")
    rows, stats = taxonomy_records(source, records)
    return source, rows, stats
