"""Explicit variants of existing reviewed Explore answers.

These are editorial Roman-letter spellings of existing entries, not new
translations collected from an external service. Reject collisions.
"""
from .catalog import normalize

# question, canonical, existing reviewed alias, additional spelling variants
VARIANTS = (
    # None uses the exact canonical name as the reference.
    ("casual-film-crew", "Camera operator", None, ("cameraman", "camerawoman", "camera person")),
    ("global-culture-costumes", "sari", None, ("saree",)),
    ("casual-fruits", "Guava", "Koyyapazham", ("Koyyapalam", "Koyya palam", "Koyya pazham")),
    ("casual-fruits", "Jackfruit", "Pala pazham", ("Pala palam", "Palaa pazham", "Palaapalam")),
    ("casual-fruits", "Custard apple", "Seethapazham", ("Seetha palam", "Seetha pazham", "Sitha pazham")),
    ("casual-fruits", "Wood apple", "Vilampazham", ("Vilam palam", "Vilam pazham", "Vilaam pazham")),
    ("casual-vegetables", "Drumstick", "Murungakkai", ("Murungaikai", "Murungai kai")),
    ("casual-vegetables", "Bottle gourd", "Sorakkai", ("Sorakai", "Soraikkai", "Suraikkai")),
    ("casual-vegetables", "Bitter gourd", "Pagarkai", ("Paagarkai", "Pagarkaai", "Pagar kai")),
    ("casual-vegetables", "Snake gourd", "Podalangai", ("Podalankai", "Pudalangai")),
    ("casual-vegetables", "Ridge gourd", "Peerkangai", ("Peerkangaai", "Peerkankai")),
    ("casual-vegetables", "Ash gourd", "Poosanikai", ("Poosanikkai", "Poosani kai")),
    ("casual-spices-herbs", "Cumin", "Seeragam", ("Seerakam", "Siragam", "Seeragham")),
    ("casual-spices-herbs", "Fenugreek", "Vendhayam", ("Vendayam", "Venthaiyam", "Vendhaiyam")),
    ("casual-spices-herbs", "Curry leaves", "Kariveppilai", ("Karuvepilai", "Karivepilai", "Karuveppilai")),
    ("p4-pulses", "Pigeon pea", "Thuvaram paruppu", ("Thovaram paruppu", "Thuvaram parup", "Tuvaram parupu")),
    ("p4-pulses", "Moong dal", "Pasi paruppu", ("Paasi parup", "Paasi parupp", "Payatham parup")),
    ("p4-pulses", "Horse gram", "Kollu paruppu", ("Kolu parupu",)),
    ("p4-pulses", "Urad dal", "Ulutham paruppu", ("Ulutham parup", "Ulutham parupp", "Ulundham paruppu")),
    ("p42-south-payasam", "Parippu payasam", "Paasi paruppu payasam", ("Paasi parup payasam", "Pasi parupp payasam")),
    ("religion-tamil-temples", "Meenakshi Amman Temple", "Meenakshi Temple", ("Meenachi amman temple", "Meenatchi amman temple", "Meenachiamman temple")),
    ("p41-south-temples", "Meenakshi Amman Temple", "Meenakshi Temple", ("Meenachi amman temple", "Meenatchi amman temple", "Meenachiamman temple")),
)

# Reject variants where the reference spelling is not in the source catalog.
# On a partial/older beta, only apply rows with an available reference.
def apply(catalog):
    questions = {q["id"]:q for q in catalog["questions"]}
    added = 0
    for qid, name, reference, variants in VARIANTS:
        q = questions.get(qid)
        if not q:
            continue
        target = next((a for a in q["answers"] if a["name"] == name), None)
        if target is None or (reference is not None and not any(normalize(a["text"]) == normalize(reference) and a["basis"] == "reviewed"
                                     for a in target["aliases"])):
            continue
        index = {}
        for answer in q["answers"]:
            for label in [answer["name"], *(a["text"] for a in answer["aliases"])]:
                index.setdefault(normalize(label), set()).add(answer["id"])
        for alias in variants:
            key = normalize(alias)
            if index.get(key, set()) - {target["id"]}:
                raise ValueError(f"Explore alias conflicts in {qid}: {alias}")
            if key in index:
                continue
            target["aliases"].append({"text":alias, "basis":"reviewed"})
            index[key] = {target["id"]}
            added += 1
        target["aliases"].sort(key=lambda a:a["text"])
    return added
