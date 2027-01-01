"""Local, voluntary blind recall study. Never writes game votes or rarity priors."""
import argparse
import json
import random
import uuid
from collections import Counter
from pathlib import Path

from engine import estimates, familiarity, practice, pools, explore_aliases, explore_challenges, rarity
from engine.catalog import build_catalog, question_fingerprint
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1] / "data"


def culture_questions(catalog):
    return {q["id"]: q for q in catalog["questions"] if practice.theme_for(q) == "culture"}


def expanded_questions(catalog):
    return {q["id"]: q for q in catalog["questions"]
            if q.get("parent_questions") or (q["id"] in familiarity.snapshot()
            and familiarity.fingerprint(q) == familiarity.snapshot()[q["id"]]["digest"])}


def beta_samples(catalog, directory):
    """Revalidate private responses locally. Only aggregate counts leave this function."""
    report = summarize(catalog, directory, select=expanded_questions)
    return {qid: {"sample_size": row["accepted"],
                  "counts": {k: v["count"] for k, v in row["answers"].items() if v["count"]}}
            for qid, row in report["questions"].items() if row["enough_for_initial_estimation"]}


def collect(catalog, directory, *, select=culture_questions, limit=None, prompts=None):
    print("Voluntary blind recall test: private local answers, no feedback. Do not search.")
    print("Do not enter private personal details or contact information. Public figures are fine when the question asks for them.")
    print("Each person should participate once. Press Enter to skip a question.")
    if input("Consent to save anonymous answer strings for review? (yes/no): ").strip().lower() != "yes":
        return
    participant = uuid.uuid4().hex
    questions = list(select(catalog).values())
    random.SystemRandom().shuffle(questions)
    questions = questions[:limit]
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (participant + ".jsonl")
    with path.open("x", encoding="utf-8") as f:
        for i, q in enumerate(questions, 1):
            prompt = (prompts or {}).get(q["id"], q["prompt"])
            print(f"\n{i}/{len(questions)}: {prompt}")
            print(q.get("accepted_scope", ""))
            raw = input("First answer: ").strip()[:160]
            row = dict(participant=participant, question_id=q["id"], raw=raw,
                       fingerprint=question_fingerprint(catalog, q))
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
    print(f"Saved locally: {path}. Do not commit or share without permission.")


def summarize(catalog, directory, *, select=culture_questions):
    questions = select(catalog)
    fingerprints = {qid: question_fingerprint(catalog, q) for qid, q in questions.items()}
    matcher = AnswerMatcher({"questions": list(questions.values())})
    seen = set()
    stats = {qid: dict(exposures=0, skipped=0, unresolved=0, counts=Counter())
             for qid in questions}
    stale = duplicate = 0
    files = sorted(directory.glob("*.jsonl"))
    if not files:
        raise ValueError("No playtest response files found.")
    for path in files:
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            qid = row["question_id"]
            if qid not in questions or row["fingerprint"] != fingerprints[qid]:
                stale += 1
                continue
            key = (uuid.UUID(hex=row["participant"]).hex, qid)
            if key in seen:
                duplicate += 1
                continue
            seen.add(key)
            score = stats[qid]
            score["exposures"] += 1
            raw = row["raw"]
            if not isinstance(raw, str) or len(raw) > 160:
                raise ValueError(f"Invalid response for {qid}")
            if not raw.strip():
                score["skipped"] += 1
                continue
            result = matcher.validate(qid, raw)
            if result["status"] == "accepted":
                score["counts"][result["answer"]["id"]] += 1
            else:
                score["unresolved"] += 1
    report = {}
    for qid, q in questions.items():
        s = stats[qid]
        counts = s.pop("counts")
        n = sum(counts.values())
        eligible = n >= rarity.MIN_SAMPLE
        # Accepted-only denominator, matching the live engine's policy. No
        # recommendations applied automatically; unresolved answers bias rates.
        priors = estimates.for_question(q)
        candidates = {}
        for a in q["answers"]:
            aid = a["id"]
            measured = rarity.score(counts[aid], n, locale="en")
            prior = estimates.receipt(priors, aid)
            blended = estimates.calibrated_receipt(measured, prior)
            candidates[aid] = {
                "name": a["name"], "count": counts[aid],
                "editorial_tier": priors.get(aid),
                "measured_tier": measured["tier_id"] if eligible else None,
                "proposed_game_tier": (blended or measured)["tier_id"] if eligible else None,
            }
        report[qid] = {**s, "accepted": n, "enough_for_initial_estimation": eligible,
                       "fully_measured_sample_size": n >= estimates.FULL_MEASURED_SAMPLE,
                       "answers": candidates}
    return {"study": "voluntary-blind-recall", "stale_rows": stale, "duplicate_rows": duplicate,
            "questions": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["collect", "summarize"])
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--pack", choices=("music", "sports", "cinema", "explore"))
    parser.add_argument("--limit", type=int, help="Prompts per volunteer")
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    select = culture_questions
    if args.limit is not None and (args.limit < 1 or args.action != "collect"):
        parser.error("--limit needs a positive count and collect")
    if args.pack == "explore":
        select = expanded_questions
    elif args.pack:
        def select(catalog):
            return {q["id"]: q for q in catalog["questions"]
                    if q.get("review_only") and q["id"].startswith("bulk-")
                    and practice.theme_for(q) == args.pack}
    data = args.data or (DATA.parent / "build/beta/data" if args.pack else DATA)
    catalog = build_catalog(data)
    if args.pack and (mapping := pools.load(data, catalog)) is not None:
        explore_aliases.apply(catalog)
        explore_challenges.extend(catalog, mapping)
    if not select(catalog):
        parser.error("No matching prompts. Build the Explore beta first.")
    args.directory = args.directory or Path("local-playtests") / (args.pack or "culture")
    args.out = args.out or Path("local-playtests") / ((args.pack or "culture") + "-summary.json")
    if args.action == "collect":
        collect(catalog, args.directory, select=select, limit=args.limit)
    else:
        report = summarize(catalog, args.directory, select=select)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Local aggregate report: {args.out}. No game scores or rarity votes changed.")


if __name__ == "__main__":
    main()
