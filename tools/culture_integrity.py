"""Phase 8.4 — frozen Culture integrity and collision audit (offline only)."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

from engine.catalog import normalize, question_fingerprint, build_catalog
from engine.match import AnswerMatcher, suffix_forms
from tools import culture_entities as pilot
from tools.culture_playtest import culture_questions

BASELINE_COMMIT = "493914d84348ad4aa7fcdea7a0d1d4ffe36eefb6"
BASELINE = pilot.PILOT / "integrity-baseline.json"
SCHEMA = "culture-integrity-v1"


def sha(value):
    return hashlib.sha256(pilot.json_compact(value).encode("utf-8")).hexdigest()


def inventory_hashes(tables, links):
    """Platform-neutral semantic hashes: actual CSV row order and values."""
    return {**{name + ".csv": sha(rows) for name, rows in tables.items()},
            "identity-links.csv": sha(links)}


def frozen_snapshot(catalog, tables, links):
    return {"schema_version": SCHEMA, "baseline_commit": BASELINE_COMMIT,
            "table_hashes": inventory_hashes(tables, links),
            "question_fingerprints": {q["id"]: question_fingerprint(catalog, q)
                                      for q in catalog["questions"]}}


def check_frozen(catalog, tables, links, baseline_path=BASELINE):
    expected = json.loads(baseline_path.read_text(encoding="utf-8"))
    actual = frozen_snapshot(catalog, tables, links)
    if expected.get("schema_version") != SCHEMA or expected.get("baseline_commit") != BASELINE_COMMIT:
        raise ValueError("Invalid Culture integrity baseline")
    if set(actual["table_hashes"]) != set(expected.get("table_hashes", {})):
        raise ValueError("Frozen table inventory changed")
    changed = [name for name, digest in actual["table_hashes"].items()
               if digest != expected["table_hashes"][name]]
    if changed:
        raise ValueError("Frozen Culture table digest changed: " + ", ".join(changed))
    if actual["question_fingerprints"] != expected.get("question_fingerprints"):
        raise ValueError("Frozen Culture question fingerprints changed")
    if actual != expected:
        raise ValueError("Unexpected integrity baseline metadata")
    return actual


def validate_locator(locator, registered_url):
    """Validate URL-shaped evidence, not the evidence's factual contents.

    Local source locators such as a page/row or record ID remain valid text.
    URL evidence must use HTTPS on the registered host (www is equivalent).
    """
    if "://" not in locator and not re.match(r"(?i)^https?:", locator):
        return
    parsed, registered = urlparse(locator), urlparse(registered_url)
    def host(value):
        return (value.hostname or "").removeprefix("www.")
    if (parsed.scheme != "https" or not host(parsed) or host(parsed) != host(registered)
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in {None, 443} or any(c.isspace() for c in locator)):
        raise ValueError("Evidence URL must use HTTPS on its registered source host")


def fold_latin(raw):
    """Diagnostic heuristic only; never used to accept input or merge entities.

    Latin-only, no cross-script transliteration. NFKC/casefold is the current
    catalog normalizer; these extra lossy rules are intentionally conservative
    in purpose, not a language model or comprehensive transliterator.
    """
    if pilot.script_of(raw) != "Latn":
        return None
    key = normalize(raw)
    key = re.sub(r"aa+", "a", key)
    key = re.sub(r"ee+|ii+", "i", key)
    key = re.sub(r"oo+|uu+", "u", key)
    for before, after in (("zh", "l"), ("th", "t"), ("dh", "d"), ("ph", "f"), ("w", "v")):
        key = key.replace(before, after)
    key = re.sub(r"([a-z])\1+", r"\1", key)
    return key or None


def indexed_labels(q, *, pending=True):
    """Keep exact evidence for every spelling and its scoped answer ID."""
    labels = defaultdict(list)
    for answer in q["answers"]:
        entries = [(answer["name"], "canonical")] + [
            (a["text"], a["basis"]) for a in answer["aliases"]
            if pending or a["basis"] == "reviewed"]
        for raw, basis in entries:
            key = normalize(raw)
            if key:
                labels[key].append({"answer_id": answer["id"], "text": raw, "basis": basis})
    return labels


def answer_ids(entries):
    return sorted({e["answer_id"] for e in entries})


def suffixes(q):
    return tuple(dict.fromkeys(k for suffix in q.get("suffixes", []) if (k := normalize(suffix))))


def question_conflicts(q, *, pending=True):
    """Find direct keys, lossy folds, and competing exact/suffix targets."""
    exact = indexed_labels(q, pending=pending)
    folded = defaultdict(list)
    conflicts = []
    for key, entries in exact.items():
        if len(answer_ids(entries)) > 1:
            conflicts.append({"kind": "exact", "key": key, "answer_ids": answer_ids(entries),
                              "entries": entries})
        for entry in entries:
            k = fold_latin(entry["text"])
            if k:
                folded[k].append(entry)
    # Inspect every possible direct or one-suffix input. Include competing
    # fallback-only keys when configured suffixes overlap, not only a full
    # stored key shadowing a shorter stored key.
    endings = suffixes(q)
    for witness in direct_witnesses(q, exact):
        matched = [key for key in suffix_forms(witness, endings) if key in exact]
        if len(matched) > 1 and len({tuple(answer_ids(exact[key])) for key in matched}) > 1:
            entries = [entry for key in matched for entry in exact[key]]
            conflicts.append({"kind": "suffix_shadow", "key": witness,
                              "fallback_key": "|".join(matched[1:]),
                              "answer_ids": answer_ids(entries), "entries": entries})
    for key, entries in folded.items():
        # A genuine fold-only conflict involves two DIFFERENT exact keys
        # belonging to different answers. Exact collisions are tracked above.
        exact_sets = defaultdict(set)
        for entry in entries:
            exact_sets[normalize(entry["text"])].add(entry["answer_id"])
        if len(exact_sets) > 1 and len(answer_ids(entries)) > 1:
            conflicts.append({"kind": "latin_fold", "key": key, "answer_ids": answer_ids(entries),
                              "entries": entries})
    return sorted(conflicts, key=lambda x: (x["kind"], x["key"], x.get("fallback_key", ""), x["answer_ids"]))


def direct_ids(index, key, endings):
    # Mirror AnswerMatcher's direct stage: exact precedes suffix stripping;
    # never run any heuristic fold or fuzzy match.
    if key and len(key) <= 120:
        for candidate in suffix_forms(key, endings):
            if candidate in index:
                return answer_ids(index[candidate])
    return []


def direct_witnesses(q, labels):
    keys = set(labels)
    tails = suffixes(q)
    for key in labels:
        keys.update(key + tail for tail in tails)
    return sorted(k for k in keys if 0 < len(k) <= 120)


def conflict_signature(row):
    return (row["kind"], row["key"], row.get("fallback_key", ""), tuple(row["answer_ids"]))


def guard_preview(baseline, candidate, changed_ids):
    """Reject new collision groups and changes to accepted direct witnesses.

    Both strict and permissive indexes are audited, including pending
    aliases; folds are used only to quarantine new ambiguous proposals,
    not to decide which answer is right. No production matcher change.
    """
    old = culture_questions(baseline)
    new = culture_questions(candidate)
    result = {"questions_checked": len(set(changed_ids)), "accepted_direct_witnesses_checked": 0,
              "new_conflicts": 0, "changed_accepted_witnesses": 0}
    for qid in sorted(set(changed_ids)):
        if qid not in old or qid not in new:
            raise ValueError("Unknown Culture question in collision gate")
        for pending in (False, True):
            before, after = old[qid], new[qid]
            prior = {conflict_signature(r) for r in question_conflicts(before, pending=pending)}
            introduced = [r for r in question_conflicts(after, pending=pending)
                          if conflict_signature(r) not in prior]
            if introduced:
                r = introduced[0]
                raise ValueError(f"New {r['kind']} collision in {qid}: {r['key']}; requires separate disambiguation review")
            old_index = indexed_labels(before, pending=pending)
            new_index = indexed_labels(after, pending=pending)
            for key in direct_witnesses(before, old_index):
                found = direct_ids(old_index, key, suffixes(before))
                if len(found) != 1:
                    continue
                result["accepted_direct_witnesses_checked"] += 1
                if found != direct_ids(new_index, key, suffixes(after)):
                    raise ValueError(f"Would change an accepted exact/suffix witness in {qid}: {key}")
    return result


def cross_scope_queue(tables):
    """Same/folded spelling across different entities is a review lead only."""
    members = pilot.unique(tables["memberships"], "legacy_answer_id")
    exact, folded = defaultdict(list), defaultdict(list)
    for qrow in tables["memberships"]:
        entry = {"question_id": qrow["question_id"], "entity_id": qrow["entity_id"],
                 "answer_id": qrow["legacy_answer_id"], "text": qrow["canonical_name"], "basis": "canonical"}
        exact[normalize(entry["text"])].append(entry)
        if k := fold_latin(entry["text"]):
            folded[k].append(entry)
    for row in tables["aliases"]:
        member = members[row["legacy_answer_id"]]
        entry = {"question_id": member["question_id"], "entity_id": row["entity_id"],
                 "answer_id": row["legacy_answer_id"], "text": row["text"], "basis": row["legacy_basis"]}
        exact[normalize(entry["text"])].append(entry)
        if k := fold_latin(entry["text"]):
            folded[k].append(entry)

    def overlap(entries, *, distinct_keys):
        return any(a["question_id"] != b["question_id"] and a["entity_id"] != b["entity_id"]
                   and (not distinct_keys or normalize(a["text"]) != normalize(b["text"]))
                   for i, a in enumerate(entries) for b in entries[i+1:])

    def queue(index, distinct_keys):
        return [{"key": key, "entries": sorted(entries, key=pilot.json_compact)}
                for key, entries in sorted(index.items()) if overlap(entries, distinct_keys=distinct_keys)]
    return {"cross_question_exact": queue(exact, False), "cross_question_fold": queue(folded, True)}


def provenance(catalog, tables, data_dir=pilot.DATA):
    """Independently validate evidence links and surface unverified provenance.

    Broad references and unknown licences remain explicitly flagged. This
    checks consistency of local records, NOT factual truth or legal clearance.
    """
    qs = culture_questions(catalog)
    known = pilot.catalog_answers(catalog)
    evidence = pilot.evidence_index(data_dir, known)
    entities = pilot.unique(tables["entities"], "entity_id")
    members = pilot.unique(tables["memberships"], "legacy_answer_id")
    sources = pilot.unique(tables["sources"], "source_id")
    issues = {"broad_memberships": [], "broad_aliases": [], "pending_aliases": [],
              "unknown_language_aliases": [], "source_licence_review": []}
    by_question = defaultdict(Counter)
    stats = Counter()
    for sid, row in sources.items():
        metadata = json.loads(row["metadata_json"])
        parsed = urlparse(row["url"])
        if (parsed.scheme != "https" or not parsed.hostname or sid not in catalog["sources"]
                or metadata != catalog["sources"][sid] or row["url"] != metadata["url"]
                or row["publisher"] != metadata.get("publisher", "") or row["kind"] != metadata.get("kind", "")):
            raise ValueError(f"Invalid source metadata: {sid}")
        # The baseline offers no licence verification. Do not infer public
        # domain or commercial permission from host, type, or publisher.
        if row["license_id"] or row["license_status"] != "not_recorded_review_required":
            raise ValueError(f"Unverified licence metadata changed: {sid}")
        issues["source_licence_review"].append({"source_id": sid, "url": row["url"]})
    for name in ("memberships", "aliases"):
        for row in tables[name]:
            aid, eid = row["legacy_answer_id"], row["entity_id"]
            if aid not in members or eid not in entities or members[aid]["entity_id"] != eid or aid not in known:
                raise ValueError(f"Orphan or mismatched {name} record: {aid}")
            qid = members[aid]["question_id"]
            if qid not in qs or known[aid][0]["id"] != qid:
                raise ValueError(f"Invalid question scope: {aid}")
            refs = pilot.ids(row["source_ids"])
            if not refs or len(refs) != len(set(refs)) or not set(refs) <= set(qs[qid]["source_ids"]) & sources.keys():
                raise ValueError(f"Unregistered or out-of-scope evidence source: {aid}")
            kind = "canonical" if name == "memberships" else "alias"
            raw = row["canonical_name"] if kind == "canonical" else row["text"]
            recs = json.loads(row["evidence_json"])
            if not isinstance(recs, list) or any(not isinstance(e, dict) for e in recs):
                raise ValueError(f"Malformed evidence records: {aid}")
            expected = list(evidence.get((aid, raw, kind), []))
            if kind == "alias" and row["correction_source_id"]:
                alias = next((a for a in known[aid][1]["aliases"] if a["text"] == raw), None)
                if not alias or row["correction_source_id"] != alias.get("source_id") or (
                        row["correction_report_id"] != alias.get("correction_report_id")):
                    raise ValueError(f"Invalid correction evidence: {aid}")
                expected.append({"ledger": "corrections.csv", "source_id": row["correction_source_id"],
                                 "locator": row["correction_report_id"]})
            if recs != expected or any(e.get("source_id") not in refs or not e.get("locator") for e in recs):
                raise ValueError(f"Item evidence mismatch: {aid}/{raw}")
            scope = "item_record" if recs else "answer_reference_only"
            if row["evidence_scope"] != scope:
                raise ValueError(f"Evidence scope mismatch: {aid}/{raw}")
            ref = {"question_id": qid, "answer_id": aid, "entity_id": eid, "text": raw,
                   "source_ids": refs}
            if kind == "alias":
                ref["alias_id"] = row["alias_id"]
                if row["alias_id"] != pilot.alias_id(eid, raw) or row["script"] != pilot.script_of(raw):
                    raise ValueError(f"Alias identity or script mismatch: {aid}/{raw}")
                if row["review_status"] == "pending_native_review":
                    issues["pending_aliases"].append(ref)
                    by_question[qid]["pending_aliases"] += 1
                if row["language"] == "und":
                    issues["unknown_language_aliases"].append(ref)
                    by_question[qid]["unknown_language_aliases"] += 1
            key = name + "_" + scope
            stats[key] += 1
            by_question[qid][key] += 1
            if not recs:
                issues["broad_memberships" if kind == "canonical" else "broad_aliases"].append(ref)
    return {"counts": {**dict(stats), **{k: len(v) for k, v in issues.items()}},
            "by_question": {k: dict(v) for k, v in sorted(by_question.items())},
            "review_queues": issues}


def audit_integrity(catalog, tables, links, *, baseline_path=BASELINE):
    frozen = check_frozen(catalog, tables, links, baseline_path)
    prov = provenance(catalog, tables)
    queue = cross_scope_queue(tables)
    conflicts = []
    witness_count = 0
    matchers = {pending: AnswerMatcher(catalog, allow_unreviewed_aliases=pending)
                for pending in (False, True)}
    for q in culture_questions(catalog).values():
        for pending in (False, True):
            idx = indexed_labels(q, pending=pending)
            for key in direct_witnesses(q, idx):
                expected = direct_ids(idx, key, suffixes(q))
                if len(expected) == 1:
                    result = matchers[pending].validate(q["id"], key)
                    if result["status"] != "accepted" or result["answer"]["id"] != expected[0]:
                        raise ValueError(f"Direct witness disagrees with actual matcher: {q['id']}/{key}")
                    witness_count += 1
                elif len(expected) > 1:
                    result = matchers[pending].validate(q["id"], key)
                    if result["status"] != "ambiguous" or sorted(a["id"] for a in result["candidates"]) != expected:
                        raise ValueError(f"Ambiguous witness disagrees with actual matcher: {q['id']}/{key}")
            for row in question_conflicts(q, pending=pending):
                conflicts.append({"question_id": q["id"], "mode": "including_pending" if pending else "strict", **row})
    # Separate actual matcher collisions and diagnostic fold overlaps. All are
    # visible, never fixed automatically or hidden by merging identities.
    collision_counts = Counter((r["mode"], r["kind"]) for r in conflicts)
    return {"schema_version": SCHEMA, "baseline_commit": BASELINE_COMMIT,
            "production_activation": False, "frozen_tables_verified": len(frozen["table_hashes"]),
            "question_fingerprints_preserved": len(frozen["question_fingerprints"]),
            "questions_audited": len(culture_questions(catalog)),
            "accepted_direct_witnesses_checked": witness_count,
            "in_question_conflict_counts": {mode: {kind: collision_counts[(mode,kind)]
                for kind in ("exact", "suffix_shadow", "latin_fold")} for mode in ("strict", "including_pending")},
            "in_question_conflicts": conflicts,
            "cross_question_exact_overlap_groups": len(queue["cross_question_exact"]),
            "cross_question_fold_overlap_groups": len(queue["cross_question_fold"]),
            "unresolved_canonical_overlap_groups": len(pilot.candidates(catalog, tables)),
            "cross_question_review_queue": queue, "provenance": prov}


def concise(report):
    return {**{k: v for k, v in report.items()
               if k not in {"in_question_conflicts", "cross_question_review_queue", "provenance"}},
            "provenance_counts": report["provenance"]["counts"]}


def write_report(name, report, root=pilot.ROOT):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name):
        raise ValueError("Report name must be a simple identifier")
    parent = root / "build" / "culture-integrity"
    if (root / "build").is_symlink() or parent.is_symlink():
        raise ValueError("Redirected integrity report directory")
    parent.mkdir(parents=True, exist_ok=True)
    path = parent / (name + ".json")
    with path.open("x", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check"])
    parser.add_argument("--report", metavar="NAME", help="new ignored JSON report in build/culture-integrity/")
    args = parser.parse_args()
    try:
        # Import only here to avoid a cycle; editorial preview imports the
        # guard and frozen digest gate above.
        from tools import culture_memberships as memberships
        catalog, tables, _ = memberships.load_context()
        links = pilot.read_table(pilot.PILOT / "identity-links.csv", pilot.LINK_COLUMNS)
        report = audit_integrity(catalog, tables, links)
        proposals, decisions = memberships.read_ledgers()
        _, preview_report = memberships.preview(catalog, tables, proposals, decisions)
        report["staged_preview"] = memberships.concise(preview_report)
        if args.report:
            report["output_file"] = str(write_report(args.report, report))
        print(json.dumps(concise(report), ensure_ascii=True, indent=2))
        return int(bool(report["in_question_conflicts"]))
    except (ValueError, OSError) as exc:
        print(f"Culture integrity error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
