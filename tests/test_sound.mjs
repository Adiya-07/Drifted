import {test} from "node:test";
import assert from "node:assert/strict";
import {existsSync,statSync} from "node:fs";
import {createSound} from "../frontend/sound.mjs";

const names=["submit","pearl","frond","lantern","bloom","crown"];
function fakeAudio(){
  const nodes=[],decoded=[],urls=[];
  const params=()=>({value:0,setTargetAtTime(v){this.value=v}});
  class Audio {
    constructor(){this.currentTime=0;this.state="suspended";this.destination={}}
    async resume(){this.state="running"}
    async decodeAudioData(data){const result={decoded:data};decoded.push(result);return result}
    createGain(){return this.node({gain:params()})}
    createBiquadFilter(){return this.node({frequency:params(),Q:params()})}
    createBufferSource(){return this.node({start(){this.started=true},stop(){this.stopped=true}})}
    node(extra){const n={connect(){},disconnect(){this.disconnected=true},...extra};nodes.push(n);return n}
  }
  const fetchAudio=async url=>{urls.push(url);return {ok:true,arrayBuffer:async()=>new ArrayBuffer(1)}};
  return {Audio,nodes,decoded,urls,fetchAudio};
}
test("sound is silent initially and graceful without Web Audio",async()=>{
  const sound=createSound({AudioContext:null});
  assert.equal(sound.isEnabled(),false);
  sound.depth(6000);sound.effect("crown");
  assert.equal(await sound.toggle(),false);
});
test("six compact MP3 cue assets are packaged",()=>{
  for(const name of names){
    const path=new URL("../frontend/audio/"+name+".mp3",import.meta.url);
    assert.equal(existsSync(path),true);assert.ok(statSync(path).size>1000&&statSync(path).size<64000);
  }
});
test("sound loads cues only on opt-in; no looping source; distinct cues and muted cleanup",async()=>{
  const {Audio,nodes,urls,decoded,fetchAudio}=fakeAudio();
  const sound=createSound({AudioContext:Audio,fetchAudio});
  sound.effect("crown");sound.depth(7000);assert.equal(nodes.length,0);assert.equal(urls.length,0);
  assert.equal(await sound.toggle(),true);
  assert.deepEqual(urls.map(url=>url.split("/").at(-1)),names.map(n=>n+".mp3"));
  assert.equal(nodes.length,2,"no continuous/looping source");
  assert.equal(nodes[1].frequency.value,7000);
  sound.depth(0);assert.equal(nodes[1].frequency.value,16000);
  sound.effect("submit");sound.effect("crown");
  assert.equal(nodes[2].buffer,decoded[0]);assert.equal(nodes[3].buffer,decoded[5]);
  assert.equal(nodes[3].started,true);
  nodes[2].onended();assert.equal(nodes[2].disconnected,true);
  assert.equal(await sound.toggle(),false);assert.equal(nodes[0].gain.value,0);assert.equal(nodes[3].stopped,true);
  sound.effect("pearl");assert.equal(nodes.length,4);
  assert.equal(await sound.toggle(),true);assert.equal(urls.length,6,"already decoded cues reused");
});
test("failed asset load leaves sound disabled without breaking the game",async()=>{
  const {Audio,nodes}=fakeAudio();
  const sound=createSound({AudioContext:Audio,fetchAudio:async()=>({ok:false})});
  assert.equal(await sound.toggle(),false);
  sound.effect("submit");assert.equal(nodes.length,2);
});
