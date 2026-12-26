import {test} from "node:test";
import assert from "node:assert/strict";
import {BIOMES,biomeAt,biomeWeights,worldSeed,worldRandom,worldFeatures,rareSighting,terrainWidth,trenchEnvelope,trenchChannel,WILDLIFE_LIMIT,paintTerrain,paintWorld,paintBoundaries} from "../frontend/world.mjs";
import {ZONES,MAX_DEPTH} from "../frontend/result.mjs";
import {oceanPalette} from "../frontend/ocean.mjs";
test("all five ocean biomes match the game's established zone thresholds",()=>{
  assert.deepEqual(BIOMES.map(b=>b.at),ZONES.map(z=>z.at));
  assert.deepEqual([0,199,200,999,1000,3999,4000,5999,6000,10000].map(d=>biomeAt(d).id),
    ["sunlight","sunlight","twilight","twilight","midnight","midnight","abyssal","abyssal","hadal","hadal"]);
  assert.ok(BIOMES.every(b=>b.forms.length===0));assert.ok(BIOMES[0].far.includes("ray"));
  assert.ok(BIOMES.slice(2).every(b=>b.forms.length===0&&b.far.length===0));
});
test("biome light and terrain blend continuously across each boundary",()=>{
  for(let d=0;d<=MAX_DEPTH;d+=17){
    const w=biomeWeights(d);assert.ok(w.every(x=>x>=0&&x<=1));assert.ok(Math.abs(w.reduce((a,b)=>a+b,0)-1)<1e-9);
    for(const side of [0,1])for(const l of [0,1])assert.ok(terrainWidth(d,side,l)>=0&&terrainWidth(d,side,l)<.5);
  }
  for(const z of ZONES.slice(1)){
    const before=biomeWeights(z.at-1),after=biomeWeights(z.at+1);
    assert.ok(before.every((v,i)=>Math.abs(v-after[i])<.03));
    assert.ok(Math.abs(terrainWidth(z.at-1,0,0)-terrainWidth(z.at+1,0,0))<.02);
  }
  assert.ok(terrainWidth(6700,0,0)>terrainWidth(600,0,0));
});
test("world layout is reproducible for the same seed, but varies for different dives",()=>{
  const a=worldSeed("daily:2026-12-25"),b=worldSeed("practice:other");
  assert.equal(a,worldSeed("daily:2026-12-25"));assert.notEqual(a,b);
  assert.ok(worldRandom(a,1)>=0&&worldRandom(a,1)<1);
  const all=worldFeatures(0,MAX_DEPTH,a);
  assert.deepEqual(worldFeatures(0,MAX_DEPTH,a),all);
  assert.ok(Array.from({length:12},(_,i)=>worldFeatures(0,MAX_DEPTH,worldSeed("other"+i))).some(layout=>JSON.stringify(layout)!==JSON.stringify(all)));
  assert.equal(new Set(all.map(f=>f.id)).size,all.length);
  assert.ok(all.every(f=>f.depth>=0&&f.depth<=MAX_DEPTH&&biomeAt(f.depth).id===f.biome));
  assert.ok(all.every(f=>f.kind==="ray"));
  assert.ok(all.every(f=>f.depth<WILDLIFE_LIMIT));assert.deepEqual(worldFeatures(1000,MAX_DEPTH,a),[]);
});
test("visible feature queries select fixed coordinates, not moving screen-bound decorations",()=>{
  for(let i=0;i<7;i++){
    const seed=worldSeed("test-"+i),all=worldFeatures(0,MAX_DEPTH,seed);
    for(let min=0;min<MAX_DEPTH;min+=137){
      const max=Math.min(MAX_DEPTH,min+341);
      assert.deepEqual(worldFeatures(min,max,seed),all.filter(f=>f.depth>=min&&f.depth<=max));
    }
  }
  assert.deepEqual(worldFeatures(900,100,1),[]);assert.deepEqual(worldFeatures(NaN,500,1),[]);
});
test("occasional sightings are deterministic, limited to one per dive, and don't depend on rarity",()=>{
  let count=0;const kinds=new Set();
  for(let i=0;i<300;i++){
    const seed=worldSeed("dive:"+i),rare=rareSighting(seed);
    assert.deepEqual(rare,rareSighting(seed));
    const all=worldFeatures(0,MAX_DEPTH,seed),sightings=all.filter(f=>f.layer==="sighting");
    assert.equal(sightings.length,rare?1:0);
    if(rare){count++;kinds.add(rare.kind);assert.deepEqual(sightings[0],rare);assert.ok(rare.depth>200&&rare.depth<WILDLIFE_LIMIT)}
  }
  assert.ok(count>85&&count<165);assert.deepEqual([...kinds],["ray"]);
});
test("all environments, boundaries and terrain render through the canvas API",()=>{
  const gradient={addColorStop(){}},calls=new Map();
  const ctx=new Proxy({},{get(o,k){if(k in o)return o[k];return (...args)=>{calls.set(k,(calls.get(k)||0)+1);if(k==="createRadialGradient"||k==="createLinearGradient")return gradient}}});
  for(const [width,height] of [[1280,800],[390,844]])for(const depth of [100,620,1480,2300,3020,4390,5480,6110,6680]){
    const args={width,height,depth,anchor:height*.34,px:2,seed:worldSeed("demo"),time:3500,palette:oceanPalette(depth)};
    paintTerrain(ctx,args);paintWorld(ctx,args);paintWorld(ctx,{...args,reduced:true});paintBoundaries(ctx,args);
  }
  assert.ok(calls.get("bezierCurveTo")>50);assert.ok(calls.get("createLinearGradient")>10);assert.ok(calls.get("fillText")>0);
});


test("Mariana-inspired canyon narrows monotonically at scale while leaving a traversable central gap",()=>{
  let previous=trenchEnvelope(0);
  for(let d=1;d<=MAX_DEPTH;d++){
    const envelope=trenchEnvelope(d);assert.ok(envelope>=previous);previous=envelope;
    for(const width of [320,390,1440]){
      const {left,right}=trenchChannel(d,width);
      assert.ok(left>=0&&right<=width&&right-left>=width*.12);
    }
  }
  for(const w of [390,1440]){
    const width=d=>{const c=trenchChannel(d,w);return c.right-c.left};
    assert.ok(width(0)>.90*w);assert.ok(width(3000)<.62*w);
    assert.ok(width(6500)<.33*w);assert.ok(width(7000)<width(4000));
  }
});
test("deep scenes render geological walls without spawning creature paths or sightings",()=>{
  let calls=0;
  const c=new Proxy({},{get:()=>()=>calls++});
  paintWorld(c,{width:390,height:844,depth:3000,anchor:280,px:2,seed:worldSeed("deep"),time:1000});
  assert.equal(calls,0);
});
