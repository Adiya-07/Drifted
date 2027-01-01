"""Isolated HTTP smoke test of the real Global Explore beta (not a human playtest)."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from engine import daily
from engine.catalog import build_catalog
from engine.casual_global import MENU
from engine.api import PREFIX, create_app
from engine.practice import THEME_CATEGORIES
from engine.sessions import DEFAULT_LIMITS


# Regression checks for known reviewed additions and removed memberships.
# This list is not a fresh coverage benchmark.
CHECKS = [
    ("gaming-gaming-platform-android", "Clash of Clans", True),
    ("gaming-gaming-platform-android", "CoC", True),
    ("gaming-gaming-platform-android", "Candy Crush", True),
    ("gaming-gaming-platform-android", "Candy Crush Saga 27", False),
    ("gaming-all-video-games", "GTA V", True),
    ("gaming-all-video-games", "Genshin Impact", True),
    ("gaming-gaming-role-playing", "Skyrim", True),
    ("gaming-gaming-role-playing", "The Witcher 3", True),
    ("gaming-gaming-fighting", "Tekken 7", True),
    ("gaming-gaming-racing", "Mario Kart 8", True),
    ("gaming-gaming-sports", "Rocket League", True),
    ("gaming-gaming-first-person-shooter", "Counter Strike", True),
    ("gaming-gaming-racing", "GTA V", False),
    ("gaming-gaming-fighting", "Genshin Impact", False),
    ("gaming-platforms", "PC", True),
    ("cinema-cinema-animation", "Frozen", True),
    ("cinema-cinema-animation", "Toy Story", True),
    ("literature-author", "Stephen King", True),
    ("literature-author", "J K Rowling", True),
    ("literature-fiction", "horror", True),
    ("food-dessert", "cake", True),
    ("food-dessert", "gulab jamun", True),
    ("science-organ", "brain", True),
    ("nature-bat", "Aba Horseshoe Bat", True),
    ("nature-bat", "Abert's Squirrel", False),
    ("nature-rodent", "Abert's Squirrel", True),
    ("nature-ape", "Agile Gibbon", True),
    ("nature-monkey", "Agile Gibbon", False),
    ("nature-deer", "Annamite Muntjac", True),
    ("nature-pinniped", "Baikal Seal", True),
    ("nature-feline", "African Golden Cat", True),
    ("food-dessert", "Black Forest cake", True),
    ("food-dessert", "kidney pie", False),
    ("food-breakfast", "pancakes", True),
    ("nature-cephalopod", "vampire squid", True),
    ("nature-dolphin", "Risso's dolphin", True),
    ("nature-dolphin", "beluga", False),
    ("nature-dolphin", "vaquita", False),
    ("food-cooking-method", "dim sum", False),
    ("gaming-gaming-developer-blizzard", "Diablo 2", True),
    ("sports-sports-gymnastics", "Simone Biles", True),
    ("food-cooking-oil", "drying oil", False),
    ("music-music-cellist", "Pablo Casals", True),
    ("lifestyle-bed", "four-poster bed", True),
    ("nature-cephalopod", "colossal squid", True),
    ("nature-parrot", "scarlet macaw", True),
    ("lifestyle-skirt", "pencil skirt", True),
    ("lifestyle-screw", "bolt", False),
    ("lifestyle-floor-covering", "flying carpet", False),
    ("gaming-gaming-platform-nes", "The Legend of Zelda", True),
    ("gaming-platforms", "Mega Drive", True),
    ("cinema-cinema-language-japanese", "My Neighbor Totoro", True),
    ("science-chemistry", "analytical chemistry", True),
    ("culture-culture-country-brazil", "MASP", True),
    ("culture-culture-country-china", "Nanjing Museum", True),
    ("culture-culture-country-china", "Palace Museum", True),
    ("culture-culture-country-china", "A.C. Embassy Hotel", False),
    ("sports-sports-field-hockey", "Dhyan Chand", True),
    ("sports-sports-label-snooker", "Stephen Hendry", True),
    ("music-music-conductor", "Gustavo Dudamel", True),
    ("lifestyle-dress", "cocktail dress", True),
    ("nature-deer", "chital", True),
    ("nature-deer", "fawn", False),
    ("gaming-gaming-platform-n64", "GoldenEye 007", True),
    ("gaming-gaming-label-real-time-strategy", "StarCraft", True),
    ("literature-shelf-american-literature", "Moby Dick", True),
]


GEOGRAPHY_CHECKS = [
    ("geo-rule-inland-europe-small", "Austria", True),
    ("geo-rule-inland-europe-small", "Czechia", False),
    ("geo-rule-inland-europe-small", "Denmark", False),
    ("geo-rule-seats-danube", "Vienna", True),
    ("geo-rule-seats-danube", "Paris", False),
    ("geo-rule-flag-asia-blue", "India", True),
    ("geo-rule-flag-asia-blue", "Japan", False),
    ("geo-rule-un-languages", "Arabic", True),
    ("geo-rule-un-languages", "German", False),
    ("geo-rule-money-peso", "Argentina", True),
    ("geo-rule-money-peso", "Brazil", False),
    ("geo-rule-independence-1960", "Nigeria", True),
    ("geo-rule-independence-1960", "Ghana", False),
    ("geo-rule-eu-nato", "Finland", True),
    ("geo-rule-eu-nato", "Ireland", False),
    ("geo-rule-point-south", "Australia", True),
    ("geo-rule-point-south", "Iceland", False),
    ("geo-rule-density-500", "Singapore", True),
    ("geo-rule-density-500", "Mongolia", False),
    ("geo-rule-indian-ocean", "Kenya", True),
    ("geo-rule-indian-ocean", "Nigeria", False),
    ("geo-rule-alps", "Switzerland", True),
    ("geo-rule-alps", "Spain", False),
    ("geo-rule-coast", "India", True), ("geo-rule-coast", "Nepal", False),
    ("geo-rule-borders-3", "Finland", True), ("geo-rule-borders-3", "Belgium", False),
    ("geo-rule-borders-4", "Belgium", True), ("geo-rule-borders-4", "Germany", False),
    ("geo-rule-population-0", "Tuvalu", True), ("geo-rule-population-0", "Maldives", False),
    ("geo-rule-capital-asia", "New Delhi", True), ("geo-rule-capital-asia", "Mumbai", False),
    ("geo-rule-places-in", "Coimbatore", True), ("geo-rule-places-in", "Bangalore", True),
    ("geo-rule-places-in", "Tokyo", False), ("geo-rule-next-to-in", "Nepal", True),
    ("global-geo-four-neighbours", "Botswana", True), ("global-geo-one-neighbour", "Cuba", False),
    ("global-geo-euro-countries", "Bulgaria", True), ("global-geo-euro-countries", "Zimbabwe", False),
    ("geo-rule-euro-area", "Montenegro", False), ("geo-rule-euro-area", "Croatia", True),
    ("geo-rule-flag-count-3", "France", True), ("geo-rule-flag-count-3", "India", False),
    ("geo-rule-flag-bands-horizontal", "India", True), ("geo-rule-flag-bands-vertical", "France", True),
    ("geo-rule-currencies-asia", "INR", True), ("geo-rule-currencies-asia", "yen", True),
    ("geo-rule-currencies-europe", "US dollar", False), ("geo-rule-currencies-europe", "euros", True),
    ("geo-rule-seat-start-b", "Beijing", True), ("geo-rule-seat-start-b", "Peking", False),
    ("geo-rule-seat-start-p", "Peking", True), ("geo-rule-seat-start-b", "Brasilia", True),
    ("geo-rule-flag-symbol-cross", "Australia", True), ("geo-rule-flag-symbol-cross", "Samoa", False),
    ("geo-rule-flag-symbol-crescent", "Pakistan", True), ("geo-rule-flag-symbol-sun", "Japan", True),
    ("geo-rule-currency-shared-names", "EUR", True), ("geo-rule-currency-shared-names", "THB", False),
    ("geo-rule-two-of-cn-in-uz", "Nepal", True), ("geo-rule-two-of-cn-in-uz", "Bangladesh", False),
    ("geo-rule-pacific-spanish", "Mexico", True), ("geo-rule-pacific-spanish", "Canada", False),
    ("geo-rule-next-to-it", "Vatican City", True), ("geo-rule-next-to-it", "Germany", False),
    ("geo-rule-first-english", "Jamaica", True), ("geo-rule-first-english", "Mexico", False),
    ("global-geo-capitals", "Astana", True),
]


# Includes canonical names and aliases, with no study or live votes loaded.
REWARDS = {
    "everyday-wood": {"a wooden chair": 10, "guitar": 50},
    "everyday-beat": {"my hands": 10, "chair": 25},
    "everyday-library": {"chair": 10, "a wooden chair": 10},
    "global12-cinema-cinema-animation": {"Frozen": 10, "A Crab in the Pool": 100},
    "p4-birds": {"Cape May warbler": 75},
    "p4-insects": {"almond moth": 75},
    "p4-wild-mammals": {"Aba Horseshoe Bat": 75},
    "geo-rule-coast": {"India": 10, "Japan": 25, "Portugal": 50, "Suriname": 75, "Tuvalu": 100},
    "geo-rule-flag-symbol-star": {"USA": 10, "Tuvalu": 100},
    "geo-rule-flag-count-3": {"France": 10, "Nauru": 100},
    "geo-rule-capital-asia": {"Tokyo": 10, "Dushanbe": 100},
    "geo-rule-capital-europe": {"Paris": 10, "Vaduz": 100},
    "geo-rule-currency-shared-names": {"EUR": 10, "Euro": 10, "XCD": 100},
    "geo-rule-places-in": {"Mumbai": 10, "Bombay": 10, "Kovai": 25, "Abhayapuri": 100},
    "global12-gaming-platforms": {"PC": 10, "Dreamcast": 100},
    "global12-nature-ant": {"fire ant": 10, "Formica fusca": 100},
}


def checked(response):
    if response.status_code not in (200, 201):
        raise RuntimeError(f"Unexpected HTTP status {response.status_code}: {response.text}")
    return response.json()


def run(beta_data):
    if not beta_data.is_dir():
        raise FileNotFoundError("Build the isolated beta using tools.explore_beta first")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        data = Path(__file__).resolve().parents[1] / "data"
        now = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
        reserved = daily.planned_questions(root / "game.db", build_catalog(data), now.date().isoformat())
        if "p4-music-genres" in reserved:
            reserved.append("bulk-music-genres")
        offered = {theme: {k for k, (t, _, _) in MENU.items() if t == theme and k not in reserved}
                   for theme in THEME_CATEGORIES}
        app = create_app(
            practice_expansion=True,
            practice_data_dir=beta_data,
            data_dir=data,
            rarity_db=root / "game.db", reviews_db=root / "reviews.db",
            sessions_db=root / "sessions.db",
            clock=lambda: now,
            # Only this isolated test client gets synthetic generous limits.
            limits={key: (2000, seconds) for key, (_, seconds) in DEFAULT_LIMITS.items()},
        )
        with TestClient(app) as client:
            session = checked(client.post(PREFIX + "/session"))
            headers = {"Authorization": "Bearer " + session["token"]}
            themes = checked(client.get(PREFIX + "/practice/themes", params={"pool": "global"},
                                        headers=headers))["themes"]
            counts = {t["id"]: t["question_count"] for t in themes}
            expected = {t: len(ids) for t, ids in offered.items()}
            if counts != expected:
                raise RuntimeError(f"Global menu differs from selection: {counts} vs {expected}")
            dives = 0
            per_theme = {}
            for theme in THEME_CATEGORIES:
                seen = set()
                for _ in range(7):
                    rows = checked(client.get(
                        PREFIX + "/practice/prompts", params={"theme": theme, "pool": "global"},
                        headers=headers))["questions"]
                    ids = {row["question_id"] for row in rows}
                    if not ids <= offered[theme] or any(MENU[row["question_id"]][2] != row["prompt"] for row in rows):
                        raise RuntimeError(f"Unexpected prompt in {theme}")
                    expected_new = min(7, counts[theme] - len(seen))
                    if len(rows) != 7 or len(ids) != 7 or len(ids - seen) != expected_new:
                        raise RuntimeError(f"Unexpected count or premature repeat in {theme}")
                    seen.update(ids)
                    dives += 1
                per_theme[theme] = len(seen)
            for _ in range(12):
                rows = checked(client.get(PREFIX + "/practice/prompts", params={"pool": "global"},
                                          headers=headers))["questions"]
                if len(rows) != 7 or any(row["question_id"] not in offered[row["category"]] for row in rows):
                    raise RuntimeError("Unexpected mixed dive")
                dives += 1
            probes = [("global12-" + suffix, answer, expect) for suffix, answer, expect in CHECKS]
            # Known editorial regression cases, separate from human playtest data.
            fixture = Path(__file__).resolve().parents[1] / "tests/fixtures/casual_global_guesses.tsv"
            for line in fixture.read_text(encoding="utf-8").splitlines():
                qid, valid, invalid = line.split("\t")
                if qid not in MENU:
                    raise RuntimeError(f"Review retired casual regression prompt: {qid}")
                probes.extend([(qid, valid, True), (qid, invalid, False)])
            for line in fixture.with_name("everyday_guesses.tsv").read_text(encoding="utf-8").splitlines():
                qid, negative, *valid = line.split("\t")
                probes.append((qid, negative, False))
                probes.extend((qid, guess, True) for guess in valid)
            # Defer reserved IDs to tomorrow instead of bypassing Daily protection.
            reward_probes = [(key, text, True) for key, values in REWARDS.items() for text in values]
            ordered = sorted(probes + GEOGRAPHY_CHECKS + reward_probes, key=lambda probe: probe[0] in reserved)
            tomorrow = now + timedelta(days=1)
            for qid, answer, expect in ordered:
                if qid in reserved and now < tomorrow:
                    now = tomorrow
                    session = checked(client.post(PREFIX + "/session"))
                    headers = {"Authorization": "Bearer " + session["token"]}
                result = checked(client.post(
                    PREFIX + "/practice/check", headers=headers,
                    json={"question_id": qid, "answer": answer}))
                if (result["match"]["status"] == "accepted") != expect:
                    raise RuntimeError(f"Unexpected membership result for {qid}: {answer}")
                points = REWARDS.get(qid, {}).get(answer)
                if points and (result.get("game_points") != points or result.get("points_basis") != "estimate"
                               or result["rarity"]["sample_size"] != 0):
                    raise RuntimeError(f"Unexpected reward for {qid}: {answer} (expected {points})")
        return {
            "scope": "isolated HTTP smoke test; no real players or browser session",
            "dives": dives,
            "distinct_questions_per_theme": per_theme,
            "reward_checks": sum(map(len, REWARDS.values())),
            "answer_checks": len(probes) + len(GEOGRAPHY_CHECKS),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--beta-data", type=Path, default=Path("build/beta/data"))
    args = parser.parse_args()
    print(json.dumps(run(args.beta_data), indent=2))


if __name__ == "__main__":
    main()
