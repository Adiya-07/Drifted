"""Build versioned Explore-only candidate banks from pinned, independent source snapshots.
All derived records are factual labels or WordNet synset members, not copied game questions.
Run with the raw inputs downloaded separately. See docs/global-content.md.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from engine.catalog import normalize
from tools.wordnet_global import WN

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data/global-content"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def clean(text):
    value = " ".join(text.replace("_", " ").split())
    return value if 1 <= len(value) <= 120 and normalize(value) else ""

def build(folder, dest=DEST):
    sources = {
        "phase12-wordnet": {"url":"https://wordnet.princeton.edu/download/current-version", "licence":"Princeton WordNet License", "attribution":"WordNet 3.0, Princeton University. See docs/licenses/princeton-wordnet-3.0.txt.", "sha256":digest(folder/"wordnet.zip")},
        "phase12-geonames": {"url":"https://download.geonames.org/export/dump/cities15000.zip", "licence":"CC-BY-4.0", "attribution":"GeoNames, https://www.geonames.org/; filtered and normalized by Drifted.", "sha256":digest(folder/"cities15000.zip")},
        "phase12-gutenberg": {"url":"https://www.gutenberg.org/ebooks/offline_catalogs.html", "licence":"Public-domain contributed metadata / factual bibliographic fields only", "attribution":"Project Gutenberg offline CSV catalog. No ebook content, illustrations or excerpts included.", "sha256":digest(folder/"pg_catalog.csv")},
        "phase12-wikidata": {"url":"https://query.wikidata.org/sparql", "licence":"CC0-1.0", "attribution":"Wikidata contributors. Direct property assertions; query and entity IDs retained."},
    }
    questions = defaultdict(list)

    def add(theme, key, prompt, source, rule, rows, *, single_word=False, shared=False):
        # A normalized label shared by distinct records is ambiguous as an
        # entity; in title/name trivia accept the text once, retaining evidence
        # for one source record. Never assign an alias to a second identity.
        by_key={}
        for ident, name, aliases, signal in rows:
            name=clean(name)
            if not name: continue
            label = normalize(name)
            existing=by_key.get(label)
            record=[str(ident),name,sorted(set(filter(None,map(clean,aliases)))),signal]
            if existing is None or str(ident)<existing[0]:
                by_key[label]=record
        owners=defaultdict(set)
        for label,row in by_key.items():
            for alias in row[2]:
                owners[normalize(alias)].add(label)
        for label,row in by_key.items():
            row[2]=[a for a in row[2] if normalize(a)!=label and normalize(a) not in by_key and owners[normalize(a)]=={label}]
        rows=sorted(by_key.values(),key=lambda a:(normalize(a[1]),a[0]))
        if len(rows)<12: return
        q={"id":f"global12-{theme}-{key}", "prompt":prompt, "category":theme, "source":source,
           "rule":rule,"rows":rows,"scope":"shared" if shared else "global"}
        if single_word:q["single_word"]=True
        questions[theme].append(q)

    wn=WN(folder/"wordnet.zip")
    def familiarity(word, ids):
        return [sum(wn.tags[word.lower(),i] for i in ids),len(ids)]
    def suitable(ident):
        return not re.search(r"\b(offensive|derogatory|vulgar|disparaging|ethnic slur)\b",wn.nodes[ident][1],re.I)
    for line in (ROOT/"tools/global_content_roots.txt").read_text().splitlines():
        if not line.strip():continue
        theme,key,root,prompt=map(str.strip,line.split("|"))
        rows=[]
        for ident in wn.descendants(root):
            if not suitable(ident):continue
            members=wn.nodes[ident][0]
            # Prefer attested common names to Latin synonyms; use source order for ties.
            terms=[w for w in members if clean(w) and not w.startswith("-") and len(w)>1]
            if not terms:continue
            canonical=max(terms,key=lambda w:wn.tags[w.lower(),ident])
            tag=max(wn.tags[w.lower(),ident] for w in terms)
            senses=max(len(wn.index.get((w.lower(),"n"),[])) for w in terms)
            rows.append((ident,canonical,terms,[tag,senses]))
        add(theme,key,prompt,"phase12-wordnet",{"kind":"wordnet-descendant","root":root,"synset":wn.root(root)},rows,shared=theme in {"nature","science"})

    # The dictionary membership, not fuzzy matches or generated variants,
    # determines which spellings satisfy each explicit letter constraint.
    vocab=defaultdict(set)
    for (word,pos), ids in wn.index.items():
        if re.fullmatch(r"[a-z]{3,30}",word) and any(word in wn.nodes[i][0] and suitable(i) for i in ids):
            vocab[word].add(pos)
    def lexical(key,prompt,predicate, pos=None):
        rows=[]
        for word,parts in vocab.items():
            if (pos is None or pos in parts) and predicate(word):
                ids=[i for p in parts for i in wn.index[word,p]]
                rows.append(("word:"+word,word,[],familiarity(word,ids)))
        add("language",key,prompt,"phase12-wordnet",{"kind":"wordnet-lexical","constraint":key},rows,single_word=True)
    # 48 different language exercises, supplementing the semantic prompts.
    for prefix in ("un","re","pre","inter","mis","over","under","anti","trans","sub"):
        lexical("prefix-"+prefix,f"Name an English word beginning with '{prefix}'.",lambda w,p=prefix:w.startswith(p) and len(w)>len(p)+1)
    for suffix in ("tion","ment","ness","able","less","ful","ous","ity","ize","ism"):
        lexical("suffix-"+suffix,f"Name an English word ending in '{suffix}'.",lambda w,s=suffix:w.endswith(s) and len(w)>len(s)+1)
    for pair in ("oo","ee","ll","ss","tt","rr","nn","mm"):
        lexical("double-"+pair,f"Name an English word containing '{pair}'.",lambda w,p=pair:p in w)
    for letters in ("q","x","z","j"):
        lexical("letter-"+letters,f"Name an English word containing the letter {letters.upper()}.",lambda w,l=letters:l in w)
    for vowel in "aeiou":
        lexical("only-vowel-"+vowel,f"Name an English word containing {vowel.upper()} and no other A, E, I, O or U.",lambda w,v=vowel:set(w)&set("aeiou")=={v})
    for n in (4,5,7,9):
        lexical("length-"+str(n),f"Name an English word with exactly {n} letters.",lambda w,n=n:len(w)==n)
    lexical("no-repeat","Name an English word of at least six letters with no repeated letters.",lambda w:len(w)>=6 and len(set(w))==len(w))
    lexical("palindrome","Name an English word that reads the same forwards and backwards.",lambda w:w==w[::-1])
    lexical("adjective","Name an English adjective with at least eight letters.",lambda w:len(w)>=8,"a")
    lexical("verb","Name an English verb of exactly five letters.",lambda w:len(w)==5,"v")
    lexical("adverb","Name an English adverb ending in 'ly'.",lambda w:w.endswith("ly"),"r")
    lexical("noun","Name an English noun that ends in 'er' and has six letters.",lambda w:w.endswith("er") and len(w)==6,"n")
    lexical("start-end","Name an English word starting and ending with the same letter, with at least five letters.",lambda w:len(w)>=5 and w[0]==w[-1])
    lexical("all-vowels","Name an English word containing all five vowels A, E, I, O and U.",lambda w:set("aeiou")<=set(w))
    lexical("three-vowels","Name an English word containing exactly three different vowels among A, E, I, O and U.",lambda w:len(set(w)&set("aeiou"))==3)
    lexical("no-vowels","Name an English word containing none of A, E, I, O or U.",lambda w:not set(w)&set("aeiou"))

    # Additional country-city scopes, plus independent latitude/elevation
    # constraints. Population is a proxy, not player answer frequency.
    with ZipFile(folder/"cities15000.zip") as z:
        cities=[l.split("\t") for l in z.read("cities15000.txt").decode().splitlines()]
    def city_bank(key,prompt,predicate):
        rows=[]
        for a in cities:
            if a[6]!="P" or a[7] not in {"PPL","PPLA","PPLA2","PPLA3","PPLA4","PPLC"} or not predicate(a):continue
            rows.append((a[0],a[1],[a[2]],int(a[14] or 0)))
        add("geography",key,prompt,"phase12-geonames",{"kind":"geonames-city","filter":key},rows)
    for code,name in (("BR","Brazil"),("DE","Germany"),("FR","France"),("IT","Italy"),("CN","China"),("MX","Mexico"),("ES","Spain"),("ZA","South Africa"),("ID","Indonesia"),("AR","Argentina")):
        city_bank("cities-"+code.lower(),f"Name a city or town in {name}.",lambda r,c=code:r[8]==c)
    city_bank("southern-capitals","Name a national capital in the Southern Hemisphere.",lambda r:r[7]=="PPLC" and float(r[4])<0)
    city_bank("northern-capitals","Name a national capital above 45° north latitude.",lambda r:r[7]=="PPLC" and float(r[4])>45)
    city_bank("equatorial-cities","Name a city within five degrees of the equator.",lambda r:abs(float(r[4]))<=5)
    city_bank("high-altitude-cities","Name a city with a listed elevation of at least 1,500 metres.",lambda r:r[15] and int(r[15])>=1500)

    # Project Gutenberg catalog subjects/bookshelves are exact source categories.
    # Ask for works in the catalog, not every book ever written.
    with (folder/"pg_catalog.csv").open(encoding="utf-8-sig",newline="") as f:
        books=[r for r in csv.DictReader(f) if r["Type"]=="Text" and r["Title"] and r["Authors"]]
    subjects = [
        "Science fiction","Fantasy fiction","Detective and mystery stories","Historical fiction","Adventure stories","Love stories",
        "Western stories","Fairy tales","Humorous stories","Sea stories","Psychological fiction","War stories","Domestic fiction",
        "Short stories","Poetry","Comedy plays","Tragedies","Bildungsromans","Gothic fiction","Ghost stories",
        "Spy stories","Animal stories","Mystery fiction","Animals -- Juvenile fiction","Friendship -- Juvenile fiction",
        "Human-alien encounters -- Fiction","Time travel -- Fiction","Robinsonades","Robots -- Fiction","Pirates -- Fiction",
        "Vampires -- Fiction","Witches -- Fiction","Dragons -- Fiction","Arthurian romances","School stories","Christmas stories",
        "Sports stories","Baseball stories","Mystery and detective stories","Fables","Allegories","Satire","Epic poetry","Ballads",
        "Sonnets","Essays","Diaries","Letters","Travel","Biography",
    ]
    for subject in subjects:
        key=re.sub(r"[^a-z0-9]+","-",subject.lower()).strip("-")
        rows=[(r["Text#"],r["Title"],[],None) for r in books if subject in [x.strip() for x in r["Subjects"].split(";")]]
        add("literature","subject-"+key,f"Name a work catalogued under '{subject}' in Project Gutenberg.","phase12-gutenberg",{"kind":"gutenberg-subject","subject":subject},rows)
    for shelf in ("Category: British Literature","Category: American Literature","Category: French Literature","Category: German Literature","Category: Russian Literature","Category: Historical Novels","Category: Plays/Films/Dramas","Category: Mythology, Legends & Folklore","Category: Children & Young Adult Reading","Category: Classics of Literature","Category: Travel Writing","Category: Biographies","Category: Novels","Category: Essays, Letters & Speeches"):
        key=re.sub(r"[^a-z0-9]+","-",shelf.removeprefix("Category: ").lower()).strip("-")
        rows=[(r["Text#"],r["Title"],[],None) for r in books if shelf in [x.strip() for x in r["Bookshelves"].split(";")]]
        add("literature","shelf-"+key,f"Name a work on Project Gutenberg's {shelf.removeprefix('Category: ')} bookshelf.","phase12-gutenberg",{"kind":"gutenberg-shelf","shelf":shelf},rows)
    # Accepted Wikidata scopes explicitly enumerated in a reviewed allowlist.
    # Each downloaded root label must exactly equal the recorded reviewed label.
    allowlist=ROOT/"tools/global_content_wikidata.tsv"
    if allowlist.exists():
        for line in allowlist.read_text().splitlines():
            if not line or line.startswith("#"):continue
            filename,expected,prompt=line.split("\t")
            path=folder/"simple"/(filename+".json")
            data=json.loads(path.read_text())
            if data["root_labels"]!=[expected]:
                raise ValueError(f"Root label mismatch: {filename}")
            theme=data["theme"].split("-")[0]
            merged={qid:(qid,name,[],None) for qid,name in data["rows"]}
            popular_path=folder/"popular"/path.name
            extra={}
            if popular_path.exists():
                popular=json.loads(popular_path.read_text())
                if popular["root"]!=data["root"]:
                    raise ValueError("Popularity source root differs")
                for qid,name,links in popular["rows"]:
                    merged[qid]=(qid,name,[],links)
                extra={"popular_query":popular["query"],"popular_sha256":digest(popular_path),"popular_returned":len(popular["rows"])}
            rows=list(merged.values())
            rule={"kind":"wikidata-direct", "root":data["root"], "root_label":expected, "query":data["query"], "sha256":digest(path), "returned":len(data["rows"]),**extra}
            add(theme,filename,prompt,"phase12-wikidata",rule,rows)
    # One broad game-title bank from the independently proven game memberships,
    # not a second blind query. Platform roots themselves form a separate
    # question about consoles/systems, not titles.
    game_banks=questions["gaming"][:]
    if game_banks:
        gaming_rows={}
        platforms=[]
        for bank in game_banks:
            for row in bank["rows"]:
                previous=gaming_rows.get(row[0])
                if previous is None or (row[3] or -1)>(previous[3] or -1):
                    gaming_rows[row[0]]=row
            if bank["id"].startswith("global12-gaming-gaming-platform-"):
                platforms.append((bank["rule"]["root"],bank["rule"]["root_label"],[],None))
        add("gaming","all-video-games","Name a video game.","phase12-wikidata",
            {"kind":"wikidata-union", "members":[q["id"] for q in game_banks]},gaming_rows.values())
        add("gaming","platforms","Name a platform or console that video games have been released on.","phase12-wikidata",
            {"kind":"wikidata-platform-roots", "members":[q["id"] for q in game_banks if "-gaming-platform-" in q["id"]]},platforms)
    dest.mkdir(parents=True,exist_ok=True)
    for path in dest.glob("*.gzpart"):path.unlink()
    for path in dest.glob("*.json.gz"):path.unlink()
    manifest={"schema":"global-content-v1","sources":sources,"packs":{}}
    for theme,qs in sorted(questions.items()):
        # Interleave different source scopes, prioritizing broader conceptual
        # questions over long sequences of similar country/platform prompts.
        qs.sort(key=lambda q: (q["rule"]["kind"]=="wikidata-direct" and theme=="culture",q["id"]))
        raw=gzip.compress(json.dumps(qs,ensure_ascii=False,separators=(",",":")).encode(),mtime=0)
        parts=[]
        for n,start in enumerate(range(0,len(raw),240_000),1):
            path=dest/f"{theme}-{n:02}.gzpart"
            path.write_bytes(raw[start:start+240_000])
            parts.append(path.name)
        manifest["packs"][theme]={"parts":parts,"sha256":hashlib.sha256(raw).hexdigest(),"questions":len(qs),"answers":sum(len(q["rows"]) for q in qs)}
    (dest/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(json.dumps({k:[v["questions"],v["answers"]] for k,v in manifest["packs"].items()},indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--out",type=Path,default=DEST)
    a=p.parse_args()
    build(a.folder,a.out)
