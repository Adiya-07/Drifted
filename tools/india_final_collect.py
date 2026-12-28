"""Collect Sports and Everyday Life factual candidates using fixed CC0 queries."""
import argparse,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from tools.india_source_collect import WD,get_json,sha,now,ENTITY_URI
from tools.india_cinema_collect import get_labels
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/planning/final-source-packs"
SPECS={}
def add(theme,key,prompt,body,scope):
    SPECS[f"india-{theme}-{key}"]=(theme,prompt,body,scope)
def athlete(key,label,q,extra=""):
    add("sports",key,f"Name an Indian {label}.",f"?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P641 wd:{q}. {extra} ?item wdt:P106/wdt:P279* wd:Q2066131.",
        "Indian sportsperson with a recorded connection to the specified competitive sport.")
for key,label,q in [
("football","football player","Q2736"),("hockey","field hockey player","Q1455"),("badminton","badminton player","Q7291"),("tennis","tennis player","Q847"),("table-tennis","table tennis player","Q3930"),("kabaddi","kabaddi player","Q148636"),("volleyball","volleyball player","Q1734"),("basketball","basketball player","Q5372"),("wrestling","wrestler","Q42486"),("boxing","boxer","Q32112"),("weightlifting","weightlifter","Q83462"),("athletics","track and field athlete","Q542"),("swimming","competitive swimmer","Q31920"),("archery","archer","Q108429"),("shooting","sport shooter","Q206989"),("chess","chess player","Q718"),("cycling","competitive cyclist","Q53121"),("judo","judo athlete","Q11420"),("gymnastics","gymnast","Q43450"),("squash","squash player","Q133201"),("rugby","rugby union player","Q5849"),("golf","golfer","Q5377"),("rowing","competitive rower","Q159354"),("fencing","fencer","Q12100"),("taekwondo","taekwondo athlete","Q36389"),("karate","karate athlete","Q11419"),("sailing","competitive sailor","Q14085739"),("equestrian","equestrian athlete","Q902378"),("wushu","wushu athlete","Q3479346"),("handball","handball player","Q8418"),("snooker","snooker player","Q11015"),("powerlifting","powerlifter","Q213796"),("bodybuilding","competitive bodybuilder","Q124100"),("triathlon","triathlete","Q10980"),("motorsport","motorsport competitor","Q5367"),("auto-racing","race car driver","Q5386"),("carrom","competitive carrom player","Q900489"),("women-cricket","woman cricketer","Q5375")]:
    athlete(key,label,q,"?item wdt:P21 wd:Q6581072." if key=="women-cricket" else "")
for key,label,q in [("olympics","Summer Olympic Games","Q159821"),("paralympics","Summer Paralympic Games","Q3327913"),("asian-games","Asian Games","Q483463"),("commonwealth","Commonwealth Games","Q178340")]:
    add("sports",key,f"Name an Indian athlete who has competed at the {label}.",f"?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P1344 ?w. ?w wdt:P31 wd:{q}.","Participation in the named competition; nationality is not proof of representing India.")
for key,label,q in [("arjuna","Arjuna Award","Q671622"),("dronacharya","Dronacharya Award","Q204011"),("khel-ratna","Major Dhyan Chand Khel Ratna Award","Q1860840")]:
    add("sports",key,f"Name a recipient of India's {label}.",f"?item wdt:P31 wd:Q5; wdt:P166 wd:{q}.","Recipient, not a nominee.")
add("sports","olympic-medalist","Name an Indian Olympic medalist.","?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P166 ?medal. VALUES ?medal { wd:Q15243387 wd:Q15889641 wd:Q15889643 }","Indian person with an Olympic medal claim.")
for key,label,q in [("coach","sports coach","Q41583"),("referee","sports referee or umpire","Q202648")]:
    add("sports",key,f"Name an Indian {label}.",f"?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P106/wdt:P279* wd:{q}.","Person with the indicated sports occupation.")
def typed(theme,key,label,q,scope=None,prompt=None,extra=""):
    add(theme,key,prompt or f"Name a {label} in India.",
        f"?item wdt:P31/wdt:P279* wd:{q}. {{ ?item wdt:P17 wd:Q668. }} UNION {{ ?item wdt:P495 wd:Q668. }} {extra}",
        scope or f"An explicitly typed {label} with Indian country or country of origin; source may include historical entries.")
for key,label,q in [("football-club","football club","Q476028"),("cricket-team","cricket team","Q17376093"),("stadium","sports stadium","Q483110"),("football-stadium","football stadium","Q1154710"),("league","sports league","Q623109"),("federation","sports governing body","Q2485448"),("competition","sports competition","Q13406554")]:
    typed("sports",key,label,q)
for key,label,q in [("bank","bank","Q22687"),("insurance","insurance company","Q2143354"),("airline","passenger or cargo airline","Q46970"),("telecom","telecommunications company","Q2401749"),("retail","retail chain","Q507619"),("supermarket","supermarket","Q180846"),("mall","shopping mall","Q11315"),("restaurant-chain","restaurant chain","Q18534542"),("hotel-chain","hotel chain","Q1631129"),("pharma","pharmaceutical company","Q19644607"),("software","software company","Q1058914"),("car-maker","automobile manufacturer","Q786820"),("motorcycle-maker","motorcycle manufacturer","Q15081030"),("newspaper","newspaper","Q11032"),("magazine","magazine","Q41298"),("tv-channel","television channel","Q2001305"),("radio-station","radio station","Q14350"),("university","university","Q3918"),("hospital","hospital","Q16917"),("publisher","book publisher","Q1320047"),("bookstore","bookstore","Q200764"),("food-company","food manufacturer","Q1252971"),("furniture-maker","furniture manufacturer","Q1817883"),("transport-company","transport company","Q740752"),("bus-company","bus operator","Q10438042"),("railway-company","railway company","Q249556"),("public-library","public library","Q28564"),("department-store","department store","Q216107"),("cinema-chain","cinema chain","Q20679540"),("payment-service","payment service provider","Q1956140")]:
    typed("lifestyle",key,label,q,prompt=f"Name a {label} based in India." if key not in ("university","hospital","public-library","mall") else f"Name a {label} in India.")
# Product and industry claims represent distinct economic roles; not merely
# a brand with a similar name. Query is an explicit source candidate filter.
def industry(key,label,q):
    add("lifestyle",key,f"Name an Indian company in the {label} industry.",
        f"?item wdt:P452 wd:{q}. {{ ?item wdt:P17 wd:Q668. }} UNION {{ ?item wdt:P495 wd:Q668. }}",
        f"Company with a recorded {label} industry and Indian country/origin.")
def product(key,label,q):
    add("lifestyle",key,f"Name an Indian company that makes {label}.",
        f"?item wdt:P1056 wd:{q}. {{ ?item wdt:P17 wd:Q668. }} UNION {{ ?item wdt:P495 wd:Q668. }}",
        f"Company with documented production of {label} and Indian country/origin.")
for key,label,q in [("textile","textile","Q607081"),("ecommerce","e-commerce","Q484847"),("financial","financial services","Q837171")]:industry(key,label,q)
for key,label,q in [("electronics","consumer electronics","Q581105"),("soft-drinks","soft drinks","Q147538"),("coffee","coffee","Q8486"),("dairy","dairy products","Q185217"),("biscuits","biscuits or cookies","Q13266"),("chocolate","chocolate","Q195"),("detergent","detergent","Q334637"),("toothpaste","toothpaste","Q35855"),("jewellery","jewellery","Q161439"),("bicycle","bicycles","Q11442"),("ev","electric vehicles","Q13629441"),("phones","mobile phones","Q17517")]:product(key,label,q)

# Additional everyday categories grounded in school, service and company types.
for key,label,q in [
("school","school","Q3914"),("engineering-college","engineering college","Q1663017"),("medical-college","medical college","Q494230"),("business-school","business school","Q1143635"),("law-school","law school","Q1321960"),("public-enterprise","state-owned enterprise","Q270791"),("architecture","architectural firm","Q4387609"),("construction","construction company","Q811930"),("real-estate","real estate company","Q1660104"),("travel-agency","travel agency","Q217107"),("online-marketplace","online marketplace","Q3390477"),("hotel","hotel","Q27686"),("tea-company","tea company","Q107898772"),("bakery","bakery","Q274393"),("grocery","grocery store","Q1295201"),("radio-network","radio network","Q1061197"),("cooperative","cooperative","Q4539"),("fast-food","fast food restaurant","Q1751429"),("bicycle-maker","bicycle manufacturer","Q29044175")]:typed("lifestyle",key,label,q)
for key,label,q in [("computer-hardware","computer hardware","Q3966"),("electronics-industry","electronics","Q5358497"),("beverage","beverage","Q4899370"),("consumer-goods","consumer goods","Q56573357")]:industry(key,label,q)
for key,label,q in [("stationery","stationery","Q875696"),("appliances","home appliances","Q212920"),("paint","paint","Q174219"),("cement","cement","Q45190"),("footwear","footwear","Q22676"),("cosmetics","cosmetics","Q131207"),("furniture","furniture","Q14745")]:product(key,label,q)
# Team-membership questions use an actual roster link. Scope is deliberately
# membership of a club that has competed in a league, not a season claim.
for key,label,q in [("ipl-player","IPL franchise","Q396412"),("isl-player","Indian Super League club","Q16056350"),("i-league-player","I-League club","Q64690793"),("pro-kabaddi-player","Pro Kabaddi League team","Q17069491")]:
    add("sports",key,f"Name a player who has been a member of a {label}.",
        f"?item wdt:P31 wd:Q5; wdt:P54 ?team. ?team wdt:P118 wd:{q}.",
        "Player with a recorded team membership; team has competed in the specified league, not proof of a particular season.")
add("sports","national-cricket-member","Name a player who has been a member of India's men's national cricket team.","?item wdt:P31 wd:Q5; wdt:P54 wd:Q1143793.","Explicit membership, separate from the existing general international cricketer prompt.")
# Avoid counting near-duplicate existing national-team prompt.
SPECS.pop("india-sports-national-cricket-member")
for key,label,q in [("women-hockey","woman field hockey player","Q1455"),("women-football","woman football player","Q2736"),("women-athletics","woman track and field athlete","Q542"),("women-tennis","woman tennis player","Q847")]:
    athlete(key,label,q,"?item wdt:P21 wd:Q6581072.")
for key,label,q in [("amusement-park","amusement park","Q194195"),("urban-park","public park","Q22746"),("movie-theater","cinema theatre","Q41253"),("theatre","theatre building","Q24354"),("market","marketplace","Q330284"),("news-agency","news agency","Q192283"),
                    ("sugar-mill","sugar mill","Q1820305")]:
    typed("lifestyle",key,label,q)
for key,label,q in [("steel","iron and steel","Q2285982"),("cement-industry","cement","Q1933500"),("sugar","sugar","Q227870"),("glass","glass","Q785222"),("footwear-industry","footwear","Q5915560")]:industry(key,label,q)
# Explicit sport occupations help where the sport-property link is missing.
for key,label,q in [("hockey","field hockey player","Q10843263"),("shooting","sport shooter","Q17486376"),("cycling","competitive cyclist","Q2125610"),("gymnastics","gymnast","Q16947675"),("rugby","rugby union player","Q14089670"),("fencing","fencer","Q13381863"),("taekwondo","taekwondo athlete","Q13382533"),("karate","karate athlete","Q9017214")]:
    add("sports",key+"-occupation",f"Name an Indian {label}.",f"?item wdt:P31 wd:Q5; wdt:P27 wd:Q668; wdt:P106 wd:{q}.","Indian person with explicit sport occupation.")
# Industry-backed alternatives for everyday brands and services with
# incomplete instance-of classification (country or Indian HQ evidence).
for key,label,q in [("automotive","automotive","Q190117"),("pharmaceutical","pharmaceutical","Q507443"),("food-industry","food","Q540912"),("electronics-hq","electronics","Q5358497"),("consumer-goods-hq","consumer goods","Q56573357")]:
    add("lifestyle",key,f"Name an Indian company in the {label} industry.",
        f"?item wdt:P452 wd:{q}. {{ ?item wdt:P17 wd:Q668. }} UNION {{ ?item wdt:P495 wd:Q668. }} UNION {{ ?item wdt:P159/wdt:P17 wd:Q668. }}",
        f"Company in the specified industry, with Indian country/origin or headquarters evidence.")
for key,label,q in [("telecom-hq","telecommunications company","Q2401749"),("insurance-hq","insurance company","Q2143354"),("car-maker-hq","automobile manufacturer","Q786820"),("restaurant-hq","restaurant chain","Q18534542"),("food-maker-hq","food manufacturer","Q1252971")]:
    add("lifestyle",key,f"Name a {label} based in India.",
        f"?item wdt:P31/wdt:P279* wd:{q}. {{ ?item wdt:P17 wd:Q668. }} UNION {{ ?item wdt:P495 wd:Q668. }} UNION {{ ?item wdt:P159/wdt:P17 wd:Q668. }}",
        f"Typed {label} with Indian country, origin or headquarters evidence.")
# Correct articles in generated prompt labels without altering source queries.
for key,(theme,prompt,body,scope) in list(SPECS.items()):
    if prompt.startswith(("Name a airline","Name a insurance","Name a automobile","Name a architecture","Name a architectural","Name a engineering","Name a online","Name a amusement","Name a IPL")):
        SPECS[key]=(theme,prompt.replace("Name a ","Name an ",1),body,scope)

def query_for(qid,limit):
    if qid not in SPECS or type(limit)!=int or not 1<=limit<=100:raise ValueError("Invalid recipe")
    body=SPECS[qid][2]
    return f"SELECT DISTINCT ?item ?links WHERE {{ {body} ?item wikibase:sitelinks ?links. }} ORDER BY DESC(?links) ?item LIMIT {limit}"
def collect_one(qid,limit):
    q=query_for(qid,limit);doc,h=get_json(WD,{"query":q,"format":"json"})
    ids=[]
    for row in doc["results"]["bindings"]:
        i=ENTITY_URI.fullmatch(row["item"]["value"])
        if not i:raise ValueError("Invalid entity")
        ids.append(i[1])
    if len(ids)!=len(set(ids)) or len(ids)>limit:raise ValueError("Invalid count")
    return ids,{"query":q,"response_sha256":h,"returned":len(ids)}
def collect(out,limit,keys=None):
    out.mkdir(parents=True,exist_ok=False)
    raw={};metadata={};failed={}
    with ThreadPoolExecutor(max_workers=6) as ex:
        jobs={ex.submit(collect_one,q,limit):q for q in (keys or SPECS)}
        for job in as_completed(jobs):
            q=jobs[job]
            try:raw[q],metadata[q]=job.result();print(q,len(raw[q]),flush=True)
            except Exception as e:failed[q]=str(e);print(q,"FAILED",str(e),flush=True)
    selected={q:r for q,r in raw.items() if len(r)>=20}
    ids=sorted({i for v in selected.values() for i in v});labels={};evidence=[]
    batches=[ids[i:i+50] for i in range(0,len(ids),50)]
    with ThreadPoolExecutor(max_workers=5) as ex:
        for batch,(part,h) in zip(batches,ex.map(get_labels,batches)):
            labels.update(part);evidence.append({"ids":batch,"sha256":h})
    rows=[{"question_id":q,"qid":i,"labels":labels[i]["labels"]} for q,v in sorted(selected.items()) for i in v if labels[i]["labels"].get("en")]
    files={}
    for n in range(0,len(rows),200):
        name=f"review-{n//200+1:02}.jsonl";part=rows[n:n+200]
        data="".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in part).encode()
        (out/name).write_bytes(data);files[name]={"rows":len(part),"sha256":sha(data)}
    (out/"summary.json").write_text(json.dumps({"schema":"india-final-source-v1","source":WD,"licence":"CC0","exhaustive":False,"collected_at":now(),"limit":limit,"queries":metadata,"files":files,"failed":failed,"label_batches":evidence},indent=2)+"\n",encoding="utf8")
    print("exported",len(rows),"banks",len(selected),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=50);a=p.parse_args();collect(a.out,a.limit)
