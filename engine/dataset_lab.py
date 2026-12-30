"""Local operator tools: test live answer matching, never score or vote."""
from . import practice, reviews
from .match import AnswerMatcher


class Lab:
    def __init__(self, catalog, review_db):
        self.catalog = catalog
        self.review_db = review_db
        self.by_id = {q["id"]: q for q in catalog["questions"]}
        self.matcher = None if catalog.get("_explore_matcher") else AnswerMatcher(catalog)
        self.fingerprints = {qid: reviews.fingerprint(catalog, q) for qid, q in self.by_id.items()}

    def questions(self):
        # Report counts are signals to investigate, not accuracy measurements.
        counts = {}
        with reviews._db(self.review_db) as connection:
            for r in connection.execute(
                """SELECT question_id, fingerprint, COUNT(*) AS distinct_reports,
                   SUM(occurrences) AS occurrences FROM reports WHERE state='pending'
                   GROUP BY question_id, fingerprint"""
            ):
                counts[(r["question_id"], r["fingerprint"])] = (r["distinct_reports"], r["occurrences"])
        questions = []
        for q in sorted(self.by_id.values(), key=lambda q: q["prompt"].casefold()):
            pending, occurrences = counts.get((q["id"], self.fingerprints[q["id"]]), (0, 0))
            questions.append({
                "question_id": q["id"], "prompt": q["prompt"],
                "theme": practice.theme_for(q), "version": q["version"],
                "accepted_scope": q.get("accepted_scope", ""),
                "answer_count": len(q["answers"]),
                "reviewed_alias_count": sum(a["basis"] == "reviewed" for answer in q["answers"] for a in answer["aliases"]),
                "pending_reports": pending, "report_occurrences": occurrences,
                "historical_pending": sum(v[0] for (qid, fingerprint), v in counts.items() if qid == q["id"] and fingerprint != self.fingerprints[qid]),
            })
        return {"themes": [{"id": key, "name": name} for key, name, _ in practice.THEMES],
                "questions": questions}

    def check(self, qid, answer):
        if qid not in self.by_id:
            raise ValueError("Unknown lab question")
        matcher = self.catalog.get("_explore_matcher")
        return {"match": (matcher(qid) if matcher else self.matcher).validate(qid, answer)}

    def report(self, qid, answer, **kwargs):
        self.check(qid, answer)
        receipt = reviews.submit(self.review_db, self.catalog, qid, answer, **kwargs)
        return {"status": "submitted", "question_version": receipt["question_version"]}
