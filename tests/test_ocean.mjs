import {test} from "node:test";
import assert from "node:assert/strict";
import {oceanPalette,depthFrame,depthDuration,createOcean,worldY,depthAtmosphere,celebrationFrame,pressureFrame,pressureReleaseFrame,trenchProcessionFrame,trenchProcessionPoses,mantaMotion} from "../frontend/ocean.mjs";
import {trenchLightFrame,trenchGlowAtY,TRENCH_LIGHT_DURATION} from "../frontend/world.mjs";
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
  assert.ok(common.particles<rare.particles);assert.equal(trench.particles,0);
  assert.ok(common.duration<rare.duration&&rare.duration<trench.duration);
  assert.equal(common.waves,0);assert.equal(rare.waves,2);assert.equal(trench.waves,0);
  assert.ok(celebrationFrame("crown",900).fade<trench.fade);
  assert.equal(celebrationFrame("crown",5000).fade,0);
});


test("Rare alone builds a full pressure blackout and opens only on arrival",()=>{
  for(const kind of ["pearl","frond","lantern","crown",null]){
    assert.deepEqual(pressureFrame(kind,1),{dim:0,closure:0});
  }
  assert.deepEqual(pressureFrame("bloom",0),{dim:0,closure:0});
  const middle=pressureFrame("bloom",.26),landed=pressureFrame("bloom",1);
  assert.ok(middle.dim>0&&middle.dim<landed.dim);
  assert.ok(landed.dim>.75&&landed.closure>.36&&landed.closure<.5);
  assert.deepEqual(pressureFrame("bloom",.8),landed);
  assert.deepEqual(pressureReleaseFrame(landed,0),landed);
  assert.ok(pressureReleaseFrame(landed,360).dim<landed.dim*.2);
  assert.deepEqual(pressureReleaseFrame(landed,720),{dim:0,closure:0});
});
test("pressure holds at earned depth until explicit reveal, then releases; reduced motion skips it",()=>{
  const keys=["document","innerWidth","innerHeight","devicePixelRatio","addEventListener","matchMedia","requestAnimationFrame","performance"],saved=keys.map(k=>[k,Object.getOwnPropertyDescriptor(globalThis,k)]);
  try{
    for(const reduced of [false,true]){
      let now=0,frame;const fills=[];
      const gradient={addColorStop(){}},ctx=new Proxy({},{
        get(obj,k){if(k==="createLinearGradient"||k==="createRadialGradient")return()=>gradient;
          if(k==="fillRect")return()=>{if(typeof obj.fillStyle==="string"&&obj.fillStyle.startsWith("rgba(1,3,10,"))fills.push(Number(obj.fillStyle.slice("rgba(1,3,10,".length,-1)))};
          return obj[k]??(()=>{})}
      });
      const globals={document:{getElementById:()=>({getContext:()=>ctx}),hidden:false},innerWidth:1280,innerHeight:800,devicePixelRatio:1,addEventListener:()=>{},matchMedia:()=>({matches:reduced}),requestAnimationFrame:f=>{frame=f},performance:{now:()=>now}};
      for(const [k,v] of Object.entries(globals))Object.defineProperty(globalThis,k,{configurable:true,writable:true,value:v});
      const scene=createOcean(()=>{});scene.setScreen("reveal");scene.beginPressure("bloom");scene.setDepth(750);
      now=1600;frame(now);
      if(reduced){assert.equal(fills.length,0);continue}
      assert.equal(scene.isSettled(),false);assert.ok(fills.at(-1)>0);
      scene.releasePressure(); // Early request is ignored.
      now=3600;frame(now);assert.ok(fills.at(-1)>.75);assert.equal(scene.isSettled(),false);
      now=3700;frame(now);assert.ok(fills.at(-1)>.75);assert.equal(scene.isSettled(),true);
      now=3900;frame(now);assert.ok(fills.at(-1)>.75); // No premature reopening
      scene.releasePressure();now=4260;frame(now);assert.ok(fills.at(-1)<.2);
      const before=fills.length;now=4650;frame(now);assert.equal(fills.length,before);
      scene.setScreen("play");now=4800;frame(now);assert.equal(fills.length,before);
    }
  }finally{
    for(const [k,d] of saved){if(d)Object.defineProperty(globalThis,k,d);else delete globalThis[k]}
  }
});

test("Trench light grows outward from earned depth and fades without flashing",()=>{
  const start=trenchLightFrame(0),early=trenchLightFrame(250),peak=trenchLightFrame(1300),end=trenchLightFrame(TRENCH_LIGHT_DURATION);
  assert.equal(start.strength,0);assert.equal(end.strength,0);
  assert.ok(early.strength>0&&early.strength<1);
  assert.equal(peak.strength,1);assert.equal(peak.reach,1);
  for(const h of [320,768,844,1080]){
    const anchor=h*.34;
    assert.ok(trenchGlowAtY(early,anchor,anchor,h)>trenchGlowAtY(early,h,anchor,h));
    assert.equal(trenchGlowAtY(peak,0,anchor,h),1);
    assert.equal(trenchGlowAtY(peak,h,anchor,h),1);
    assert.equal(trenchGlowAtY(end,anchor,anchor,h),0);
    let previous=0;
    for(let t=0;t<=1150;t+=20){
      const g=trenchGlowAtY(trenchLightFrame(t),h*.8,anchor,h);
      assert.ok(g>=previous-.000001&&g<=1);previous=g;
    }
  }
});

test("Golden canyon renders only on settled Trench rewards, ends cleanly, and respects reduced motion",()=>{
  const keys=["document","innerWidth","innerHeight","devicePixelRatio","addEventListener","matchMedia","requestAnimationFrame","performance"],saved=keys.map(k=>[k,Object.getOwnPropertyDescriptor(globalThis,k)]);
  try{
    for(const reduced of [false,true])for(const [width,height] of [[1280,800],[390,844]]){
      let now=0,frame,veins=0,rayBodies=0;
      const gradient={addColorStop(){}};
      const ctx=new Proxy({},{get(obj,k){
        if(k==="createLinearGradient"||k==="createRadialGradient")return()=>gradient;
        if(k==="stroke")return()=>{if(typeof obj.strokeStyle==="string"&&obj.strokeStyle.startsWith("rgba(255,219,112,"))veins++};
        if(k==="fill")return()=>{if(obj.fillStyle==="#e5a14c")rayBodies++};
        return obj[k]??(()=>{});
      }});
      const globals={document:{getElementById:()=>({getContext:()=>ctx}),hidden:false},innerWidth:width,innerHeight:height,devicePixelRatio:1,addEventListener:()=>{},matchMedia:()=>({matches:reduced}),requestAnimationFrame:f=>{frame=f},performance:{now:()=>now}};
      for(const [k,v] of Object.entries(globals))Object.defineProperty(globalThis,k,{configurable:true,writable:true,value:v});
      let reported=0;const ocean=createOcean((_d,_z,d)=>{reported=d});
      ocean.setScreen("reveal");ocean.setDepth(4500);now=4500;frame(now);
      assert.equal(reported,4500);assert.equal(ocean.isSettled(),true);
      ocean.react([255,53,175],true,"bloom");now=5900;frame(now);assert.equal(veins,0);
      ocean.react([255,215,61],true,"crown");const rays=rayBodies;
      now=7200;frame(now);assert.equal(reported,4500);
      if(!reduced){assert.ok(veins>0);assert.equal(rayBodies-rays,1)}else assert.equal(veins,0);
      const lit=veins;now=9200;frame(now);assert.equal(veins,lit);
      ocean.react([255,215,61],true,"crown");now=10500;frame(now);
      if(!reduced)assert.ok(veins>lit);
      const before=veins;ocean.setScreen("play");now=10600;frame(now);assert.equal(veins,before);
    }
  }finally{
    for(const [k,d] of saved){if(d)Object.defineProperty(globalThis,k,d);else delete globalThis[k]}
  }
});

test("Trench procession gathers from all sides and disperses with the golden illumination",()=>{
  for(const [w,h,count] of [[1280,800,10],[390,844,8]]){
    const anchor=h*.34,poses=(p,light=null)=>trenchProcessionPoses(p,light,w,h,anchor);
    assert.equal(poses(0).length,0);
    const early=poses(.3),gathered=poses(1);
    assert.ok(early.length>0&&early.length<gathered.length);
    assert.equal(gathered.length,count);
    assert.ok(gathered.some(p=>p.x<w*.25));
    assert.ok(gathered.some(p=>p.x>w*.75));
    assert.ok(gathered.some(p=>p.y<h*.2));
    assert.ok(gathered.some(p=>p.y>h*.8));
    const partial=poses(1,trenchLightFrame(430));
    assert.ok(partial.length>0);
    assert.ok(partial.length<gathered.length||partial.some(p=>p.opacity<gathered.find(q=>q.x===p.x&&q.y===p.y).opacity));
    assert.equal(poses(1,trenchLightFrame(1300)).length,0);
    assert.equal(trenchProcessionFrame(0).dim,0);
    assert.ok(trenchProcessionFrame(.4).dim>0);
    assert.equal(trenchProcessionFrame(1).dim,.36);
    assert.equal(trenchProcessionFrame(1,trenchLightFrame(1300)).dim,0);
  }
});

test("Trench procession holds until arrival, disappears permanently, and cancels on navigation",()=>{
  const keys=["document","innerWidth","innerHeight","devicePixelRatio","addEventListener","matchMedia","requestAnimationFrame","performance"],saved=keys.map(k=>[k,Object.getOwnPropertyDescriptor(globalThis,k)]);
  try{
    for(const reduced of [false,true]){
      let now=0,frame,silhouettes=0,mascots=0;
      const gradient={addColorStop(){}},ctx=new Proxy({},{
        get(obj,k){
          if(k==="createLinearGradient"||k==="createRadialGradient")return()=>gradient;
          if(k==="stroke")return()=>{if(obj.strokeStyle==="rgba(154,207,226,.54)")silhouettes++};
          if(k==="fill")return()=>{if(obj.fillStyle==="#e5a14c")mascots++};
          return obj[k]??(()=>{});
        }
      });
      const globals={document:{getElementById:()=>({getContext:()=>ctx}),hidden:false},innerWidth:1280,innerHeight:800,devicePixelRatio:1,addEventListener:()=>{},matchMedia:()=>({matches:reduced}),requestAnimationFrame:f=>{frame=f},performance:{now:()=>now}};
      for(const [k,v] of Object.entries(globals))Object.defineProperty(globalThis,k,{configurable:true,writable:true,value:v});
      const ocean=createOcean(()=>{});
      ocean.setScreen("reveal");ocean.reset(3000);
      ocean.beginTrenchGather(true);ocean.setDepth(4000);
      now=2000;frame(now);
      if(reduced){assert.equal(silhouettes,0);assert.equal(ocean.isSettled(),true);continue}
      assert.ok(silhouettes>0);assert.equal(ocean.isSettled(),false);
      let before=silhouettes,priorMascots=mascots;
      now=4200;frame(now);assert.equal(ocean.isSettled(),true);
      assert.equal(silhouettes-before,10);assert.equal(mascots-priorMascots,1);
      before=silhouettes;now=4400;frame(now);assert.equal(silhouettes-before,10);
      ocean.react([255,215,61],true,"crown");
      before=silhouettes;
      now=5700;frame(now);assert.equal(silhouettes,before);
      now=6700;frame(now);assert.equal(silhouettes,before);
      now=7700;frame(now);assert.equal(silhouettes,before);
      ocean.reset(4000);ocean.beginTrenchGather(true);ocean.setDepth(5000);
      now=9700;frame(now);assert.ok(silhouettes>before);
      before=silhouettes;ocean.setScreen("play");now=9800;frame(now);
      assert.equal(silhouettes,before);
    }
  }finally{
    for(const [k,d] of saved){if(d)Object.defineProperty(globalThis,k,d);else delete globalThis[k]}
  }
});

test("tier pacing gives higher rarities longer descents without changing depth",()=>{
  for(const [index,kind] of ["pearl","frond","lantern","bloom","crown"].entries()){
    const ms=depthDuration(1000,2000,kind);
    assert.equal(ms,[1800,2250,2800,3750,4650][index]);
    assert.equal(depthFrame(1000,2000,ms,ms),2000);
    assert.ok(depthFrame(1000,2000,ms-50,ms)<2000);
    assert.equal(depthDuration(1000,1000,kind),0);
  }
});
test("manta glide eases into and out of movement with a continuous bank",()=>{
  const start=mantaMotion(0,1000),mid=mantaMotion(.5,1000),end=mantaMotion(1,1000);
  assert.equal(start.glide,0);assert.equal(mid.glide,1);
  assert.ok(end.glide<.000001);assert.equal(start.bank,end.bank);
  assert.ok(mid.bank>start.bank);
  const reduced=mantaMotion(.5,1000,true);
  assert.equal(reduced.glide,0);assert.equal(reduced.flap,0);assert.equal(reduced.bob,0);
});

import {fin,skins} from "../frontend/manta.mjs";

test("manta skins cover a full room and fins stay attached through each stroke",()=>{
  assert.equal(new Set(skins).size,10);
  for(const side of [-1,1]){
    const root=fin(0,0,0,side);
    for(let step=0;step<=60;step++){
      const phase=step*Math.PI/30;
      assert.deepEqual(fin(0,phase,1,side),root);
      let x=0;
      for(let j=0;j<=16;j++){
        const rib=fin(j/16,phase,1,side);
        assert.ok(rib.x>x && rib.bottom>=rib.top);
        x=rib.x;
      }
    }
    assert.notEqual(fin(1,0,0,side).top,fin(1,Math.PI,0,side).top);
  }
});
