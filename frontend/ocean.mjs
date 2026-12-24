// Drifted's own dusk-to-trench scene. The camera follows the displayed depth,
// while fish occupy world coordinates (rather than being stuck to the screen).
import {MAX_DEPTH,zoneOf,fmt} from "./result.mjs";
import {EMBLEMS} from "./emblems.mjs";
const STOPS=[
  [0,[22,74,104],[115,206,207]],
  [200,[14,46,74],[82,180,208]],
  [1000,[9,23,49],[72,132,210]],
  [4000,[5,10,25],[118,103,215]],
  [6000,[7,8,20],[174,120,200]],
  [10000,[11,8,19],[238,171,104]]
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
  return {water:STOPS.at(-1)[1],light:STOPS.at(-1)[2]};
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
  const intensity=Object.hasOwn(EMBLEMS,kind)?EMBLEMS[kind].intensity:0;
  const duration=intensity===5?2800:intensity===4?1900:intensity===3?1250:850;
  const p=clamp(elapsed/duration,0,1);
  return {intensity,duration,progress:p,fade:(1-p)*(1-p),
    particles:intensity===5?64:intensity===4?36:intensity===3?15:intensity===2?8:4,
    waves:intensity===5?3:intensity===4?2:0};
}
export function depthDuration(from,to){return from===to?0:clamp(2400+Math.abs(to-from)*1.65,2600,4200)}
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
  let horizon=.72,horizonFrom=.72,horizonTo=.72,horizonStart=0;
  function emit(force=false){
    const text=fmt(depth),zone=zoneOf(depth).name+" zone";
    if(force||reported?.text!==text||reported?.zone!==zone||(depth===target&&reported?.depth!==depth)){reported={text,zone,depth};onDepth(text,zone,depth)}
  }
  function reset(value=0){target=depth=from=clamp(Number.isFinite(value)?value:0,0,MAX_DEPTH);duration=velocity=0;signal=null;emit(true);dirty=true}
  function setDepth(value){
    const next=clamp(Number.isFinite(value)?value:0,0,MAX_DEPTH);if(next===target)return;
    from=depth;target=next;start=performance.now();duration=RM||!cx?0:depthDuration(from,target);dirty=true;
    if(!duration){depth=target;emit(true)}
  }
  function setScreen(next){
    if(screen===next)return;if(screen==="reveal")signal=null;screen=next;horizonFrom=horizon;horizonTo=next==="intro"?.72:.34;horizonStart=performance.now();
    if(RM||!cx)horizon=horizonTo;dirty=true;
  }
  function react(color,ranked=true,kind=null){
    if(RM||!cx||!Array.isArray(color)||color.length!==3||!color.every(v=>Number.isFinite(v)&&v>=0&&v<=255))return;
    signal={color:[...color],at:performance.now(),ranked,kind};dirty=true;
  }
  let W=0,H=0,DPR=1,PX=2.1,RX=30,snow=[];
  emit(true);
  if(!cx)return {setDepth,reset,react,setScreen,isSettled:()=>depth===target};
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
    const g=cx.createLinearGradient(0,0,0,Math.max(y,1));g.addColorStop(0,"#102537");g.addColorStop(.8,"#345b6b");g.addColorStop(1,"#597c84");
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
      const deep=d>=1000;
      // Shoals become sparse at depth. Seeded decisions are fixed in world space.
      if(d>=1000&&noise(band*13+7)<depthAtmosphere(d).biolume*.67)continue;
      const group=deep?1+band%2:3+band%5;
      const travel=(RM?0:t/1000)*(deep?10:18)+noise(band*3+7)*(W+120);
      const leader=((travel%(W+160))+W+160)%(W+160)-80;
      const color=deep?mix(pal.light,[31,52,70],.38):mix(pal.water,[4,19,30],.79);
      for(let j=0;j<group;j++){
        const x=dir===1?leader-j*33:W-leader+j*33;
        const y=worldY(d+j*4+Math.sin((RM?0:t)/1700+j)*2,depth,anchor,PX);
        if(x<-35||x>W+35||y<0||y>H+30)continue;
        const sz=(W<650?6:10)+noise(band*7+j)*8;
        fish(x,y,sz,dir,j+band,t,color,deep?.67:.83,deep);
      }
    }
  }
  // A small amber ray is Drifted's original protagonist. It banks and tucks
  // its wings while the world scrolls upward with each earned depth change.
  function ray(t){
    if(screen==="intro")return;
    const moving=clamp(Math.abs(velocity)/700,0,1),x=W*(W<650?.76:.77)-moving*W*.11,baseY=H*horizon+15;
    const age=signal?clamp((t-signal.at)/1100,0,1):1;
    const kick=signal?Math.sin(age*Math.PI)*20:0;
    const y=baseY+Math.sin(t/1400)*4+moving*60+kick;
    const s=W<650?12:19,flap=(RM?0:Math.sin(t/(moving>0.1?125:230)))*s*.22;
    if(signal&&age<1)halo(x,y,90,signal.color,.24*(1-age));
    halo(x,y,s*3.5,[246,174,93],.11);
    cx.save();cx.translate(x,y);cx.rotate(.20+moving*.37);cx.lineWidth=1.25;
    // Tapering whip tail and a forked diamond-shaped body, seen from above.
    cx.strokeStyle="#b7774d";cx.beginPath();cx.moveTo(-s*.35,s*.50);cx.quadraticCurveTo(-s*.65,s*1.15,-s*.25,s*1.85);cx.quadraticCurveTo(s*.1,s*2.2,-s*.14,s*2.55);cx.stroke();
    cx.fillStyle="#d28a51";cx.beginPath();cx.moveTo(0,-s*.70);cx.quadraticCurveTo(s*.47,-s*.9,s*1.7,-s*.02+flap);cx.quadraticCurveTo(s*.85,s*.03,s*.36,s*.64);cx.quadraticCurveTo(0,s*.79,-s*.36,s*.64);cx.quadraticCurveTo(-s*.85,s*.03,-s*1.7,-s*.02+flap);cx.quadraticCurveTo(-s*.47,-s*.9,0,-s*.70);cx.closePath();cx.fill();
    cx.strokeStyle="#f3ca98";cx.stroke();cx.fillStyle="#f0b978";cx.beginPath();cx.ellipse(0,-s*.04,s*.43,s*.60,0,0,Math.PI*2);cx.fill();
    cx.fillStyle="#492f2e";for(const dir of [-1,1]){cx.beginPath();cx.arc(dir*s*.24,-s*.34,s*.08,0,Math.PI*2);cx.fill()}
    cx.strokeStyle="#f7d9a5a0";cx.beginPath();cx.moveTo(-s*1.28,flap);cx.quadraticCurveTo(-s*.66,-s*.1,0,s*.35);cx.quadraticCurveTo(s*.66,-s*.1,s*1.28,flap);cx.stroke();cx.restore();

  }
  // Distant living lights, positioned at fixed depth bands. Long filaments
  // drift at the sides rather than visually competing with the player.
  function strangeLife(t,anchor,pal,atmo){
    if(atmo.biolume<=.01)return;
    const bandSize=126,min=Math.max(280,depth-anchor/PX-48),max=depth+(H-anchor)/PX+48;
    for(let n=Math.floor(min/bandSize);n<=Math.ceil(max/bandSize);n++){
      const d=n*bandSize+32+noise(n*9)*62;if(d<280||d>MAX_DEPTH)continue;
      const y=worldY(d,depth,anchor,PX);
      if(y<-85||y>H+85)continue;
      const side=n%2,drift=(RM?0:Math.sin(t/5000+n))*W*.022;
      const x=W*(side?.86-noise(n*13)*.13:.13+noise(n*13)*.13)+drift;
      const size=(W<650?13:20)+noise(n*17)*24,alpha=.12+.30*atmo.biolume;
      const color=n%3===0?[95,231,213]:mix(pal.light,[148,233,248],.25);
      cx.save();cx.translate(x,y);
      if(d>=2500&&n%3===0){
        // Slowly coiling siphonophore: tapering spaced glow nodes.
        for(let i=0;i<14;i++){
          const yy=(i-7)*size*.39,xx=Math.sin(i*.63+(RM?0:t/2900)+n)*size*.26;
          halo(xx,yy,size*.7,color,alpha*.16);
          cx.fillStyle=rgba(color,alpha*(1-i/20));cx.beginPath();cx.ellipse(xx,yy,Math.max(1,size*.12*(1-i/18)),Math.max(1,size*.08),0,0,Math.PI*2);cx.fill();
        }
      }else{
        const pulse=RM?1:1+.08*Math.sin(t/1900+n);
        halo(0,-size*.12,size*2,color,alpha*.24);
        cx.strokeStyle=rgba(color,alpha*.8);cx.fillStyle=rgba(color,alpha*.13);cx.lineWidth=.9;
        cx.beginPath();cx.moveTo(-size*.65,0);cx.quadraticCurveTo(-size*.56,-size*pulse,0,-size*.74*pulse);cx.quadraticCurveTo(size*.56,-size*pulse,size*.65,0);cx.quadraticCurveTo(0,size*.21,-size*.65,0);cx.closePath();cx.fill();cx.stroke();
        for(let i=-2;i<=2;i++){const xx=i*size*.23;cx.beginPath();cx.moveTo(xx,0);cx.bezierCurveTo(xx+size*.32,size*.60,xx-size*.27,size*1.05,xx+Math.sin(t/2700+i)*size*.2,size*1.45);cx.stroke()}
        cx.fillStyle=rgba(color,alpha);cx.beginPath();cx.arc(0,-size*.30,2,0,Math.PI*2);cx.fill();
      }
      cx.restore();
    }
  }
  function pressureWalls(anchor,pal,atmo){
    if(atmo.abyss<=.01)return;
    // Curving canyon edges instead of repeated foreground rocks. Geometry
    // follows camera depth so silhouettes move naturally during descent.
    for(const side of [-1,1]){
      cx.save();if(side===1){cx.translate(W,0);cx.scale(-1,1)}
      const width=Math.min(W*.23,240)*(.45+atmo.hadal*.55);
      for(let layer=0;layer<2;layer++){
        cx.fillStyle=rgba(mix(pal.water,[1,3,10],.76),atmo.abyss*(layer?.68:.34));
        cx.beginPath();cx.moveTo(0,0);
        for(let y=0;y<=H+24;y+=24){
          const d=depth+(y-anchor)/PX,edge=width*(.55+.19*Math.sin(d/170+side*2+layer)+.13*Math.sin(d/49+layer*2.3))*(layer?.6:1);
          cx.lineTo(edge,y);
        }
        cx.lineTo(0,H+24);cx.closePath();cx.fill();
      }
      cx.restore();
    }
  }
  function celebration(t){
    if(!signal)return;
    const f=celebrationFrame(signal.kind,t-signal.at);
    if(f.progress>=1){signal=null;return}
    // A brief current of light through the water, no solid flash or card.
    const x=W*.5,y=H*.46,r=Math.min(W,H),p=f.progress,col=signal.color;
    halo(x,y,r*(.31+p*.70),col,(f.intensity>=4?.16:.065)*f.fade);
    if(f.waves){
      cx.lineWidth=1.2;
      for(let n=0;n<f.waves;n++){
        const q=clamp(p*1.35-n*.16,0,1);if(q<=0||q>=1)continue;
        cx.strokeStyle=rgba(col,.48*(1-q)*(1-q));
        cx.beginPath();cx.ellipse(x,y,Math.max(2,r*(.10+q*.78)),Math.max(2,r*(.075+q*.54)),0,0,Math.PI*2);cx.stroke();
      }
    }
    cx.lineCap="round";
    for(let i=0;i<f.particles;i++){
      const a=i*Math.PI*2/f.particles+noise(i*11)*.18,
        speed=.45+noise(i*7+21)*.55,dist=r*(.09+p*speed*.61),
        xx=x+Math.cos(a)*dist,yy=y+Math.sin(a)*dist*.72,
        opacity=(.35+noise(i*19)*.55)*f.fade;
      cx.strokeStyle=rgba(col,opacity*.76);cx.lineWidth=1+noise(i*3)*1.5;
      cx.beginPath();cx.moveTo(xx,yy);cx.lineTo(xx-Math.cos(a)*(8+20*p),yy-Math.sin(a)*(8+20*p));cx.stroke();
      cx.fillStyle=rgba([241,254,255],opacity);cx.beginPath();cx.arc(xx,yy,1+noise(i*9)*1.5,0,Math.PI*2);cx.fill();
    }
  }
  function reef(t,anchor,pal){
    // Scattered, original silhouettes anchored in the water column.
    for(const [d,side,seed] of [[145,0,1],[410,1,2],[940,0,3],[1390,1,4],[2600,0,5],[4150,1,6],[6100,0,7],[7850,1,8]]){
      const y=worldY(d,depth,anchor,PX),w=Math.min(W*.16,170),x=side?W-w:0;
      if(y<-160||y>H+180)continue;
      cx.fillStyle=rgba(mix(pal.water,[2,8,17],.67),.78);
      cx.beginPath();cx.moveTo(x,y+60);cx.lineTo(x,y-70);
      for(let i=0;i<=8;i++){const xx=x+i*w/8,yy=y-20-noise(seed*19+i)*70;cx.lineTo(xx,yy)}
      cx.lineTo(x+w,y+70);cx.closePath();cx.fill();
      // Small soft coral / sea fans on ledges.
      cx.strokeStyle=rgba(mix(pal.light,[9,21,34],.80),.86);cx.lineWidth=3;cx.lineCap="round";
      for(let i=0;i<4;i++){
        let xx=x+w*(.13+i*.19),yy=y-15-noise(i+seed)*35,h=12+noise(i*9+seed)*27;
        const bend=Math.sin(t/1900+i)*2;
        cx.beginPath();cx.moveTo(xx,yy);cx.quadraticCurveTo(xx+4,yy-h*.5,xx+bend,yy-h);cx.moveTo(xx+1,yy-h*.3);cx.lineTo(xx-8,yy-h*.7);cx.moveTo(xx+2,yy-h*.5);cx.lineTo(xx+9,yy-h*.85);cx.stroke();
      }
    }
  }
  function draw(t,dt){
    const pal=oceanPalette(depth),atmo=depthAtmosphere(depth),anchor=H*horizon,surface=worldY(0,depth,anchor,PX),bottom=worldY(MAX_DEPTH,depth,anchor,PX)+H*.30,tt=RM?0:t;
    const grad=cx.createLinearGradient(0,0,0,H);grad.addColorStop(0,rgb(mix(pal.water,[5,16,32],.30)));grad.addColorStop(.62,rgb(pal.water));grad.addColorStop(1,rgb(mix(pal.water,[3,10,25],.52)));cx.fillStyle=grad;cx.fillRect(0,0,W,H);
    halo(W*.52,H*.32,Math.max(W,H)*.68,pal.light,.09-.04*atmo.abyss);
    if(atmo.abyss>0)halo(W*.76,H*.72,Math.min(W,H)*.46,pal.light,.04*atmo.abyss);
    const light=atmo.sun;
    if(light>.01){cx.save();cx.globalCompositeOperation="screen";for(let i=0;i<6;i++){
      const x=W*(i*.19-.08)+Math.sin(tt/5100+i)*20,top=Math.max(0,surface);
      const g=cx.createLinearGradient(0,top,0,H);g.addColorStop(0,rgba([160,222,223],.11*light));g.addColorStop(1,"rgba(160,222,223,0)");cx.fillStyle=g;cx.beginPath();cx.moveTo(x,top);cx.lineTo(x+29,top);cx.lineTo(x+160,H);cx.lineTo(x+76,H);cx.closePath();cx.fill();
    }cx.restore()}
    if(screen!=="intro"){pressureWalls(anchor,pal,atmo);reef(tt,anchor,pal)}
    wildlife(tt,pal,anchor);
    if(screen!=="intro")strangeLife(tt,anchor,pal,atmo);
    // Marine snow speeds up during the plunge; no flashing or timer blocking.
    const speed=RM?0:Math.min(Math.abs(velocity)*PX,2200);
    for(const p of snow){
      p.y-=((RM?0:5)+speed*.34)*p.z*dt;if(p.y<-24){p.y+=H+48;p.x=(p.x+W*.37)%W}
      if(p.y<surface)continue;
      const len=Math.min(45,speed*p.z*.028),a=(.18+p.z*.28)*(1-atmo.abyss*.42);cx.strokeStyle=rgba(pal.light,a);cx.fillStyle=rgba([203,229,233],a);
      cx.beginPath();if(len>3){cx.moveTo(p.x,p.y);cx.lineTo(p.x,p.y+len);cx.lineWidth=p.r*.8;cx.stroke()}else{cx.arc(p.x,p.y,p.r*p.z+.35,0,Math.PI*2);cx.fill()}
    }
    sky(surface,tt);
    if(bottom<H+50){
      for(let k=0;k<2;k++){cx.fillStyle=k?"#100f1b":"#1b1827";cx.beginPath();cx.moveTo(0,H+3);cx.lineTo(0,bottom);for(let x=0;x<=W+20;x+=16)cx.lineTo(x,bottom+Math.sin(x*.018+k*1.7)*13+Math.sin(x*.007)*12+k*18);cx.lineTo(W,H+3);cx.closePath();cx.fill()}
    }
    if(screen!=="intro"){
      celebration(t);
      // One quiet scale on the left, not a separate sidebar.
      cx.strokeStyle="#d5e7e654";cx.fillStyle="#c4dbddaa";cx.lineWidth=1;cx.font='11px ui-monospace,monospace';cx.textAlign="left";
      const fmin=Math.max(0,Math.ceil((depth-anchor/PX)/25)*25),fmax=Math.min(MAX_DEPTH,depth+(H-anchor)/PX);
      cx.beginPath();cx.moveTo(RX,Math.max(0,surface));cx.lineTo(RX,Math.min(H,bottom));cx.stroke();
      for(let f=fmin;f<=fmax;f+=25){const y=worldY(f,depth,anchor,PX),major=f%100===0;cx.beginPath();cx.moveTo(RX,y);cx.lineTo(RX+(major?10:4),y);cx.stroke();if(major&&W>=650)cx.fillText(fmt(f)+" m",RX+15,y+4)}
      cx.fillStyle="#f3b66d";cx.beginPath();cx.moveTo(RX-7,anchor);cx.lineTo(RX-14,anchor-5);cx.lineTo(RX-14,anchor+5);cx.closePath();cx.fill();
      ray(tt);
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
  return {setDepth,reset,react,setScreen,isSettled:()=>depth===target};
}
