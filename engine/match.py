"""Conservative exact/alias matching with optional spelling suggestions."""

from __future__ import annotations

from collections import defaultdict
from difflib import SequenceMatcher

from .catalog import normalize



def one_edit_apart(left: str, right: str) -> bool:
    """Single insertion, deletion, substitution or adjacent transposition."""
    if left == right or abs(len(left)-len(right)) > 1:
        return False
    if len(left) == len(right):
        mismatches = [i for i, (a,b) in enumerate(zip(left,right)) if a != b]
        return len(mismatches) == 1 or (
            len(mismatches) == 2 and mismatches[1] == mismatches[0]+1
            and left[mismatches[0]] == right[mismatches[1]]
            and left[mismatches[1]] == right[mismatches[0]])
    if len(left) > len(right):
        left,right = right,left
    i=next((i for i,(a,b) in enumerate(zip(left,right)) if a!=b),len(left))
    return left[i:]==right[i+1:]


def suffix_forms(key: str, endings: tuple[str, ...]) -> list[str]:
    """Keep the full key, plus nonempty question-scoped suffix removals."""
    return list(dict.fromkeys([key] + [
        key[:-len(ending)] for ending in endings
        if key.endswith(ending) and len(key) > len(ending)
    ]))


def suggestion_score(query: str, existing: str) -> float | None:
    """Keep existing typo thresholds; short stems must not match loosely."""
    if len(query) < 4 or len(existing) < 3 or abs(len(existing)-len(query)) > max(2, len(query)//4):
        return None
    if query == existing:
        return 1.0
    score = SequenceMatcher(None, query, existing, autojunk=False).ratio()
    short = min(len(query), len(existing)) < 5
    qualifies = one_edit_apart(query, existing) if short else (
        score >= 0.84 or one_edit_apart(query, existing))
    return score if qualifies else None


class AnswerMatcher:
    def __init__(self, catalog: dict, *, allow_unreviewed_aliases: bool = False):
        self.catalog = catalog
        self.questions = {q["id"]: q for q in catalog["questions"]}
        self.index: dict[str, dict] = {}
        self.suffixes = {
            qid: tuple(dict.fromkeys(ending for suffix in question.get("suffixes", [])
                                      if (ending := normalize(suffix))))
            for qid, question in self.questions.items()
        }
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

    def _candidate_items(self, question_id, stems, keys, endings):
        return self.index[question_id].items()

    def _score_pair(self, query, existing):
        return suggestion_score(query, existing)

    def _allow_suggestion(self, question_id, raw, existing):
        return True

    def validate(self, question_id: str, raw: str) -> dict:
        if question_id not in self.questions:
            raise KeyError(f"Unknown question: {question_id}")
        if not isinstance(raw, str) or len(raw) > 120 or not normalize(raw):
            return {"status":"invalid_input","message":"Enter an answer of 1–120 characters."}
        key = normalize(raw)
        index = self.index[question_id]
        # Preserve existing exact and reviewed-alias acceptance behaviour.
        endings = self.suffixes[question_id]
        keys = suffix_forms(key, endings)
        for candidate in keys:
            if candidate in index:
                matches = sorted(index[candidate].values(), key=lambda a: a["id"])
                if len(matches) == 1:
                    return {"status":"accepted", "answer":matches[0]}
                return {"status":"ambiguous", "candidates":matches,
                        "message":"Choose which answer you mean."}

        # Suggestions are advisory; only a subsequent explicit exact/alias
        # submission can accept them. Compare like with like: the old matcher
        # stripped an input suffix, but never stripped the stored labels.
        # With suffixes on both sides, use the meaningful stems, not the
        # shared generic suffix (e.g. Temple) to inflate the similarity.
        if key not in endings:
            scores: dict[str, tuple[float,dict]] = {}
            query_stems = keys[1:] or keys
            if any(len(stem) >= 4 for stem in query_stems):
                for existing, entities in self._candidate_items(question_id, query_stems, keys, endings):
                    if not self._allow_suggestion(question_id, raw, existing):
                        continue
                    existing_keys = suffix_forms(existing, endings)
                    existing_stems = existing_keys[1:] or existing_keys
                    pairs = [(q, e) for q in query_stems for e in existing_stems]
                    # If just one side has a recognised suffix, compare the
                    # original forms too to allow a typo within the suffix.
                    if (len(keys) > 1) != (len(existing_keys) > 1):
                        pairs.append((key, existing))
                    qualified = [
                        score for q, e in pairs
                        if (score := self._score_pair(q, e)) is not None
                    ]
                    if not qualified:
                        continue
                    best = max(qualified)
                    for aid, answer in entities.items():
                        if aid not in scores or best > scores[aid][0]:
                            scores[aid] = (best, answer)
            if scores:
                ranked = sorted(scores.values(), key=lambda item: (-item[0], item[1]["id"]))
                return {"status":"confirm", "candidates":[
                    {**{k:v for k,v in answer.items() if k != "match_basis"}, "similarity":round(score,3)}
                    for score,answer in ranked[:3]
                ], "message":("Confirm the suggested spelling or edit your answer."
                               if len(ranked)==1 else "Choose the answer you meant.")}
        return {"status":"not_found", "message":"Answer not found in this snapshot. It may need review."}
