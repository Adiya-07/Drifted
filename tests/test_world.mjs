import {test} from "node:test";
import assert from "node:assert/strict";
import {BIOMES,biomeAt,biomeWeights,worldSeed,worldRandom,worldFeatures,rareSighting,terrainWidth,paintTerrain,paintWorld,paintBoundaries} from "../frontend/world.mjs";
import {ZONES,MAX_DEPTH} from "../frontend/result.mjs";
import {oceanPalette} from "../frontend/ocean.mjs";
test("all five ocean biomes match the game's established zone thresholds",()=>{
  assert.deepEqual(BIOMES.map(b=>b.at),ZONES.map(z=>z.at));
  assert.deepEqual([0,199,200,999,1000,3999,4000,5999,6000,10000].map(d=>biomeAt(d).id),
    ["sunlight","sunlight","twilight","twilight","midnight","midnight","abyssal","abyssal","hadal","hadal"]);
  const expected=["kelp","jellyBloom","lantern","vent","ridge"];
  for(let i=0;i<5;i++)assert.ok(BIOMES[i].forms.includes(expected[i]));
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
  assert.notDeepEqual(worldFeatures(0,MAX_DEPTH,b),all);
  assert.equal(new Set(all.map(f=>f.id)).size,all.length);
  assert.ok(all.every(f=>f.depth>=0&&f.depth<=MAX_DEPTH&&biomeAt(f.depth).id===f.biome));
  for(const zone of BIOMES)assert.ok(all.some(f=>f.biome===zone.id&&f.layer==="landmark"));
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
    if(rare){count++;kinds.add(rare.kind);assert.deepEqual(sightings[0],rare);assert.ok(rare.depth>200&&rare.depth<=7000)}
  }
  assert.ok(count>85&&count<165);assert.ok(kinds.size>=4);
});
test("all environments, boundaries and terrain render through the canvas API",()=>{
  const gradient={addColorStop(){}},calls=new Map();
  const ctx=new Proxy({},{get(o,k){if(k in o)return o[k];return (...args)=>{calls.set(k,(calls.get(k)||0)+1);if(k==="createRadialGradient"||k==="createLinearGradient")return gradient}}});
  for(const [width,height] of [[1280,800],[390,844]])for(const depth of [100,620,1480,2300,3020,4390,5480,6110,6680]){
    const args={width,height,depth,anchor:height*.34,px:2,seed:worldSeed("demo"),time:3500,palette:oceanPalette(depth)};
    paintTerrain(ctx,args);paintWorld(ctx,args);paintWorld(ctx,{...args,reduced:true});paintBoundaries(ctx,args);
  }
  assert.ok(calls.get("bezierCurveTo")>50);assert.ok(calls.get("createRadialGradient")>10);assert.ok(calls.get("fillText")>0);
});
