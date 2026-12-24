import {MAX_DEPTH as MAXDEPTH,ZONES,zoneOf,fmt} from "./result.mjs";
export function createOcean(onDepth){
  const RM=globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches??false;
  let depth=0,target=0,velocity=0;
/* ---------- the ocean ---------- */
const cv=document.getElementById('sea'),cx=cv?.getContext?.('2d');
if(!cx)return {setDepth(){},reset(){}};
let W=0,H=0,DPR=1,PX=5,RX=40,YM=0;
const STOPS=[[0,[26,125,136]],[110,[15,88,112]],[550,[10,47,74]],[2187,[5,21,38]],[3281,[3,10,20]],[6000,[1,3,6]]];
function water(d){
  d=Math.max(0,Math.min(6000,d));
  for(let i=1;i<STOPS.length;i++){
    if(d<=STOPS[i][0]){const a=STOPS[i-1],b=STOPS[i],t=(d-a[0])/(b[0]-a[0]);return a[1].map((v,k)=>Math.round(v+(b[1][k]-v)*t))}
  }
  return STOPS[STOPS.length-1][1];
}
const rgb=c=>'rgb('+c[0]+','+c[1]+','+c[2]+')';
const snow=[],glow=[];
function rand(a,b){return a+Math.random()*(b-a)}
function resize(){
  DPR=Math.min(2,window.devicePixelRatio||1);W=innerWidth;H=innerHeight;
  cv.width=W*DPR;cv.height=H*DPR;cx.setTransform(DPR,0,0,DPR,0,0);
  PX=W<700?4:5;RX=W<700?12:40;YM=H*.38;
  const n=RM?50:(W<700?90:150);
  while(snow.length<n)snow.push({x:rand(0,W),y:rand(0,H),z:rand(.2,1),r:rand(.6,2),ph:rand(0,6.28)});
  snow.length=n;
  while(glow.length<46)glow.push({x:rand(0,W),y:rand(0,H),z:rand(.3,1),ph:rand(0,6.28),sp:rand(.6,1.8),warm:Math.random()<.16});
}
addEventListener('resize',resize);resize();

function drawSea(dt,t){
  const d=depth,vel=velocity,y0=YM+(0-d)*PX;
  /* water column */
  const top=water(d-120),bot=water(d+220);
  let g=cx.createLinearGradient(0,0,0,H);g.addColorStop(0,rgb(top));g.addColorStop(1,rgb(bot));
  cx.fillStyle=g;cx.fillRect(0,0,W,H);
  /* light shafts */
  const ray=Math.pow(Math.max(0,1-d/520),1.6);
  if(ray>.01){
    const yTop=Math.max(0,y0);
    cx.save();cx.globalCompositeOperation='screen';
    for(let i=0;i<7;i++){
      const x=(i*.17+.06)*W+(RM?0:Math.sin(t/4200+i*1.7)*40),w=40+((i*37)%70),sl=160+i*30;
      const lg=cx.createLinearGradient(0,yTop,0,H);
      lg.addColorStop(0,'rgba(190,255,245,'+(.16*ray)+')');lg.addColorStop(1,'rgba(190,255,245,0)');
      cx.fillStyle=lg;cx.beginPath();cx.moveTo(x,yTop);cx.lineTo(x+w,yTop);cx.lineTo(x+w+sl,H);cx.lineTo(x+sl-w*.4,H);cx.closePath();cx.fill();
    }
    cx.restore();
  }
  /* dusk sky above the waterline */
  if(y0>0){
    const sg=cx.createLinearGradient(0,0,0,y0);sg.addColorStop(0,'#0a1c2a');sg.addColorStop(1,'#2d6676');
    cx.fillStyle=sg;cx.beginPath();cx.moveTo(0,0);cx.lineTo(W,0);
    for(let x=W;x>=0;x-=16)cx.lineTo(x,y0+Math.sin(x/70+(RM?0:t/900))*2.2);
    cx.closePath();cx.fill();
    cx.strokeStyle='rgba(233,240,232,.7)';cx.lineWidth=1.5;cx.beginPath();
    for(let x=0;x<=W;x+=16){const y=y0+Math.sin(x/70+(RM?0:t/900))*2.2;x?cx.lineTo(x,y):cx.moveTo(x,y)}
    cx.stroke();
  }
  /* seabed */
  const yb=YM+(MAXDEPTH-d)*PX;
  if(yb<H+20){
    cx.fillStyle='#010204';cx.beginPath();cx.moveTo(0,H+2);cx.lineTo(0,yb);
    for(let x=0;x<=W;x+=24)cx.lineTo(x,yb+Math.sin(x*.05)*5+Math.sin(x*.013)*9);
    cx.lineTo(W,H+2);cx.closePath();cx.fill();
  }
  /* marine snow, streaks when sinking fast */
  const sp=RM?0:Math.abs(vel)*PX;
  cx.strokeStyle='rgba(220,240,235,.6)';cx.fillStyle='rgba(220,240,235,.7)';
  for(const s of snow){
    s.y-=(sp*s.z*.75+(RM?0:9)*s.z)*dt;s.x+=(RM?0:Math.sin(t/1500+s.ph)*6*s.z*dt);
    if(s.y<-30){s.y=H+rand(0,30);s.x=rand(0,W)}
    if(s.x<-5)s.x=W+5;if(s.x>W+5)s.x=-5;
    cx.globalAlpha=(.12+.4*s.z)*(d>3000?.8:1);
    const len=Math.min(90,sp*s.z*.04);
    if(len>3){cx.lineWidth=s.r*.8;cx.beginPath();cx.moveTo(s.x,s.y);cx.lineTo(s.x,s.y+len);cx.stroke()}
    else{cx.beginPath();cx.arc(s.x,s.y,s.r*s.z+.3,0,6.283);cx.fill()}
  }
  cx.globalAlpha=1;
  /* living light, thicker with depth */
  const gn=Math.floor(Math.max(0,Math.min(1,(d-250)/2400))*40)+(d>110?6:0);
  for(let i=0;i<gn&&i<glow.length;i++){
    const o=glow[i];o.y-=(sp*o.z*.5+(RM?0:4)*o.z)*dt;o.x+=(RM?0:Math.cos(t/2300+o.ph)*7*o.z*dt);
    if(o.y<-20){o.y=H+20;o.x=rand(0,W)}
    const a=RM?.65:(.5+.5*Math.sin(t/1000*o.sp+o.ph));const al=Math.pow(a,2)*.9*o.z;
    const r=(o.warm?9:7)*o.z+2;
    const gr=cx.createRadialGradient(o.x,o.y,0,o.x,o.y,r*3);
    const c=o.warm?'255,122,80':'120,245,255';
    gr.addColorStop(0,'rgba('+c+','+al+')');gr.addColorStop(1,'rgba('+c+',0)');
    cx.fillStyle=gr;cx.beginPath();cx.arc(o.x,o.y,r*3,0,6.283);cx.fill();
  }
  /* zone lines */
  cx.font='400 10px "DM Mono",monospace';cx.textAlign='right';cx.lineWidth=1;
  for(const z of ZONES.slice(1)){
    const y=YM+(z.at-d)*PX;if(y<-20||y>H+20)continue;
    cx.strokeStyle='rgba(233,240,232,.16)';cx.setLineDash([3,6]);cx.beginPath();cx.moveTo(RX,y);cx.lineTo(W,y);cx.stroke();cx.setLineDash([]);
    cx.fillStyle='rgba(233,240,232,.7)';cx.fillText((z.name+' zone begins · '+fmt(z.at)+' fm').toUpperCase(),W-12,y-6);
  }
  if(yb<H+20&&yb>-20){cx.fillStyle='rgba(255,122,80,.95)';cx.fillText('CHALLENGER DEEP · ≈ 6,000 FM',W-12,yb-10)}
  /* depth ruler */
  cx.textAlign='left';
  const fmin=Math.max(0,Math.floor((d-YM/PX)/10)*10),fmax=Math.min(6000,d+(H-YM)/PX);
  cx.strokeStyle='rgba(233,240,232,.55)';cx.fillStyle='rgba(233,240,232,.8)';
  cx.beginPath();cx.moveTo(RX,Math.max(0,y0));cx.lineTo(RX,Math.min(H,yb));cx.stroke();
  for(let f=fmin;f<=fmax;f+=10){
    const y=YM+(f-d)*PX,maj=f%50===0,lab=f%100===0;
    cx.beginPath();cx.moveTo(RX,y);cx.lineTo(RX+(lab?16:maj?11:5),y);cx.lineWidth=lab?1.6:1;cx.stroke();
    if(lab&&W>=700)cx.fillText(fmt(f),RX+22,y+3.5);
  }
  if(y0>-20&&y0<H+20&&W>=700){cx.fillStyle='rgba(233,240,232,.9)';cx.fillText('SURFACE',RX+22,y0-8)}
  /* marker */
  cx.fillStyle='#ff6a3d';cx.beginPath();cx.moveTo(RX-12,YM-7);cx.lineTo(RX+2,YM);cx.lineTo(RX-12,YM+7);cx.closePath();cx.fill();
  cx.fillRect(RX,YM-1,W<700?18:30,2);
}


  let last=performance.now(),lastText="";
  function frame(t){
    const dt=Math.max(0,Math.min(.05,(t-last)/1000));last=t;
    const diff=target-depth;
    if(RM||Math.abs(diff)<.05){depth=target;velocity=0}
    else{const step=diff*(1-Math.exp(-dt*1.7));depth+=step;velocity=dt?step/dt:0}
    if(!document.hidden)drawSea(dt,t);
    const text=fmt(depth);
    if(text!==lastText){lastText=text;onDepth(text,zoneOf(depth).name+" zone")}
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  return {setDepth(value){target=Math.max(0,Math.min(MAXDEPTH,value))},reset(value=0){target=depth=Math.max(0,Math.min(MAXDEPTH,value));velocity=0}};
}
