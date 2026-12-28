import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from engine.catalog import audit, build_catalog, normalize
from engine.match import AnswerMatcher

DATA = Path(__file__).resolve().parents[1]/"data"


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = build_catalog(DATA)
        cls.matcher = AnswerMatcher(cls.catalog, allow_unreviewed_aliases=True)
        cls.strict = AnswerMatcher(cls.catalog)

    def test_counts(self):
        expected = {
            "casual-asia":50, "casual-clothing":132, "casual-drinks":105, "casual-europe":52,
            "casual-film-crew":72, "casual-film-genres":57, "casual-flowers":100, "casual-footwear-types":69,
            "casual-fruits":111, "casual-indian-festivals":77, "casual-indian-snacks":131, "casual-indian-sweets":135,
            "casual-instruments":103, "casual-kitchen":110, "casual-pets":67, "casual-spices-herbs":93,
            "casual-sports":107, "casual-stationery-items":95, "casual-vegetables":107, "casual-vehicles":77,
            "cinema-allu-arjun":24, "cinema-anirudh-ravichander":39, "cinema-devi-sri-prasad":24, "cinema-dulquer-salmaan":28,
            "cinema-jeethu-joseph":19, "cinema-kannada-2024":208, "cinema-malayalam-2024":229, "cinema-mani-ratnam":29,
            "cinema-puneeth-rajkumar":34, "cinema-rajinikanth":47, "cinema-ravi-basrur":27, "cinema-ss-rajamouli":12,
            "cinema-sushin-shyam":27, "cinema-tamil-2024":218, "cinema-telugu-2024":253, "cinema-upendra":11,
            "culture-classical-dance":8, "culture-harvest-festivals":10,
            "culture-indian-buddhist-sites":46, "culture-indian-embroidery":24, "culture-indian-painting":26,
            "culture-indian-palaces":45, "culture-indian-pottery":17, "culture-indian-rock-cut-caves":36, "district-ap":28, "district-ka":31,
            "district-kl":14, "district-tg":33, "district-tn":38, "food-kerala-sadya":23,
            "food-south-breakfast":44, "geo-indian-states":28, "geo-major-rivers":6, "geo-south-hill-stations":22,
            "lifestyle-chennai-malls":23, "lifestyle-south-indian-restaurants":40, "music-carnatic-instruments":8, "music-female-playback-award":33,
            "music-male-playback-award":37, "p4-africa":54, "p4-bags":45, "p4-birds":123,
            "p4-board-games":42, "p4-breads":83, "p4-breakfast-india":70, "p4-card-games":48,
            "p4-cleaning":43, "p4-dairy":52, "p4-dog-breeds":49, "p4-dosa-types":42,
            "p4-egg-dishes":44, "p4-fish":87, "p4-furniture":67, "p4-game-genres":44,
            "p4-gemstones":54, "p4-grooming":40, "p4-hand-tools":57, "p4-headwear":52,
            "p4-ice-cream":38, "p4-indian-dances":93, "p4-indian-garments":59, "p4-indian-languages":198,
            "p4-indian-rivers":58, "p4-insects":43, "p4-jewellery":40, "p4-marine-animals":56,
            "p4-music-genres":48, "p4-north-america":23, "p4-nuts-seeds":37, "p4-pulses":35,
            "p4-reptiles":47, "p4-rice-dishes":67, "p4-sauces":53, "p4-south-districts":144,
            "p4-state-capitals":27, "p4-trees":51, "p4-tv-genres":41, "p4-wild-mammals":107,
            "p41-india-breads":63, "p41-india-cities":928, "p41-india-cricketers":191, "p41-india-deities":93,
            "p41-india-monuments":218, "p41-india-parks":98, "p41-south-actors":235, "p41-south-actresses":185,
            "p41-south-chutneys":49, "p41-south-cities":500, "p41-south-coast":58, "p41-south-composers":118,
            "p41-south-curries":95, "p41-south-dances":58, "p41-south-directors":229, "p41-south-festivals":57,
            "p41-south-games":28, "p41-south-rice":47, "p41-south-rivers":54, "p41-south-sarees":33,
            "p41-south-singers":147, "p41-south-snacks":79, "p41-south-sweets":72, "p41-south-temples":126,
            "p42-biryani":24, "p42-ipl-teams":15, "p42-south-airports":27, "p42-south-crafts":88,
            "p42-south-forts":58, "p42-south-idli":35, "p42-south-instruments":36, "p42-south-lakes":39,
            "p42-south-malls":42, "p42-south-payasam":25, "p42-south-pickles":28, "p42-south-waterfalls":63,
            "p42-t20-teams":25, "p5-clothing-brands":96, "p5-elements":118, "p5-india-hill-stations":53,
            "p5-trousers-shorts":52, "p6-cheeses":35, "p6-containers":52, "p6-household-appliances":44,
            "p6-human-bones":52, "p6-jobs":73, "p6-pasta-shapes":43, "p6-sports-equipment":59,
            "p7-cakes":56, "p7-fabrics":79, "p7-paper":36, "p7-rooms":45, "p7-south-crops":87,
            "p6-toys":33, "religion-tamil-temples":70, "religion-vishnu-avatars":11,
            "culture-churches":27,
            "culture-dynasties":66,
            "culture-gurdwaras":25,
            "culture-jain-sites":27,
            "culture-jewellery":36,
            "culture-martial-arts":15,
            "culture-metal-crafts":23,
            "culture-mosques":33,
            "culture-puppetry":15,
            "culture-rulers":85,
            "culture-sacred-texts":60,
            "culture-scripts":39,
            "culture-stepwells":19,
            "culture-stone-crafts":10,
            "culture-textile-printing":26,
            "culture-theatre":25,
            "culture-unesco-sites":37,
            "culture-wood-crafts":26,
        }
        actual = {q["id"]:len(q["answers"]) for q in self.catalog["questions"]}
        self.assertEqual(actual, expected)
        self.assertEqual(audit(self.catalog)["total_answers"], 12014)
        self.assertEqual(audit(self.catalog)["total_aliases"], 7998)

    def test_phase5_new_catalog_regressions(self):
        from engine.estimates import for_question
        lookup={q["id"]:q for q in self.catalog["questions"]}
        for qid, raw, canonical in [
            ("p5-elements","H","Hydrogen"),
            ("p5-elements","Og","Oganesson"),
            ("p5-elements","Sulphur","Sulfur"),
            ("p5-elements","Aluminum","Aluminium"),
            ("p5-clothing-brands","Reliance Trends","Trends"),
            ("p5-clothing-brands","USPA","U.S. Polo Assn."),
            ("p5-india-hill-stations","Ootacamund","Ooty"),
            ("p5-india-hill-stations","Sohra","Cherrapunji"),
            ("p5-trousers-shorts","Palazzos","Palazzo pants"),
            ("p4-indian-dances","Parai Attam","Thappattam"),
            ("p41-south-dances","Pooja Kunitha","Puja Kunitha"),
            ("p4-indian-garments","Pavadai dhavani","Half sari"),
            ("p41-south-composers","Shaktikanth Karthik","Shakthikanth Karthick"),
        ]:
            with self.subTest(qid=qid,raw=raw):
                result=self.strict.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],canonical)
                direct=self.strict.validate(qid,canonical)
                self.assertEqual(direct["answer"]["id"],result["answer"]["id"])
                self.assertIn(result["answer"]["id"],for_question(lookup[qid]))
        for qid,raw in [
            ("p5-elements","Water"),("p5-elements","Steel"),
            ("p5-india-hill-stations","Mount Everest"),
            ("p5-clothing-brands","Flipkart"),("p5-trousers-shorts","Saree"),
        ]:
            with self.subTest(qid=qid,raw=raw):
                self.assertNotEqual(self.strict.validate(qid,raw)["status"],"accepted")

    def test_phase5_regional_aliases_and_review_boundary(self):
        for qid,raw,canonical in [
            ("casual-fruits","mambazham","Mango"),
            ("casual-fruits","chakkapazham","Jackfruit"),
            ("casual-vegetables","kathirikkai","Brinjal"),
            ("casual-vegetables","vendakai","Okra"),
            ("casual-kitchen","thengai thuruvi","Coconut scraper"),
            ("casual-kitchen","dosa penam","Tawa"),
        ]:
            with self.subTest(qid=qid,raw=raw):
                result=self.strict.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],canonical)
        self.assertEqual(self.matcher.validate("casual-kitchen","garite")["status"],"accepted")
        self.assertNotEqual(self.strict.validate("casual-kitchen","garite")["status"],"accepted")

    def test_coimbatore_airport_aliases_share_one_answer(self):
        from engine.estimates import for_question
        q = next(q for q in self.catalog["questions"] if q["id"] == "p42-south-airports")
        self.assertEqual(q["version"], 3)
        ids = set()
        for alias in ("Sitra Airport", "Sitra International Airport", "Coimbatore Airport", "CJB"):
            result = self.strict.validate(q["id"], alias)
            self.assertEqual(result["status"], "accepted")
            ids.add(result["answer"]["id"])
        self.assertEqual(len(ids), 1)
        self.assertEqual(for_question(q)[ids.pop()], "familiar")
        self.assertNotEqual(self.strict.validate(q["id"], "SITRA")["status"], "accepted")

    def test_phase42_recognition_and_scope(self):
        # Representative regression for each new prompt; not an accuracy benchmark.
        samples = [
            ("p41-south-cities","Udumalpet","Udumalpet"),
            ("p41-india-cities","Udumalpettai","Udumalpet"),
            ("p42-south-waterfalls","Siruvani Falls","Kovai Kutralam Falls"),
            ("p42-south-idli","Kushboo idli","Mallige idli"),
            ("p42-south-idli","Ramassery idli","Ramassery idli"),
            ("p42-south-pickles","Narthangai pickle","Citron pickle"),
            ("casual-fruits","മാങ്ങ","Mango"),
            ("casual-fruits","మామిడి","Mango"),
            ("p42-south-waterfalls","Kutralam","Courtallam Falls"),
            ("p42-south-forts","Senji","Gingee Fort"),
            ("p42-south-lakes","Kodai Lake","Kodaikanal Lake"),
            ("p42-south-airports","CJB","Coimbatore International Airport"),
            ("p42-south-airports","sitra airport","Coimbatore International Airport"),
            ("p42-south-airports","Sitra International Airport","Coimbatore International Airport"),
            ("p42-south-airports","Coimbatore Airport","Coimbatore International Airport"),
            ("p42-south-malls","Brookfields","Brookefields Mall"),
            ("p42-south-instruments","Nadhaswaram","Nadaswaram"),
            ("p42-south-pickles","Maavadu","Vadu mango pickle"),
            ("p42-south-idli","Tatte idli","Thatte idli"),
            ("p42-south-crafts","Tanjore painting","Thanjavur painting"),
            ("p42-south-payasam","Javvarisi payasam","Sago payasam"),
            ("p42-t20-teams","Afghanistan","Afghanistan"),
            ("p42-ipl-teams","Kings XI Punjab","Punjab Kings"),
            ("p42-biryani","Tellicherry biryani","Thalassery biryani"),
            ("p41-south-cities","Kancheepuram","Kanchipuram"),
            ("p41-india-cities","Hosapete","Hosapete"),
            ("p41-india-cricketers","AB Dinda","Ashoke Dinda"),
            ("lifestyle-south-indian-restaurants","Annapoorna","Sree Annapoorna"),
            ("p41-south-actresses","Ansiba","Ansiba Hassan"),
            ("p41-south-sweets","Bandar ladoo","Bandar laddu"),
        ]
        for qid, raw, expected in samples:
            with self.subTest(qid=qid, raw=raw):
                result = self.matcher.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],expected)
        for qid,raw in [
            ("p42-south-airports","DEL"),("p42-south-waterfalls","Niagara"),
            ("p42-south-forts","Red Fort"),("p42-ipl-teams","India"),
            ("p42-t20-teams","CSK"),("p42-south-idli","Pizza"),
            ("p42-south-pickles","youtube"),("p42-south-payasam","payasam"),
        ]:
            with self.subTest(qid=qid, raw=raw):
                self.assertNotEqual(self.matcher.validate(qid,raw)["status"],"accepted")

    def test_phase42_native_and_tanglish(self):
        for qid,raw,expected in [
            ("p42-south-waterfalls","குற்றாலம்","Courtallam Falls"),
            ("p42-south-airports","சென்னை","Chennai International Airport"),
            ("p42-south-instruments","பறை","Parai"),
            ("p42-south-idli","ఇడ్లీ","Plain idli"),
            ("p42-south-idli","ಇಡ್ಲಿ","Plain idli"),
            ("p42-south-crafts","ആറന്മുള കണ്ണാടി","Aranmula Kannadi"),
            ("p41-south-cities","మిర్యాలగూడ","Miryalaguda"),
            ("p41-south-cities","madhurai","Madurai"),
            ("casual-vegetables","murungakai","Drumstick"),
        ]:
            with self.subTest(qid=qid,raw=raw):
                result=self.matcher.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],expected)

    def test_phase41_reported_answer_regressions(self):
        for qid,raw,canonical in [
           ("p4-breakfast-india","Ven pongal","Pongal"),
           ("p4-breakfast-india","Ragi dosa","Ragi dosa"),
           ("food-south-breakfast","Ragi dosa","Ragi dosa"),
           ("p4-dosa-types","Ragi dosa","Ragi dosa"),
           ("p4-birds","Parakeet","Parrot"),
           ("casual-pets","Parakeet","Parrot"),
           ("casual-clothing","T-shirts","T-shirt"),
           ("casual-indian-snacks","முறுக்கு","Murukku"),
           ("p41-south-cities","ಬೆಂಗಳೂರು","Bengaluru"),
           ("p41-south-cities","കൊച്ചി","Kochi"),
           ("p41-south-cities","హైదరాబాద్","Hyderabad"),
           ("p41-south-cities","கோவை","Coimbatore"),
           ("p41-south-actors","Thalapathy","Vijay"),
           ("p4-breakfast-india","ఉప్మా","Upma"),
           ("p4-breakfast-india","ಉಪ್ಪಿಟ್ಟು","Upma"),
           ("casual-indian-snacks","సర్వపిండి","Sarva Pindi"),
           ("casual-indian-sweets","ಮೈಸೂರು ಪಾಕ್","Mysore pak"),
        ]:
            with self.subTest(qid=qid,raw=raw):
                result=self.strict.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],canonical)

    def test_phase4_observed_rejections_and_native_scripts(self):
        samples=[
            ("casual-indian-snacks","peanut chikki","Peanut chikki"),
            ("casual-indian-snacks","கடலை மிட்டாய்","Peanut chikki"),
            ("casual-clothing","shirts","Shirt"),
            ("casual-fruits","plantain","Plantain"),
            ("casual-drinks","mooru","Buttermilk"),
            ("geo-indian-states","orrisa","Odisha"),
            ("p4-south-districts","Kovai","Coimbatore"),
            ("casual-fruits","மாம்பழம்","Mango"),
            ("casual-fruits","മാമ്പഴം","Mango"),
            ("casual-fruits","మామిడి పండు","Mango"),
            ("casual-fruits","ಮಾವಿನ ಹಣ್ಣು","Mango"),
            ("p4-indian-languages","മലയാളം","Malayalam"),
            ("p4-indian-languages","ಕನ್ನಡ","Kannada"),
            ("p4-indian-languages","తెలుగు","Telugu"),
            ("p4-state-capitals","Bangalore","Bengaluru"),
            ("p4-birds","rooster","Chicken"),
            ("p4-south-districts","Coimbatore","Coimbatore"),
            ("p4-breads","சப்பாத்தி","Roti"),
        ]
        for qid,raw,name in samples:
            with self.subTest(qid=qid,raw=raw):
                result=self.strict.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],name)
        for qid,raw in [("p4-insects","spider"),("p4-reptiles","frog"),
                        ("p4-africa","Canada"),("p4-state-capitals","Delhi"),
                        ("p4-hand-tools","coffee"),("p4-dosa-types","sambar")]:
            self.assertNotEqual(self.strict.validate(qid,raw)["status"],"accepted")

    def test_every_canonical_name(self):
        for question in self.catalog["questions"]:
            for answer in question["answers"]:
                with self.subTest(answer=answer["id"]):
                    result = self.strict.validate(question["id"], answer["name"])
                    self.assertEqual(result["status"], "accepted")
                    self.assertEqual(result["answer"]["id"], answer["id"])

    def test_aliases_resolve_to_correct_entity_or_explicit_ambiguity(self):
        for question in self.catalog["questions"]:
            for answer in question["answers"]:
                for alias in answer["aliases"]:
                    with self.subTest(alias=alias):
                        result = self.matcher.validate(question["id"], alias["text"])
                        if result["status"] == "accepted":
                            self.assertEqual(result["answer"]["id"], answer["id"])
                        else:
                            self.assertEqual(result["status"],"ambiguous")
                            self.assertIn(answer["id"], [a["id"] for a in result["candidates"]])

    def test_script_marks_preserved(self):
        self.assertEqual(normalize("கோவை"), "கோவை")
        self.assertNotEqual(normalize("கோவை"), normalize("கவை"))
        self.assertEqual(normalize("കണ്ണൂര്‍"), "കണ്ണൂര്")

    def test_spelling_aliases(self):
        for qid, answer, canonical in [
            ("district-tn","Kovai","Coimbatore"),
            ("district-tn","  TRICHY  ","Tiruchirappalli"),
            ("district-kl","Calicut","Kozhikode"),
            ("district-ka","Mysore","Mysuru"),
            ("district-ka","Ramanagara","Bengaluru South"),
            ("district-ap","Vizag","Visakhapatnam"),
            ("district-tg","Ranga Reddy","Rangareddy"),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(self.matcher.validate(qid,answer)["answer"]["name"],canonical)

    def test_everyday_question_aliases_and_scope(self):
        examples = [
            ("cinema-tamil-2024","GOAT","The Greatest of All Time"),
            ("cinema-malayalam-2024","Aadujeevitham","The Goat Life"),
            ("cinema-telugu-2024","Pushpa 2","Pushpa 2: The Rule"),
            ("geo-south-hill-stations","Udhagamandalam","Ooty"),
            ("geo-indian-states","Orissa","Odisha"),
            ("music-male-playback-award","SPB","S. P. Balasubrahmanyam"),
            ("food-south-breakfast","Dosai","Dosa"),
            ("food-kerala-sadya","Aviyal","Avial"),
            ("religion-tamil-temples","Palani","Palani Murugan Temple"),
            ("lifestyle-chennai-malls","Forum Vijaya","Nexus Vijaya Mall"),
            ("lifestyle-south-indian-restaurants","A2B","Adyar Ananda Bhavan"),
        ]
        for qid, raw, name in examples:
            with self.subTest(qid=qid,raw=raw):
                result=self.strict.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],name)
        for qid,raw in [("geo-indian-states","Delhi"),("cinema-tamil-2024","Jailer"),
                        ("culture-classical-dance","Bhangra"),("music-female-playback-award","SPB")]:
            self.assertNotEqual(self.strict.validate(qid,raw)["status"],"accepted")

    def test_native_scripts_and_suffixes(self):
        for qid,answer,name in [
            ("district-tn","கோவை மாவட்டம்","Coimbatore"),
            ("district-kl","മലപ്പുറം ജില്ല","Malappuram"),
            ("district-ka","ಮೈಸೂರು ಜಿಲ್ಲೆ","Mysuru"),
            ("district-ap","గుంటూరు జిల్లా","Guntur"),
            ("district-tg","హైదరాబాద్ జిల్లా","Hyderabad"),
            ("district-ap","Markapuram district","Markapuram"),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(self.matcher.validate(qid,answer)["answer"]["name"],name)

    def test_ambiguity(self):
        result=self.matcher.validate("district-ka","Bangalore")
        self.assertEqual(result["status"],"ambiguous")
        self.assertEqual(len(result["candidates"]),3)

    def test_typo_requires_confirmation(self):
        result=self.matcher.validate("district-tn","Coimbatoree")
        self.assertEqual(result["status"],"confirm")
        self.assertEqual(result["candidates"][0]["name"],"Coimbatore")

    def test_casual_answers_and_regional_synonyms(self):
        examples = [
            ("casual-fruits","nungu","Palmyra fruit"),
            ("casual-vegetables","vendakkai","Okra"),
            ("casual-kitchen","mixie","Mixer grinder"),
            ("casual-clothing","veshti","Dhoti"),
            ("casual-indian-sweets","ladoo","Laddu"),
            ("casual-indian-snacks","golgappa","Pani puri"),
            ("casual-drinks","neer mor","Buttermilk"),
            ("casual-spices-herbs","hing","Asafoetida"),
            ("casual-sports","soccer","Football"),
            ("casual-instruments","nagaswaram","Nadaswaram"),
            ("casual-stationery-items","rubber","Eraser"),
            ("casual-vehicles","lorry","Truck"),
        ]
        for question,raw,name in examples:
            with self.subTest(question=question,answer=raw):
                result=self.strict.validate(question,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],name)

    def test_unicycle_is_a_question_scoped_road_vehicle(self):
        for raw in ("unicycle", "uni-cycle", "unicycles", "one-wheeled cycle", "one wheeled bicycle"):
            with self.subTest(raw=raw):
                match = self.strict.validate("casual-vehicles", raw)
                self.assertEqual(match["status"], "accepted")
                self.assertEqual(match["answer"]["id"], "casual-vehicles-unicycle")
        typo = self.strict.validate("casual-vehicles", "unicyle")
        self.assertEqual(typo["status"], "confirm")
        self.assertIn("casual-vehicles-unicycle", [a["id"] for a in typo["candidates"]])
        self.assertNotEqual(self.strict.validate("casual-kitchen", "unicycle")["status"], "accepted")

    def test_everyday_expansion_representative_answers_and_aliases(self):
        cases=[
          ("casual-asia","Viet Nam","Vietnam"),
          ("casual-europe","Swiss Confederation","Switzerland"),
          ("geo-indian-states","Tamizh Nadu","Tamil Nadu"),
          ("casual-clothing","Polo tshirt","Polo shirt"),
          ("casual-drinks","Cortado","Cortado"),
          ("casual-film-crew","1st AC","Focus puller"),
          ("casual-film-genres","Spoof film","Parody film"),
          ("casual-flowers","Christmas rose","Hellebore"),
          ("casual-footwear-types","Monk straps","Monk strap shoes"),
          ("casual-fruits","Eggfruit","Canistel"),
          ("casual-indian-festivals","Panguni Uththiram","Panguni Uthiram"),
          ("casual-indian-snacks","Kati roll","Kathi roll"),
          ("casual-indian-sweets","Bihari khaja","Khaja"),
          ("casual-instruments","Damru","Damaru"),
          ("casual-kitchen","Basting brush","Pastry brush"),
          ("casual-pets","Cory catfish","Corydoras"),
          ("casual-spices-herbs","Melegueta pepper","Grains of paradise"),
          ("casual-sports","Synchronized swimming","Artistic swimming"),
          ("casual-stationery-items","Sheet protector","Sheet protector"),
          ("casual-vegetables","Murungai keerai","Moringa leaves"),
          ("casual-vehicles","Recumbent bike","Recumbent bicycle"),
        ]
        for qid,raw,name in cases:
            with self.subTest(qid=qid,raw=raw):
                result=self.strict.validate(qid,raw)
                self.assertEqual(result["status"],"accepted")
                self.assertEqual(result["answer"]["name"],name)
        self.assertEqual(self.strict.validate("casual-indian-sweets","Khaja")["answer"]["name"],"Khaja")
        self.assertEqual(self.strict.validate("casual-indian-sweets","Kakinada kaja")["answer"]["name"],"Kakinada kaja")
        self.assertNotEqual(self.strict.validate("casual-fruits","Cortado")["status"],"accepted")

    def test_phase37_reviewed_aliases_accept_without_confirming(self):
        for qid, raw, canonical in [
            ("casual-fruits","nellikkai","Indian gooseberry"),
            ("casual-vegetables","broad beans","Broad bean"),
            ("casual-kitchen","kitchen shears","Kitchen scissors"),
            ("casual-spices-herbs","thippili","Long pepper"),
            ("casual-vehicles","concrete mixer truck","Cement mixer truck"),
            ("casual-pets","axolotls","Axolotl"),
        ]:
            with self.subTest(qid=qid,raw=raw):
                match=self.strict.validate(qid,raw)
                self.assertEqual(match["status"],"accepted")
                self.assertEqual(match["answer"]["name"],canonical)
        self.assertEqual(self.strict.validate("casual-fruits","not a fruit")["status"],"not_found")

    def test_feedback_regional_spellings_and_missing_answers(self):
        examples=[
            ("casual-indian-snacks","thattu vada set","Thattu Vadai Set"),
            ("casual-indian-snacks","thattuvadai settu","Thattu Vadai Set"),
            ("casual-indian-snacks","goli bajji","Goli Baje"),
            ("casual-indian-snacks","sarvapindi","Sarva Pindi"),
            ("casual-fruits","mosambi","Sweet lime"),
            ("casual-fruits","jeedi pandu","Cashew apple"),
            ("casual-fruits","mampazham","Mango"),       # Tamil
            ("casual-fruits","nellikka","Indian gooseberry"), # Malayalam
            ("casual-fruits","mambazham","Mango"),    # Telugu
            ("casual-fruits","mavina hannu","Mango"),     # Kannada
            ("casual-vegetables","kathirikkai","Brinjal"),
            ("casual-vegetables","nuggekayi","Drumstick"),
            ("casual-vegetables","muringakka","Drumstick"),
            ("casual-spices-herbs","kariveppilai","Curry leaves"),
            ("casual-spices-herbs","kariveppila","Curry leaves"),
            ("casual-spices-herbs","karivepaku","Curry leaves"),
            ("casual-spices-herbs","kari bevu","Curry leaves"),
        ]
        for qid,raw,name in examples:
            with self.subTest(qid=qid,raw=raw):
                match=self.strict.validate(qid,raw)
                self.assertEqual(match["status"],"accepted")
                self.assertEqual(match["answer"]["name"],name)
        self.assertNotEqual(self.strict.validate("casual-indian-snacks","mavina hannu")["status"],"accepted")
        self.assertNotEqual(self.strict.validate("casual-fruits","thattu vada set")["status"],"accepted")

    def test_short_and_long_typos_require_explicit_confirmation(self):
        for question,raw,name in [
            ("geo-indian-states","chattigar","Chhattisgarh"),
            ("casual-fruits","mngo","Mango"),
            ("casual-fruits","aple","Apple"),
            ("casual-clothing","shrit","Shirt"),
            ("casual-indian-sweets","jalbi","Jalebi"),
        ]:
            with self.subTest(question=question,answer=raw):
                result=self.strict.validate(question,raw)
                self.assertEqual(result["status"],"confirm")
                self.assertEqual([a["name"] for a in result["candidates"]],[name])
                self.assertEqual(self.strict.validate(question,name)["status"],"accepted")
        synthetic=AnswerMatcher({"questions":[{"id":"test","answers":[
            {"id":"honey","name":"Honey","aliases":[]}
        ]}]})
        self.assertEqual(synthetic.validate("test","hony")["status"],"confirm")
        self.assertEqual(synthetic.validate("test","hony")["candidates"][0]["name"],"Honey")
        self.assertEqual(synthetic.validate("test","hny")["status"],"not_found")
        self.assertEqual(self.strict.validate("casual-fruits","zqxv")["status"],"not_found")

    def test_missing_vowels_in_multiword_answer_require_confirmation(self):
        synthetic=AnswerMatcher({"questions":[{"id":"test","answers":[
            {"id":"river","name":"Kumari River","aliases":[]}
        ]}]})
        for raw in ("kmri river", "kmari river"):
            with self.subTest(raw=raw):
                result=synthetic.validate("test",raw)
                self.assertEqual(result["status"],"confirm")
                self.assertEqual([a["name"] for a in result["candidates"]],["Kumari River"])
        self.assertEqual(synthetic.validate("test","Kumari River")["status"],"accepted")

    def test_temple_suffix_typo_regression(self):
        qid = "religion-tamil-temples"
        for raw in ("meenachi amman temple", "meenatchi amman temple",
                    "meenatchi amman kovil", "meenakshi amman tempe"):
            with self.subTest(raw=raw):
                result = self.strict.validate(qid, raw)
                self.assertEqual(result["status"], "confirm")
                self.assertEqual(result["candidates"][0]["name"], "Meenakshi Amman Temple")
        self.assertEqual(self.strict.validate(qid, "Meenakshi Amman Temple")["status"], "accepted")
        for raw in ("temple", "abcd temple", "taj mahal temple", "ab temple"):
            with self.subTest(raw=raw):
                self.assertEqual(self.strict.validate(qid, raw)["status"], "not_found")

    def test_suffix_suggestions_are_scoped_and_conservative(self):
        answer = {"id": "temple", "name": "Meenakshi Amman Temple",
                  "aliases": [{"text": "unreviewed alternate temple", "basis": "provisional"}]}
        synthetic = AnswerMatcher({"questions": [
            {"id": "temples", "suffixes": ["temple", "kovil"], "answers": [answer]},
            {"id": "other", "answers": [answer]},
            {"id": "rivers", "suffixes": ["river"], "answers": [
                {"id": "kaveri", "name": "Kaveri", "aliases": []}]}]})
        for raw in ("Meenakshi Amman", "Meenachi Amman kovil"):
            with self.subTest(raw=raw):
                result = synthetic.validate("temples", raw)
                self.assertEqual(result["status"], "confirm")
                self.assertEqual(result["candidates"][0]["id"], "temple")
        self.assertEqual(synthetic.validate("other", "Meenakshi Amman")["status"], "not_found")
        self.assertEqual(synthetic.validate("temples", "unreviewed alternate temple")["status"], "not_found")
        self.assertEqual(synthetic.validate("rivers", "Kaveri River")["status"], "accepted")
        self.assertEqual(synthetic.validate("rivers", "Kaverii River")["status"], "confirm")
        self.assertEqual(synthetic.validate("rivers", "Amazon River")["status"], "not_found")

    def test_multiple_typo_candidates_are_not_accepted(self):
        synthetic=AnswerMatcher({"questions":[{"id":"test","answers":[
            {"id":"honey","name":"Honey","aliases":[]},
            {"id":"pony","name":"Pony","aliases":[]}
        ]}]})
        result=synthetic.validate("test","hony")
        self.assertEqual(result["status"],"confirm")
        self.assertEqual({a["name"] for a in result["candidates"]},{"Honey","Pony"})

    def test_no_automatic_acceptance_of_unknown_answers(self):
        for answer in ["Pollachi", "Ooty", "Mars", "xyz", "Hyderabad"]:
            with self.subTest(answer=answer):
                self.assertNotEqual(self.matcher.validate("district-tn",answer)["status"],"accepted")

    def test_unreviewed_aliases_disabled_by_default(self):
        self.assertNotEqual(self.strict.validate("district-tn","Kovai")["status"],"accepted")

    def test_invalid_input(self):
        for answer in ["", "!?","a"*121,None]:
            self.assertEqual(self.matcher.validate("district-tn",answer)["status"],"invalid_input")

    def test_source_provenance(self):
        for question in self.catalog["questions"]:
            for answer in question["answers"]:
                self.assertTrue(answer["source_ids"])
                for sid in answer["source_ids"]:
                    self.assertTrue(self.catalog["sources"][sid]["url"].startswith("https://"))

    def test_missing_answer_detected_by_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"data"
            shutil.copytree(DATA,path)
            rows = (path/"answers.csv").read_text(encoding="utf-8").splitlines()
            removed_id = rows.pop().split(",")[0]
            (path/"answers.csv").write_text("\n".join(rows)+"\n",encoding="utf-8")
            aliases = (path/"aliases.csv").read_text(encoding="utf-8").splitlines()
            (path/"aliases.csv").write_text("\n".join(row for row in aliases if not row.startswith(removed_id+","))+"\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"expected"):
                build_catalog(path)

    def test_duplicate_answer_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"data"
            shutil.copytree(DATA,path)
            file=path/"answers.csv"
            rows=file.read_text(encoding="utf-8").splitlines()
            with file.open("a",encoding="utf-8") as f:
                f.write(rows[1]+"\n")
            with self.assertRaisesRegex(ValueError,"Duplicate answer"):
                build_catalog(path)

    def test_repeatable(self):
        self.assertEqual(build_catalog(DATA),self.catalog)


if __name__=="__main__":
    unittest.main()
