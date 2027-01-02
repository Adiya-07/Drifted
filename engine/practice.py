"""Read-only practice against live catalog prompts excluded from today's daily.

Practice never creates a rarity snapshot, daily round, streak, or observation.
Its game points are local to practice, and never count toward daily results.
"""
from collections import Counter
from random import SystemRandom

from . import daily, rarity, estimates, pools
from .match import AnswerMatcher

# Every catalog question belongs to exactly one theme, including specialist prompts.
THEMES = (
    ("food", "Food & drink", ("food",)),
    ("cinema", "Cinema & TV", ("cinema",)),
    ("music", "Music", ("music",)),
    ("geography", "Geography", ("geography",)),
    ("nature", "Animals & nature", ("nature",)),
    ("sports", "Sports", ("sports",)),
    ("science", "Science", ("science",)),
    ("lifestyle", "Everyday life", ("lifestyle",)),
    ("culture", "Indian culture", ("culture", "religion")),
    ("language", "Words & Language", ("language",)),
    ("gaming", "Gaming", ("gaming",)),
    ("literature", "Literature & Fiction", ("literature",)),
)
THEME_CATEGORIES = {key: categories for key, _, categories in THEMES}

def theme_for(question):
    category = daily.question_category(question)
    return next((key for key, _, categories in THEMES if category in categories), None)

def themes(db, catalog, *, now=None, pool=None, pool_mapping=None):
    available = _pool_questions(db, catalog, now, pool, pool_mapping)
    counts = Counter(theme_for(q) for q in available)
    return [{"id": key, "name": "World culture" if key == "culture" and pool == "global" else name,
             "question_count": counts[key],
             "dive_length": min(7, counts[key])}
            for key, name, _ in THEMES if counts[key] or key not in {"language", "gaming", "literature"}]



def _available(db, catalog, now):
    instant = daily._clock(now)
    with daily._connect(db) as connection:
        challenge = daily._load_challenge(connection, instant.date())
        excluded = ({slot["question_id"] for slot in challenge["slots"]}
                    if challenge else set(daily._planned_questions(connection, catalog.get("daily_catalog", catalog), instant.date())))
    # The expanded genre bank overlaps the shared Daily prompt. Hide it
    # everywhere on that daily, and avoid asking the same question twice.
    if "p4-music-genres" in excluded:
        excluded.add("bulk-music-genres")
    return [q for q in catalog["questions"] if q["id"] not in excluded
            and not excluded.intersection(q.get("parent_questions", []))]


def _pool_questions(db, catalog, now, pool, mapping):
    selected = pools.select(_available(db, catalog, now), pool, mapping)
    if catalog.get("_casual_global"):
        from . import explore_review
        selected = explore_review.active(selected)
    if mapping and pool != "regional" and "_explore_matcher" in catalog:
        if catalog.get("_casual_global"):
            from .casual_global import playable
        else:
            from .casual_geography import playable
        selected = list(playable(selected, mapping))
    if any(q["id"] == "bulk-music-genres" for q in selected):
        selected = [q for q in selected if q["id"] != "p4-music-genres"]
    return selected


def varied_questions(available, *, mixed, rng=None):
    rng = rng or SystemRandom()
    remaining = list(available)
    rng.shuffle(remaining)
    chosen, used, represented = [], set(), set()

    def use(q):
        chosen.append(q["id"])
        used.update([q["id"], *q.get("parent_questions", [])])
        represented.add(theme_for(q))

    # A single constrained challenge per dive introduces variety while keeping
    # the round accessible. Its parent(s) cannot appear in the same round.
    challenge = next((q for q in remaining if q.get("parent_questions")), None)
    if challenge:
        use(challenge)
    ordinary = [q for q in remaining if not q.get("parent_questions")]
    while len(chosen) < 7:
        candidates = [q for q in ordinary if q["id"] not in used]
        if not candidates:
            break
        diverse = [q for q in candidates if theme_for(q) not in represented] if mixed else []
        use((diverse or candidates)[0])
    rng.shuffle(chosen)
    return chosen


def question_family(question):
    """Group bulk prompt templates for rotation without altering content hashes."""
    if "practice_family" in question:
        return question["practice_family"]
    key=question["id"]
    if key.startswith(("global-geo-cities-", "global12-geography-cities-")):
        return "geography-cities"
    if question.get("geo_family"):
        return "geography-" + question["geo_family"]
    if not key.startswith("global12-"):
        return key
    suffix=key.removeprefix("global12-")
    for prefix in ("cinema-cinema-country-","cinema-cinema-language-",
                   "culture-culture-country-","geography-cities-",
                   "gaming-gaming-developer-","gaming-gaming-platform-",
                   "music-music-album-","sports-sports-","language-prefix-",
                   "language-suffix-","language-double-","language-letter-",
                   "language-length-","language-only-vowel-",
                   "literature-subject-","literature-shelf-"):
        if suffix.startswith(prefix):return prefix.rstrip("-")
    for prefix in ("cinema-cinema-","gaming-gaming-","music-music-"):
        if suffix.startswith(prefix):return prefix.rstrip("-")
    return key


def rotating_questions(available, *, mixed, seen, rng=None):
    """Least-recently offered first, random ties, shared history across themes.

    Derived challenges are optional and never displace unseen ordinary prompts
    solely because they are challenges. At most one is included per dive.
    """
    rng = rng or SystemRandom()
    ordinary = [q for q in available if not q.get("parent_questions")]
    challenges = [q for q in available if q.get("parent_questions")]
    rng.shuffle(ordinary)
    rng.shuffle(challenges)
    age = lambda q: seen.get(q["id"], 0)
    ordinary.sort(key=age)
    challenges.sort(key=age)
    target = min(7, max([len(ordinary)] + [
        1 + sum(q["id"] not in c["parent_questions"] for q in ordinary)
        for c in challenges]))
    chosen, used, represented, families = [], set(), set(), set()
    cohort_total = Counter(age(q) for q in ordinary)
    cohort_family = Counter((age(q),question_family(q)) for q in ordinary)
    used_cohort = Counter()
    used_family = Counter()

    def use(q):
        chosen.append(q["id"])
        used.update([q["id"], *q.get("parent_questions", [])])
        represented.add(theme_for(q))
        families.add(question_family(q))
        if not q.get("parent_questions"):
            used_cohort[age(q)] += 1
            used_family[age(q),question_family(q)] += 1

    # Choose a challenge only when it is as fresh as the ordinary pool and
    # preserves the maximal number of unseen prompts and the dive length.
    unseen = sum(age(q) == 0 for q in ordinary)
    for c in challenges:
        eligible = [q for q in ordinary if q["id"] not in c["parent_questions"]]
        if 1 + len(eligible) < target:
            continue
        if ordinary and age(c) > age(ordinary[0]):
            continue
        c_unseen = (age(c) == 0) + min(target - 1, sum(age(q) == 0 for q in eligible))
        if c_unseen < min(target, unseen):
            continue
        use(c)
        break
    while len(chosen) < target:
        candidates = [q for q in ordinary if q["id"] not in used]
        if not candidates:
            break
        freshest = age(candidates[0])
        tied = [q for q in candidates if age(q) == freshest]
        diverse = [q for q in tied if theme_for(q) not in represented] if mixed else []
        eligible = diverse or tied
        if mixed:
            novel_family = [q for q in eligible if question_family(q) not in families]
            use((novel_family or eligible)[0])
        else:
            # Allocate common templates proportionally across the whole
            # freshness cohort instead of exhausting rarer templates first.
            # Integer deficits avoid unstable floating-point tie handling.
            def deficit(q):
                family = question_family(q)
                return ((used_cohort[freshest]+1)*cohort_family[freshest,family]
                        - used_family[freshest,family]*cohort_total[freshest])
            use(max(eligible,key=deficit))
    rng.shuffle(chosen)
    return chosen


def prompts(db, catalog, *, now=None, theme=None, pool=None, pool_mapping=None, rotation=None):
    available = _pool_questions(db, catalog, now, pool, pool_mapping)
    by_id = {q["id"]: q for q in available}
    if rotation is not None:
        if theme is not None and theme not in THEME_CATEGORIES:
            raise ValueError("Unknown practice theme")
        eligible = [q for q in available if theme is None or theme_for(q) == theme]
        ids = rotation(lambda seen: rotating_questions(eligible, mixed=theme is None, seen=seen))
    elif "_explore_matcher" in catalog and (pool is not None or theme is not None):
        if theme is not None and theme not in THEME_CATEGORIES:
            raise ValueError("Unknown practice theme")
        ids = varied_questions([q for q in available if theme is None or theme_for(q) == theme],
                               mixed=theme is None)
    elif theme is None and pool is not None:
        rng = SystemRandom()
        groups = {}
        for q in available:
            groups.setdefault(theme_for(q), []).append(q["id"])
        ids = []
        while groups and len(ids) < 7:
            for key in rng.sample(list(groups), len(groups)):
                ids.append(groups[key].pop(rng.randrange(len(groups[key]))))
                if not groups[key]:
                    del groups[key]
                if len(ids) == 7:
                    break
    elif theme is None:
        ids = daily.balanced_questions(available, SystemRandom().randrange(1 << 30))
    else:
        if theme not in THEME_CATEGORIES:
            raise ValueError("Unknown practice theme")
        pool = [q["id"] for q in available if theme_for(q) == theme]
        ids = SystemRandom().sample(pool, min(7, len(pool)))
    from .explore_challenges import SCENARIOS
    def display_prompt(q):
        if "_explore_matcher" in catalog:
            return q.get("practice_prompt") or SCENARIOS.get(q["id"], q["prompt"])
        return q["prompt"]

    return [{"question_id":q["id"], "prompt":display_prompt(q), "category":daily.question_category(q),
             "accepted_scope":q.get("accepted_scope",""), "ranked":False}
            for q in (by_id[qid] for qid in ids)]


def check(db, catalog, question_id, answer, *, now=None):
    question = next((q for q in _available(db, catalog, now) if q["id"] == question_id), None)
    if question is None:
        raise ValueError("Practice prompt is unavailable")
    matcher = catalog.get("_explore_matcher")
    return (matcher(question_id) if matcher else AnswerMatcher({"questions":[question]})).validate(question_id,answer)


def check_scored(db, catalog, question_id, answer, *, now=None, study=None):
    """Read-only practice. Never pool the optional beta study with game votes."""
    match=check(db,catalog,question_id,answer,now=now)
    if match["status"]!="accepted":
        return {"match":match}
    stats=rarity.stats(db,catalog,question_id)
    sample = (study or {}).get(question_id)
    use_study = not stats["sample_size"] and sample and sample["sample_size"] >= rarity.MIN_SAMPLE
    if use_study:
        stats = sample
    measured=rarity.score(stats["counts"].get(match["answer"]["id"], 0),stats["sample_size"],locale="en")
    if use_study:
        measured["source"] = "voluntary-blind-recall"
    question=rarity._question(catalog,question_id)
    editorial=estimates.receipt(estimates.for_question(question),match["answer"]["id"])
    estimate=editorial if measured["points"] is None else None
    calibrated=estimates.calibrated_receipt(measured,editorial)
    return {"match":match,"rarity":measured,"estimated_rarity":estimate,
            "game_rarity":calibrated,**daily.game_reward("accepted",measured,estimate,calibrated)}

def report(db, reviews_db, catalog, question_id, answer, *, source="", note="", now=None):
    """Only review unresolved non-daily prompts; never grant points or votes."""
    from . import reviews
    match=check(db,catalog,question_id,answer,now=now)
    if match["status"] not in {"not_found","confirm","ambiguous"}:
        raise ValueError("Only unresolved, valid answers can be reported")
    return reviews.submit(reviews_db,catalog,question_id,answer,source=source,note=note)
