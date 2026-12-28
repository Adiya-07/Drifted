"""Shadow entity/alias pilot: no production loader or database modifications."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import unicodedata

from engine.catalog import build_catalog, normalize, question_fingerprint
from engine.match import AnswerMatcher
from tools import culture_benchmark
from tools.culture_playtest import culture_questions

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PILOT = DATA / "entity-pilot" / "culture"
BASELINE_COMMIT = "20fe56bce841c7d8813957fbc6bfb8688004fd9f"
TABLES = {
    "entities": ("entity_id", "preferred_label", "wikidata_qid", "identity_status",
                 "anchor_legacy_answer_id", "source_ids"),
    "memberships": ("legacy_answer_id", "question_id", "question_version", "entity_id",
                    "canonical_name", "source_ids", "status", "evidence_scope", "evidence_json",
                    "reviewer", "reviewed_at"),
    # A spelling has one reusable alias_id, with one assertion per approved
    # legacy membership. Keep evidence and review status question-specific.
    "aliases": ("alias_id", "entity_id", "text", "legacy_answer_id", "language", "script",
                "kind", "review_status", "legacy_basis", "source_ids", "evidence_scope",
                "evidence_json", "reviewer", "reviewed_at", "correction_source_id",
                "correction_report_id"),
    "sources": ("source_id", "url", "publisher", "kind", "license_id", "license_status",
                "metadata_json"),
}
LINK_COLUMNS = ("anchor_legacy_answer_id", "member_legacy_answer_id", "basis",
                "source_ids", "locator", "reviewer", "reviewed_at")
LEDGERS = (
    "phase6-reviewed-public.csv", "phase7-reviewed-public.csv", "phase71-playtest-reviews.csv",
    "phase72-fabric-reviews.csv", "phase73-wikidata-reviewed.csv",
    "phase77-official-culture-reviews.csv", "phase78-culture-review.csv",
)
SCRIPTS = {"LATIN": "Latn", "TAMIL": "Taml", "TELUGU": "Telu", "KANNADA": "Knda",
           "MALAYALAM": "Mlym", "DEVANAGARI": "Deva", "BENGALI": "Beng", "GUJARATI": "Gujr",
           "GURMUKHI": "Guru", "ORIYA": "Orya", "ARABIC": "Arab", "CYRILLIC": "Cyrl",
           "GREEK": "Grek"}


def json_compact(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def script_of(text):
    scripts = set()
    for char in text:
        if unicodedata.category(char)[0] not in "LM":
            continue
        prefix = unicodedata.name(char, "").split(" ", 1)[0]
        if prefix == "COMBINING":
            continue
        scripts.add(SCRIPTS.get(prefix, "Zzzz"))
    return next(iter(scripts)) if len(scripts) == 1 else "Zyyy" if not scripts else "Zmix"  # Local sentinel for multiple scripts, not an ISO code.


def read_table(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if tuple(reader.fieldnames or ()) != tuple(columns):
            raise ValueError(f"Unexpected schema in {path.name}")
        rows = list(reader)
        if any(None in row or any(v is None for v in row.values()) for row in rows):
            raise ValueError(f"Malformed row in {path.name}")
        return rows


def write_table(path, columns, rows):
    with path.open("x", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=columns, lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def ids(value):
    return value.split("|") if value else []


def catalog_answers(catalog):
    return {a["id"]: (q, a) for q in culture_questions(catalog).values() for a in q["answers"]}


def evidence_index(data_dir, known):
    evidence = defaultdict(list)
    for name in LEDGERS:
        with (data_dir / "candidates" / name).open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                aid = row.get("answer_id")
                if aid not in known:
                    continue
                q, a = known[aid]
                kind = row.get("kind", row.get("record_type"))
                kind = "canonical" if kind in {"answer", "canonical"} else kind
                raw = row.get("text", row.get("label", ""))
                sid = row.get("source_id", "")
                if (row.get("question_id") != q["id"] or sid not in q["source_ids"]
                    or kind not in {"canonical", "alias"}):
                    continue
                if kind == "canonical" and raw != a["name"]:
                    continue
                if kind == "alias" and raw not in {x["text"] for x in a["aliases"]}:
                    continue
                record = {"ledger": name, "source_id": sid,
                          "locator": row.get("locator", row.get("source_locator", row.get("source_record", "")))}
                if row.get("evidence_url"):
                    record["url"] = row["evidence_url"]
                key = (aid, raw, kind)
                if record not in evidence[key]:
                    evidence[key].append(record)
    return {k: sorted(v, key=json_compact) for k, v in evidence.items()}


def alias_id(entity_id, text):
    return "ca-" + hashlib.sha256((entity_id + "\0" + text).encode("utf-8")).hexdigest()[:32]


def source_references(records, fallback):
    return sorted({x["source_id"] for x in records}) if records else sorted(fallback)


def link_map(known, evidence, links):
    """Consume an explicit ledger of reviewed identity links; no fuzzy merging."""
    mapping = {aid: aid for aid in known}
    link_members = set()
    for row in links:
        anchor, member = row["anchor_legacy_answer_id"], row["member_legacy_answer_id"]
        if anchor not in known or member not in known or anchor == member or member in link_members:
            raise ValueError("Unknown, duplicate or self identity link")
        aq, a = known[anchor]
        bq, b = known[member]
        if aq["id"] == bq["id"]:
            raise ValueError("No within-question entity merges in this pilot")
        if not row["reviewer"] or not row["reviewed_at"] or not row["locator"]:
            raise ValueError("Identity link lacks review provenance")
        refs = set(ids(row["source_ids"]))
        if not refs or not refs <= set(a["source_ids"]) | set(b["source_ids"]):
            raise ValueError("Identity link source is not inherited from its answers")
        if row["basis"] == "same_source_record":
            ra = {(x["source_id"], x["locator"]) for x in evidence.get((anchor, a["name"], "canonical"), [])}
            rb = {(x["source_id"], x["locator"]) for x in evidence.get((member, b["name"], "canonical"), [])}
            if len(refs) != 1 or (next(iter(refs)), row["locator"]) not in ra & rb:
                raise ValueError("Shared record identity link lacks matching item-level evidence")
        elif row["basis"] != "editorial_same_identity":
            raise ValueError("Unknown identity review basis")
        # Initial editor approves only equal labels from compatible scopes;
        # later different-label proposals must have explicitly reviewed schema.
        if normalize(a["name"]) != normalize(b["name"]):
            raise ValueError("Different identity labels require a future reviewed migration")
        mapping[member] = anchor
        link_members.add(member)
    if any(anchor in link_members for anchor in mapping.values()):
        raise ValueError("Chained identity links are not allowed; reference stable anchor directly")
    seen = set()
    for aid, anchor in mapping.items():
        key = (known[aid][0]["id"], anchor)
        if key in seen:
            raise ValueError("Entity has two legacy answers in one question")
        seen.add(key)
    return mapping


def seed_tables(catalog, data_dir, links):
    known = catalog_answers(catalog)
    evidence = evidence_index(data_dir, known)
    mapping = link_map(known, evidence, links)
    groups = defaultdict(list)
    for aid, anchor in mapping.items():
        groups[anchor].append(aid)
    tables = {name: [] for name in TABLES}
    all_source_ids = set()
    for anchor, members in sorted(groups.items()):
        entity_id = "ce-" + anchor
        refs = sorted({sid for aid in members for sid in known[aid][1]["source_ids"]})
        all_source_ids.update(refs)
        tables["entities"].append(dict(entity_id=entity_id, preferred_label=known[anchor][1]["name"],
            wikidata_qid="", identity_status="linked_editorial" if len(members) > 1 else "legacy_unlinked",
            anchor_legacy_answer_id=anchor, source_ids="|".join(refs)))
        for aid in sorted(members):
            q, a = known[aid]
            records = evidence.get((aid, a["name"], "canonical"), [])
            tables["memberships"].append(dict(legacy_answer_id=aid, question_id=q["id"],
                question_version=str(q["version"]), entity_id=entity_id, canonical_name=a["name"],
                source_ids="|".join(a["source_ids"]), status="legacy_inherited",
                evidence_scope="item_record" if records else "answer_reference_only",
                evidence_json=json_compact(records), reviewer="", reviewed_at=""))
            for alias in a["aliases"]:
                raw, basis = alias["text"], alias["basis"]
                recs = evidence.get((aid, raw, "alias"), [])
                if alias.get("source_id"):
                    recs = recs + [{"ledger": "corrections.csv", "source_id": alias["source_id"],
                                    "locator": alias["correction_report_id"]}]
                sids = source_references(recs, a["source_ids"])
                all_source_ids.update(sids)
                tables["aliases"].append(dict(alias_id=alias_id(entity_id, raw), entity_id=entity_id,
                    text=raw, legacy_answer_id=aid, language="und", script=script_of(raw),
                    kind="legacy_variant", review_status="legacy_reviewed" if basis=="reviewed" else "pending_native_review",
                    legacy_basis=basis, source_ids="|".join(sids),
                    evidence_scope="item_record" if recs else "answer_reference_only",
                    evidence_json=json_compact(recs), reviewer="", reviewed_at="",
                    correction_source_id=alias.get("source_id", ""), correction_report_id=alias.get("correction_report_id", "")))
    # Include all question-level references too so future projection needs no
    # fabricated source metadata. Preserve the complete registered record.
    all_source_ids.update(sid for q in culture_questions(catalog).values() for sid in q["source_ids"])
    for sid in sorted(all_source_ids):
        metadata = catalog["sources"][sid]
        tables["sources"].append(dict(source_id=sid, url=metadata["url"], publisher=metadata.get("publisher",""),
            kind=metadata.get("kind",""), license_id="", license_status="not_recorded_review_required",
            metadata_json=json_compact(metadata)))
    tables["memberships"].sort(key=lambda r: r["legacy_answer_id"])
    tables["aliases"].sort(key=lambda r: (r["alias_id"], r["legacy_answer_id"]))
    return tables


def unique(rows, column):
    index = {}
    for row in rows:
        if not row[column] or row[column] in index:
            raise ValueError(f"Missing or duplicate {column}")
        index[row[column]] = row
    return index


def project(catalog, tables):
    """Build a shadow catalog solely from migrated answer/alias tables.

    Question definition (scope/version/metadata) and non-culture data remain
    unchanged. Alias assertions never leak across memberships.
    """
    result = deepcopy(catalog)
    qs = culture_questions(result)
    entities = unique(tables["entities"], "entity_id")
    members = unique(tables["memberships"], "legacy_answer_id")
    sources = unique(tables["sources"], "source_id")
    for sid, row in sources.items():
        metadata = json.loads(row["metadata_json"])
        if (sid not in result["sources"] or metadata != result["sources"][sid]
            or row["url"] != metadata["url"] or row["publisher"] != metadata.get("publisher","")
            or row["kind"] != metadata.get("kind","")):
            raise ValueError("Pilot source metadata changed")
    for q in qs.values():
        q["answers"] = []
    answer_map = {}
    seen = set()
    for aid, row in members.items():
        qid, eid = row["question_id"], row["entity_id"]
        if qid not in qs or eid not in entities or row["status"] != "legacy_inherited":
            raise ValueError("Invalid or non-inherited membership")
        if row["question_version"] != str(qs[qid]["version"]):
            raise ValueError("Question version mismatch")
        if (qid, eid) in seen:
            raise ValueError("Duplicate question/entity membership")
        seen.add((qid,eid))
        refs = ids(row["source_ids"])
        if not refs or not set(refs) <= set(qs[qid]["source_ids"]) & sources.keys():
            raise ValueError("Membership source missing")
        answer = {"id": aid, "name": row["canonical_name"], "source_ids": refs, "aliases": []}
        qs[qid]["answers"].append(answer)
        answer_map[aid] = answer
    alias_keys = set()
    for row in tables["aliases"]:
        aid, eid, raw = row["legacy_answer_id"], row["entity_id"], row["text"]
        if aid not in members or members[aid]["entity_id"] != eid or row["alias_id"] != alias_id(eid, raw):
            raise ValueError("Alias entity / membership mismatch")
        if not normalize(raw) or not set(ids(row["source_ids"])) <= sources.keys() or not row["source_ids"]:
            raise ValueError("Alias lacks text or registered evidence")
        key = (row["alias_id"], aid)
        if key in alias_keys:
            raise ValueError("Duplicate alias assertion")
        alias_keys.add(key)
        basis = row["legacy_basis"]
        if (basis, row["review_status"]) not in {("reviewed","legacy_reviewed"),
                  ("curated_pending_native_speaker_review","pending_native_review")}:
            raise ValueError("Alias review status changed")
        alias = {"text": raw, "basis": basis}
        if row["correction_source_id"] or row["correction_report_id"]:
            if not row["correction_source_id"] or not row["correction_report_id"]:
                raise ValueError("Missing correction provenance")
            alias.update(source_id=row["correction_source_id"], correction_report_id=row["correction_report_id"])
        answer_map[aid]["aliases"].append(alias)
    if set(row["entity_id"] for row in members.values()) != entities.keys():
        raise ValueError("Unreferenced entity")
    for q in qs.values():
        q["answers"].sort(key=lambda a:a["id"])
        for a in q["answers"]:
            a["aliases"].sort(key=lambda x:x["text"])
    return result


def candidates(catalog, tables):
    """Unresolved normalized-name overlaps are proposals only, not links."""
    groups = defaultdict(list)
    for row in tables["memberships"]:
        groups[normalize(row["canonical_name"])].append(row)
    return [{"normalized_name": k, "entries": [{field:r[field] for field in
              ("question_id","legacy_answer_id","entity_id","canonical_name")} for r in rows]}
            for k, rows in sorted(groups.items()) if len({r["entity_id"] for r in rows}) > 1]


def stats(catalog, tables):
    groups = Counter(r["entity_id"] for r in tables["memberships"])
    return {"questions": len(culture_questions(catalog)),
            "legacy_memberships": len(tables["memberships"]), "entities": len(tables["entities"]),
            "linked_entities": sum(n > 1 for n in groups.values()),
            "duplicate_memberships_consolidated": sum(n-1 for n in groups.values()),
            "alias_assertions": len(tables["aliases"]),
            "unique_entity_spellings": len({r["alias_id"] for r in tables["aliases"]}),
            "pending_alias_assertions": sum(r["review_status"] == "pending_native_review" for r in tables["aliases"]),
            "alias_item_evidence": sum(r["evidence_scope"] == "item_record" for r in tables["aliases"]),
            "sources": len(tables["sources"]),
            "unresolved_name_overlap_groups": len(candidates(catalog,tables))}


def check(catalog, tables, expected):
    # Exact seed equality validates provenance, stable IDs, scope, script,
    # review state, and every inherited field. 8.3 can extend this explicitly.
    for name in TABLES:
        if tables[name] != expected[name]:
            raise ValueError(f"{name}.csv differs from the 8.2 reviewed migration")
    shadow = project(catalog, tables)
    if shadow != catalog:
        raise ValueError("Shadow projection differs from live catalog")
    fingerprints = {q["id"]: question_fingerprint(catalog,q) for q in catalog["questions"]}
    if fingerprints != {q["id"]: question_fingerprint(shadow,q) for q in shadow["questions"]}:
        raise ValueError("Question fingerprint changed")
    rows, _ = culture_benchmark.load_baseline()
    compare = culture_benchmark.compare(rows, AnswerMatcher(shadow))
    if compare["changes"]:
        raise ValueError("Frozen benchmark changed: " + json_compact(compare["changes"][:5]))
    return {"schema_version": "culture-shadow-v1", "baseline_commit": BASELINE_COMMIT,
            **stats(catalog,tables), "catalog_identical": True,
            "fingerprints_preserved": len(fingerprints), "benchmark_cases": len(rows),
            "benchmark_changes": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["seed", "check"])
    parser.add_argument("--candidates", type=Path, help="write unresolved name-overlap proposals locally (not approved)")
    args = parser.parse_args()
    catalog = build_catalog(DATA)
    links = read_table(PILOT / "identity-links.csv", LINK_COLUMNS)
    expected = seed_tables(catalog, DATA, links)
    if args.command == "seed":
        if any((PILOT / (name + ".csv")).exists() for name in TABLES):
            raise ValueError("Pilot tables exist. Refusing to overwrite migrated data.")
        check(catalog, expected, expected)
        for name, fields in TABLES.items():
            write_table(PILOT / (name + ".csv"), fields, expected[name])
    tables = {name: read_table(PILOT / (name + ".csv"), fields) for name, fields in TABLES.items()}
    report = check(catalog, tables, expected)
    if args.candidates:
        args.candidates.parent.mkdir(parents=True, exist_ok=True)
        args.candidates.write_text(json.dumps(candidates(catalog,tables), indent=2, ensure_ascii=True)+"\n",
                                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
