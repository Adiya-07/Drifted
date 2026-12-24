import {test} from "node:test";
import assert from "node:assert/strict";
import {scoreSummary,scaled,receiptTier,receiptPoints,observedFrequency,shareMessage,remainingMilliseconds} from "../frontend/result.mjs";
import {dropPosition} from "../frontend/drop.mjs";

const makeCard=overrides=>({
  date:"2026-12-19",total_points:3850,ranked_questions:8,question_count:8,
  accepted:6,results:[],...overrides
});
test("display score conversion uses actual ranked maximum",()=>{
  assert.deepEqual(scoreSummary(makeCard()),{practice:false,score:385,max:800,percentage:48.125,description:"6/8 correct"});
  const mixed=scoreSummary(makeCard({total_points:1100,ranked_questions:3}));
  assert.equal(mixed.max,300);assert.equal(mixed.score,110);
  assert.equal(scaled(750),"75");
  assert.equal(scaled(null),"—");
});
test("practice rounds never present an invented rarity score",()=>{
  const summary=scoreSummary(makeCard({total_points:null,ranked_questions:0}));
  assert.equal(summary.practice,true);assert.equal(summary.score,6);
  assert.equal(summary.max,8);assert.equal(summary.percentage,null);
});
test("ranked maximum and zero are valid; inconsistent scorecards fail",()=>{
  assert.equal(scoreSummary(makeCard({total_points:8000})).percentage,100);
  assert.equal(scoreSummary(makeCard({total_points:0})).percentage,0);
  for(const total_points of [-1,NaN,Infinity,"8000",8001,null])
    assert.throws(()=>scoreSummary(makeCard({total_points})),TypeError);
  assert.throws(()=>scoreSummary(makeCard({ranked_questions:0})),TypeError);
});
test("receipt presentation only uses known tier IDs and server points",()=>{
  const receipt={outcome:"accepted",rarity:{tier_id:"rare",points:500,count:4,sample_size:100}};
  assert.equal(receiptTier(receipt),"rare");
  assert.equal(receiptPoints(receipt),"50");
  assert.equal(observedFrequency(receipt),"4 of 100 previous answers");
  assert.equal(observedFrequency({rarity:{points:null,count:0,sample_size:4}}),"");
  assert.equal(receiptTier({outcome:"accepted",rarity:{tier_id:"__proto__"}}),null);
  assert.equal(receiptPoints({outcome:"timed_out",points:0}),"0");
  assert.equal(receiptPoints(null),"·");
});
test("spoiler-free share preserves ranked score and practice status",()=>{
  const result=makeCard({results:[{outcome:"accepted",answer:{name:"SECRET"},rarity:{tier_id:"rare",points:500}}]});
  const ranked=shareMessage(result);
  assert.ok(ranked.includes("385/800 points"));assert.ok(!ranked.includes("SECRET"));
  assert.ok(shareMessage(makeCard({ranked_questions:0,total_points:null})).includes("Practice round"));
});
test("clock follows server deadline and monotonic elapsed time",()=>{
  const deadline="2026-12-19T12:05:00Z",server="2026-12-19T12:00:00Z";
  assert.equal(remainingMilliseconds(deadline,server,1000,2000),299000);
  assert.equal(remainingMilliseconds(deadline,server,1000,500000),0);
  assert.equal(remainingMilliseconds(null,server,1000,2000),null);
  assert.equal(remainingMilliseconds(deadline,server,1000,500),300000);
  assert.equal(remainingMilliseconds(deadline,"invalid",1000,2000),0);
});

test("vertical score follows absolute earned points and never invents practice depth",()=>{
  for(const [score,percent] of [[0,0],[200,25],[400,50],[600,75],[700,87.5],[800,100]]){
    assert.equal(dropPosition(score*10,8,8).percent,percent);
  }
  assert.equal(dropPosition(3000,8,3).percent,37.5);
  assert.deepEqual(dropPosition(null,8,0),{score:null,max:800,attainable:0,percent:0,practice:true});
  assert.throws(()=>dropPosition(4000,8,3),TypeError);
  assert.throws(()=>dropPosition(-1,8,8),TypeError);
});
