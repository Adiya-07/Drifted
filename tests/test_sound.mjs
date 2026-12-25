import {test} from "node:test";
import assert from "node:assert/strict";
import {createSound} from "../frontend/sound.mjs";
test("sound is silent initially and graceful without Web Audio",async()=>{
  const sound=createSound({AudioContext:null});
  assert.equal(sound.isEnabled(),false);
  sound.depth(6000);sound.effect("crown");
  assert.equal(await sound.toggle(),false);
});
test("sound has opt-in master gain, filtered depth and safe per-effect cleanup",async()=>{
  const params=()=>({value:0,setTargetAtTime(v){this.value=v},setValueAtTime(v){this.value=v},linearRampToValueAtTime(v){this.value=v},exponentialRampToValueAtTime(v){this.value=v}});
  const nodes=[];
  class Audio {
    constructor(){this.currentTime=0;this.sampleRate=100;this.state="suspended";this.destination={}}
    async resume(){this.state="running"}
    createBuffer(_,count){const data=new Float32Array(count);return {getChannelData:()=>data}}
    createGain(){return this.node({gain:params()})}
    createBiquadFilter(){return this.node({frequency:params(),Q:params()})}
    createBufferSource(){return this.node({start(){this.started=true},stop(){this.stopped=true}})}
    node(extra){const n={connect(){},disconnect(){this.disconnected=true},...extra};nodes.push(n);return n}
  }
  const sound=createSound({AudioContext:Audio,random:()=>.5});
  sound.effect("crown");assert.equal(nodes.length,0);
  assert.equal(await sound.toggle(),true);
  sound.depth(7000);assert.equal(nodes[2].frequency.value,120);
  sound.effect("crown");assert.equal(nodes.length,7);assert.equal(nodes[4].started,true);
  nodes[4].onended();assert.equal(nodes[4].disconnected,true);
  assert.equal(await sound.toggle(),false);assert.equal(nodes[0].gain.value,0);
});
