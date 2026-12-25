import {test} from "node:test";
import assert from "node:assert/strict";
import {oceanPalette,depthFrame,depthDuration,createOcean,worldY,depthAtmosphere,celebrationFrame} from "../frontend/ocean.mjs";
test("depth motion is bounded, smooth, settles exactly at the earned score",()=>{
  const duration=depthDuration(0,6000);assert.ok(duration<=4200);assert.ok(depthDuration(0,100)>=2600);assert.ok(depthDuration(0,100)<depthDuration(0,1000));
  assert.equal(depthFrame(0,6000,0,duration),0);
  let previous=0;
  for(let t=0;t<duration;t+=25){const next=depthFrame(0,6000,t,duration);assert.ok(next>=previous&&next<=6000);previous=next}
  assert.equal(depthFrame(0,6000,duration,duration),6000);
  assert.equal(depthFrame(3000,1000,duration*2,duration),1000);
  assert.equal(depthFrame(0,550,0,0),550);
});
test("water colors change continuously between zones and clamp depth",()=>{
  assert.deepEqual(oceanPalette(-1),oceanPalette(0));
  assert.deepEqual(oceanPalette(99999),oceanPalette(10000));
  assert.notDeepEqual(oceanPalette(0).light,oceanPalette(3281).light);
  const before=oceanPalette(999).water,after=oceanPalette(1001).water;
  assert.ok(before.every((n,i)=>Math.abs(n-after[i])<=2));
});
test("no canvas fallback preserves actual depth without inventing animation",()=>{
  const doc=globalThis.document;globalThis.document={getElementById:()=>null};
  try{
    const updates=[],scene=createOcean((label,zone,depth)=>updates.push({label,zone,depth}));
    scene.setDepth(2500);assert.equal(updates.at(-1).depth,2500);
    assert.equal(updates.at(-1).zone,"Midnight zone");scene.react([1,2,3]);
    scene.reset();assert.equal(updates.at(-1).depth,0);
  }finally{globalThis.document=doc}
});
test("canvas animation reaches the authoritative depth and reduced motion snaps directly",()=>{
  const keys=["document","innerWidth","innerHeight","devicePixelRatio","addEventListener","matchMedia","requestAnimationFrame","performance"],saved=keys.map(k=>[k,Object.getOwnPropertyDescriptor(globalThis,k)]);
  try{
    for(const reduced of [false,true]){
      let now=0,frame,draws=0;
      const gradient={addColorStop(){}},ctx=new Proxy({},{
        get(obj,k){if(k==="createLinearGradient"||k==="createRadialGradient")return()=>gradient;if(k==="fillRect")return()=>{draws++};return obj[k]??(()=>{})}
      });
      const canvas={getContext:()=>ctx};
      const globals={document:{getElementById:()=>canvas,hidden:false},innerWidth:1280,innerHeight:800,devicePixelRatio:1,addEventListener:()=>{},matchMedia:()=>({matches:reduced}),requestAnimationFrame:f=>{frame=f},performance:{now:()=>now}};
      for(const [k,v] of Object.entries(globals))Object.defineProperty(globalThis,k,{configurable:true,writable:true,value:v});
      let observed;
      const scene=createOcean((label,zone,depth)=>{observed=depth});
      scene.setScreen("play");scene.setDepth(6000);scene.react([255,207,114]);
      assert.equal(observed,reduced?6000:0);assert.equal(scene.isSettled(),reduced);
      for(now=40;now<=4400;now+=40)frame(now);
      assert.equal(observed,6000);assert.equal(scene.isSettled(),true);assert.ok(draws>0);
      scene.reset();assert.equal(observed,0);frame(now);
      scene.setDepth(550);if(reduced)assert.equal(observed,550);
    }
  }finally{
    for(const [k,d] of saved){if(d)Object.defineProperty(globalThis,k,d);else delete globalThis[k]}
  }
});

test("fish pass upward as depth increases and maintain fixed world positions",()=>{
  assert.equal(worldY(200,0,300,2),700);
  assert.equal(worldY(200,150,300,2),400);
  assert.equal(worldY(200,300,300,2),100);
});

test("ocean atmosphere progressively loses surface light and introduces bioluminescence and deep walls",()=>{
  const shallow=depthAtmosphere(0),middle=depthAtmosphere(1400),abyss=depthAtmosphere(4000),hadal=depthAtmosphere(6500);
  assert.equal(shallow.sun,1);assert.equal(middle.sun,0);
  assert.ok(middle.biolume>shallow.biolume);assert.ok(abyss.abyss>middle.abyss);
  assert.ok(hadal.hadal>abyss.hadal);assert.equal(hadal.hadal,1);
  assert.ok(oceanPalette(6500).water.reduce((a,b)=>a+b,0)<oceanPalette(100).water.reduce((a,b)=>a+b,0));
});
test("Rare and Trench have stronger and longer celebrations, without any delayed scoring",()=>{
  const common=celebrationFrame("pearl",0),rare=celebrationFrame("bloom",0),trench=celebrationFrame("crown",0);
  assert.ok(common.particles<rare.particles&&rare.particles<trench.particles);
  assert.ok(common.duration<rare.duration&&rare.duration<trench.duration);
  assert.equal(common.waves,0);assert.equal(rare.waves,2);assert.equal(trench.waves,3);
  assert.ok(celebrationFrame("crown",900).fade<trench.fade);
  assert.equal(celebrationFrame("crown",5000).fade,0);
});
