"""Complementary factual source adapters for review-only World Culture.

The import is offline, deterministic, and records the actual input digest.
No source rows are promoted into the live catalog.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

from engine.catalog import normalize
from tools.india_source_collect import sha
from tools.global_culture_collect import ROOT

PACK = ROOT / "docs/planning/culture-multisource"
SOURCES = {
    "unicode": {
        "file": "unicode.txt", "url": "https://www.unicode.org/Public/17.0.0/ucd/PropertyValueAliases.txt",
        "repository": "https://github.com/unicode-org/unicodetools/blob/main/unicodetools/data/ucd/17.0.0/PropertyValueAliases.txt",
        "publisher": "Unicode, Inc.", "license": "Unicode-3.0",
        "license_url": "https://www.unicode.org/license.txt",
        "upstream_blob": "b92662eda2867baed56e55440e5187d52c1cb341",
        "scope": "Unicode 17.0.0 script property value aliases; technical codes excluded as game answers.",
        "questions": ["scripts"],
    },
    "glottolog": {
        "file": "glottolog.csv", "url": "https://github.com/glottolog/glottolog-cldf/blob/master/cldf/languages.csv",
        "repository": "https://github.com/glottolog/glottolog-cldf",
        "publisher": "Hammarström, Forkel, Haspelmath & Bank (2026), Glottolog 5.4, MPI-EVA",
        "license": "CC-BY-4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "upstream_blob": "ae726f85d573b462c0ab95d9c83c63f3e8faa17a",
        "scope": "First 4,000 physical lines (including header) of CLDF LanguageTable; nonexhaustive, not a popularity sample.",
        "questions": ["languages", "language-families", "sign-languages"],
    },
    "nga": {
        "file": "nga.csv", "url": "https://github.com/NationalGalleryOfArt/opendata/blob/main/data/objects.csv",
        "repository": "https://github.com/NationalGalleryOfArt/opendata",
        "publisher": "National Gallery of Art", "license": "CC0",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "upstream_blob": "749c6b93ae5db39d3b74455ec2700c43638fc4ff",
        "scope": "First 1,800 physical lines of objects.csv; complete accessioned painting/sculpture title records only.",
        "questions": ["paintings", "sculptures"],
    },
}
SCRIPT_CODES_EXCLUDED = {"Zinh", "Zyyy", "Zzzz", "Hrkt"}
# Glottolog's non-genealogical bookkeeping trees must never become language families.
NON_GENEALOGICAL = {"unat1236", "mixe1287", "arti1236", "uncl1493", "book1242",
                    "spee1234", "sign1238", "pidg1258"}
COLUMNS = ("source", "record_id", "question", "name", "aliases")
# Digests pin the exact fetched slices, not claims about an arbitrary local file.
PINNED_INPUTS = {
    "unicode": ("64e9a5f76f7a1e8b5a47d6a1f9a26522a251208f5276bdfa1559dac7cf2e827a",
                "fe5c62b543e287981db198f2acfa0ca732d12591a1024536dc8fd85dacd77104"),
    "glottolog": ("9ddfd31a66d04010693d3a083896c56bfd72ee9c927d005fa2bc4b8d4d0d19db",
                  "945fbcb37deca05bccd7c3ca0e261679f1f5373515504fdbad68f6f3cf6f49b9"),
    "nga": ("0e550b90c3afa833a6370f43240e69e03710b99693e5a7446e8800541222cc57",
            "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499"),
}

def record(source, ident, question, name, aliases=()):
    return {"source": source, "record_id": ident, "question": question,
            "name": name.strip(), "aliases": sorted(set(aliases))}

def unicode_rows(path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = [x.strip() for x in line.split("#", 1)[0].split(";")]
        if fields[0] != "sc":
            continue
        if len(fields) < 3 or not re.fullmatch(r"[A-Z][a-z]{3}", fields[1]):
            raise ValueError("Malformed Unicode script row")
        code, name = fields[1:3]
        if code in SCRIPT_CODES_EXCLUDED:
            continue
        name = name.replace("_", " ")
        # Standard English script names, never ISO technical codes.
        aliases = [name + " script"]
        aliases += [x.replace("_", " ") for x in fields[3:] if len(x) > 4]
        rows.append(record("unicode", code, "scripts", name, aliases))
    if not rows:
        raise ValueError("No Unicode scripts found")
    return rows

def glottolog_rows(path):
    rows = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        required = {"ID", "Name", "Level", "Family_ID", "ISO639P3code"}
        if not required <= set(reader.fieldnames or []):
            raise ValueError("Unexpected Glottolog columns")
        for row in reader:
            ident, name, level, family, iso = (row[k] for k in ("ID", "Name", "Level", "Family_ID", "ISO639P3code"))
            if None in (ident, name, level, family, iso) or not re.fullmatch(r"[a-z0-9]{4}[0-9]{4}", ident):
                raise ValueError("Invalid Glottolog record")
            if level == "family" and not family and ident not in NON_GENEALOGICAL:
                # Only top-level genealogical families; no unattested/dialect trees.
                # Avoid accepting generic words as standalone family names.
                if name in {"Border", "Isolate", "Other", "Unknown"}:
                    name += " languages"
                rows.append(record("glottolog", ident, "language-families", name))
            elif level == "language" and re.fullmatch(r"[a-z]{3}", iso):
                if family == "sign1238":
                    rows.append(record("glottolog", ident, "sign-languages", name))
                elif family not in NON_GENEALOGICAL:
                    rows.append(record("glottolog", ident, "languages", name))
    if not rows:
        raise ValueError("No Glottolog rows found")
    return rows

def nga_rows(path, *, allow_truncated_tail=False):
    rows = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if not {"objectid", "title", "classification", "accessioned"} <= set(reader.fieldnames or []):
            raise ValueError("Unexpected NGA columns")
        try:
            for row in reader:
                # Physical line slice can end inside a quoted CSV record.
                if None in row or any(x is None for x in row.values()):
                    raise ValueError("Incomplete NGA record")
                kind = {"Painting": "paintings", "Sculpture": "sculptures"}.get(row["classification"])
                name = row["title"].strip()
                if kind and row["accessioned"] == "1" and re.fullmatch(r"[0-9]+", row["objectid"]):
                    if not name or re.match(r"(?i)^(?:untitled|unknown|unidentified|fragment)(?:\b|$)", name):
                        continue
                    rows.append(record("nga", row["objectid"], kind, name))
        except csv.Error as exc:
            if not allow_truncated_tail or str(exc) != "unexpected end of data":
                raise
    if not rows:
        raise ValueError("No NGA objects found")
    return rows

ADAPTERS = {"unicode": unicode_rows, "glottolog": glottolog_rows,
            "nga": lambda path: nga_rows(path, allow_truncated_tail=True)}

def write_pack(raw, out):
    """Project source records, retain metadata, digest and exact license notices."""
    raw, out = Path(raw), Path(out)
    for source, spec in SOURCES.items():
        if (sha((raw / spec["file"]).read_bytes()),
            sha((raw / (source+"-license.txt")).read_bytes())) != PINNED_INPUTS[source]:
            raise ValueError("Input differs from pinned extract; review a new source version before importing")
    out.mkdir(parents=True, exist_ok=False)
    meta = {}
    for source, spec in SOURCES.items():
        path = raw / spec["file"]
        rows = ADAPTERS[source](path)
        name = source + ".jsonl"
        blob = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                       for r in sorted(rows, key=lambda r: (r["question"], r["record_id"]))).encode()
        (out / name).write_bytes(blob)
        notice = (raw / (source + "-license.txt")).read_bytes()
        (out / (source + "-license.txt")).write_bytes(notice)
        meta[source] = {**spec, "input_sha256": sha(path.read_bytes()), "projected_sha256": sha(blob),
                        "license_sha256": sha(notice), "rows": len(rows)}
    (out / "manifest.json").write_text(json.dumps({"schema": "culture-source-v1", "activation": False,
        "sources": meta}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

def read_pack(path=PACK):
    path = Path(path)
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema"] != "culture-source-v1" or manifest["activation"] is not False or set(manifest["sources"]) != set(SOURCES):
        raise ValueError("Invalid complementary source manifest")
    rows = []
    for source, spec in SOURCES.items():
        m = manifest["sources"][source]
        if any(m[k] != v for k, v in spec.items()) or (m["input_sha256"], m["license_sha256"]) != PINNED_INPUTS[source]:
            raise ValueError("Unregistered source metadata")
        blob = (path / (source+".jsonl")).read_bytes()
        if sha(blob) != m["projected_sha256"] or sha((path / (source+"-license.txt")).read_bytes()) != m["license_sha256"]:
            raise ValueError("Source digest mismatch")
        part = [json.loads(line) for line in blob.decode().splitlines()]
        if len(part) != m["rows"] or len({r["record_id"] for r in part}) != len(part):
            raise ValueError("Duplicate or missing source records")
        for r in part:
            if set(r) != set(COLUMNS) or r["source"] != source or r["question"] not in spec["questions"]:
                raise ValueError("Unauthorized source record")
            pattern = {"unicode": r"[A-Z][a-z]{3}", "glottolog": r"[a-z0-9]{4}[0-9]{4}", "nga": r"[0-9]+"}[source]
            if not re.fullmatch(pattern, r["record_id"]) or not isinstance(r["name"], str) or not isinstance(r["aliases"], list) or any(not isinstance(a,str) for a in r["aliases"]):
                raise ValueError("Malformed source record")
        rows.extend(part)
    return rows

def reference(row):
    if row["source"] == "glottolog":
        return "https://glottolog.org/resource/languoid/id/" + row["record_id"]
    # Exact source file; per-record identity is retained in the evidence ledger.
    return SOURCES[row["source"]]["url"]

def source_metadata(url):
    for key, s in SOURCES.items():
        if url == s["url"] or (key == "glottolog" and re.fullmatch(r"https://glottolog.org/resource/languoid/id/[a-z0-9]{4}[0-9]{4}", url)):
            return {"publisher": s["publisher"], "licence_status": s["license"],
                    "note": s["repository"] + "; " + s["license_url"] +
                            "; source labels filtered/formatted by Drifted; see docs/planning/culture-multisource for notices. Review-only."}
    return None

def merge(drafts, rows):
    """Union exact playable spellings; quarantine conflicting aliases, not guess identities."""
    from tools.global_culture_preview import valid_name
    questions = {q["id"].removeprefix("global-culture-"): q for q in drafts}
    report = defaultdict(Counter)
    quarantine = []
    by_question = defaultdict(list)
    for r in rows:
        by_question[r["question"]].append(r)
    for key, candidates in by_question.items():
        q = questions[key]
        canonical = {normalize(a["name"]): a for a in q["answers"]}
        owners = defaultdict(set)
        for norm, a in canonical.items():
            for text in [a["name"]] + [v["text"] for v in a["aliases"]]:
                owners[normalize(text)].add(norm)
        proposed = defaultdict(set)
        for r in candidates:
            n = normalize(r["name"])
            if valid_name(r["name"]):
                proposed[n].add(n)
                for alias in r["aliases"]:
                    if valid_name(alias):
                        proposed[normalize(alias)].add(n)
        def hold(r, reason, value):
            report[key][reason] += 1
            quarantine.append({"question":key, "source":r["source"], "record_id":r["record_id"], "value":value, "reason":reason})
        for r in candidates:
            n = normalize(r["name"])
            if not valid_name(r["name"]):
                hold(r, "invalid_name", r["name"]); continue
            if owners[n] and owners[n] != {n}:
                hold(r, "canonical_conflicts_with_alias", r["name"]); continue
            if n in canonical:
                a = canonical[n]
                report[key]["existing_spelling"] += 1
            else:
                a = {"id": q["id"]+"-"+hashlib.sha256(n.encode()).hexdigest()[:18],
                     "name":r["name"], "aliases":[], "source_ids":[]}
                canonical[n] = a
                q["answers"].append(a)
                owners[n].add(n)
                report[key]["new_names"] += 1
            src = reference(r)
            if src not in a["source_ids"]:
                a["source_ids"].append(src)
            for alias in r["aliases"]:
                an = normalize(alias)
                if not valid_name(alias) or an == n:
                    continue
                if (owners[an] and owners[an] != {n}) or proposed[an] != {n}:
                    hold(r, "alias_collision", alias); continue
                if owners[an] == {n}:
                    continue
                owners[an].add(n)
                a["aliases"].append({"text":alias,"basis":"reviewed"})
                report[key]["new_aliases"] += 1
        q["answers"].sort(key=lambda a: a["id"])
    return {"per_question": {k:dict(v) for k,v in sorted(report.items())},
            "quarantine":quarantine, "source_records":len(rows)}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    write_pack(a.raw_dir, a.out)

if __name__ == "__main__":
    main()
