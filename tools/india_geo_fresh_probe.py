"""New factual editorial probes after the repair batch; no automatic promotion."""
import json
from engine.match import AnswerMatcher
from tools.india_geo_preview import build_preview
# Independently named examples in official references; not seeded from the
# generated gazetteer selection and not used as repair targets in this batch.
POSITIVE=[
 ("india-mountains","Nanda Kot","https://kumaon.gov.in/places-centres/pindari-glacier/"),
 ("india-mountain-ranges","Karakoram Range","https://www.prod.incredibleindia.gov.in/content/incredible-india-v2/en/experiences/nature-and-wildlife/mountain-ranges.html"),
 ("india-mountain-passes","Namkila Pass","https://www.incredibleindia.gov.in/en/trips/trip-listing/srinagar-to-manali-via-ladakh"),
 ("india-islands","Kalijai Island","https://www.prod.incredibleindia.gov.in/content/incredible-india-v2/en/destinations/puri/chilika-lake.html"),
 ("india-valleys","Pin Valley","https://www.incredibleindia.gov.in/en/himachal-pradesh/spiti-valley"),
 ("india-beaches","Govind Nagar Beach","https://tourism.andamannicobar.gov.in/islands_details.php?data=PQvEOAZg5SARPDqTFROzfbSO9ePiC5WL4uLS65G1vk5TlVTmVCpXbIs"),
 ("india-lakes","Sangestar Tso","https://www.incredibleindia.gov.in/en/arunachal-pradesh/tawang/bumla-pass"),
 ("india-dams","Bhavanisagar Dam","https://www.prod.incredibleindia.gov.in/content/incredible-india-v2/en/destinations/coimbatore.html"),
 ("india-bridges","Digha-Sonpur Bridge","https://www.pib.gov.in/PressReleasePage.aspx?PRID=2206921&lang=1&reg=3"),
 ("india-railway-stations","Mangalore Junction Railway Station","https://eatrightindia.gov.in/eatrightstation/certifiedStation.php"),
]
NEGATIVE=[
 ("india-mountains","Nanda Devi National Park"),
 ("india-islands","Bay of Bengal"),
 ("india-railway-stations","Chennai city"),
 ("india-airports","Coimbatore Junction"),
 ("india-dams","Stanley Reservoir"),
 ("india-reservoirs","Mettur Dam"),
 ("india-lighthouses","Marina Beach"),
 ("india-ports","New Delhi Railway Station"),
 ("india-mountain-passes","Karakoram Range"),
 ("india-waterfalls","Tehri Lake"),
]
def check():
    m=AnswerMatcher(build_preview())
    yes=[{"question_id":q,"input":raw,"source_url":url,"status":m.validate(q,raw)["status"]} for q,raw,url in POSITIVE]
    no=[{"question_id":q,"input":raw,"status":m.validate(q,raw)["status"]} for q,raw in NEGATIVE]
    return {"human_reviewed":False,"positive_probes":len(yes),"directly_recognized":sum(x["status"]=="accepted" for x in yes),
            "negative_probes":len(no),"false_accepts":sum(x["status"]=="accepted" for x in no),
            "positive_results":yes,"negative_results":no,
            "note":"Fresh, small, targeted editorial sample; not representative human recall. Gaps intentionally remain for next review."}
if __name__=="__main__":print(json.dumps(check(),indent=2,ensure_ascii=False))
