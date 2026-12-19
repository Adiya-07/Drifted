"""Conservative exact/alias matching with optional spelling suggestions."""

from __future__ import annotations

from collections import defaultdict
from difflib import SequenceMatcher

from .catalog import normalize


class AnswerMatcher:
    def __init__(self, catalog: dict, *, allow_unreviewed_aliases: bool = False):
        self.catalog = catalog
        self.questions = {q["id"]: q for q in catalog["questions"]}
        self.index: dict[str, dict] = {}
        for qid, question in self.questions.items():
            index = defaultdict(dict)
            for answer in question["answers"]:
                for label, basis in [(answer["name"], "canonical")] + [
                    (a["text"], a["basis"]) for a in answer["aliases"]
                    if allow_unreviewed_aliases or a["basis"] == "reviewed"
                ]:
                    key = normalize(label)
                    entity = {"id": answer["id"], "name": answer["name"], "match_basis": basis}
                    if "film_id" in answer:
                        for field in ("film_id", "release_year", "languages"):
                            entity[field] = answer[field]
                    if answer["id"] not in index[key] or basis == "canonical":
                        index[key][answer["id"]] = entity
            self.index[qid] = dict(index)

    def validate(self, question_id: str, raw: str) -> dict:
        if question_id not in self.questions:
            raise KeyError(f"Unknown question: {question_id}")
        if not isinstance(raw, str) or len(raw) > 120 or not normalize(raw):
            return {"status":"invalid_input","message":"Enter an answer of 1–120 characters."}
        key = normalize(raw)
        index = self.index[question_id]
        keys = [key]
        # Suffix support is specific to question configuration, not global.
        for suffix in self.questions[question_id].get("suffixes", []):
            ending = normalize(suffix)
            if ending and key.endswith(ending) and len(key) > len(ending):
                keys.append(key[:-len(ending)])
        for candidate in keys:
            if candidate in index:
                matches = sorted(index[candidate].values(), key=lambda a: a["id"])
                if len(matches) == 1:
                    return {"status":"accepted", "answer":matches[0]}
                return {"status":"ambiguous", "candidates":matches,
                        "message":"Choose which answer you mean."}

        # Suggestions are advisory; only a subsequent explicit exact/alias
        # submission can accept them. Do not guess very short submissions.
        query = keys[-1]
        if len(query) >= 5:
            scores: dict[str, tuple[float,dict]] = {}
            for existing, entities in index.items():
                if len(existing) < 5 or abs(len(existing)-len(query)) > max(2, len(query)//4):
                    continue
                score = SequenceMatcher(None, query, existing, autojunk=False).ratio()
                if score >= 0.84:
                    for aid, answer in entities.items():
                        if aid not in scores or score > scores[aid][0]:
                            scores[aid] = (score, answer)
            if scores:
                ranked = sorted(scores.values(), key=lambda item: (-item[0], item[1]["id"]))
                return {"status":"confirm", "candidates":[
                    {**{k:v for k,v in answer.items() if k != "match_basis"}, "similarity":round(score,3)}
                    for score,answer in ranked[:3]
                ], "message":"Did you mean one of these? Confirm by entering its name."}
        return {"status":"not_found", "message":"Answer not found in this snapshot. It may need review."}
