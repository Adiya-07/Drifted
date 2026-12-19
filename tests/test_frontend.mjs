import {test} from "node:test";
import assert from "node:assert/strict";
import {teaOutcome,remainingMilliseconds} from "../frontend/result.mjs";

test("score conversion and exact sugar thresholds",()=>{
  for(const [raw,score,stage,sugar] of [
    [0,0,"low",0],[5999,599.9,"low",0],[6000,600,"partial",25],
    [6999,699.9,"partial",25],[7000,700,"half",50],
    [7999,799.9,"half",50],[8000,800,"full",100],[9000,900,"full",100]
  ]){
    const outcome=teaOutcome(raw);
    assert.deepEqual([outcome.score,outcome.stage,outcome.sugar],[score,stage,sugar]);
  }
});
test("practice never claims a scored result",()=>{
  const outcome=teaOutcome(null);
  assert.equal(outcome.stage,"practice");assert.equal(outcome.score,null);
  assert.equal(outcome.sugar,0);
});
test("depth increases continuously, with a hard stop at 800",()=>{
  let previous=-Infinity;
  for(let raw=0;raw<=9000;raw+=10){
    const depth=teaOutcome(raw).depth;
    assert.ok(depth>=previous&&depth<=0);previous=depth;
  }
  assert.equal(teaOutcome(8000).depth,teaOutcome(9000).depth);
});
test("invalid scores do not produce a visual result",()=>{
  for(const score of [-1,NaN,Infinity,"8000"])assert.throws(()=>teaOutcome(score),TypeError);
});
test("clock follows server deadline and monotonic elapsed time",()=>{
  const deadline="2026-12-19T12:05:00Z",server="2026-12-19T12:00:00Z";
  assert.equal(remainingMilliseconds(deadline,server,1000,2000),299000);
  assert.equal(remainingMilliseconds(deadline,server,1000,500000),0);
  assert.equal(remainingMilliseconds(null,server,1000,2000),null);
  assert.equal(remainingMilliseconds(deadline,server,1000,500),300000);
  assert.equal(remainingMilliseconds(deadline,"invalid",1000,2000),0);
});
