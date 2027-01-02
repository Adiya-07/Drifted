import {test} from "node:test";
import assert from "node:assert/strict";
import {nextGoal,createJournal,eligibleSpecimens,encounterStats,parseJournal,SPECIMENS,JOURNAL_KEY} from "../frontend/journal.mjs";
import {TIERS} from "../frontend/result.mjs";
import {paintSpecimen} from "../frontend/specimens.mjs";
const date="2026-12-24";
function receipt(tier,position){
  if(tier==="pass"||tier==="timeout")return {position,outcome:tier==="pass"?"passed":"timed_out",game_points:0,points_basis:"none"};
  const game_points=tier==="starter"?10:TIERS[tier].points;
  return {position,outcome:"accepted",answer:{name:"Verified answer"},rarity:{tier_id:"unranked",points:null},
    ...(tier==="starter"?{points_basis:"starter"}:{points_basis:"estimate",estimated_rarity:{tier_id:tier,points:game_points*10,policy_id:"editorial-recognition-v2"}}),game_points};
}
function card(tiers,{count=7,completed=false}={}){
  const results=tiers.map((tier,i)=>receipt(tier,i+1));
  return {date,status:completed?"completed":"in_progress",question_count:count,ranked_questions:0,total_points:null,results,
    game_score:results.reduce((n,r)=>n+r.game_points,0),accepted:results.filter(r=>r.outcome==="accepted").length,
    starter_answers:results.filter(r=>r.points_basis==="starter").length,estimated_answers:results.filter(r=>r.points_basis==="estimate").length};
}
const ids=c=>eligibleSpecimens(c).map(s=>s.id);
function memory(){const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v)}}
test("depth milestones are exact; skips and starter rewards do not grant rare finds",()=>{
  assert.deepEqual(ids(card(["pass","timeout"])),[]);
  assert.deepEqual(ids(card(["starter"])),["moon-jelly"]);
  assert.deepEqual(ids(card(["familiar","familiar"])),["moon-jelly","manta"]);
  assert.deepEqual(ids(card(["rare","rare"])),["moon-jelly","manta","lanternfish","comb-jelly"]);
  assert.deepEqual(ids(card(["deep_cut"])),["moon-jelly","manta","comb-jelly","anglerfish"]);
  assert.ok(ids(card(["kodi"])).includes("siphonophore"));
  assert.ok(!ids(card(["rare","rare","rare"])).includes("anglerfish"));
});
test("late mastery and depth milestones require the actual verified receipts",()=>{
  assert.ok(ids(card(["deep_cut","deep_cut"])).includes("gulper-eel"));
  assert.ok(ids(card(["rare","deep_cut","kodi"])).includes("glass-sponge"));
  assert.ok(!ids(card(["rare","rare","familiar"])).includes("glass-sponge"));
  assert.ok(!ids(card(Array(7).fill("common"))).includes("nautilus"));
  assert.ok(!ids(card([...Array(6).fill("common"),"pass"],{completed:true})).includes("nautilus"));
  assert.ok(ids(card(Array(7).fill("common"),{completed:true})).includes("nautilus"));
  assert.ok(!ids(card(["common"],{count:1,completed:true})).includes("nautilus"));
  assert.ok(!ids(card(Array(5).fill("kodi"))).includes("sea-pig"));
  assert.ok(ids(card(Array(6).fill("kodi"))).includes("sea-pig"));
  assert.equal(ids(card(Array(7).fill("kodi"),{completed:true})).length,SPECIMENS.length);
});
test("measured tiers and estimated tiers share cosmetics without changing reward receipts",()=>{
  const c=card(["deep_cut"]);const r=c.results[0];r.rarity={tier_id:"deep_cut",points:750,count:1,sample_size:500};r.points_basis="rarity";delete r.estimated_rarity;
  c.ranked_questions=1;c.total_points=750;c.estimated_answers=0;
  const before=JSON.stringify(c);
  assert.equal(encounterStats(c).rare,1);assert.ok(ids(c).includes("anglerfish"));assert.equal(JSON.stringify(c),before);
});
test("persist unlocks across reloads and dives; duplicate replay does not change discovery metadata",()=>{
  const storage=memory(),a=createJournal(storage);
  const first=a.record(card(["common"]),{practice:true});
  assert.deepEqual(first.fresh.map(s=>s.id),["moon-jelly"]);
  assert.equal(first.entries["moon-jelly"].mode,"practice");assert.equal(first.entries["moon-jelly"].depth,100);
  const b=createJournal(storage);assert.deepEqual(b.read(),first.entries);
  const next=b.record(card(["kodi"]),{practice:false});
  assert.ok(next.fresh.some(s=>s.id==="siphonophore"));assert.ok(!next.fresh.some(s=>s.id==="moon-jelly"));
  assert.equal(next.entries["moon-jelly"].mode,"practice");assert.equal(next.entries["siphonophore"].mode,"daily");
  assert.deepEqual(b.record(card(["kodi"])).fresh,[]);assert.deepEqual(a.read(),next.entries);
  assert.equal(JSON.parse(storage.getItem(JOURNAL_KEY)).version,1);
  assert.ok(!storage.getItem(JOURNAL_KEY).includes("Verified answer"));
});
test("malformed, unknown and unavailable storage is safe",()=>{
  assert.deepEqual(parseJournal("not-json"),{});assert.deepEqual(parseJournal('{"version":2,"entries":{}}'),{});
  const bad={version:1,entries:{"moon-jelly":{date,mode:"daily",depth:100},"manta":{date,mode:"invalid",depth:500},"invented":{date,mode:"daily",depth:100},"lanternfish":{date,mode:"daily",depth:-1}}};
  assert.deepEqual(Object.keys(parseJournal(JSON.stringify(bad))),["moon-jelly"]);
  const j=createJournal({getItem(){throw Error("blocked")},setItem(){throw Error("blocked")}});
  assert.deepEqual(j.read(),{});assert.equal(j.isPersistent(),false);
  assert.equal(j.record(card(["common"])).persistent,false);assert.equal(Object.keys(j.read()).length,1);assert.equal(j.record(card(["common"])).fresh.length,0);
});
test("all specimen art renders via the same Canvas API with locked treatment and no external assets",()=>{
  const gradient={addColorStop(){}},calls=[];
  const ctx=new Proxy({},{get(o,k){return o[k]??((...args)=>{calls.push(String(k));if(k==="createRadialGradient")return gradient})}});
  const canvas={getContext:()=>ctx};
  for(const specimen of SPECIMENS){
    assert.equal(paintSpecimen(canvas,specimen.id,specimen.color),true);
    assert.equal(paintSpecimen(canvas,specimen.id,specimen.color,true),true);
  }
  assert.equal(paintSpecimen(canvas,"unknown",[0,0,0]),false);
  assert.ok(calls.includes("bezierCurveTo"));assert.ok(calls.includes("ellipse"));
});

test("next discovery compares one dive against attainable locked goals",()=>{
  const journal=createJournal(memory());
  const c=card(["kodi","rare","pass"],{count:3,completed:true});
  const {entries}=journal.record(c);
  const goal=nextGoal(entries,c);
  assert.equal(goal.species.id,"glass-sponge");
  assert.equal(goal.current,2);
  assert.equal(goal.limit,3);
  const all=Object.fromEntries(SPECIMENS.map(s=>[s.id,true]));
  assert.equal(nextGoal(all,c),null);
  delete all.nautilus;
  assert.equal(nextGoal(all,c).feasible,false);
  assert.equal(nextGoal(all,card(["pass"])).current,0);
});
