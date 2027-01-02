import {test} from "node:test";
import {safeStore, readJSON} from "../frontend/compat.mjs";
import {EMBLEMS,paintEmblem} from "../frontend/emblems.mjs";
import assert from "node:assert/strict";
import {summary,metres,receiptView,shareText,profileMarkup,remainingMilliseconds,zoneOf,TIERS,promptProgress,driftWordPose,diveHighlights} from "../frontend/result.mjs";

const accepted=(tier,points,position=1)=>({position,outcome:"accepted",answer:{name:"SECRET"},rarity:{tier_id:tier,points,count:1,sample_size:500}});
const makeCard=overrides=>({date:"2026-12-24",total_points:3850,ranked_questions:7,question_count:7,accepted:5,results:[],...overrides});
test("exact words from Drifted design and scaled server points",()=>{
  assert.deepEqual(Object.values(TIERS).map(t=>t.name),["Obvious","Familiar","Uncommon","Rare","Trench"]);
  const s=summary(makeCard());assert.equal(s.points,385);assert.equal(s.maximum,700);assert.equal(s.depth,3850);
  assert.equal(metres(100),1000);
  assert.equal(summary(makeCard({total_points:7000})).depth,7000);
  assert.equal(zoneOf(6500).name,"Hadal");
});
test("partially ranked and unranked rounds never invent depth",()=>{
  const mixed=summary(makeCard({total_points:1500,ranked_questions:2}));
  assert.equal(mixed.available,200);assert.equal(mixed.depth,metres(150));
  const unranked=summary(makeCard({total_points:null,ranked_questions:0}));
  assert.equal(unranked.unranked,true);assert.equal(unranked.depth,0);assert.equal(unranked.points,null);
  assert.throws(()=>summary(makeCard({total_points:3000,ranked_questions:2})),TypeError);
});
test("receipt presentation only uses real tier points, distinguishes skips and timeouts",()=>{
  const r=receiptView(accepted("deep_cut",750));assert.equal(r.name,"Rare");assert.equal(r.points,75);assert.equal(r.frequency,"1 of 500 previous answers");
  assert.equal(receiptView({outcome:"timed_out"}).name,"Time’s up");
  assert.equal(receiptView({outcome:"passed"}).name,"Skipped");
  assert.equal(receiptView(accepted("unranked",null)).name,"Correct");
  assert.throws(()=>receiptView(accepted("common",1000)),TypeError);
  assert.throws(()=>receiptView(accepted("__proto__",10)),TypeError);
});
test("share and graph only use real receipts and never reveal answer text",()=>{
  const card=makeCard({results:[accepted("deep_cut",750),{position:2,outcome:"passed"}],total_points:750});
  const text=shareText(card);assert.match(text,/Drifted/);assert.match(text,/75\/700 points/);assert.ok(!text.includes("SECRET"));
  const graph=profileMarkup(card);assert.match(graph,/Depth in metres/);assert.ok(!graph.includes("SECRET"));assert.equal((graph.match(/<circle/g)||[]).length,2);
  assert.match(shareText(makeCard({ranked_questions:0,total_points:null}),{practice:true}),/practice dive/);
});
test("server countdown follows monotonic time",()=>{
  const deadline="2026-12-24T12:00:25Z",server="2026-12-24T12:00:00Z";
  assert.equal(remainingMilliseconds(deadline,server,1000,2000),24000);
  assert.equal(remainingMilliseconds(deadline,server,1000,26000),0);
  assert.equal(remainingMilliseconds(null,server,1000,2000),null);
  assert.equal(remainingMilliseconds(deadline,server,1000,500),25000);
});


test("progress slots distinguish rarity, incorrect outcomes, unranked and pending",()=>{
  const slots=promptProgress(6,[accepted("deep_cut",750),{position:2,outcome:"passed"},{position:3,outcome:"timed_out"},accepted("unranked",null,4)],5);
  assert.deepEqual(slots.map(s=>s.state),["ranked","passed","timed_out","correct","current","pending"]);
  assert.equal(slots[0].color,"var(--t4)");assert.match(slots[0].label,/Rare/);
  assert.equal(slots[1].symbol,"–");assert.equal(slots[2].symbol,"×");
});
test("starter points and measured rarity reconcile exactly with metres",()=>{
  const starter={...accepted("unranked",null),game_points:10,points_basis:"starter"};
  const measured={...accepted("deep_cut",750,2),game_points:75,points_basis:"rarity"};
  const card=makeCard({ranked_questions:1,total_points:750,accepted:2,results:[starter,measured],game_score:85,starter_answers:1});
  assert.equal(summary(card).depth,850);assert.equal(summary(card).points,85);
  assert.equal(receiptView(starter).ranked,false);assert.match(receiptView(starter).frequency,/unmeasured/);
  assert.match(shareText(card),/850 m · 85\/700 points/);assert.match(shareText(card),/starter answers/);
  assert.throws(()=>summary({...card,game_score:99}),TypeError);
  assert.throws(()=>receiptView({...starter,game_points:100}),TypeError);
  assert.throws(()=>receiptView({outcome:"passed",game_points:10}),TypeError);
});


test("provisional tiers have distinct colors and no fake frequencies",()=>{
  const est={...accepted("unranked",null),game_points:75,points_basis:"estimate",estimated_rarity:{tier_id:"deep_cut",points:750,policy_id:"editorial-recognition-v1"}};
  const view=receiptView(est);assert.equal(view.name,"Rare");assert.equal(view.color,"var(--t4)");assert.equal(view.frequency,"Estimated rarity");assert.equal(view.ranked,false);
  assert.equal(promptProgress(1,[est])[0].color,"var(--t4)");
  const card=makeCard({question_count:1,ranked_questions:0,total_points:null,accepted:1,results:[est],game_score:75,starter_answers:0,estimated_answers:1});
  assert.equal(summary(card).depth,750);assert.match(shareText(card),/estimated rarity answers/);
  assert.throws(()=>receiptView({...est,game_points:100}),TypeError);
  assert.throws(()=>summary({...card,estimated_answers:0}),TypeError);
});
test("word sinks monotonically while swaying, settling without a tilt",()=>{
  const a=driftWordPose(0),b=driftWordPose(1);assert.equal(a.y,18);assert.equal(b.y,74);
  let previous=a.y,xmin=0,xmax=0;
  for(let i=1;i<=100;i++){const p=driftWordPose(i/100);assert.ok(p.y>=previous);previous=p.y;xmin=Math.min(xmin,p.x);xmax=Math.max(xmax,p.x);assert.ok(Math.abs(p.tilt)<=5)}
  assert.ok(xmin<-5&&xmax>5);assert.ok(Math.abs(b.x)<.001&&Math.abs(b.tilt)<.001);
});

test("new provisional trench is playable without claiming measured rarity; old receipts still render",()=>{
  const est={...accepted("unranked",null),game_points:100,points_basis:"estimate",estimated_rarity:{tier_id:"kodi",points:1000,policy_id:"editorial-recognition-v2"}};
  const view=receiptView(est);assert.equal(view.name,"Trench");assert.equal(view.color,"var(--t5)");assert.equal(view.frequency,"Estimated rarity");assert.equal(view.ranked,false);
  assert.deepEqual(receiptView({...est,estimated_rarity:{...est.estimated_rarity,policy_id:"explore-familiarity-v1"}}),view);
  assert.throws(()=>receiptView({...est,estimated_rarity:{...est.estimated_rarity,policy_id:"unknown"}}),TypeError);
});

test("five original emblems have distinct silhouettes linked to validated tiers",()=>{
  const tierList=Object.entries(TIERS);
  assert.deepEqual(tierList.map(([key,t])=>receiptView(accepted(key,t.points*10)).emblem),["pearl","frond","lantern","bloom","crown"]);
  assert.equal(new Set(Object.values(EMBLEMS).map(e=>e.name)).size,5);
  const signatures=[];
  for(const [,t] of tierList){
    const calls=[],gradient={addColorStop(){}};
    const ctx=new Proxy({},{get(obj,k){if(k==="createLinearGradient"||k==="createRadialGradient")return()=>gradient;return obj[k]??((...args)=>calls.push([k,...args]))}});
    const canvas={getContext:()=>ctx};
    assert.equal(paintEmblem(canvas,t.emblem,t.rgb),true);
    assert.equal(canvas.width,360);assert.equal(canvas.height,360);
    assert.ok(calls.length>10);
    signatures.push(JSON.stringify(calls));
  }
  assert.equal(new Set(signatures).size,5);
  assert.equal(paintEmblem(null,"pearl",[1,2,3]),false);
  assert.equal(receiptView({...accepted("unranked",null),points_basis:"starter",game_points:10}).emblem,null);
});

test("calibrating rarity uses its reward color and depth without asserting measured rarity",()=>{
  const r={...accepted("rare",500),points_basis:"blended",game_points:100,
    game_rarity:{policy_id:"game-calibration-v1",tier_id:"kodi",points:1000,editorial_tier:"kodi",measured_weight:0.1}};
  const v=receiptView(r);
  assert.equal(v.name,"Trench");assert.equal(v.color,"var(--t5)");assert.equal(v.ranked,false);
  assert.match(v.frequency,/Calibrating rarity/);
  const card=makeCard({question_count:1,ranked_questions:1,total_points:500,accepted:1,results:[r],game_score:100,starter_answers:0,estimated_answers:0,blended_answers:1});
  assert.equal(summary(card).depth,1000);assert.match(shareText(card),/calibrating rarity answers/);
  assert.equal(promptProgress(1,[r])[0].color,"var(--t5)");
  assert.throws(()=>receiptView({...r,game_points:50}),TypeError);
  assert.throws(()=>summary({...card,blended_answers:0}),TypeError);
});

test("compact depth graph keeps its own readable coordinate system and shares no answer text",()=>{
  const card=makeCard({results:[accepted("deep_cut",750),{position:2,outcome:"passed"}],total_points:750});
  const compact=profileMarkup(card,{compact:true});
  assert.match(compact,/viewBox="0 0 360 250"/);assert.match(compact,/200 m/);assert.doesNotMatch(compact,/SECRET/);
  const highlights=diveHighlights(card);assert.equal(highlights.best.name,"Rare");
  assert.equal(highlights.groups[0].count,1);assert.deepEqual(diveHighlights({results:[]}),{best:null,groups:[]});
});


test("legacy requests cover stalled bodies and unavailable abort controllers", async()=>{
  const {fetch,AbortController}=globalThis;
  try {
    globalThis.AbortController=undefined;
    globalThis.fetch=async()=>({json:async()=>({code:"ABC"})});
    assert.deepEqual((await readJSON("/stub",{})).data,{code:"ABC"});
    globalThis.fetch=async()=>({json:()=>new Promise(()=>{})});
    await assert.rejects(readJSON("/stub",{},5),/timed out/);
    globalThis.AbortController=AbortController;
    let signal;
    globalThis.fetch=async(_,opts)=>{signal=opts.signal;return new Promise(()=>{})};
    await assert.rejects(readJSON("/stub",{},5),/timed out/);
    assert.ok(signal.aborted);
  } finally { Object.assign(globalThis,{fetch,AbortController}) }
});

test("storage getter may throw before the first lobby request",()=>{
  Object.defineProperty(globalThis,"denied",{configurable:true,get(){throw Error("denied")}});
  try {
    const store=safeStore("denied");
    assert.equal(store.getItem("key"),null);
    store.setItem("key","abc");
    store.removeItem("key");
  } finally { delete globalThis.denied }
});
