import {test} from "node:test";
import assert from "node:assert/strict";
import {createSound,CUES,rewardCue,uiCueSamples} from "../frontend/sound.mjs";
function harness({off=false,deferred=false}={}){
  let saved=off?"off":null,resolveLoad,clock=0;
  const starts=[],stops=[];
  class FakeAudio{
    state="suspended";destination={};
    resume(){this.state="running";return Promise.resolve()}
    decodeAudioData(){return deferred?new Promise(r=>{resolveLoad=()=>r({duration:24})}):Promise.resolve({duration:24})}
    createBuffer(channels,length,rate){const data=new Float32Array(length);return {duration:length/rate,getChannelData:()=>data,synthetic:true}}
    createGain(){return {gain:{value:0},connect(){},disconnect(){}}}
    createBufferSource(){
      return {playbackRate:{value:1},connect(){},disconnect(){},start(when,offset,length){starts.push({offset,length,rate:this.playbackRate.value,synthetic:!!this.buffer.synthetic})},stop(){stops.push(true);this.onended?.()}};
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
  for(const ms of [1800,2250,2800,3750,4650]){
    assert.equal(await sound.play("descent",{duration:ms}),true);
    const clip=starts.at(-1);assert.ok(Math.abs(clip.length/clip.rate-ms/1000)<.05);
    sound.stop("descent");
  }
  assert.equal(await sound.play("bloom"),true);
  assert.equal(starts.at(-1).offset,CUES.bloom[0]);
});
test("launch, rejection and correction use short generated buffers, not the old speech-like sprite slices",async()=>{
  const h=harness({deferred:true}),{sound,starts}=h;
  const pending=sound.prepare();
  assert.equal(await sound.play("launch"),true);
  assert.equal(await sound.play("invalid"),true);
  assert.equal(await sound.play("correction"),true);
  const [launch,invalid,correction]=starts;
  assert.equal(launch.synthetic,true);assert.equal(invalid.synthetic,true);
  assert.equal(launch.offset,0);assert.equal(invalid.offset,0);
  assert.ok(Math.abs(launch.length-.17)<.0001);
  assert.ok(Math.abs(invalid.length-.20)<.0001);
  assert.equal(correction.synthetic,true);assert.equal(correction.offset,0);
  assert.ok(Math.abs(correction.length-.115)<.0001);
  assert.ok(!Object.hasOwn(CUES,"launch"));assert.ok(!Object.hasOwn(CUES,"invalid"));
  assert.ok(!Object.hasOwn(CUES,"correction"));
  for(const name of ["launch","invalid","correction"]){
    const pcm=uiCueSamples(name);
    assert.equal(pcm[0],0);assert.ok(Math.abs(pcm.at(-1))<1e-8);
    assert.ok(pcm.every(Number.isFinite));
    assert.ok(Math.max(...pcm.map(Math.abs))<1);assert.ok(Math.max(...pcm.map(Math.abs))>.1);
    assert.deepEqual(pcm,uiCueSamples(name));
  }
  assert.equal(uiCueSamples("bloom"),null);
  await new Promise(r=>setImmediate(r));h.resolve();await pending;
  assert.equal(await sound.play("warning"),true);
  assert.equal(starts.at(-1).synthetic,false);assert.equal(starts.at(-1).offset,22);
  assert.equal(await sound.play("bloom"),true);assert.equal(starts.at(-1).offset,16);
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
  const prep=sound.prepare();const play=sound.play("pearl");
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
