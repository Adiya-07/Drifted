// An original, lightweight procedural ocean scene. All motion is decorative;
// depth targets come only from the authoritative scorecard.
import {MAX_DEPTH,ZONES,zoneOf,fmt} from "./result.mjs";

const STOPS=[
  [0,[13,64,80],[63,177,168]],
  [109,[12,48,80],[50,145,208]],
  [547,[19,30,79],[98,121,229]],
  [2187,[29,21,62],[150,100,217]],
  [3281,[36,17,50],[199,101,175]],
  [6000,[30,17,32],[255,174,106]]
];
const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
const mix=(a,b,f)=>a.map((v,i)=>Math.round(v+(b[i]-v)*f));
const rgba=(c,a)=>"rgba("+c.join(",")+","+clamp(a,0,1)+")";
const rgb=c=>"rgb("+c.join(",")+")";
const rand=(min,max)=>min+Math.random()*(max-min);

// Piecewise palette changes remain continuous as the player's score increases.
export function oceanPalette(depth){
  const d=clamp(Number.isFinite(depth)?depth:0,0,MAX_DEPTH);
  for(let i=1;i<STOPS.length;i++){
    const a=STOPS[i-1],b=STOPS[i];
    if(d<=b[0]){const f=(d-a[0])/(b[0]-a[0]);return {water:mix(a[1],b[1],f),light:mix(a[2],b[2],f)}}
  }
  return {water:STOPS.at(-1)[1],light:STOPS.at(-1)[2]};
}
export function depthDuration(from,to){return from===to?0:clamp(650+Math.abs(to-from)*.65,750,1850)}
export function depthFrame(from,to,elapsed,duration){
  if(!duration||elapsed>=duration)return to;
  const p=clamp(elapsed/duration,0,1),ease=p<.5?2*p*p:1-2*(1-p)*(1-p);
  return from+(to-from)*ease;
}

export function createOcean(onDepth){
  const RM=globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches??false;
  const cv=document.getElementById("sea"),cx=cv?.getContext?.("2d");
  let depth=0,target=0,from=0,start=0,duration=0,velocity=0,signal=null;
  let reported=null;
  function emit(force=false){
    const text=fmt(depth),zone=zoneOf(depth).name+" zone";
    if(force||reported?.text!==text||reported?.zone!==zone||(depth===target&&reported?.depth!==depth)){reported={text,zone,depth};onDepth(text,zone,depth)}
  }
  function reset(value=0){
    target=depth=from=clamp(Number.isFinite(value)?value:0,0,MAX_DEPTH);duration=velocity=0;signal=null;emit(true);dirty=true;
  }
  function setDepth(value){
    const next=clamp(Number.isFinite(value)?value:0,0,MAX_DEPTH);
    if(next===target)return;
    from=depth;target=next;start=performance.now();duration=RM||!cx?0:depthDuration(from,target);dirty=true;
    if(!duration){depth=target;emit(true)}
  }
  function react(color){
    if(RM||!cx||!Array.isArray(color)||color.length!==3||!color.every(v=>Number.isFinite(v)&&v>=0&&v<=255))return;
    signal={color:[...color],at:performance.now()};dirty=true;
  }
  let dirty=true;
  if(!cx){emit(true);return {setDepth,reset,react}}

  let W=0,H=0,DPR=1,RX=40,YM=0,PX=1;
  let snow=[],glows=[];
  function resize(){
    W=Math.max(1,innerWidth);H=Math.max(1,innerHeight);DPR=Math.min(1.6,devicePixelRatio||1);
    cv.width=Math.round(W*DPR);cv.height=Math.round(H*DPR);cx.setTransform(DPR,0,0,DPR,0,0);
    RX=W<700?13:40;YM=H*.42;PX=W<700?2.4:3.8;
    const n=RM?34:W<700?64:110;
    snow=Array.from({length:n},()=>({x:rand(0,W),y:rand(0,H),z:rand(.2,1),r:rand(.5,1.9),phase:rand(0,Math.PI*2)}));
    glows=Array.from({length:W<700?15:30},()=>({x:rand(W*.44,W),y:rand(0,H),r:rand(1.3,3.3),z:rand(.35,1),phase:rand(0,Math.PI*2)}));
    dirty=true;
  }
  addEventListener("resize",resize);resize();

  function halo(x,y,r,color,opacity){
    const g=cx.createRadialGradient(x,y,0,x,y,Math.max(1,r));
    g.addColorStop(0,rgba(color,opacity));g.addColorStop(.38,rgba(color,opacity*.3));g.addColorStop(1,rgba(color,0));
    cx.fillStyle=g;cx.fillRect(x-r,y-r,2*r,2*r);
  }
  function waterline(y,t){
    if(y<=0)return;
    const sky=cx.createLinearGradient(0,0,0,y);
    sky.addColorStop(0,"#061322");sky.addColorStop(1,"#163e50");
    cx.fillStyle=sky;cx.beginPath();cx.moveTo(0,0);cx.lineTo(W,0);
    for(let x=W;x>=0;x-=16)cx.lineTo(x,y+Math.sin(x/90+(RM?0:t/1900))*3);
    cx.lineTo(0,y);cx.closePath();cx.fill();
    cx.strokeStyle="rgba(144,235,231,.38)";cx.lineWidth=1.3;cx.beginPath();
    for(let x=0;x<=W;x+=12){const yy=y+Math.sin(x/90+(RM?0:t/1900))*3;if(x)cx.lineTo(x,yy);else cx.moveTo(x,yy)}
    cx.stroke();
  }

  // Hand-drawn jelly silhouettes, gently pulsing rather than mimicking another game's mascot.
  function jelly(x,y,size,color,opacity,phase,t){
    const wobble=RM?0:Math.sin(t/2100+phase);
    cx.save();cx.translate(x,y);cx.scale(size/100,size/100);cx.rotate(.055*wobble);
    const stretch=1+.065*wobble;
    cx.scale(stretch,1/stretch);
    const bell=cx.createLinearGradient(0,-52,0,13);
    bell.addColorStop(0,rgba(color,.34*opacity));bell.addColorStop(.65,rgba(color,.1*opacity));bell.addColorStop(1,rgba(color,.025*opacity));
    cx.beginPath();cx.moveTo(-48,4);cx.bezierCurveTo(-51,-22,-34,-47,0,-49);cx.bezierCurveTo(34,-47,51,-22,48,4);
    cx.bezierCurveTo(36,14,24,-1,12,8);cx.bezierCurveTo(4,14,-4,14,-12,8);cx.bezierCurveTo(-24,-1,-36,14,-48,4);
    cx.closePath();cx.fillStyle=bell;cx.fill();cx.strokeStyle=rgba(color,.52*opacity);cx.lineWidth=1.1;cx.stroke();
    // Rib lines within the translucent bell.
    for(let j=-2;j<=2;j++){
      cx.beginPath();cx.moveTo(0,-44);cx.bezierCurveTo(j*10,-34,j*20,-9,j*19,4);cx.strokeStyle=rgba(color,.2*opacity);cx.lineWidth=.75;cx.stroke();
    }
    for(let j=-4;j<=4;j++){
      const xx=j*9,len=34+(4-Math.abs(j))*11+((j+4)%3)*10;
      cx.beginPath();cx.moveTo(xx,5);
      cx.bezierCurveTo(xx+Math.sin(phase+j+t/2100)*14,16,xx-Math.cos(phase+j+t/2700)*18,len*.65,xx+Math.sin(j+phase+t/3000)*21,len);
      cx.strokeStyle=rgba(color,(j%2?.28:.43)*opacity);cx.lineWidth=j%2?.8:1.35;cx.stroke();
    }
    for(let j=-2;j<=2;j++){
      cx.beginPath();cx.arc(j*15,5+Math.sin(j)*2,1.6,0,Math.PI*2);cx.fillStyle=rgba(color,.73*opacity);cx.fill();
    }
    cx.restore();
  }
  function shoal(t,light,visibility){
    if(visibility<.02)return;
    const drift=RM?0:Math.sin(t/4800)*W*.025;
    for(let i=0;i<12;i++){
      const x=W*(.60+((i*73)%33)/100)+drift,y=H*(.66+Math.sin(i*2.3)*.13)+Math.sin(i+t/2300)*8;
      const s=(W<700?4:7)+(i%4)*2;
      cx.save();cx.translate(x,y);cx.rotate(Math.sin(i)*.16);cx.fillStyle=rgba(light,visibility*(.14+(i%4)*.055));
      cx.beginPath();cx.ellipse(0,0,s,s*.38,0,0,Math.PI*2);cx.fill();
      cx.beginPath();cx.moveTo(-s*.75,0);cx.lineTo(-s*1.65,-s*.5);cx.lineTo(-s*1.65,s*.5);cx.closePath();cx.fill();cx.restore();
    }
  }
  function creatures(t,light){
    const mobile=W<700,fade=mobile?.48:1,depthShift=depth/650;
    const tt=RM?0:t;
    shoal(tt,light,clamp(1-depth/1800,0,1)*fade);
    const items=[
      {x:.77,y:.48,size:mobile?75:Math.min(W*.13,182),p:1.1,a:.82},
      {x:.92,y:.7,size:mobile?52:Math.min(W*.088,118),p:3.5,a:.52},
      {x:.61,y:.83,size:mobile?32:Math.min(W*.05,75),p:4.9,a:.39},
      {x:.9,y:.25,size:mobile?38:Math.min(W*.045,66),p:2.6,a:.34}
    ];
    for(const o of items){
      const x=W*o.x+Math.sin(tt/4700+o.p+depthShift)*W*.015;
      const y=H*o.y+Math.sin(tt/3600+o.p+depthShift*.7)*H*.035;
      const c=mix(light,[197,247,255],.25+(o.p%2)*.12);
      halo(x,y,o.size*1.6,c,.09*o.a*fade);
      jelly(x,y,o.size,c,o.a*fade,o.p,tt);
    }
  }
  function currents(t,color){
    const tt=RM?0:t;
    for(let i=0;i<6;i++){
      const y=H*(.17+i*.145),amp=12+i*5,phase=tt/8500+i;
      cx.beginPath();cx.moveTo(W*.45,y);
      for(let x=W*.45;x<=W+20;x+=18){cx.lineTo(x,y+Math.sin(x/165+phase)*amp)}
      cx.strokeStyle=rgba(color,.045+(i%2)*.018);cx.lineWidth=1;cx.stroke();
    }
  }
  function draw(t,dt){
    const pal=oceanPalette(depth),ySurface=YM-depth*PX,yBottom=YM+(MAX_DEPTH-depth)*PX;
    const bg=cx.createLinearGradient(0,0,W*.94,H);
    bg.addColorStop(0,rgb(mix(pal.water,[2,7,18],.75)));bg.addColorStop(.48,rgb(mix(pal.water,[4,9,23],.35)));bg.addColorStop(1,rgb(mix(pal.water,[3,8,20],.08)));
    cx.fillStyle=bg;cx.fillRect(0,0,W,H);
    halo(W*.81,H*.51,Math.max(W,H)*.64,pal.light,.29);
    halo(W*.98,H*.86,Math.max(W,H)*.36,pal.light,.14);
    const rays=clamp(1-depth/700,0,1);
    if(rays>.02){
      cx.save();cx.globalCompositeOperation="screen";
      const top=Math.max(0,ySurface);
      for(let i=0;i<5;i++){
        const x=W*(.56+i*.105)+Math.sin((RM?0:t)/5100+i)*30;
        const g=cx.createLinearGradient(0,top,0,H);g.addColorStop(0,rgba([151,238,232],rays*.1));g.addColorStop(1,"rgba(151,238,232,0)");
        cx.fillStyle=g;cx.beginPath();cx.moveTo(x,top);cx.lineTo(x+27,top);cx.lineTo(x+180+i*20,H);cx.lineTo(x+112+i*20,H);cx.closePath();cx.fill();
      }
      cx.restore();
    }
    waterline(ySurface,t);
    currents(t,pal.light);creatures(t,pal.light);
    // Bounded motion on each frame; high scores feel like a descent, not a flash.
    const speed=RM?0:Math.min(1800,Math.abs(velocity)*PX),tt=RM?0:t;
    for(const p of snow){
      p.y-=(RM?0:7*p.z+speed*.27*p.z)*dt;p.x+=(RM?0:Math.sin(tt/2100+p.phase)*4*p.z)*dt;
      if(p.y<-25){p.y=H+rand(0,25);p.x=rand(0,W)}if(p.x<0)p.x=W;if(p.x>W)p.x=0;
      const a=.12+.35*p.z,len=Math.min(28,speed*p.z*.02);
      if(len>3){cx.strokeStyle=rgba(pal.light,a);cx.lineWidth=p.r*.65;cx.beginPath();cx.moveTo(p.x,p.y);cx.lineTo(p.x,p.y+len);cx.stroke()}
      else{cx.fillStyle=rgba([200,226,235],a);cx.beginPath();cx.arc(p.x,p.y,p.r*p.z+.35,0,Math.PI*2);cx.fill()}
    }
    for(const g of glows){
      g.y-=(RM?0:3*g.z+speed*.05*g.z)*dt;if(g.y<-12){g.y=H+12;g.x=rand(W*.45,W)}
      const a=RM?.48:.28+.35*(.5+.5*Math.sin(tt/1900+g.phase));
      halo(g.x,g.y,g.r*4,pal.light,a*.25);cx.fillStyle=rgba(pal.light,a*.75);cx.beginPath();cx.arc(g.x,g.y,g.r*.45,0,Math.PI*2);cx.fill();
    }
    if(signal){
      const f=(t-signal.at)/950;
      if(f>=1)signal=null;
      else{halo(W*.8,H*.45,Math.max(W,H)*(.18+.2*Math.max(0,f)),signal.color,.30*(1-Math.max(0,f)));cx.strokeStyle=rgba(signal.color,.15*(1-Math.max(0,f)));cx.lineWidth=1.7;cx.beginPath();cx.arc(W*.8,H*.45,30+190*Math.max(0,f),0,Math.PI*2);cx.stroke()}
    }
    if(yBottom<H+20){
      cx.fillStyle="#060813";cx.beginPath();cx.moveTo(0,H+2);cx.lineTo(0,yBottom);
      for(let x=0;x<=W;x+=18)cx.lineTo(x,yBottom+Math.sin(x*.025)*5+Math.sin(x*.009)*11);
      cx.lineTo(W,H+2);cx.closePath();cx.fill();cx.fillStyle=rgba(pal.light,.85);cx.font='500 10px "DM Mono",monospace';cx.textAlign="right";cx.fillText("CHALLENGER DEEP · 6,000 FM",W-15,yBottom-12);
    }
    // Local scale follows the descent. The web UI supplies the full-zone overview.
    cx.font='400 10px "DM Mono",monospace';cx.lineWidth=1;cx.textAlign="right";
    for(const z of ZONES.slice(1)){
      const y=YM+(z.at-depth)*PX;if(y<-20||y>H+20)continue;
      cx.strokeStyle=rgba(pal.light,.2);cx.setLineDash([3,7]);cx.beginPath();cx.moveTo(RX,y);cx.lineTo(W,y);cx.stroke();cx.setLineDash([]);
      if(W>700){cx.fillStyle=rgba(pal.light,.7);cx.fillText(z.name.toUpperCase()+" · "+fmt(z.at)+" FM",W-14,y-8)}
    }
    cx.textAlign="left";cx.strokeStyle="rgba(173,213,230,.42)";cx.fillStyle="rgba(207,232,241,.72)";
    cx.beginPath();cx.moveTo(RX,Math.max(0,ySurface));cx.lineTo(RX,Math.min(H,yBottom));cx.stroke();
    const fmin=Math.max(0,Math.floor((depth-YM/PX)/10)*10),fmax=Math.min(MAX_DEPTH,depth+(H-YM)/PX);
    for(let f=fmin;f<=fmax;f+=10){
      const y=YM+(f-depth)*PX,major=f%50===0,label=f%100===0;
      cx.beginPath();cx.moveTo(RX,y);cx.lineTo(RX+(label?14:major?9:4),y);cx.lineWidth=label?1.4:.8;cx.stroke();
      if(label&&W>=700)cx.fillText(fmt(f),RX+19,y+3.5);
    }
    cx.fillStyle=rgb(pal.light);cx.beginPath();cx.moveTo(RX-10,YM-6);cx.lineTo(RX+3,YM);cx.lineTo(RX-10,YM+6);cx.closePath();cx.fill();cx.fillRect(RX,YM-1,W<700?15:26,2);
  }

  let last=performance.now(),lastDraw=0;
  function frame(t){
    const dt=clamp((t-last)/1000,0,.05),old=depth;last=t;
    depth=depthFrame(from,target,t-start,duration);velocity=dt?(depth-old)/dt:0;emit();
    // Render at ~30 FPS, and once per state change with reduced motion.
    if(!document.hidden&&(dirty||(!RM&&t-lastDraw>=31))){draw(t,clamp((t-lastDraw)/1000,0,.05));dirty=false;lastDraw=t}
    requestAnimationFrame(frame);
  }
  emit(true);requestAnimationFrame(frame);
  return {setDepth,reset,react};
}
