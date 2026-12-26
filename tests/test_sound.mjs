import {test} from "node:test";
import assert from "node:assert/strict";
import {createSound,CUES,rewardCue} from "../frontend/sound.mjs";
function harness({off=false,deferred=false}={}){
  let saved=off?"off":null,resolveLoad,clock=0;
  const starts=[],stops=[];
  class FakeAudio{
    state="suspended";destination={};
    resume(){this.state="running";return Promise.resolve()}
    decodeAudioData(){return deferred?new Promise(r=>{resolveLoad=()=>r({duration:24})}):Promise.resolve({duration:24})}
    createGain(){return {gain:{value:0},connect(){},disconnect(){}}}
    createBufferSource(){
      return {playbackRate:{value:1},connect(){},disconnect(){},start(when,offset,length){starts.push({offset,length,rate:this.playbackRate.value})},stop(){stops.push(true);this.onended?.()}};
    }
  }
  const sound=createSound({Audio:FakeAudio,storage:{get:()=>saved,set:(_,v)=>{saved=v}},fetchFile:async()=>({ok:true,arrayBuffer:async()=>new ArrayBuffer(1)}),now:()=>clock});
  return {sound,starts,stops,saved:()=>saved,advance:n=>{clock+=n},resolve:()=>resolveLoad()};
}
test("all five ranked tiers have distinct reward cues, skip is silent, timeout is gentle",()=>{
  for(const kind of ["pearl","frond","lantern","bloom","crown"])assert.equal(rewardCue({emblem:kind},"accepted"),kind);
  assert.equal(rewardCue({},"accepted"),"pearl");
  assert.equal(rewardCue({},"passed"),null);
  assert.equal(rewardCue({},"timed_out"),"invalid");
  const values=Object.values(CUES);
  for(let i=0;i<values.length;i++){assert.ok(values[i][1]>values[i][0]);if(i)assert.ok(values[i-1][1]<=values[i][0])}
});
test("sound starts only after a gesture prepares the context and glide matches descent",async()=>{
  const {sound,starts,stops}=harness();
  assert.equal(await sound.play("launch"),false);
  await sound.prepare();
  assert.equal(await sound.play("descent",{duration:3800}),true);
  assert.equal(starts.length,1);assert.equal(starts[0].offset,CUES.descent[0]);
  assert.ok(Math.abs(starts[0].length/starts[0].rate-3.8)<.05);
  sound.stop("descent");assert.equal(stops.length,1);
  assert.equal(await sound.play("bloom"),true);
  assert.equal(starts.at(-1).offset,CUES.bloom[0]);
});
test("mute persists, cancels existing voices and never changes gameplay",async()=>{
  const {sound,starts,stops,saved}=harness({off:true});
  assert.equal(sound.enabled,false);
  await sound.prepare();assert.equal(await sound.play("crown"),false);
  sound.setEnabled(true);await sound.prepare();
  assert.equal(saved(),"on");assert.equal(await sound.play("crown"),true);
  sound.setEnabled(false);assert.equal(saved(),"off");assert.equal(stops.length,1);
  assert.equal(await sound.play("bloom"),false);assert.equal(starts.length,1);
});
test("late decoding never plays stale events or resurrects muted sounds",async()=>{
  const h=harness({deferred:true});const {sound,starts}=h;
  const prep=sound.prepare();const play=sound.play("launch");
  await new Promise(r=>setImmediate(r));h.advance(600);h.resolve();await prep;
  assert.equal(await play,false);assert.equal(starts.length,0);
  assert.equal(await sound.play("pearl"),true);
  sound.stopAll();assert.equal(h.stops.length,1);
});
test("missing audio support and asset failure are silent fallbacks",async()=>{
  const noSound=createSound({Audio:null});await noSound.prepare();assert.equal(await noSound.play("crown"),false);
  class BadAudio{state="running"}
  const broken=createSound({Audio:BadAudio,fetchFile:async()=>{throw Error("offline")}});
  await broken.prepare();assert.equal(await broken.play("bloom"),false);
});
