// Drifted's original, fictional marine environments. Everything is placed
// in world metres, not pinned to the screen. These are atmospheric game
// scenes, not a scientific map of actual species distribution.
import {MAX_DEPTH,ZONES,fmt} from "./result.mjs";
const TAU=Math.PI*2,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const rgba=(c,a)=>"rgba("+c.join(",")+","+clamp(a,0,1)+")";
const mix=(a,b,p)=>a.map((v,i)=>Math.round(v+(b[i]-v)*p));
const smooth=p=>{p=clamp(p,0,1);return p*p*(3-2*p)};
export const BIOMES=Object.freeze([
  {id:"sunlight",at:0,end:200,step:72,forms:[],far:["ray"],light:[112,233,188],wall:.085},
  {id:"twilight",at:200,end:1000,step:120,forms:[],far:["ray"],light:[104,167,255],wall:.045},
  {id:"midnight",at:1000,end:4000,step:190,forms:[],far:[],light:[88,208,222],wall:.06},
  {id:"abyssal",at:4000,end:6000,step:175,forms:[],far:[],light:[232,153,112],wall:.17},
  {id:"hadal",at:6000,end:MAX_DEPTH+1,step:160,forms:[],far:[],light:[162,210,229],wall:.28}
].map(b=>Object.freeze({...b,forms:Object.freeze(b.forms),far:Object.freeze(b.far),light:Object.freeze(b.light)})));
export const biomeAt=d=>BIOMES.reduce((b,next)=>d>=next.at?next:b,BIOMES[0]);
export function biomeWeights(depth){
  const d=clamp(Number.isFinite(depth)?depth:0,0,MAX_DEPTH),weights=BIOMES.map(()=>0);
  // Blend across the boundary instead of cutting to a new background.
  for(let i=1;i<BIOMES.length;i++){
    const at=BIOMES[i].at,half=i===1?70:i===2?150:220;
    if(d>=at-half&&d<=at+half){const p=smooth((d-at+half)/(half*2));weights[i-1]=1-p;weights[i]=p;return weights}
  }
  weights[BIOMES.indexOf(biomeAt(d))]=1;return weights;
}
export function worldSeed(value){
  let h=2166136261;
  for(const ch of String(value)){h^=ch.codePointAt(0);h=Math.imul(h,16777619)}
  return h>>>0;
}
export function worldRandom(seed,n){
  let x=(seed+Math.imul(n+1,0x9e3779b9))>>>0;
  x=Math.imul(x^(x>>>16),0x21f0aaad);x=Math.imul(x^(x>>>15),0x735a2d97);
  return ((x^(x>>>15))>>>0)/4294967296;
}
export const WILDLIFE_LIMIT=1000;
const SIGHTINGS=[
  {at:450,kind:"ray",name:"A wandering ray"},
  {at:770,kind:"ray",name:"A wandering ray"},
  {at:860,kind:"ray",name:"A wandering ray"}
];
export function rareSighting(seed){
  if(worldRandom(seed,3021)>=.42)return null;
  const item=SIGHTINGS[Math.floor(worldRandom(seed,3022)*SIGHTINGS.length)];
  return {id:"sighting-"+item.kind,depth:item.at,kind:item.kind,label:item.name,
    side:worldRandom(seed,3023)<.5?0:1,scale:1.25,layer:"sighting",
    biome:biomeAt(item.at).id,phase:worldRandom(seed,3024)*TAU};
}
export function worldFeatures(min,max,seed){
  if(!Number.isFinite(min)||!Number.isFinite(max)||max<min)return [];
  min=Math.max(0,min);max=Math.min(WILDLIFE_LIMIT-1,max);
  const ray=rareSighting(seed);
  return ray&&ray.depth>=min&&ray.depth<=max?[ray]:[];
}
const projected=(d,depth,anchor,px)=>anchor+(d-depth)*px;
// Terrain remains anchored in depth even when the player stops.
// The canyon envelope narrows gradually, with locally irregular walls.
// Fractions are per side of the viewport and are artistic, not bathymetry.
const TRENCH_STOPS=[[0,.025],[200,.04],[650,.075],[1000,.11],[2000,.17],[3500,.245],[5000,.32],[6000,.365],[7000,.392],[MAX_DEPTH,.414]];
export function trenchEnvelope(worldDepth){
  const d=clamp(Number.isFinite(worldDepth)?worldDepth:0,0,MAX_DEPTH);
  for(let i=1;i<TRENCH_STOPS.length;i++){
    const [a,x]=TRENCH_STOPS[i-1],[b,y]=TRENCH_STOPS[i];
    if(d<=b)return x+(y-x)*smooth((d-a)/(b-a));
  }
  return TRENCH_STOPS[TRENCH_STOPS.length-1][1];
}
function rockNoise(d,step,seed){
  const cell=Math.floor(d/step),t=(d/step)-cell;
  const a=worldRandom(seed,cell)*2-1,b=worldRandom(seed,cell+1)*2-1;
  return a+(b-a)*t;
}
export function terrainWidth(worldDepth,side,layer){
  const d=clamp(worldDepth,0,MAX_DEPTH),base=trenchEnvelope(d);
  // Continuous cliff shelves in world metres, never tiled screen geometry.
  const seed=12487+side*2049;
  const relief=(.023*rockNoise(d,205,seed)+.014*rockNoise(d,68,seed+87)+.007*rockNoise(d,22,seed+139))*smooth(d/850);
  const offset=layer===0?0:layer===1?.028:.052;
  return clamp(base+relief-offset,0,.435);
}
export function trenchChannel(worldDepth,width){
  return {left:width*terrainWidth(worldDepth,0,0),right:width*(1-terrainWidth(worldDepth,1,0))};
}
// Trench light radiates outward along the existing rock surfaces. The
// reveal has one smooth rise and decay, with no strobe or creature clones.
export const TRENCH_LIGHT_DURATION=3200;
export function trenchLightFrame(elapsed){
  const t=clamp(Number.isFinite(elapsed)?elapsed:0,0,TRENCH_LIGHT_DURATION);
  return {strength:smooth(t/420)*(1-smooth((t-1900)/1300)),reach:smooth(t/1150)};
}
export function trenchGlowAtY(frame,y,anchor,height){
  if(!frame||frame.strength<=0)return 0;
  const feather=Math.max(18,height*.13),extent=Math.max(anchor,height-anchor);
  return frame.strength*smooth((frame.reach*(extent+feather)+feather-Math.abs(y-anchor))/feather);
}
export function paintTerrain(c,{width:W,height:H,depth,anchor,px,palette,trenchLight=null}){
  const top=-18,bottom=H+24;
  const deep=smooth((depth-450)/1450),abyss=smooth((depth-2900)/3000);
  const gold=y=>trenchGlowAtY(trenchLight,y,anchor,H);
  const lit=trenchLight?.strength>0;
  for(const side of [0,1]){
    c.save();if(side){c.translate(W,0);c.scale(-1,1)}
    const edge=(y,layer=0)=>W*terrainWidth(depth+(y-anchor)/px,side,layer);
    // Far ridgeline, a shadowed cliff face, and nearer irregular rock.
    for(let layer=0;layer<3;layer++){
      c.beginPath();c.moveTo(0,top);
      for(let y=top;y<=bottom;y+=12)c.lineTo(edge(y,layer),y);
      c.lineTo(edge(bottom,layer),bottom);c.lineTo(0,bottom);c.closePath();
      const fill=c.createLinearGradient(0,0,Math.max(1,W*trenchEnvelope(depth)),0);
      const rock=mix([10,24,40],[25,24,44],abyss);
      const dark=mix(rock,[0,2,9],layer*.34);
      const illuminated=mix(mix(palette.water,palette.light,.12+deep*.1),rock,.65+layer*.08);
      fill.addColorStop(0,rgba(dark,.98));fill.addColorStop(.72,rgba(illuminated,.93));fill.addColorStop(1,rgba(mix(illuminated,rock,.34),.98));
      c.fillStyle=fill;c.fill();
      if(layer<2){
        c.beginPath();for(let y=top;y<=bottom;y+=12){const x=edge(y,layer);y===top?c.moveTo(x,y):c.lineTo(x,y)}
        c.strokeStyle=rgba(palette.light,(layer===0?.12:.06)*(.35+.65*deep));c.lineWidth=layer===0?1.4:1;c.stroke();
      }
    }
    if(lit){
      // Wash only the actual rock silhouette. The water is independently
      // lit by the ocean renderer, leaving the center clear for the answer.
      c.save();c.beginPath();c.moveTo(0,top);
      for(let y=top;y<=bottom;y+=10)c.lineTo(edge(y,0),y);
      c.lineTo(edge(bottom,0),bottom);c.lineTo(0,bottom);c.closePath();c.clip();
      const wash=c.createLinearGradient(0,0,0,H);
      for(let n=0;n<=24;n++){
        const y=H*n/24;wash.addColorStop(n/24,rgba([184,112,24],gold(y)*.30));
      }
      c.fillStyle=wash;c.fillRect(0,0,W,H);c.restore();
    }
    // Long, shaded facets run inside the cliffs. Their uneven world-depth
    // vertices make the rock read as a canyon face rather than a smooth tube.
    if(depth>450){
      const first=Math.max(0,Math.floor((depth-anchor/px)/83)*83);
      for(let d=first;d<=Math.min(MAX_DEPTH,depth+(H-anchor)/px+95);d+=83){
        const y=projected(d,depth,anchor,px),next=y+83*px;
        const key=Math.round(d/83),r=worldRandom(7712+side*137,key);
        const q=.40+r*.24;
        c.beginPath();c.moveTo(edge(y,0)*.91,y);
        c.lineTo(edge(y+21*px,0)*q,y+21*px);
        c.lineTo(edge(y+52*px,0)*(.22+r*.18),y+52*px);
        c.lineTo(edge(next,0)*(.80-r*.19),next);
        c.lineTo(edge(y+55*px,0)*.95,y+55*px);c.closePath();
        const gleam=gold(y+41*px);
        c.fillStyle=rgba(mix(mix(palette.light,[12,21,38],.64),[243,175,53],gleam*.85),(.14+.10*r)*deep+gleam*.15);c.fill();
        c.beginPath();c.moveTo(edge(y,0)*.91,y);
        c.lineTo(edge(y+21*px,0)*q,y+21*px);
        c.lineTo(edge(y+52*px,0)*(.22+r*.18),y+52*px);
        c.strokeStyle=rgba(mix([0,3,10],[255,183,55],gleam),.38*deep+gleam*.30);c.lineWidth=1.2+gleam*.7;c.stroke();
      }
    }
    // A restrained series of sloping mineral bands reveals the scale of
    // the canyon; all positions are tied to depth, not randomly animated.
    const first=Math.max(0,Math.floor((depth-anchor/px)/58)*58);
    for(let d=first;d<=Math.min(MAX_DEPTH,depth+(H-anchor)/px+40);d+=58){
      if(d<750)continue;
      const y=projected(d,depth,anchor,px),w=edge(y,0);
      if(w<15)continue;
      const drift=Math.sin(d/97+side*2)*12;
      c.beginPath();c.moveTo(0,y+drift+5);
      c.bezierCurveTo(w*.24,y-22+drift,w*.54,y+18-drift,w*.88,y-4);
      c.strokeStyle=rgba(palette.light,.05+.08*deep);c.lineWidth=.85;c.stroke();
      const g=gold(y);
      if(g>.002){
        // Illuminate the existing mineral bands, rather than spawning
        // unrelated geometry. Broad amber bloom plus narrow hot core.
        c.strokeStyle=rgba([255,166,34],g*.27);c.lineWidth=7;c.stroke();
        c.strokeStyle=rgba([255,219,112],g*.92);c.lineWidth=1.65;c.stroke();
        if(Math.round(d/58)%2===0&&w>45){
          const r=worldRandom(918+side*27,Math.round(d/58));
          c.beginPath();c.moveTo(w*.54,y+5-drift*.3);
          c.lineTo(w*(.58+r*.06),y-15);c.lineTo(w*(.70+r*.07),y-25);
          c.lineTo(w*(.73+r*.12),y-43);
          c.strokeStyle=rgba([255,184,58],g*.74);c.lineWidth=1.1;c.stroke();
        }
      }
      if(Math.round(d/58)%3===0){
        c.beginPath();c.moveTo(w*.32,y-11);c.lineTo(w*.44,y+10);c.lineTo(w*.65,y+17);
        c.strokeStyle=rgba([1,4,13],.56);c.lineWidth=1.5;c.stroke();
      }
    }
    if(lit){
      // A smooth golden seam follows the canyon's actual silhouette.
      const glow=c.createLinearGradient(0,0,0,H),core=c.createLinearGradient(0,0,0,H);
      for(let n=0;n<=24;n++){
        const a=gold(H*n/24);glow.addColorStop(n/24,rgba([255,173,36],a*.24));
        core.addColorStop(n/24,rgba([255,224,135],a*.87));
      }
      c.beginPath();for(let y=top;y<=bottom;y+=10){const x=edge(y,0);y===top?c.moveTo(x,y):c.lineTo(x,y)}
      c.strokeStyle=glow;c.lineWidth=11;c.stroke();
      c.strokeStyle=core;c.lineWidth=2.2;c.stroke();
    }
    c.restore();
  }
}
export function paintWorld(c,{width:W,height:H,depth,anchor,px,seed,time=0,reduced=false}){
  const fade=1-smooth((depth-700)/450);if(fade<=0)return;
  const t=reduced?0:time,farPx=px*.64,base=clamp(Math.min(W,H)/440,.64,1.55);
  for(const f of worldFeatures(depth-anchor/farPx-120/farPx,depth+(H-anchor)/farPx+120/farPx,seed)){
    const y=projected(f.depth,depth,anchor,farPx);
    if(y<-120||y>H+120)continue;
    const x=W*(f.side?.80:.20)+Math.sin(t*.00022+f.phase)*W*.022;
    const flap=(reduced?0:Math.sin(t*.0012+f.phase))*7;
    const alpha=.28*fade,ink=biomeAt(f.depth).light;
    c.save();c.translate(x,y);c.scale(base*f.scale*(f.side?-1:1),base*f.scale);
    c.beginPath();c.moveTo(0,-24);c.bezierCurveTo(-28,-42,-74,-19,-96,12+flap);
    c.quadraticCurveTo(-45,-4,-24,22);c.quadraticCurveTo(0,36,24,22);
    c.quadraticCurveTo(45,-4,96,12+flap);c.bezierCurveTo(74,-19,28,-42,0,-24);c.closePath();
    c.fillStyle=rgba(ink,alpha*.18);c.fill();c.strokeStyle=rgba(ink,alpha*.6);c.lineWidth=1;c.stroke();
    c.beginPath();c.moveTo(0,31);c.bezierCurveTo(10,44,-20,58,-3,83);c.stroke();c.restore();
  }
}
export function paintBoundaries(c,{width:W,height:H,depth,anchor,px}){
  for(const z of ZONES.slice(1)){
    const y=projected(z.at,depth,anchor,px);if(y<45||y>H-35)continue;
    const ink=biomeAt(z.at).light,alpha=.52;
    c.strokeStyle=rgba(ink,alpha*.6);c.lineWidth=1;
    const start=W<650?24:W*.08,end=W<650?W*.24:W*.29;
    c.beginPath();c.moveTo(start,y);c.lineTo(end,y);c.moveTo(W*.77,y);c.lineTo(W-20,y);c.stroke();
    if(W>=650){c.fillStyle=rgba(ink,alpha);c.font='10px ui-monospace,monospace';c.textAlign="left";c.fillText(z.name.toUpperCase()+" · "+fmt(z.at)+" m",start+12,y-7)}
  }
}
