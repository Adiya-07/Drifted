// Drifted's original, fictional marine environments. Everything is placed
// in world metres, not pinned to the screen. These are atmospheric game
// scenes, not a scientific map of actual species distribution.
import {MAX_DEPTH,ZONES,fmt} from "./result.mjs";
const TAU=Math.PI*2,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const rgba=(c,a)=>"rgba("+c.join(",")+","+clamp(a,0,1)+")";
const mix=(a,b,p)=>a.map((v,i)=>Math.round(v+(b[i]-v)*p));
const smooth=p=>{p=clamp(p,0,1);return p*p*(3-2*p)};
export const BIOMES=Object.freeze([
  {id:"sunlight",at:0,end:200,step:72,forms:["kelp","coral"],far:["ray"],light:[112,233,188],wall:.085},
  {id:"twilight",at:200,end:1000,step:120,forms:["jellyBloom","comb"],far:["ray","jellyBloom"],light:[104,167,255],wall:.045},
  {id:"midnight",at:1000,end:4000,step:190,forms:["lantern","angler","colony"],far:["squid","lantern"],light:[88,208,222],wall:.06},
  {id:"abyssal",at:4000,end:6000,step:175,forms:["vent","sponge","chimney"],far:["colony","squid"],light:[232,153,112],wall:.17},
  {id:"hadal",at:6000,end:MAX_DEPTH+1,step:160,forms:["anemone","sponge","ridge"],far:["ghost","amphipods"],light:[162,210,229],wall:.28}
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
const LANDMARKS=[
  {id:"kelp-garden",at:115,kind:"kelp",side:0,scale:1.75},
  {id:"moon-bloom",at:620,kind:"jellyBloom",side:1,scale:1.65},
  {id:"lantern-current",at:1480,kind:"lantern",side:0,scale:1.7},
  {id:"quiet-colony",at:3020,kind:"colony",side:1,scale:1.5},
  {id:"vent-field",at:4390,kind:"vent",side:0,scale:1.8},
  {id:"glass-garden",at:5480,kind:"sponge",side:1,scale:1.55},
  {id:"hadal-gate",at:6110,kind:"ridge",side:1,scale:1.8},
  {id:"pale-garden",at:6680,kind:"anemone",side:0,scale:1.65}
];
const SIGHTINGS=[
  {at:770,kind:"ray",name:"A wandering ray"},
  {at:1690,kind:"squid",name:"A distant squid"},
  {at:2790,kind:"colony",name:"A drifting light colony"},
  {at:4760,kind:"ghost",name:"A pale jelly"},
  {at:6410,kind:"squid",name:"A shadow in the trench"}
];
export function rareSighting(seed){
  if(worldRandom(seed,3021)>=.42)return null;
  const item=SIGHTINGS[Math.floor(worldRandom(seed,3022)*SIGHTINGS.length)];
  return {id:"sighting-"+item.kind,depth:item.at,kind:item.kind,label:item.name,side:worldRandom(seed,3023)<.5?0:1,scale:2.1,layer:"sighting",biome:biomeAt(item.at).id,phase:worldRandom(seed,3024)*TAU};
}
export function worldFeatures(min,max,seed){
  if(!Number.isFinite(min)||!Number.isFinite(max)||max<min)return [];
  min=Math.max(0,min);max=Math.min(MAX_DEPTH,max);
  const result=[],rare=rareSighting(seed);
  for(let z=0;z<BIOMES.length;z++){
    const b=BIOMES[z];
    if(max<b.at||min>=b.end)continue;
    const first=Math.max(0,Math.floor((min-b.at)/b.step)-1),last=Math.min(Math.ceil((b.end-b.at)/b.step)-1,Math.ceil((max-b.at)/b.step));
    for(let i=first;i<=last;i++){
      const key=z*1000+i*13,d=b.at+i*b.step+b.step*(.24+.45*worldRandom(seed,key));
      if(d>=b.end||d>MAX_DEPTH)continue;
      // Keep authored landmark silhouettes uncluttered.
      if(LANDMARKS.some(l=>Math.abs(l.at-d)<b.step*.35))continue;
      const side=(i+z)%2;
      if(d>=min&&d<=max&&!(rare&&rare.side===side&&Math.abs(rare.depth-d)<72))result.push({id:b.id+"-"+i,depth:d,kind:b.forms[Math.floor(worldRandom(seed,key+1)*b.forms.length)],side,
        scale:.75+worldRandom(seed,key+2)*.65,phase:worldRandom(seed,key+3)*TAU,layer:"near",biome:b.id});
      if(i%2===0&&d+28<b.end&&d+28>=min&&d+28<=max){
        const farDepth=d+28;
        result.push({id:b.id+"-far-"+i,depth:farDepth,kind:b.far[Math.floor(worldRandom(seed,key+4)*b.far.length)],side:1-side,
          scale:.8+worldRandom(seed,key+5)*.5,phase:worldRandom(seed,key+6)*TAU,layer:"far",biome:b.id});
      }
    }
  }
  for(const l of LANDMARKS)if(l.at>=min&&l.at<=max)result.push({id:l.id,depth:l.at,kind:l.kind,side:l.side,scale:l.scale,layer:"landmark",phase:worldRandom(seed,l.at)*TAU,biome:biomeAt(l.at).id});
  if(rare&&rare.depth>=min&&rare.depth<=max)result.push(rare);
  return result.sort((a,b)=>a.depth-b.depth||a.id.localeCompare(b.id));
}
const projected=(d,depth,anchor,px)=>anchor+(d-depth)*px;
// Terrain remains anchored in depth even when the player stops.
export function terrainWidth(worldDepth,side,layer){
  const d=clamp(worldDepth,0,MAX_DEPTH),weights=biomeWeights(d);
  const base=weights.reduce((s,w,i)=>s+w*BIOMES[i].wall,0);
  const ridge=.72+.18*Math.sin(d/108+side*2.1+layer*.8)+.12*Math.cos(d/31+layer*1.7);
  return base*ridge*(layer===0?1.35:.77);
}
export function paintTerrain(c,{width:W,height:H,depth,anchor,px,palette}){
  for(const side of [0,1]){
    c.save();if(side){c.translate(W,0);c.scale(-1,1)}
    for(let layer=0;layer<2;layer++){
      c.beginPath();c.moveTo(0,-12);
      for(let y=-12;y<=H+24;y+=18){
        const d=depth+(y-anchor)/px;
        const edge=Math.min(W*.33,W*terrainWidth(d,side,layer));
        c.lineTo(edge,y);
      }
      c.lineTo(0,H+24);c.closePath();
      c.fillStyle=rgba(mix(palette.water,[0,5,14],layer?.91:.70),layer?.89:.64);c.fill();
      if(layer===0){
        c.beginPath();
        for(let y=-12;y<=H+24;y+=18){const d=depth+(y-anchor)/px,x=Math.min(W*.33,W*terrainWidth(d,side,0));y===-12?c.moveTo(x,y):c.lineTo(x,y)}
        c.strokeStyle=rgba(palette.light,.12);c.lineWidth=1;c.stroke();
      }
    }
    // Faint geological strata inside the walls, aligned to world metres.
    const first=Math.max(0,Math.floor((depth-anchor/px)/46)*46);
    for(let d=first;d<=Math.min(MAX_DEPTH,depth+(H-anchor)/px+40);d+=46){
      const y=projected(d,depth,anchor,px),edge=Math.min(W*.33,W*terrainWidth(d,side,1));
      if(edge<10||d<3200)continue;
      c.beginPath();c.moveTo(0,y+6);c.bezierCurveTo(edge*.25,y-12,edge*.64,y+9,edge*.95,y-4);
      c.strokeStyle=rgba(palette.light,.09+.06*clamp((d-4000)/2000,0,1));c.lineWidth=.8;c.stroke();
    }
    c.restore();
  }
}
function paintCreature(c,f,t,alpha){
  const b=BIOMES.find(b=>b.id===f.biome)??BIOMES[0],ink=b.light,phase=f.phase,pulse=Math.sin(t*.0012+phase),sway=Math.sin(t*.00065+phase);
  const tone=(a=.6)=>rgba(ink,a*alpha);
  const darkness=(a=.8)=>rgba([4,15,27],a*alpha);
  const begin=(x,y)=>{c.beginPath();c.moveTo(x,y)};
  const stroke=(w=1,a=.6)=>{c.strokeStyle=tone(a);c.lineWidth=w;c.stroke()};
  const fill=(a=.18,edge=.6,w=1)=>{c.closePath();c.fillStyle=tone(a);c.fill();stroke(w,edge)};
  const dot=(x,y,r=1.5,a=.95)=>{c.fillStyle=tone(a);c.beginPath();c.arc(x,y,r,0,TAU);c.fill()};
  const oval=(x,y,rx,ry,rot=0,a=.15,edge=.6)=>{c.beginPath();c.ellipse(x,y,rx,ry,rot,0,TAU);c.fillStyle=tone(a);c.fill();stroke(1,edge)};
  const halo=(x,y,r,a=.23)=>{const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,tone(a));g.addColorStop(1,tone(0));c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2)};
  c.lineJoin="round";c.lineCap="round";
  if(f.kind==="kelp"){
    // Tall layered fronds with broad blades, unlike the pelagic life below.
    begin(-76,80);c.quadraticCurveTo(-62,58,-38,48);c.quadraticCurveTo(-11,53,15,41);c.quadraticCurveTo(40,47,67,66);c.lineTo(89,80);c.closePath();c.fillStyle=darkness(.88);c.fill();
    for(let i=0;i<8;i++){
      const x=-51+i*15,h=58+25*Math.sin(i*1.9+phase),lean=9*Math.sin(i+phase)+sway*7;
      begin(x,62);c.bezierCurveTo(x-8,35,x+lean*1.4,4,x+lean,-h*.55);stroke(2.5,.67);
      for(let j=1;j<=4;j++){
        const y=55-j*(h+10)/5,xx=x+lean*j/5,dir=(i+j)%2?1:-1;
        begin(xx,y);c.quadraticCurveTo(xx+dir*28,y-6,xx+dir*19,y-20);c.quadraticCurveTo(xx+dir*1,y-13,xx,y);fill(.31,.55,.7);
      }
    }
  }else if(f.kind==="coral"||f.kind==="anemone"){
    const pale=f.kind==="anemone";
    begin(-68,64);c.quadraticCurveTo(-64,32,-40,26);c.quadraticCurveTo(-16,36,6,34);c.quadraticCurveTo(32,22,44,22);c.quadraticCurveTo(67,34,72,64);c.closePath();c.fillStyle=darkness(.88);c.fill();
    for(let j=0;j<5;j++){
      const x=-46+j*23,y=38+Math.sin(j*2)*8,h=20+9*Math.sin(j+phase);
      if(pale){
        halo(x,y-10,32,.13);for(let i=0;i<9;i++){const a=i*Math.PI/8;begin(x,y);c.quadraticCurveTo(x+Math.cos(a)*h*.8,y-Math.sin(a)*h*.9,x+Math.cos(a)*(h+10),y-Math.sin(a)*h-5);stroke(1.5,.7);dot(x+Math.cos(a)*(h+10),y-Math.sin(a)*h-5,1.5,.7)}
      }else{
        begin(x,y);c.quadraticCurveTo(x+5,y-14,x+sway*5,y-h-14);stroke(3,.68);
        for(let i=0;i<3;i++){const yy=y-i*8-7;for(const d of [-1,1]){begin(x,yy);c.quadraticCurveTo(x+d*10,yy-6,x+d*(11-i),yy-12);stroke(1.8,.7);dot(x+d*(11-i),yy-12,1.6,.64)}}
      }
    }
  }else if(f.kind==="jellyBloom"||f.kind==="ghost"){
    const count=f.kind==="ghost"?1:4;
    for(let j=0;j<count;j++){
      c.save();c.translate(count===1?0:(j%2?28:-24)+(j>1?13:-12),count===1?0:-45+j*32);const r=count===1?43:17+j%2*8,p=1+pulse*.07;
      halo(0,0,r*2,.19);
      begin(-r,1);c.bezierCurveTo(-r,-r*p,r,-r*p,r,1);c.quadraticCurveTo(0,r*.37,-r,1);fill(.20,.78,1.3);
      for(let i=-3;i<=3;i++){const x=i*r/4;begin(x,4);c.bezierCurveTo(x+sway*r*.45,r*.6,x-r*.4,r*1.1,x+sway*r*.25,r*1.55);stroke(.85,.55)}
      begin(-r*.72,0);c.quadraticCurveTo(0,r*.15,r*.72,0);stroke(1.2,.88);dot(0,-r*.37,2.5);
      c.restore();
    }
  }else if(f.kind==="comb"){
    for(let j=0;j<3;j++){
      c.save();c.translate((j-1)*32,-18+j*20);c.rotate((j-1)*.25);
      oval(0,0,17,30,0,.12,.7);
      for(let k=-2;k<=2;k++){begin(0,-29);c.bezierCurveTo(k*13,-10,k*13,10,0,29);stroke(.9,.62);for(let i=0;i<7;i++){const a=i/6;dot(k*9*Math.sin(a*Math.PI),-27+a*54,1.35,.8)}}
      c.restore();
    }
  }else if(f.kind==="ray"){
    // A large passing animal, distinct from the small amber player ray.
    const flap=pulse*7;
    begin(0,-24);c.bezierCurveTo(-28,-42,-74,-19,-96,12+flap);c.quadraticCurveTo(-45,-4,-24,22);c.quadraticCurveTo(0,36,24,22);c.quadraticCurveTo(45,-4,96,12+flap);c.bezierCurveTo(74,-19,28,-42,0,-24);fill(.11,.45,1.2);
    begin(0,31);c.bezierCurveTo(10,44,-20,58,-3,83);stroke(1.4,.5);
    for(const d of [-1,1]){begin(d*8,-20);c.quadraticCurveTo(d*23,7,d*70,8+flap);stroke(.85,.32)}
  }else if(f.kind==="lantern"){
    // A local current of clearly lit photophores, not the shallow fish shoals.
    for(let j=0;j<13;j++){
      const row=Math.floor(j/4),x=-62+(j%4)*28+row*12+Math.sin(j*2.2+phase)*10+sway*3,y=-48+row*25+Math.sin(j+phase)*12-(j%4)*4,r=5.5+(j%3)*2.1;
      c.save();c.translate(x,y);c.rotate(-.19);
      begin(r,0);c.quadraticCurveTo(0,-r*.65,-r,-2);c.lineTo(-r*1.65,-r*.6);c.lineTo(-r*1.42,0);c.lineTo(-r*1.65,r*.6);c.lineTo(-r,2);c.quadraticCurveTo(0,r*.65,r,0);fill(.16,.35,.7);
      for(let k=0;k<4;k++)dot(-r*.6+k*r*.35,r*.2,1.1,.95);
      c.restore();
    }
  }else if(f.kind==="angler"){
    halo(27,-52,31,.27);
    begin(46,-5);c.bezierCurveTo(17,-39,-40,-38,-53,-3);c.lineTo(-70,-23);c.lineTo(-65,0);c.lineTo(-70,21);c.lineTo(-52,13);c.bezierCurveTo(-25,47,20,35,47,13);c.lineTo(9,10);c.quadraticCurveTo(19,6,46,-5);fill(.20,.58,1.1);
    begin(-3,-30);c.bezierCurveTo(0,-65,34,-68,27,-52);stroke(1.3,.82);dot(27,-52,4.6,1);
    dot(21,-9,3.8);for(let i=0;i<5;i++){begin(12+i*6,10);c.lineTo(15+i*6,4);c.lineTo(18+i*6,10);stroke(.8,.6)}
  }else if(f.kind==="colony"){
    begin(0,-71);for(let i=0;i<=20;i++)c.lineTo(Math.sin(i*.47+phase+sway)*18,-71+i*7);stroke(.9,.55);
    for(let i=0;i<18;i++){
      const x=Math.sin(i*.52+phase+sway)*20,y=-63+i*7.1,r=4.1*(1-i/35);
      if(i%4===0)halo(x,y,18,.15);
      oval(x,y,r*1.45,r,.3,.26,.7);dot(x,y,r*.38,.9);
      begin(x,y+2);c.quadraticCurveTo(x+16,y+9,x+11,y+19);stroke(.65,.42);
    }
  }else if(f.kind==="squid"){
    // Distant silhouettes have restrained light, especially in the trench.
    begin(0,-68);c.bezierCurveTo(-20,-50,-34,-18,-20,17);c.quadraticCurveTo(0,27,20,17);c.bezierCurveTo(34,-18,20,-50,0,-68);fill(.10,.45,1.4);
    for(const d of [-1,1]){begin(d*3,-56);c.quadraticCurveTo(d*44,-44,d*32,-15);c.lineTo(d*19,-8);fill(.08,.33)}
    for(let i=-3;i<=3;i++){const x=i*5;begin(x,19);c.bezierCurveTo(x*2+sway*6,38,x*3-sway*9,50,x*4+Math.sin(i+phase)*11,60+Math.abs(i)*6);stroke(i%2?1.8:1.3,.53)}
    dot(-8,8,2.4,.6);dot(8,8,2.4,.6);
  }else if(f.kind==="vent"||f.kind==="chimney"){
    const count=f.kind==="vent"?4:2;
    begin(-78,80);c.quadraticCurveTo(-71,50,-56,47);c.lineTo(-34,39);c.quadraticCurveTo(-3,48,14,32);c.lineTo(42,39);c.quadraticCurveTo(63,45,81,80);c.closePath();c.fillStyle=darkness(.95);c.fill();
    for(let j=0;j<count;j++){
      const x=-47+j*30,h=40+19*Math.sin(j*1.7+phase),y=54-h;
      begin(x-15,56);c.lineTo(x-11,y+23);c.lineTo(x-13,y+15);c.lineTo(x-7,y+7);c.lineTo(x-9,y);c.lineTo(x+3,y-3);c.lineTo(x+10,y+2);c.lineTo(x+7,y+12);c.lineTo(x+14,y+21);c.lineTo(x+11,y+32);c.lineTo(x+18,56);
      c.closePath();
      const stone=c.createLinearGradient(x-16,y,x+18,y+5);stone.addColorStop(0,darkness(.97));stone.addColorStop(.6,tone(.16));stone.addColorStop(1,darkness(.94));c.fillStyle=stone;c.fill();
      begin(x-8,y+4);c.lineTo(x-10,y+19);c.lineTo(x-7,y+29);c.lineTo(x-13,54);stroke(1.15,.39);
      oval(x,y-1,8,3,0,.13,.55);halo(x,y-4,30,.23);
      // Soft mineral plumes rise from the chimney mouths; no lava/fire.
      for(let k=0;k<7;k++){const yy=y-7-k*9,xx=x+sway*(k+2)*1.7+Math.sin(k*.6+j)*6;halo(xx,yy,9+k*2,.09*(1-k/8));dot(xx,yy,1.1,.37*(1-k/8))}
    }
  }else if(f.kind==="sponge"){
    for(let j=0;j<3;j++){
      c.save();c.translate(-40+j*40,16+Math.sin(j*2)*12);c.rotate((j-1)*.13);const h=j===1?70:49,w=j===1?23:18;
      begin(-w,-h/2);c.quadraticCurveTo(-w*.7,h*.28,-8,h*.5);c.lineTo(8,h*.5);c.quadraticCurveTo(w*.7,h*.28,w,-h/2);fill(.07,.7);
      oval(0,-h/2,w,5,0,.07,.8);
      for(let k=-3;k<=3;k++){begin(k*w/3,-h/2);c.lineTo(k*8/3,h*.5);stroke(.75,.45)}
      for(let y=-h/2+6;y<h/2;y+=9){const r=w-(y+h/2)*(w-8)/h;begin(-r,y);c.quadraticCurveTo(0,y+5,r,y);stroke(.7,.6)}
      c.restore();
    }
  }else if(f.kind==="ridge"){
    // A massive sidewall spur, with layered contours and mineral seams,
    // rather than a standalone geometric boulder.
    begin(-95,-78);c.lineTo(-66,-65);c.lineTo(-48,-47);c.lineTo(-27,-50);c.lineTo(-10,-22);c.lineTo(12,-15);c.lineTo(24,6);c.lineTo(49,16);c.lineTo(69,45);c.lineTo(85,59);c.lineTo(91,79);c.lineTo(-102,79);
    c.closePath();c.fillStyle=darkness(.97);c.fill();
    begin(-90,-68);c.lineTo(-55,-46);c.lineTo(-28,-40);c.lineTo(-12,-13);c.lineTo(11,1);c.lineTo(20,22);c.lineTo(44,29);c.lineTo(67,60);stroke(2,.36);
    for(let j=0;j<6;j++){const y=-36+j*17;begin(-92,y);c.quadraticCurveTo(-53,y-17,-25,y+4);c.lineTo(0+j*8,y+8);stroke(1,.22);if(j%2===0)dot(0+j*8,y+8,1.6,.55)}
  }else if(f.kind==="amphipods"){
    for(let j=0;j<6;j++){
      c.save();c.translate(-50+j*20,Math.sin(j*2+phase)*26);
      oval(0,0,10,5,-.25,.12,.64);for(let i=-2;i<3;i++){begin(i*3,3);c.lineTo(i*3-3,10);stroke(.8,.45)}
      begin(7,-3);c.quadraticCurveTo(15,-5,17,-11);stroke(.8,.52);dot(5,-1,1,.78);c.restore();
    }
  }
}
export function paintWorld(c,{width:W,height:H,depth,anchor,px,seed,time=0,reduced=false}){
  const t=reduced?0:time,base=clamp(Math.min(W,H)/440,.64,1.55);
  const farPx=px*.64,margin=220/farPx,min=depth-anchor/farPx-margin,max=depth+(H-anchor)/farPx+margin;
  const features=worldFeatures(min,max,seed),ordered=[...features].sort((a,b)=>(a.layer==="far"?0:1)-(b.layer==="far"?0:1));
  for(const f of ordered){
    const far=f.layer==="far",sighting=f.layer==="sighting",landmark=f.layer==="landmark",y=projected(f.depth,depth,anchor,far?farPx:px);
    if(y<-220||y>H+220)continue;
    const lane=f.side?1:0,attached=["kelp","coral","vent","chimney","sponge","anemone","ridge"].includes(f.kind),sideX=attached?(lane?.88:.12):(lane?.82:.18);
    const shift=far?Math.sin(t*.00022+f.phase)*W*.026:Math.sin(t*.0004+f.phase)*W*.008;
    const x=W*(sideX+(far?(lane?-.07:.07):0))+shift;
    const scale=base*f.scale*(far?.70:1)*(W<650?.74:1),alpha=far?.32:sighting?.82:landmark?.80:.61;
    c.save();c.translate(x,y);c.scale(scale*(lane?-1:1),scale);
    paintCreature(c,f,t,alpha);c.restore();
    // Ambient sightings aren't unlocks and never block gameplay. Only label
    // a passing encounter when its position is comfortably on screen.
    if(sighting&&y>H*.16&&y<H*.77){
      const labelX=clamp(x,W<650?61:100,W-(W<650?61:100));
      const labelY=Math.min(H-32,y+Math.min(145,scale*88));
      c.fillStyle=rgba([200,225,230],.82);c.font='10px ui-monospace,monospace';c.textAlign="center";
      c.fillText("SIGHTING",labelX,labelY,W<650?104:180);
      c.fillStyle=rgba([184,213,225],.74);c.fillText(f.label,labelX,labelY+12,W<650?114:190);
    }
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
