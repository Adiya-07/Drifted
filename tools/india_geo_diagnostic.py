"""Seed regressions plus a predeclared editorial recognition-gap sample.

This is NOT independent human recall or accuracy measurement. Positives in this
sample are plausible factual inputs selected for review, not promotion decisions.
"""
import json
from engine.match import AnswerMatcher
from tools.india_geo_preview import build_preview
# The first obvious examples are repaired regression targets; the last 1–2 are
# gap probes. Leave gaps visible rather than training to the measured test.
CASES={
"india-mountains":(["Kanchenjunga","Nanda Devi","Anamudi","Chembra Peak"],["Mount Everest","Delhi"]),
"india-mountain-ranges":(["Western Ghats","Aravalli Range","Himalayas","Satpura Range"],["Mount Fuji","Ganga"]),
"india-mountain-passes":(["Nathu La","Zoji La","Rohtang Pass","Bum La"],["Nanda Devi","Chennai"]),
"india-islands":(["Majuli","Elephanta Island","Havelock Island","Swaraj Dweep"],["Sri Lanka","Bali"]),
"india-valleys":(["Spiti Valley","Dzukou Valley","Kangra Valley","Nubra Valley"],["Mumbai","Grand Canyon"]),
"india-coastal-points":(["Indira Point","Cape Comorin","Point Calimere","Dhanushkodi"],["Cape Town","New Delhi"]),
"india-beaches":(["Marina Beach","Radhanagar Beach","Palolem Beach","Juhu Beach"],["Howrah Bridge","Bondi Beach"]),
"india-caves":(["Ajanta Caves","Borra Caves","Edakkal Caves","Amarnath Cave"],["India Gate","Mount Everest"]),
"india-plateaus":(["Deccan Plateau","Chota Nagpur Plateau","Shillong Plateau","Malwa Plateau"],["Thar Desert","Tibetan Plateau"]),
"india-lakes":(["Dal Lake","Chilika Lake","Loktak Lake","Pulicat Lake","Kolleru Lake"],["Ganges River","Lake Superior"]),
"india-reservoirs":(["Hirakud Reservoir","Mettur Reservoir","Gobind Sagar","Tehri Reservoir"],["Hirakud Dam","Pacific Ocean"]),
"india-dams":(["Mettur Dam","Hirakud Dam","Tehri Dam","Sardar Sarovar Dam"],["Dal Lake","Hoover Dam"]),
"india-waterfalls":(["Jog Falls","Hogenakkal Falls","Athirappilly Falls","Dudhsagar Falls","Chitrakote Falls"],["Niagara Falls","Dal Lake"]),
"india-glaciers":(["Gangotri Glacier","Siachen Glacier","Pindari Glacier","Zemu Glacier"],["Ganges River","Antarctica"]),
"india-canals":(["Buckingham Canal","Upper Ganges Canal","Indira Gandhi Canal","Western Yamuna Canal"],["Panama Canal","Mount Abu"]),
"india-bays-gulfs":(["Gulf of Kutch","Bay of Bengal","Gulf of Khambhat","Back Bay"],["Hudson Bay","Delhi"]),
"india-ports":(["Chennai Port","Mumbai Port","Paradip Port","Kandla Port","Jawaharlal Nehru Port"],["Chennai Airport","Port of Rotterdam"]),
"india-lighthouses":(["Aguada Lighthouse","Kaup Lighthouse","Chennai Lighthouse","Pondicherry Lighthouse"],["Eiffel Tower","Delhi"]),
"india-bridges":(["Howrah Bridge","Pamban Bridge","Bandra-Worli Sea Link","Chenab Bridge"],["Golden Gate Bridge","Kolkata"]),
"india-railway-stations":(["Coimbatore Junction","Chennai Central","Howrah Junction","New Delhi Railway Station","Mumbai Central"],["Coimbatore","Bengaluru","Delhi Airport"]),
"india-airports":(["Chennai International Airport","Coimbatore International Airport","Mumbai Airport","Indira Gandhi International Airport","Delhi Airport"],["Chennai Central","Heathrow Airport"]),
"india-districts":(["Coimbatore","Madurai","Kolkata","Jaipur","Mumbai Suburban"],["Tamil Nadu","India"]),
}
def diagnose(preview=None):
    c=preview or build_preview();m=AnswerMatcher(c)
    seeded=matched=0
    reports=[]
    for q in c["questions"]:
        qid=q["id"]
        for a in q["answers"]:
            for raw in [a["name"],*[v["text"] for v in a["aliases"]]]:
                seeded+=1
                match=m.validate(qid,raw)
                matched+=match.get("answer",{}).get("id")==a["id"]
        positive,negative=CASES[qid]
        gaps=[raw for raw in positive if m.validate(qid,raw)["status"]!="accepted"]
        false=[raw for raw in negative if m.validate(qid,raw)["status"]=="accepted"]
        reports.append({"question_id":qid,"editorial_positive_probes":len(positive),"unrecognized":gaps,
                        "scope_negative_probes":len(negative),"false_accepts":false})
    return {"seeded_label_regressions":seeded,"direct_identity_matches":matched,
            "editorial_positive_probes":sum(r["editorial_positive_probes"] for r in reports),
            "recognized_editorial_probes":sum(r["editorial_positive_probes"]-len(r["unrecognized"]) for r in reports),
            "negative_probes":sum(r["scope_negative_probes"] for r in reports),
            "false_accepts":sum(len(r["false_accepts"]) for r in reports),
            "human_reviewed":False,"questions":reports}
if __name__=="__main__":print(json.dumps(diagnose(),indent=2,ensure_ascii=False))
