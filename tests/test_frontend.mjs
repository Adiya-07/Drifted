import {test} from "node:test";
import assert from "node:assert/strict";
import {summary,fathoms,receiptView,shareText,profileMarkup,remainingMilliseconds,zoneOf,TIERS,promptProgress,displayDepth} from "../frontend/result.mjs";

const accepted=(tier,points,position=1)=>({position,outcome:"accepted",answer:{name:"SECRET"},rarity:{tier_id:tier,points,count:1,sample_size:500}});
const makeCard=overrides=>({date:"2026-12-24",total_points:3850,ranked_questions:7,question_count:7,accepted:5,results:[],...overrides});
test("exact words from Drifted design and scaled server points",()=>{
  assert.deepEqual(Object.values(TIERS).map(t=>t.name),["Obvious","Familiar","Uncommon","Rare","Trench"]);
  const s=summary(makeCard());assert.equal(s.points,385);assert.equal(s.maximum,700);assert.equal(s.depth,3300);
  assert.equal(fathoms(100,7),6000/7);
  assert.equal(summary(makeCard({total_points:7000})).depth,6000);
  assert.equal(zoneOf(3300).name,"Hadal");
});
test("partially ranked and unranked rounds never invent depth",()=>{
  const mixed=summary(makeCard({total_points:1500,ranked_questions:2}));
  assert.equal(mixed.available,200);assert.equal(mixed.depth,fathoms(150,7));
  const unranked=summary(makeCard({total_points:null,ranked_questions:0}));
  assert.equal(unranked.unranked,true);assert.equal(unranked.depth,0);assert.equal(unranked.points,null);
  assert.throws(()=>summary(makeCard({total_points:3000,ranked_questions:2})),TypeError);
});
test("receipt presentation only uses real tier points, distinguishes skips and timeouts",()=>{
  const r=receiptView(accepted("deep_cut",750));assert.equal(r.name,"Rare");assert.equal(r.points,75);assert.equal(r.frequency,"1 of 500 previous answers");
  assert.equal(receiptView({outcome:"timed_out"}).answer,"Time ran out.");
  assert.equal(receiptView({outcome:"passed"}).answer,"Skipped.");
  assert.equal(receiptView(accepted("unranked",null)).name,"Correct");
  assert.throws(()=>receiptView(accepted("common",1000)),TypeError);
  assert.throws(()=>receiptView(accepted("__proto__",10)),TypeError);
});
test("share and graph only use real receipts and never reveal answer text",()=>{
  const card=makeCard({results:[accepted("deep_cut",750),{position:2,outcome:"passed"}],total_points:750});
  const text=shareText(card);assert.match(text,/Drifted/);assert.match(text,/75\/700 points/);assert.ok(!text.includes("SECRET"));
  const graph=profileMarkup(card);assert.match(graph,/Depth in fathoms/);assert.ok(!graph.includes("SECRET"));assert.equal((graph.match(/<circle/g)||[]).length,2);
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
test("exploration is visible without changing ranked depth or score",()=>{
  const card=makeCard({ranked_questions:0,total_points:null,accepted:2});
  assert.deepEqual(displayDepth(card),{depth:12000/7,scenic:true});
  assert.equal(summary(card).depth,0);assert.equal(summary(card).points,null);
  assert.match(shareText(card),/unranked/);assert.doesNotMatch(shareText(card),/fathoms/);
  assert.deepEqual(displayDepth(makeCard()),{depth:3300,scenic:false});
  assert.deepEqual(displayDepth({...card,accepted:7}),{depth:6000,scenic:true});
});
