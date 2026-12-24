import {test} from "node:test";
import assert from "node:assert/strict";
import {summary,metres,receiptView,shareText,profileMarkup,remainingMilliseconds,zoneOf,TIERS,promptProgress} from "../frontend/result.mjs";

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
  assert.equal(receiptView(starter).ranked,false);assert.match(receiptView(starter).frequency,/calibrating/);
  assert.match(shareText(card),/850 m · 85\/700 points/);assert.match(shareText(card),/starter answers/);
  assert.throws(()=>summary({...card,game_score:99}),TypeError);
  assert.throws(()=>receiptView({...starter,game_points:100}),TypeError);
  assert.throws(()=>receiptView({outcome:"passed",game_points:10}),TypeError);
});
