"""Fast, advisory spelling suggestions for the isolated Explore catalog."""
from collections import defaultdict
from difflib import SequenceMatcher
from functools import lru_cache
import re

from .catalog import normalize
from .match import AnswerMatcher, one_edit_apart, suffix_forms


def fold(key):
    """A deliberately lossy key for advisory suggestions only."""
    if not re.fullmatch(r"[a-z]{5,}", key):
        return None
    for before, after in (("zh", "l"), ("th", "t"), ("dh", "d"), ("ph", "f"),
                          ("sh", "s"), ("w", "v")):
        key = key.replace(before, after)
    key = re.sub(r"[aeiou]", "", key)
    key = re.sub(r"(.)\1+", r"\1", key)
    return key if len(key) >= 4 else None


class ExploreMatcher(AnswerMatcher):
    def __init__(self, question):
        super().__init__({"questions": [question]})
        self.qid = question["id"]
        buckets = defaultdict(set)
        self.folded = defaultdict(dict)
        for key, entities in self.index[self.qid].items():
            forms = suffix_forms(key, self.suffixes[self.qid])
            for form in forms:
                buckets[len(form)].add(key)
                skeleton = fold(form)
                if skeleton:
                    for aid, answer in entities.items():
                        self.folded[skeleton].setdefault(aid, []).append((form, answer))
        self.buckets = dict(buckets)

    def _candidate_items(self, question_id, stems, keys, endings):
        # The original scorer cannot accept a pair outside its length window.
        # Include full keys too because suffix mismatch comparisons use them.
        lengths = {n for stem in (*stems, *keys)
                   for n in range(max(3, len(stem) - max(2, len(stem)//4)),
                                  len(stem) + max(2, len(stem)//4) + 1)}
        candidates = set().union(*(self.buckets.get(n, set()) for n in lengths))
        return ((key, self.index[question_id][key]) for key in candidates)

    def _score_pair(self, query, existing):
        if len(query) < 4 or len(existing) < 3 or abs(len(existing)-len(query)) > max(2, len(query)//4):
            return None
        if query == existing:
            return 1.0
        matcher = SequenceMatcher(None, query, existing, autojunk=False)
        short = min(len(query), len(existing)) < 5
        edit = one_edit_apart(query, existing)
        if not edit and (short or matcher.quick_ratio() < 0.84):
            return None
        score = matcher.ratio()
        return score if edit or score >= 0.84 else None

    def validate(self, question_id, raw):
        if self.questions[question_id].get("single_word") and (not isinstance(raw, str) or not re.fullmatch(r"[A-Za-z]+", raw.strip())):
            return {"status":"invalid_input","message":"Enter one English word using letters only."}
        result = super().validate(question_id, raw)
        if result["status"] != "not_found":
            return result
        key = normalize(raw)
        endings = self.suffixes[question_id]
        if key in endings:
            return result
        candidates = {}
        for stem in suffix_forms(key, endings):
            skeleton = fold(stem)
            if not skeleton:
                continue
            for aid, variants in self.folded.get(skeleton, {}).items():
                for form, answer in variants:
                    if abs(len(form)-len(stem)) > max(3, max(len(form),len(stem))//2):
                        continue
                    similarity = SequenceMatcher(None, stem, form, autojunk=False).ratio()
                    if similarity < .60:
                        continue
                    previous = candidates.get(aid)
                    if previous is None or similarity > previous[0]:
                        candidates[aid] = (similarity, answer)
        if candidates:
            ranked = sorted(candidates.values(), key=lambda pair: (-pair[0], pair[1]["id"]))[:3]
            return {"status": "confirm", "candidates": [
                {**{k:v for k,v in answer.items() if k != "match_basis"}, "similarity":round(score,3)}
                for score, answer in ranked], "message": "Confirm the suggested spelling or edit your answer."}
        return result


def attach(catalog):
    """Bound indexes to this immutable beta catalog and one process."""
    questions = {q["id"]: q for q in catalog["questions"]}

    @lru_cache(maxsize=8)
    def matcher(qid):
        return ExploreMatcher(questions[qid])
    catalog["_explore_matcher"] = matcher
