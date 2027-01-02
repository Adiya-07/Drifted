import {paintManta,skins,fin} from "./manta.mjs";
// Drifted's own dusk-to-trench scene. The camera follows the displayed depth,
// while fish occupy world coordinates (rather than being stuck to the screen).
import {MAX_DEPTH,zoneOf,fmt} from "./result.mjs";
import {EMBLEMS} from "./emblems.mjs";
import {worldSeed,biomeWeights,BIOMES,paintTerrain,paintWorld,paintBoundaries,trenchChannel,trenchLightFrame,trenchGlowAtY} from "./world.mjs";
const STOPS=[
  [0,[11,105,137],[115,249,237]],
  [200,[10,57,109],[68,204,255]],
  [1000,[9,24,63],[82,151,255]],
  [4000,[6,9,30],[148,101,245]],
  [6000,[8,7,21],[191,107,255]],
  [10000,[8,7,15],[171,182,202]]
];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const mix=(a,b,f)=>a.map((v,i)=>Math.round(v+(b[i]-v)*f));
const rgba=(c,a)=>"rgba("+c.join(",")+","+clamp(a,0,1)+")";
const rgb=c=>"rgb("+c.join(",")+")";
const fract=v=>v-Math.floor(v);
const noise=i=>fract(Math.sin(i*127.1+311.7)*43758.5453);
export function oceanPalette(depth){
  const d=clamp(Number.isFinite(depth)?depth:0,0,MAX_DEPTH);
  for(let i=1;i<STOPS.length;i++){const a=STOPS[i-1],b=STOPS[i];if(d<=b[0]){const f=(d-a[0])/(b[0]-a[0]);return {water:mix(a[1],b[1],f),light:mix(a[2],b[2],f)}}}
  return {water:STOPS[STOPS.length-1][1],light:STOPS[STOPS.length-1][2]};
}
// Gradual environment changes tied to actual depth, never the player's score tier.
export function depthAtmosphere(depth){
  const d=clamp(Number.isFinite(depth)?depth:0,0,MAX_DEPTH);
  return {sun:clamp(1-d/900,0,1),
    biolume:clamp((d-200)/1500,0,1),
    abyss:clamp((d-1800)/2600,0,1),
    hadal:clamp((d-4700)/1800,0,1)};
}
export function celebrationFrame(kind,elapsed){
  const intensity=Object.prototype.hasOwnProperty.call(EMBLEMS,kind)?EMBLEMS[kind].intensity:0;
  const duration=intensity===5?3200:intensity===4?2400:intensity===3?1450:850;
  const p=clamp(elapsed/duration,0,1);
  return {intensity,duration,progress:p,fade:(1-p)*(1-p),
    particles:intensity===5?0:intensity===4?58:intensity===3?22:intensity===2?10:4,
    waves:intensity===4?2:0};
}
// Trench's approach is a brief gathering of spectral manta silhouettes.
// They are atmospheric apparitions, never extra player mascots or wildlife.
const smoothstep=v=>{const p=clamp(v,0,1);return p*p*(3-2*p)};
const PROCESSION=Object.freeze([
  {x:.13,y:.17,size:.105,angle:.38,dx:-.24,dy:-.09,delay:.10},
  {x:.12,y:.50,size:.155,angle:.62,dx:-.24,dy:.04,delay:.18},
  {x:.18,y:.80,size:.105,angle:-.45,dx:-.28,dy:.15,delay:.29},
  {x:.87,y:.22,size:.125,angle:-.42,dx:.24,dy:-.09,delay:.16},
  {x:.88,y:.55,size:.145,angle:-.58,dx:.25,dy:.0,delay:.09},
  {x:.84,y:.81,size:.115,angle:.39,dx:.27,dy:.15,delay:.35},
  {x:.35,y:.095,size:.095,angle:.19,dx:-.02,dy:-.20,delay:.25},
  {x:.65,y:.105,size:.085,angle:-.18,dx:.04,dy:-.21,delay:.39},
  {x:.37,y:.91,size:.12,angle:2.84,dx:-.09,dy:.22,delay:.32},
  {x:.64,y:.91,size:.105,angle:-2.95,dx:.08,dy:.24,delay:.21}
]);
export function trenchProcessionFrame(progress,light=null){
  const p=clamp(Number.isFinite(progress)?progress:0,0,1);
  return {progress:p,dim:.36*smoothstep((p-.06)/.75)*(1-(light?.strength??0))};
}
export function trenchProcessionPoses(progress,light,width,height,anchor){
  const p=clamp(Number.isFinite(progress)?progress:0,0,1),r=Math.min(width,height);
  const fleet=width<650?PROCESSION.filter((_,i)=>i!==7&&i!==8):PROCESSION;
  return fleet.flatMap((slot,i)=>{
    // Stagger the approach without a second timer: if the dive slows,
    // the silhouettes slow with it. Full strength is held until arrival.
    const travel=smoothstep((p-slot.delay)/(.91-slot.delay));
    const x=(slot.x+slot.dx*(1-travel))*width,y=(slot.y+slot.dy*(1-travel))*height;
    const fade=light?1-trenchGlowAtY(light,y,anchor,height):1;
    const opacity=smoothstep((p-slot.delay)/.24)*fade*(.68+.10*(i%3));
    return opacity>.001?[{x,y,size:r*slot.size,angle:slot.angle+.12*(1-travel),opacity,index:i}]:[];
  });
}
// Rare's pressure surge is coupled to earned-depth progress, never a
// parallel timeout. Keep a narrow readable channel until the word lands.
export function pressureFrame(kind,progress){
  if(kind!=="bloom")return {dim:0,closure:0};
  const p=clamp(Number.isFinite(progress)?progress:0,0,1);
  const rise=clamp(p/.56,0,1),ease=rise*rise*(3-2*rise);
  return {dim:.79*ease,closure:.39*ease};
}
export function pressureReleaseFrame(atLanding,elapsed,duration=720){
  const p=clamp(elapsed/duration,0,1),ease=1-(1-p)*(1-p)*(1-p);
  return {dim:atLanding.dim*(1-ease),closure:atLanding.closure*(1-ease)};
}
// Reward pacing is a presentation choice, not part of scoring. Restoring a
// saved depth still uses the bounded travel animation without a rarity cue.
const TIER_DIVE_MS=Object.freeze({pearl:1800,frond:2250,lantern:2800,bloom:3750,crown:4650});
export function depthDuration(from,to,kind=null){
  if(from===to)return 0;
  if(Object.prototype.hasOwnProperty.call(TIER_DIVE_MS,kind))return TIER_DIVE_MS[kind];
  return clamp(2400+Math.abs(to-from)*1.65,2600,4200);
}
export function mantaMotion(progress,time,reduced=false){
  const p=clamp(Number.isFinite(progress)?progress:1,0,1),t=reduced?0:time;
  const glide=reduced?0:Math.sin(Math.PI*p)**2;
  // Wing beats accelerate smoothly rather than switching frequencies mid-frame.
  const phase=t/490+glide*Math.sin(p*Math.PI*2)*1.6;
  return {glide,bob:reduced?0:Math.sin(t/1400)*4,flap:reduced?0:Math.sin(phase)*(.18+.14*glide),bank:.20+.37*glide};
}
export function depthFrame(from,to,elapsed,duration){
  if(!duration||elapsed>=duration)return to;
  const p=clamp(elapsed/duration,0,1),ease=p*p*(3-2*p);
  return from+(to-from)*ease;
}
// Pure world-to-screen projection; descent makes a given fish rise out of frame.
export function worldY(worldDepth,cameraDepth,anchor,scale){return anchor+(worldDepth-cameraDepth)*scale}
export function createOcean(onDepth){
  const RM=globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches??false;
  const cv=document.getElementById("sea"),cx=cv?.getContext?.("2d");
  let depth=0,target=0,from=0,start=0,duration=0,velocity=0,signal=null,reported=null,dirty=true,screen="intro";
  let horizon=.72,horizonFrom=.72,horizonTo=.72,horizonStart=0,seed=worldSeed("surface");
  let shield=false,out=false,impact=-Infinity,depart=-Infinity;
  function survival(protectedNow,eliminated,hit){
    if(hit&&!RM)impact=performance.now();
    if(eliminated&&!out&&!RM)depart=performance.now();
    shield=protectedNow;out=eliminated;dirty=true;
  }
  let slot=0;
  function setSkin(index){slot=skins[index]?index:0;dirty=true}
  let pressureKind=null,pressureRelease=null,trenchGather=false;
  function setSeed(value){const next=worldSeed(value);if(next!==seed){seed=next;dirty=true}}
  function emit(force=false){
    const text=fmt(depth),zone=zoneOf(depth).name+" zone";
    if(force||reported?.text!==text||reported?.zone!==zone||(depth===target&&reported?.depth!==depth)){reported={text,zone,depth};onDepth(text,zone,depth)}
  }
  function reset(value=0){clearPressure();trenchGather=false;target=depth=from=clamp(Number.isFinite(value)?value:0,0,MAX_DEPTH);duration=velocity=0;signal=null;emit(true);dirty=true}
  function setDepth(value,kind=null){
    const next=clamp(Number.isFinite(value)?value:0,0,MAX_DEPTH);if(next===target)return;
    from=depth;target=next;start=performance.now();duration=RM||!cx?0:depthDuration(from,target,kind);dirty=true;
    if(!duration){depth=target;emit(true)}
  }
  function setScreen(next){
    if(screen===next)return;if(screen==="reveal"){signal=null;clearPressure();trenchGather=false;}screen=next;horizonFrom=horizon;horizonTo=next==="intro"?.72:.34;horizonStart=performance.now();
    if(RM||!cx)horizon=horizonTo;dirty=true;
  }
  function clearPressure(){pressureKind=null;pressureRelease=null;dirty=true}
  function beginPressure(kind){
    clearPressure();
    if(!RM&&cx&&kind==="bloom")pressureKind=kind;
  }
  function beginTrenchGather(active){
    trenchGather=Boolean(active&&!RM&&cx);dirty=true;
  }
  function pressureState(t){
    if(!pressureKind)return {dim:0,closure:0};
    if(pressureRelease){
      const f=pressureReleaseFrame(pressureRelease.frame,t-pressureRelease.at);
      if(f.dim===0&&f.closure===0)clearPressure();
      return f;
    }
    return pressureFrame(pressureKind,target>from&&duration?(depth-from)/(target-from):0);
  }
  function releasePressure(){
    if(!pressureKind||pressureRelease||depth!==target)return;
    const at=performance.now(),frame=pressureState(at);
    if(frame.dim===0){clearPressure();return}
    pressureRelease={at,frame};dirty=true;
  }
  function react(color,ranked=true,kind=null){
    if(RM||!cx||!Array.isArray(color)||color.length!==3||!color.every(v=>Number.isFinite(v)&&v>=0&&v<=255))return;
    signal={color:[...color],at:performance.now(),ranked,kind};dirty=true;
  }
  let W=0,H=0,DPR=1,PX=2.1,RX=30,snow=[];
  emit(true);
  if(!cx)return {survival,setSkin,setDepth,reset,react,setScreen,setSeed,beginPressure,releasePressure,beginTrenchGather,isSettled:()=>depth===target};
  function resize(){
    W=Math.max(1,innerWidth);H=Math.max(1,innerHeight);DPR=Math.min(1.6,devicePixelRatio||1);
    cv.width=Math.round(W*DPR);cv.height=Math.round(H*DPR);cx.setTransform(DPR,0,0,DPR,0,0);
    RX=W<650?10:Math.max(40,W*.048);PX=clamp(H/310,1.5,3.0);
    snow=Array.from({length:RM?32:W<650?58:110},(_,i)=>({x:noise(i*4)*W,y:noise(i*4+1)*H,z:.2+noise(i*4+2)*.8,r:.5+noise(i*4+3)*1.25}));dirty=true;
  }
  addEventListener("resize",resize);resize();
  function halo(x,y,r,color,alpha){
    const g=cx.createRadialGradient(x,y,0,x,y,Math.max(1,r));g.addColorStop(0,rgba(color,alpha));g.addColorStop(1,rgba(color,0));cx.fillStyle=g;cx.fillRect(x-r,y-r,r*2,r*2);
  }
  function sky(y,t){
    if(y<=0)return;
    const g=cx.createLinearGradient(0,0,0,Math.max(y,1));g.addColorStop(0,"#10385c");g.addColorStop(.72,"#216d9b");g.addColorStop(1,"#5cb4c7");
    cx.fillStyle=g;cx.beginPath();cx.moveTo(0,0);cx.lineTo(W,0);
    for(let x=W;x>=0;x-=12)cx.lineTo(x,y+Math.sin(x/120+t/1800)*3);
    cx.lineTo(0,y);cx.closePath();cx.fill();
    if(screen==="intro"){
      const moonX=W*.82,moonY=y*.24,r=clamp(W*.035,22,54);
      halo(moonX,moonY,r*3.4,[247,208,152],.18);cx.fillStyle="#efd1a3";cx.beginPath();cx.arc(moonX,moonY,r,0,Math.PI*2);cx.fill();
      for(let i=0;i<30;i++){const x=noise(i+60)*W,yy=noise(i+120)*y*.43;cx.fillStyle="rgba(232,230,202,.34)";cx.fillRect(x,yy,1.2,1.2)}
      // Quiet, layered coastline silhouettes; no copied boat, sprite or scanlines.
      for(let k=0;k<2;k++){
        cx.fillStyle=k?"#213c46":"#34535e";cx.beginPath();cx.moveTo(0,y);
        for(let x=0;x<=W*.33;x+=14){const f=x/(W*.33),yy=y-Math.max(0,(1-f)*(35+26*Math.sin(x*.014+k)+14*Math.cos(x*.032+k)));cx.lineTo(x,yy)}
        cx.lineTo(W*.33,y);cx.closePath();cx.fill();
      }
    }
    cx.strokeStyle="#bcd9d67a";cx.lineWidth=1;cx.beginPath();
    for(let x=0;x<=W+12;x+=12){let yy=y+Math.sin(x/120+t/1800)*3;if(x)cx.lineTo(x,yy);else cx.moveTo(x,yy)}cx.stroke();
  }
  function fish(x,y,size,dir,phase,t,color,alpha,deep=false){
    const tail=(RM?0:Math.sin(t*0.006+phase))*size*.2;
    cx.save();cx.translate(x,y);cx.scale(dir,1);
    cx.fillStyle=rgba(color,alpha);
    cx.beginPath();cx.moveTo(size*.75,0);cx.quadraticCurveTo(size*.1,-size*.52,-size*.7,-size*.08);cx.quadraticCurveTo(size*.02,size*.45,size*.75,0);cx.closePath();cx.fill();
    cx.beginPath();cx.moveTo(-size*.57,0);cx.lineTo(-size*1.22,-size*.4+tail);cx.lineTo(-size*1.05,0);cx.lineTo(-size*1.22,size*.36+tail);cx.closePath();cx.fill();
    cx.strokeStyle=rgba(color,alpha*.64);cx.lineWidth=.9;cx.beginPath();cx.moveTo(-size*.05,-size*.12);cx.lineTo(-size*.28,-size*.55);cx.stroke();
    cx.fillStyle=deep?rgba([171,232,218],alpha*.85):rgba([148,193,197],alpha*.38);cx.beginPath();cx.arc(size*.42,-size*.055,Math.max(.65,size*.075),0,Math.PI*2);cx.fill();
    if(deep){cx.strokeStyle=rgba([160,220,218],alpha*.56);cx.beginPath();cx.moveTo(-size*.49,size*.13);cx.quadraticCurveTo(0,size*.23,size*.43,size*.07);cx.stroke()}
    cx.restore();
  }
  function wildlife(t,pal,anchor){
    // Seeded groups exist at fixed metres, so the player actually passes them.
    const min=Math.max(4,depth-anchor/PX-50),max=Math.min(MAX_DEPTH,depth+(H-anchor)/PX+50);
    const first=Math.max(0,Math.floor(min/42)-1),last=Math.ceil(max/42);
    for(let band=first;band<=last;band++){
      const d=band*42+10+noise(band*3+3)*22,dir=noise(band*3+5)>.5?1:-1;
      // Open-water shoals remain in the upper kilometre only.
      if(d>=1000)continue;
      const fade=clamp((1000-d)/250,0,1);
      const group=3+band%5;
      const travel=(RM?0:t/1000)*18+noise(band*3+7)*(W+120);
      const leader=((travel%(W+160))+W+160)%(W+160)-80;
      const color=mix(pal.water,[4,19,30],.79);
      for(let j=0;j<group;j++){
        const x=dir===1?leader-j*33:W-leader+j*33;
        const y=worldY(d+j*4+Math.sin((RM?0:t)/1700+j)*2,depth,anchor,PX);
        if(x<-35||x>W+35||y<0||y>H+30)continue;
        const sz=(W<650?6:10)+noise(band*7+j)*8;
        fish(x,y,sz,dir,j+band,t,color,.83*fade);
      }
    }
  }
  // A small amber ray is Drifted's original protagonist. It banks and tucks
  // its wings while the world scrolls upward with each earned depth change.
  function ray(t,trenchLight){
    if(screen==="intro")return;
    const progress=target!==from&&duration?clamp((depth-from)/(target-from),0,1):1;
    const motion=mantaMotion(progress,t,RM),moving=motion.glide,baseY=H*horizon+15;
    const age=signal?clamp((t-signal.at)/1100,0,1):1;
    const kick=signal&&signal.kind!=="crown"?Math.sin(age*Math.PI)*20:0;
    const loss=clamp((t-impact)/1050,0,1);
    const rise=out?clamp((t-depart)/1800,0,1):0;
    if(rise>=1)return;
    const y=baseY+motion.bob+moving*48+kick-24*Math.sin(loss*Math.PI)-rise*rise*H*.37;
    const channel=trenchChannel(depth+(y-H*horizon)/PX,W);
    const s=Math.min(W<650?17:26,(channel.right-channel.left)/5.2);
    const preferred=W*(W<650?.76:.77)-moving*W*.11;
    const x=clamp(preferred,channel.left+s*1.9,channel.right-s*1.9);
    const phase=t/510+slot*2.4;
    // Paired wingtip vortices peel away and dissolve as the ray brakes.
    if(!RM && moving>.02){
      cx.save();
      cx.translate(x,y);
      cx.rotate(motion.bank);
      for(const side of [-1,1]){
        const ink=trenchLight?.strength>0?[255,218,116]:[134,251,252];
        for(let j=0;j<28;j++){
          const f=(j/28+t/1280)%1;
          const curl=Math.sin(f*8-t/430)*f*.55;
          const tip=fin(1,phase-f*2.5,moving,side);
          const dx=side*s*(tip.x+f*1.25+curl);
          const dy=tip.top*s*(1-f)-f*s*(4+moving*6);
          cx.fillStyle=rgba(ink,moving*(1-f)**2*.84);
          cx.beginPath();
          cx.arc(dx,dy,(.75+noise(j)*1.6)*(1-f*.7),0,Math.PI*2);
          cx.fill();
        }
      }
      cx.restore();
    }
    if(signal&&age<1&&signal.kind!=="crown")halo(x,y,90,signal.color,.24*(1-age));
    if(trenchLight?.strength>0)halo(x,y,s*6,[255,216,104],.32*trenchLight.strength);
    const tint=skins[slot].slice(1).match(/../g).map(hex=>parseInt(hex,16));
    const deep=clamp(depth/3500,0,1);
    halo(x,y,s*3.6,tint,(.2+.16*deep)*(1-rise));
    cx.save();
    cx.globalAlpha=1-rise;
    if(shield){
      const radius=s*(2.13+.055*Math.sin(t/500));
      const glass=cx.createRadialGradient(x,y,0,x,y,radius);
      glass.addColorStop(0,"#8fffff00");glass.addColorStop(.8,"#8fffff12");
      glass.addColorStop(1,"#8fffff66");
      cx.beginPath();cx.arc(x,y,radius,0,Math.PI*2);
      cx.fillStyle=glass;cx.fill();cx.strokeStyle="#a9fffd";cx.lineWidth=1.3;cx.stroke();
      cx.beginPath();cx.arc(x,y,radius*.91,3.55,4.47);cx.stroke();
    }
    if(loss<1){
      cx.strokeStyle=rgba([255,157,165],1-loss);cx.lineWidth=2;
      for(let j=0;j<16;j++){
        const a=j*Math.PI/8;
        cx.beginPath();cx.arc(x,y,s*(1.6+loss*(1+noise(j)*2)),a,a+.28*(1-loss));cx.stroke();
      }
    }
    paintManta(cx,x,y,s,t,slot,moving,motion.bank,deep);
    cx.restore();
  }
  function celebration(t){
    if(!signal)return;
    const f=celebrationFrame(signal.kind,t-signal.at);
    if(f.progress>=1){signal=null;return}
    if(signal.kind==="crown")return; // The canyon itself is the reveal.
    // A brief current of light through the water, no solid flash or card.
    const x=W*.5,y=H*.46,r=Math.min(W,H),p=f.progress,col=signal.color;
    const power=f.intensity===4?.36:f.intensity===3?.20:f.intensity===2?.11:.035;
    halo(x,y,r*(.37+p*.70),col,power*f.fade);
    if(f.intensity>=4){
      halo(x,y,r*(.10+p*.46),col,power*.8*f.fade);
      halo(x,y,r*.24,[235,248,255],.09*f.fade);
    }
    if(f.waves){
      cx.lineWidth=1.65;
      for(let n=0;n<f.waves;n++){
        const q=clamp(p*1.35-n*.16,0,1);if(q<=0||q>=1)continue;
        cx.strokeStyle=rgba(col,.86*(1-q)*(1-q));
        cx.beginPath();cx.ellipse(x,y,Math.max(2,r*(.10+q*.78)),Math.max(2,r*(.075+q*.54)),0,0,Math.PI*2);cx.stroke();
      }
    }
    cx.lineCap="round";
    for(let i=0;i<f.particles;i++){
      const a=i*Math.PI*2/f.particles+noise(i*11)*.18,
        speed=.45+noise(i*7+21)*.55,dist=r*(.09+p*speed*.61),
        xx=x+Math.cos(a)*dist,yy=y+Math.sin(a)*dist*.72,
        opacity=(.48+noise(i*19)*.52)*Math.pow(1-p,1.4);
      cx.strokeStyle=rgba(col,opacity*.76);cx.lineWidth=1+noise(i*3)*(f.intensity>=4?2.7:1.5);
      cx.beginPath();cx.moveTo(xx,yy);cx.lineTo(xx-Math.cos(a)*(8+20*p),yy-Math.sin(a)*(8+20*p));cx.stroke();
      cx.fillStyle=rgba([241,254,255],opacity);cx.beginPath();cx.arc(xx,yy,1+noise(i*9)*(f.intensity>=4?2.3:1.5),0,Math.PI*2);cx.fill();
      if(f.intensity>=4&&i%5===0){cx.strokeStyle=rgba(col,opacity*.9);cx.lineWidth=1;cx.beginPath();cx.moveTo(xx-5,yy);cx.lineTo(xx+5,yy);cx.moveTo(xx,yy-5);cx.lineTo(xx,yy+5);cx.stroke()}
    }
  }
  function drawTrenchProcession(t,light,anchor){
    if(!trenchGather||screen!=="reveal")return;
    // After the illumination reaches every edge, discard the apparition
    // permanently, rather than making it reappear as the gold fades.
    if(light&&light.reach>=1){trenchGather=false;return}
    const p=target>from&&duration?clamp((depth-from)/(target-from),0,1):0;
    const state=trenchProcessionFrame(p,light);
    if(state.dim>0){cx.fillStyle=rgba([2,6,17],state.dim);cx.fillRect(0,0,W,H)}
    for(const pose of trenchProcessionPoses(p,light,W,H,anchor)){
      const {x,y,size:s,angle,opacity,index}=pose;
      const flap=Math.sin(t/900+index*.9)*s*.12;
      // Backlit sea shadows, broad organic wings and long tapering tails.
      // The clear central corridor remains reserved for the answer text.
      halo(x,y,s*1.65,[114,166,193],.15*opacity);
      cx.save();cx.translate(x,y);cx.rotate(angle);cx.globalAlpha=opacity;
      const skin=cx.createLinearGradient(0,-s*.65,0,s*.65);
      skin.addColorStop(0,"#344c61");skin.addColorStop(.45,"#142c43");skin.addColorStop(1,"#050d1b");
      cx.fillStyle=skin;cx.beginPath();cx.moveTo(0,-s*.44);
      cx.bezierCurveTo(s*.15,-s*.67,s*.54,-s*.40,s*1.12,-s*.08+flap);
      cx.bezierCurveTo(s*.76,s*.04,s*.52,s*.24,s*.21,s*.43);
      cx.quadraticCurveTo(0,s*.59,-s*.21,s*.43);
      cx.bezierCurveTo(-s*.52,s*.24,-s*.76,s*.04,-s*1.12,-s*.08+flap);
      cx.bezierCurveTo(-s*.54,-s*.40,-s*.15,-s*.67,0,-s*.44);
      cx.closePath();cx.fill();
      cx.strokeStyle="rgba(154,207,226,.54)";cx.lineWidth=Math.max(1,s*.022);cx.stroke();
      // Restrained wing highlights distinguish them from the amber mascot.
      cx.strokeStyle="rgba(110,160,191,.28)";cx.lineWidth=Math.max(.75,s*.013);
      cx.beginPath();cx.moveTo(-s*.18,-s*.22);cx.quadraticCurveTo(-s*.54,-s*.11,-s*.91,-s*.06+flap);
      cx.moveTo(s*.18,-s*.22);cx.quadraticCurveTo(s*.54,-s*.11,s*.91,-s*.06+flap);cx.stroke();
      cx.strokeStyle="rgba(125,181,207,.48)";cx.lineWidth=Math.max(.9,s*.015);
      cx.beginPath();cx.moveTo(0,s*.50);cx.bezierCurveTo(-s*.13,s*.78,s*.16,s*.92,-s*.04,s*1.21);cx.stroke();
      cx.restore();
    }
  }
  function drawPressure(t){
    const {dim,closure}=pressureState(t);
    if(dim<=0)return;
    // Darken the whole water column; the answer and accessible HUD are
    // drawn above the canvas so meaning and progress remain readable.
    cx.fillStyle=rgba([1,3,10],dim);cx.fillRect(0,0,W,H);
    const strength=closure/.39;
    for(const side of [0,1]){
      cx.save();if(side){cx.translate(W,0);cx.scale(-1,1)}
      // Two layered banks of darkness converge, following the irregular
      // silhouettes of Drifted's rock canyon rather than a solid shutter.
      for(const layer of [0,1]){
        const extent=W*closure*(layer===0?1.16:.92);
        const edge=y=>{
          const f=y/H;
          const bend=.96+.10*Math.sin(f*5.5+side*1.7+layer*.6)+.055*Math.sin(f*13.1+side*2.6);
          return Math.min(W*.445,extent*bend);
        };
        const g=cx.createLinearGradient(0,0,Math.max(1,extent),0);
        g.addColorStop(0,rgba([1,2,8],strength*(layer===0?.91:.99)));
        g.addColorStop(.78,rgba([2,4,13],strength*(layer===0?.70:.98)));
        g.addColorStop(1,rgba([5,6,18],strength*(layer===0?.16:.72)));
        cx.fillStyle=g;cx.beginPath();cx.moveTo(0,-12);
        for(let y=-12;y<=H+24;y+=20)cx.lineTo(edge(y),y);
        cx.lineTo(edge(H+24),H+24);cx.lineTo(0,H+24);cx.closePath();cx.fill();
        if(layer===1){
          cx.beginPath();
          for(let y=-12;y<=H+24;y+=20){const x=edge(y);y===-12?cx.moveTo(x,y):cx.lineTo(x,y)}
          cx.strokeStyle=rgba([98,69,122],strength*.20);cx.lineWidth=1;cx.stroke();
        }
      }
      cx.restore();
    }
  }
  function draw(t,dt){
    const pal=oceanPalette(depth),atmo=depthAtmosphere(depth),anchor=H*horizon,surface=worldY(0,depth,anchor,PX),bottom=worldY(MAX_DEPTH,depth,anchor,PX)+H*.30,tt=RM?0:t;
    const trenchLight=!RM&&screen==="reveal"&&signal?.kind==="crown"&&depth===target?trenchLightFrame(t-signal.at):null;
    const grad=cx.createLinearGradient(0,0,0,H);grad.addColorStop(0,rgb(mix(pal.water,[5,16,32],.30)));grad.addColorStop(.62,rgb(pal.water));grad.addColorStop(1,rgb(mix(pal.water,[3,10,25],.52)));cx.fillStyle=grad;cx.fillRect(0,0,W,H);
    halo(W*.52,H*.32,Math.max(W,H)*.68,pal.light,.19-.10*atmo.abyss);
    // Depth-linked water layers replace decorative wildlife below the surface.
    // Keep the central corridor legible and leave the gold reveal unmuted.
    const haze=atmo.biolume*(1-.68*atmo.hadal);
    if(haze>.01){
      const r=Math.min(W,H),offset=Math.sin(tt/8500)*W*.035;
      halo(W*.33+offset,H*.74,r*.8,pal.light,.085*haze);
      halo(W*.71-offset,H*.13,r*.65,pal.light,.06*haze);
    }
    const weights=biomeWeights(depth);
    // Zone-specific light washes travel softly at the edges; the central
    // answer/reveal area remains quiet and readable.
    for(let i=0;i<weights.length;i++)if(weights[i]>.01){
      const tint=BIOMES[i].light;
      halo(W*.15,H*.66,Math.min(W,H)*.53,tint,.19*weights[i]);
      halo(W*.84,H*.30,Math.min(W,H)*.46,tint,.12*weights[i]);
    }
    const light=atmo.sun;
    if(light>.01){cx.save();cx.globalCompositeOperation="screen";for(let i=0;i<6;i++){
      const x=W*(i*.19-.08)+Math.sin(tt/5100+i)*20,top=Math.max(0,surface);
      const g=cx.createLinearGradient(0,top,0,H);g.addColorStop(0,rgba([160,222,223],.075*light));g.addColorStop(1,"rgba(160,222,223,0)");cx.fillStyle=g;cx.beginPath();cx.moveTo(x,top);cx.lineTo(x+29,top);cx.lineTo(x+160,H);cx.lineTo(x+76,H);cx.closePath();cx.fill();
    }cx.restore()}
    if(trenchLight?.strength>0){
      // Broad soft warm light washing into the ocean from the walls.
      const r=Math.min(W,H),channel=trenchChannel(depth,W),g=trenchLight.strength;
      halo(W*.5,anchor,r*.84,[255,207,98],.19*g);
      for(const x of [channel.left,channel.right])halo(x,anchor,r*.52,[255,174,37],.31*g);
      // Two soft traveling fronts carry light along the water column.
      // The terrain painted next naturally occludes these at its edges.
      if(trenchLight.reach<1){
        const extent=Math.max(anchor,H-anchor)+H*.13,front=trenchLight.reach*extent;
        for(const direction of [-1,1]){
          const y=anchor+direction*front;
          if(y<-H*.1||y>H*1.1)continue;
          const c=trenchChannel(depth+(y-anchor)/PX,W);
          const band=Math.max(14,H*.065),fade=g*(1-trenchLight.reach)*.22;
          const glow=cx.createLinearGradient(0,y-band,0,y+band);
          glow.addColorStop(0,"rgba(255,202,81,0)");glow.addColorStop(.5,rgba([255,205,97],fade));glow.addColorStop(1,"rgba(255,202,81,0)");
          cx.fillStyle=glow;cx.beginPath();cx.moveTo(c.left,y-band);
          cx.quadraticCurveTo((c.left+c.right)/2,y-band*.45,c.right,y-band);
          cx.lineTo(c.right,y+band);cx.quadraticCurveTo((c.left+c.right)/2,y+band*.45,c.left,y+band);cx.closePath();cx.fill();
        }
      }
    }
    if(screen!=="intro")paintTerrain(cx,{width:W,height:H,depth,anchor,px:PX,palette:pal,trenchLight});
    wildlife(tt,pal,anchor);
    if(screen!=="intro")paintWorld(cx,{width:W,height:H,depth,anchor,px:PX,seed,time:tt,reduced:RM});
    // Marine snow speeds up during the plunge; no flashing or timer blocking.
    const speed=RM?0:Math.min(Math.abs(velocity)*PX,2200);
    for(const p of snow){
      p.y-=((RM?0:5)+speed*.34)*p.z*dt;if(p.y<-24){p.y+=H+48;p.x=(p.x+W*.37)%W}
      if(p.y<surface)continue;
      const channel=trenchChannel(depth+(p.y-anchor)/PX,W);if(p.x<channel.left||p.x>channel.right)continue;
      const len=Math.min(45,speed*p.z*.028),a=(.18+p.z*.28)*(1-atmo.abyss*.42);cx.strokeStyle=rgba(pal.light,a);cx.fillStyle=rgba([203,229,233],a);
      cx.beginPath();if(len>3){cx.moveTo(p.x,p.y);cx.lineTo(p.x,p.y+len);cx.lineWidth=p.r*.8;cx.stroke()}else{cx.arc(p.x,p.y,p.r*p.z+.35,0,Math.PI*2);cx.fill()}
    }
    sky(surface,tt);
    if(bottom<H+50){
      for(let k=0;k<2;k++){cx.fillStyle=k?"#100f1b":"#1b1827";cx.beginPath();cx.moveTo(0,H+3);cx.lineTo(0,bottom);for(let x=0;x<=W+20;x+=16)cx.lineTo(x,bottom+Math.sin(x*.018+k*1.7)*13+Math.sin(x*.007)*12+k*18);cx.lineTo(W,H+3);cx.closePath();cx.fill()}
    }
    if(screen!=="intro"){
      paintBoundaries(cx,{width:W,height:H,depth,anchor,px:PX});
      // One quiet scale on the left, not a separate sidebar.
      cx.strokeStyle="#d5e7e654";cx.fillStyle="#c4dbddaa";cx.lineWidth=1;cx.font='11px ui-monospace,monospace';cx.textAlign="left";
      const fmin=Math.max(0,Math.ceil((depth-anchor/PX)/25)*25),fmax=Math.min(MAX_DEPTH,depth+(H-anchor)/PX);
      cx.beginPath();cx.moveTo(RX,Math.max(0,surface));cx.lineTo(RX,Math.min(H,bottom));cx.stroke();
      for(let f=fmin;f<=fmax;f+=25){const y=worldY(f,depth,anchor,PX),major=f%100===0;cx.beginPath();cx.moveTo(RX,y);cx.lineTo(RX+(major?10:4),y);cx.stroke();if(major&&W>=650)cx.fillText(fmt(f)+" m",RX+15,y+4)}
      cx.fillStyle="#f3b66d";cx.beginPath();cx.moveTo(RX-7,anchor);cx.lineTo(RX-14,anchor-5);cx.lineTo(RX-14,anchor+5);cx.closePath();cx.fill();
      // A cool pressure gradient deepens with the water column; use no
      // global dimming during the gold payoff or Rare's own pressure effect.
      const shade=atmo.abyss*.14+atmo.hadal*.10;
      if(shade>.01&&!pressureKind&&!trenchGather&&!trenchLight?.strength){
        const edge=cx.createLinearGradient(0,0,W,0);
        edge.addColorStop(0,rgba([0,4,14],shade));
        edge.addColorStop(.26,rgba([0,4,14],shade*.12));
        edge.addColorStop(.5,rgba([0,4,14],0));
        edge.addColorStop(.74,rgba([0,4,14],shade*.12));
        edge.addColorStop(1,rgba([0,4,14],shade));
        cx.fillStyle=edge;cx.fillRect(0,0,W,H);
      }
      drawTrenchProcession(t,trenchLight,anchor);
      ray(tt,trenchLight);
      drawPressure(t);
      celebration(t);
    }
  }
  let last=performance.now(),lastDraw=0;
  function frame(t){
    const dt=clamp((t-last)/1000,0,.05),old=depth;last=t;
    horizon=depthFrame(horizonFrom,horizonTo,t-horizonStart,RM?0:1100);
    depth=depthFrame(from,target,t-start,duration);velocity=dt?(depth-old)/dt:0;emit();
    if(!document.hidden&&(dirty||(!RM&&t-lastDraw>=31))){draw(t,clamp((t-lastDraw)/1000,0,.05));dirty=false;lastDraw=t}
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  return {survival,setSkin,setDepth,reset,react,setScreen,setSeed,beginPressure,releasePressure,beginTrenchGather,isSettled:()=>depth===target};
}
