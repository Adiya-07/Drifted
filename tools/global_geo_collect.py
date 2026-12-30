"""Reproducible candidate collection from GeoNames and Natural Earth, no live writes."""
from __future__ import annotations
import argparse, csv, hashlib, io, json, re, struct, zipfile
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen
from engine.catalog import normalize

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/planning/global-geography"
GN = "https://download.geonames.org/export/dump/"
NE = "https://naturalearth.s3.amazonaws.com/10m_physical/"
FILES = {k:GN+k for k in ("countryInfo.txt","cities15000.zip","admin1CodesASCII.txt")}
NE_FILES = ("geography_regions_polys","geography_regions_points","geography_marine_polys",
            "geography_regions_elevation_points","rivers_lake_centerlines","lakes")
FILES.update({f"ne_{k}.zip":NE+f"ne_10m_{k}.zip" for k in NE_FILES})
ISO = set("AF AL DZ AD AO AG AR AM AU AT AZ BS BH BD BB BY BE BZ BJ BT BO BA BW BR BN BG BF BI CV KH CM CA CF TD CL CN CO KM CG CD CR CI HR CU CY CZ DK DJ DM DO EC EG SV GQ ER EE SZ ET FJ FI FR GA GM GE DE GH GR GD GT GN GW GY HT HN HU IS IN ID IR IQ IE IL IT JM JP JO KZ KE KI KP KR KW KG LA LV LB LS LR LY LI LT LU MG MW MY MV ML MT MH MR MU MX FM MD MC MN ME MA MZ MM NA NR NP NL NZ NI NE NG MK NO OM PK PW PS PA PG PY PE PH PL PT QA RO RU RW KN LC VC WS SM ST SA SN RS SC SL SG SK SI SB SO ZA SS ES LK SD SR SE CH SY TJ TZ TH TL TG TO TT TN TR TM TV UG UA AE GB US UY UZ VU VA VE VN YE ZM ZW".split())
LANDLOCKED = set("AF AD AM AT AZ BY BT BO BW BF BI CF TD CZ ET SZ HU KZ KG LA LS LI LU MW ML MD MN NP NE MK PY RW SM RS SK SS CH TJ TM UG UZ VA ZM ZW".split())
ISLAND = set("AG BS BH BB BN CV KM CU CY DM DO FJ GD HT IS ID IE JM JP KI MG MV MT MH MU FM NR NZ PW PG PH KN LC VC WS ST SC SG SB LK TL TO TT TV GB VU".split())
COUNTRY_NAMES = {
"BS":("Bahamas","The Bahamas"),"BO":("Bolivia",),"BN":("Brunei","Brunei Darussalam"),
"CV":("Cabo Verde","Cape Verde"),"CD":("Democratic Republic of the Congo","DR Congo","DRC","Congo-Kinshasa"),
"CG":("Republic of the Congo","Congo-Brazzaville"),"CI":("Ivory Coast","Côte d’Ivoire","Cote d'Ivoire"),
"CZ":("Czechia","Czech Republic"),"SZ":("Eswatini","Swaziland"),"GM":("Gambia","The Gambia"),
"GB":("United Kingdom","UK"),"IR":("Iran",),"KP":("North Korea","DPRK"),
"KR":("South Korea","Republic of Korea"),"LA":("Laos","Lao PDR"),"MM":("Myanmar","Burma"),
"MK":("North Macedonia",),"NL":("Netherlands","The Netherlands"),"PS":("Palestine","State of Palestine"),"RU":("Russia","Russian Federation"),
"ST":("Sao Tome and Principe","São Tomé and Príncipe"),"SY":("Syria",),"TZ":("Tanzania",),
"TL":("Timor-Leste","East Timor"),"TR":("Turkey","Türkiye"),"AE":("United Arab Emirates","UAE"),
"US":("United States","USA","United States of America","US"),"VA":("Vatican City","Holy See"),
"VE":("Venezuela",),"VN":("Vietnam","Viet Nam"),"FM":("Micronesia","Federated States of Micronesia"),
}
DOLLARS = set("USD AUD NZD XCD BBD BSD BZD CAD FJD GYD JMD LRD NAD SGD SBD SRD TTD".split())
STATE_CODES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
# Natural Earth map classes are not a complete taxonomy. Exclude generic or
# mixed classes unless names identify the relevant feature unambiguously.
PHYSICAL = {
"rivers":("a river",(("rivers_lake_centerlines",("river","river (intermittent)")),),"river"),
"lakes":("a natural lake",(("lakes",("lake","alkaline lake")),),"lake"),
"mountains":("a mountain peak",(("geography_regions_elevation_points",("mountain",)),),"mount"),
"ranges":("a mountain range",(("geography_regions_polys",("range/mtn",)),),"range"),
"deserts":("a desert",(("geography_regions_polys",("desert",)),),"desert"),
"islands":("an island",(("geography_regions_polys",("island",)),("geography_regions_points",("island",))),"island"),
"archipelagos":("an island group or archipelago",(("geography_regions_polys",("island group",)),("geography_regions_points",("island group",))),""),
"seas":("a sea",(("geography_marine_polys",("sea",)),),"sea"),
"gulfs":("a gulf",(("geography_marine_polys",("gulf",)),),"gulf"),
"bays":("a bay",(("geography_marine_polys",("bay",)),),"bay"),
"straits":("a strait",(("geography_marine_polys",("strait",)),),"strait"),
"capes":("a cape or headland",(("geography_regions_points",("cape",)),("geography_regions_polys",("pen/cape",))),"cape"),
"plateaus":("a plateau or named highland",(("geography_regions_polys",("plateau",)),),"plateau"),
"plains":("a plain or lowland",(("geography_regions_polys",("plain","lowland")),),"plain"),
"peninsulas":("a peninsula",(("geography_regions_polys",("pen/cape","peninsula")),),"peninsula"),
"channels":("a natural sea channel or sound",(("geography_marine_polys",("channel","sound")),),""),
"reservoirs":("a named reservoir",(("lakes",("reservoir",)),),"reservoir"),
"coasts":("a named coastal region",(("geography_regions_polys",("coast",)),),"coast"),
}
def sha(blob): return hashlib.sha256(blob).hexdigest()
def txt(v): return " ".join(str(v or "").split())
def dbf(path):
    with zipfile.ZipFile(path) as z: raw=z.read(next(n for n in z.namelist() if n.endswith(".dbf")))
    n,header,length=struct.unpack_from("<IHH",raw,4)
    fields=[]; p=32; offset=1
    while raw[p]!=13:
        name=raw[p:p+11].split(b"\0")[0].decode("ascii").lower(); size=raw[p+16]
        fields.append((name,offset,offset+size)); offset+=size;p+=32
    if offset!=length or header+n*length>len(raw):raise ValueError("Malformed DBF")
    for i in range(n):
        row=raw[header+i*length:header+(i+1)*length]
        if row[:1]==b"*":continue
        yield {k:row[a:b].strip(b" \0").decode("utf8",errors="replace") for k,a,b in fields}
def get_files(cache):
    cache.mkdir(parents=True,exist_ok=True)
    for name,url in FILES.items():
        p=cache/name
        if not p.exists():
            with urlopen(Request(url,headers={"User-Agent":"Drifted/0.1 (github.com/Adiya-07/Drifted)"}),timeout=45) as r:
                b=r.read(20_000_001)
            if len(b)>20_000_000:raise ValueError("Source byte cap")
            p.write_bytes(b)
    return {k:{"url":url,"sha256":sha((cache/k).read_bytes()),"license":"CC-BY-4.0" if url.startswith(GN) else "public-domain"} for k,url in FILES.items()}
def row(key,name,aliases,source,record):
    return [key,txt(name),sorted({txt(v) for v in aliases if txt(v) and normalize(txt(v))!=normalize(txt(name))}),source,str(record)]
def gn_url(ref):return "https://www.geonames.org/"+str(ref)
def build(cache):
    metadata=get_files(cache)
    countries={}
    for line in (cache/"countryInfo.txt").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):continue
        r=line.split("\t")
        if r[0] not in ISO:continue
        names=COUNTRY_NAMES.get(r[0],(r[4],))
        countries[r[0]]=(r,row(r[0],names[0],names[1:]+(r[4],),gn_url(r[16]),r[16]))
    if set(countries)!=ISO or len(ISO)!=195:raise ValueError(f"Country inventory mismatch: {len(countries)} {ISO-set(countries)}")
    allq={}
    def add(key,prompt,scope,records):
        allq[key]={"prompt":prompt,"scope":scope,"rows":records}
    def country(key,prompt,predicate,scope="195 UN members and two observer states; conventional English country names."):
        add(key,prompt,scope,[a for code,(r,a) in countries.items() if predicate(code,r,a)])
    country("south-america","Name a country in South America.",lambda c,r,a:r[8]=="SA")
    country("oceania","Name a country in Oceania.",lambda c,r,a:c in set("AU FJ FM KI MH NR NZ PG PW SB TO TV VU WS".split()))
    capitals={}
    for code,(r,a) in countries.items():
        if r[5]:
            capitals[code]=row(code,r[5],(),gn_url(r[16]),r[16])
    # Additional spelling variants; no unverified aliases.
    for code,forms in {"GB":["London"],"UA":["Kiev"],"CZ":["Prague","Praha"],"CN":["Peking"],
                       "KR":["Seoul"],"MM":["Nay Pyi Taw","Naypyidaw"],"MN":["Ulan Bator"],
                       "LK":["Sri Jayawardenepura Kotte"]}.items():
        if code in capitals and code!="LK":capitals[code]=row(code,capitals[code][1],forms,capitals[code][3],capitals[code][4])
    # Correct the source's Colombo record and explicitly retain other genuine
    # national capitals where official evidence establishes their status.
    capitals["LK"]=row("LK-kotte","Sri Jayawardenepura Kotte",["Sri Jayewardenepura Kotte","Sri Jayawardhanapura Kotte","Kotte"],"https://www.mfa.gov.lk/national-profile-and-geography","LK")
    official=[row("ZA-cape-town","Cape Town",[],"https://www.gov.za/south-africa-glance","ZA"),
              row("ZA-bloemfontein","Bloemfontein",[],"https://www.gov.za/south-africa-glance","ZA")]
    add("capitals","Name a national capital city.","National capitals from GeoNames for the 195-state roster, plus separately evidenced administrative, legislative and judicial capitals; other multiple-capital cases require review.",list(capitals.values())+official)
    country("landlocked","Name a landlocked country.",lambda c,r,a:c in LANDLOCKED)
    country("island-countries","Name an island country.",lambda c,r,a:c in ISLAND,"195-state roster; countries entirely on islands, including shared-island states; continental Australia excluded.")
    country("four-neighbours","Name a country with at least four land neighbours.",lambda c,r,a:len(set(r[17].split(","))&ISO)>=4,"Land neighbours listed in the GeoNames country export; disputed/overseas borders require review.")
    country("one-neighbour","Name a country with exactly one land neighbour.",lambda c,r,a:len(set(r[17].split(","))&ISO)==1,"Land neighbours listed in the GeoNames country export; disputed/overseas borders require review.")
    country("dollar-countries","Name a country whose listed primary currency is called a dollar.",lambda c,r,a:r[10] in DOLLARS,"Primary currency code in this GeoNames snapshot; not every currency accepted in shops.")
    country("euro-countries","Name a country that uses the euro as its listed primary currency.",lambda c,r,a:r[10]=="EUR","Primary currency code in this GeoNames snapshot; includes non-EU users.")
    country("land-names","Name a country whose common English name contains 'land'.",lambda c,r,a:"land" in a[1].casefold(),"Conventional English names of the 195-state roster; accepted aliases must also meet the letter rule during review.")
    country("s-names","Name a country whose common English name starts with S.",lambda c,r,a:a[1].lower().startswith("s"),"Conventional English names of the 195-state roster; accepted aliases must also meet the letter rule during review.")
    country("ia-names","Name a country whose common English name ends in 'ia'.",lambda c,r,a:a[1].lower().endswith("ia"),"Conventional English names of the 195-state roster; accepted aliases must also meet the letter rule during review.")
    add("us-states","Name a state of the United States.","The 50 states, excluding Washington DC and territories.",
        [row(code[3:],name,(),gn_url(gid),gid) for code,name,ascii_name,gid in csv.reader((cache/"admin1CodesASCII.txt").open(encoding="utf8"),delimiter="\t") if code.startswith("US.") and code[3:] in STATE_CODES])
    cities=defaultdict(list)
    with zipfile.ZipFile(cache/"cities15000.zip") as z:
        with z.open("cities15000.txt") as f:
            for line in io.TextIOWrapper(f,encoding="utf8"):
                r=line.rstrip("\r\n").split("\t")
                if len(r)==19 and r[6]=="P" and r[8] in ("US","GB","CA","AU","JP") and r[7] not in ("PPLX","PPLH","PPLQ","PPLW"):
                    cities[r[8]].append(row(r[0],r[1],[r[2]],gn_url(r[0]),r[0]))
    for code,label in (("US","the United States"),("GB","the United Kingdom"),("CA","Canada"),("AU","Australia"),("JP","Japan")):
        add("cities-"+code.lower(),f"Name a city or town in {label}.",
            "Named populated places from GeoNames cities15000 (population over 15,000 or capital seats); starter coverage, not an exhaustive city register.",cities[code])
    db={k:list(dbf(cache/f"ne_{k}.zip")) for k in NE_FILES}
    # Prevent clear errors in broad cartographic categories: mixed range/mountain
    # classes need range-like name; peninsula/cape classes need a matching name;
    # desert class includes salt flats, not necessarily deserts.
    for key,(label,parts,kind) in PHYSICAL.items():
        records=[]
        for file,classes in parts:
            source=FILES[f"ne_{file}.zip"]
            for r in db[file]:
                if r["featurecla"].casefold() not in classes:continue
                original=txt(r.get("name")); english=txt(r.get("name_en"))
                if english in ("-99","None","null"):english=""
                if not original or original=="-99" or "�" in original+english:continue
                name=english or original; merged=(original+" "+english).casefold()
                if key=="capes" and r["featurecla"].casefold()=="pen/cape" and not re.search(r"\bcape\b|\bcap\b|\bcabo\b|\bheadland\b",merged):continue
                if key=="peninsulas" and r["featurecla"].casefold()=="pen/cape" and not re.search(r"peninsula|península|pen\.",merged):continue
                if key=="ranges" and not re.search(r"\brange\b|mountains|\bmts\.|cordillera|\bsierra\b|\balps\b|\bandes\b|\bhimalay|\bpyrenees\b",merged):continue
                if key=="deserts" and re.search(r"\bpan(s)?\b|\bsalar\b|salt flat",merged):continue
                variants=[original]
                # Keep one whole alternate name only; splitting composite labels
                # could turn fragments into accepted answers.
                alt=txt(r.get("name_alt") or r.get("namealt"))
                if alt and not re.search(r"[,;/|]",alt):variants.append(alt)
                if kind:
                    for v in [name]+variants.copy():
                        # Only remove explicit class words; never accept an empty/generic stem.
                        stem=re.sub(rf"^(?:{re.escape(kind)}|mt\.)\s+|\s+{re.escape(kind)}$", "",v,flags=re.I).strip()
                        if len(normalize(stem))>=3 and stem!=v:variants.append(stem)
                ref=r.get("wikidataid") or r.get("ne_id")
                if not ref:continue
                records.append(row(ref,name,variants,source,ref))
        add(key,f"Name {label}.","Named examples from Natural Earth's 1:10m geographic map; class-filtered starter coverage. Other real feature names may require review.",records)
    # Explicit repair ledger for the first editorial probe. Do not treat the
    # repaired inputs as independent holdout accuracy.
    for rec in allq["cities-ca"]["rows"]:
        if normalize(rec[1])==normalize("Québec"):
            rec[2]=sorted(set(rec[2])|{"Quebec City","Québec City"})
    for rec in allq["archipelagos"]["rows"]:
        if normalize(rec[1])==normalize("Maldive Islands"):
            rec[2]=sorted(set(rec[2])|{"Maldives"})
    # Natural Earth labels Iberia as a plateau in this cartographic layer;
    # the named object itself is the peninsula (Q12837), so fix membership.
    allq["plateaus"]["rows"]=[r for r in allq["plateaus"]["rows"] if r[0]!="Q12837"]
    allq["peninsulas"]["rows"].append(row("Q12837","Iberian Peninsula",["Iberia"],"https://www.wikidata.org/wiki/Q12837","Q12837"))
    allq["straits"]["rows"].append(row("Q11769","Bering Strait",[],"https://www.wikidata.org/wiki/Q11769","Q11769"))
    allq["plateaus"]["rows"].append(row("Q319288","Ethiopian Highlands",["Ethiopian Plateau"],"https://www.wikidata.org/wiki/Q319288","Q319288"))
    allq["coasts"]["rows"].append(row("Q212214","Amalfi Coast",["Costiera Amalfitana"],"https://whc.unesco.org/en/list/830/","Q212214"))
    allq["reservoirs"]["rows"].append(row("three-gorges-reservoir","Three Gorges Reservoir",[],"https://en.hubei.gov.cn/news/newslist/202111/t20211101_3838507.shtml","Three Gorges Reservoir"))
    # Second, separately authored probe; explicit corrections become known
    # regression cases, never a new held-out accuracy claim.
    for rec in allq["lakes"]["rows"]:
        if rec[0]=="Q35342":rec[2]=sorted(set(rec[2])|{"Lake Titicaca"})
    allq["lakes"]["rows"]=[r for r in allq["lakes"]["rows"] if r[0]!="Q2000567"]
    for rec in allq["coasts"]["rows"]:
        if rec[0]=="Q528042":rec[2]=sorted(set(rec[2])|{"Dalmatian Coast"})
    for key,qid,name,variants in [
        ("straits","Q79883","Strait of Hormuz",["Hormuz Strait"]),
        ("plateaus","Q1046643","Anatolian Plateau",[]),
        ("plains","Q185032","Pannonian Basin",["Pannonian Plain"]),
        ("peninsulas","Q36755","Sinai Peninsula",["Sinai"]),
        ("channels","Q209113","North Channel",[]),
    ]:
        allq[key]["rows"].append(row(qid,name,variants,"https://www.wikidata.org/wiki/"+qid,qid))
    allq["coasts"]["rows"].append(row("sunshine-coast-au","Sunshine Coast",[],"https://www.studyqueensland.qld.gov.au/why-queensland/destinations/sunshine-coast","Sunshine Coast"))
    if len(allq)!=36:raise ValueError(f"Unexpected draft count {len(allq)}")
    return allq,metadata

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();qs,meta=build(a.cache)
    a.out.mkdir(parents=True,exist_ok=False)
    files={}
    for key,q in qs.items():
        # Same source table may repeat river segments or polygons. Preserve
        # records for source review; consolidation is performed by the preview.
        for i in range(0,len(q["rows"]),300):
            chunk=dict(q,rows=q["rows"][i:i+300])
            data=(json.dumps(chunk,ensure_ascii=False,separators=(",",":"))+"\n").encode()
            filename=f"{key}-{i//300+1:02d}.json";(a.out/filename).write_bytes(data)
            files[filename]={"sha256":sha(data),"rows":len(chunk["rows"]),"question":key}
    (a.out/"manifest.json").write_text(json.dumps({"schema":"global-geography-candidates-v1","sources":meta,"files":files,"date":"2026-12-29","activation":False,"exhaustive":False},indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:len(v["rows"]) for k,v in qs.items()},indent=2))
if __name__=="__main__":main()
