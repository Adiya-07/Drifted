// A personal, browser-local field journal. Unlocks are cosmetic only;
// server receipts still decide every point and rarity tier.
import {summary,receiptView,metres} from "./result.mjs";
export const JOURNAL_KEY="drifted-journal-v1";
export const GROUPS=[
  {id:"depth",name:"Into the deep"},
  {id:"rarity",name:"Exceptional encounters"},
  {id:"skill",name:"Mastery"}
];
const specimen=(id,name,group,goal,color,description,metric,target)=>Object.freeze({
  id,name,group,goal,color,description,metric,target,
  eligible:stats=>stats[metric]>=(target??Math.max(7,stats.count))&&(metric!=="accepted"||stats.complete)
});
export const SPECIMENS=Object.freeze([
  specimen("moon-jelly","Moon jelly","depth","Reach 100 m in a dive",[164,226,245],"A drifting, translucent bell.","depth",100),
  specimen("manta","Manta ray","depth","Reach 500 m in a dive",[103,217,198],"Sweeping wings and a graceful silhouette.","depth",500),
  specimen("lanternfish","Lanternfish","depth","Reach 1,000 m in a dive",[92,178,255],"A small fish dotted with points of light.","depth",1000),
  specimen("vampire-squid","Vampire squid","depth","Reach 2,500 m in a dive",[245,112,152],"A dark cloak of webbed arms.","depth",2500),
  specimen("dumbo","Dumbo octopus","depth","Reach 4,000 m in a dive",[179,147,255],"Rounded fins and delicate curling arms.","depth",4000),
  specimen("sea-pig","Sea pig","depth","Reach 6,000 m in a dive",[240,191,161],"A soft, curious silhouette from the deepest dark.","depth",6000),
  specimen("comb-jelly","Comb jelly","rarity","Find an Uncommon or better answer",[72,233,240],"Iridescent rows of shimmering light.","uncommon",1),
  specimen("anglerfish","Anglerfish","rarity","Find a Rare or Trench answer",[248,98,215],"A solitary shape beneath a glowing lure.","rare",1),
  specimen("siphonophore","Siphonophore","rarity","Find a Trench answer",[255,218,104],"A chain of luminous, delicate forms.","trench",1),
  specimen("gulper-eel","Gulper eel","rarity","Find 2 Rare or Trench answers in one dive",[219,130,255],"An extraordinary mouth and trailing tail.","rare",2),
  specimen("glass-sponge","Glass sponge","skill","Find 3 Uncommon or better answers in one dive",[124,240,203],"A lattice-like form, suspended in the dark.","uncommon",3),
  specimen("nautilus","Nautilus","skill","Answer every prompt in a dive of at least 7 prompts",[241,192,124],"A quietly spiralling, chambered shell.","accepted",null)
]);
const BY_ID=new Map(SPECIMENS.map(s=>[s.id,s]));
const validDate=d=>typeof d==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(d);
export function encounterStats(card){
  const s=summary(card),views=card.results.map(receiptView);
  // Starter and historical unranked answers are never treated as rare.
  const tiers=views.filter(v=>v.basis==="estimate"||v.basis==="blended"||v.basis==="rarity");
  return {...s,complete:card.status==="completed"&&card.results.length===s.count,
    uncommon:tiers.filter(v=>["lantern","bloom","crown"].includes(v.emblem)).length,
    rare:tiers.filter(v=>["bloom","crown"].includes(v.emblem)).length,
    trench:tiers.filter(v=>v.emblem==="crown").length};
}
export function eligibleSpecimens(card){
  const stats=encounterStats(card);
  return SPECIMENS.filter(s=>s.eligible(stats));
}
// Each challenge resets every dive. Only unlocked species persist.
export function nextGoal(entries,card){
  const stats=encounterStats(card);
  const goals=SPECIMENS.filter(s=>!entries[s.id]).map(species=>{
    const {metric,target}=species;
    const limit=target??Math.max(7,stats.count);
    const current=stats[metric];
    const feasible=metric==="depth"?!stats.unranked&&limit<=metres(stats.maximum):limit<=stats.count;
    return {species,current,limit,feasible};
  });
  // Pick the closest achievable goal, breaking ties in journal order.
  return goals.filter(g=>g.feasible).reduce((best,g)=>
    !best||g.current/g.limit>best.current/best.limit?g:best,null)??goals[0]??null;
}
export function parseJournal(raw){
  const entries={};
  try{
    const parsed=JSON.parse(raw);
    if(parsed?.version!==1||!parsed.entries||typeof parsed.entries!=="object")return entries;
    for(const [id,entry] of Object.entries(parsed.entries)){
      if(!BY_ID.has(id)||!entry||!["daily","practice","archive"].includes(entry.mode)||!validDate(entry.date)||
          !Number.isInteger(entry.depth)||entry.depth<0||entry.depth>10000)continue;
      entries[id]={date:entry.date,mode:entry.mode,depth:entry.depth};
    }
  }catch{/* An invalid or unavailable save starts with an empty journal. */}
  return entries;
}
export function createJournal(storage){
  let entries={},persistent=true;
  function read(){
    try{entries={...entries,...parseJournal(storage.getItem(JOURNAL_KEY))}}
    catch{persistent=false}
    return {...entries};
  }
  function record(card,{practice=false}={}){
    read();
    const stats=encounterStats(card);
    const fresh=SPECIMENS.filter(s=>s.eligible(stats)&&!Object.prototype.hasOwnProperty.call(entries,s.id));
    if(fresh.length){
      const date=validDate(card.date)?card.date:new Date().toISOString().slice(0,10);
      for(const s of fresh)entries[s.id]={date,mode:card.archive_source?"archive":practice?"practice":"daily",depth:stats.depth};
      try{
        storage.setItem(JOURNAL_KEY,JSON.stringify({version:1,entries}));
        persistent=true;
      }catch{persistent=false}
    }
    return {fresh,entries:{...entries},persistent};
  }
  return {read,record,isPersistent:()=>persistent};
}
