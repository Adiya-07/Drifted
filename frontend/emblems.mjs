// Original emblems drawn with paths, not external artwork. All five use the
// same 180-unit coordinate system, but silhouettes and details are distinct.
const TAU=Math.PI*2;
const tint=(rgb,alpha)=>'rgba('+rgb.join(',')+','+alpha+')';
const white=[231,255,250];
export const EMBLEMS=Object.freeze({
  pearl:{name:"Pearl",intensity:1},
  frond:{name:"Sea fern",intensity:2},
  lantern:{name:"Lantern jelly",intensity:3},
  bloom:{name:"Radiant bloom",intensity:4},
  crown:{name:"Abyssal crown",intensity:5}
});
export function paintEmblem(canvas,kind,rgb){
  const c=canvas?.getContext?.("2d");if(!c)return false;
  const size=180,ratio=2;
  canvas.width=size*ratio;canvas.height=size*ratio;
  c.setTransform(ratio,0,0,ratio,0,0);c.clearRect(0,0,size,size);
  if(!Object.prototype.hasOwnProperty.call(EMBLEMS,kind))return false;
  const tier=EMBLEMS[kind].intensity;
  c.translate(90,90);
  const g=c.createRadialGradient(0,0,0,0,0,88);
  g.addColorStop(0,tint(rgb,.15+tier*.06));g.addColorStop(.5,tint(rgb,.04+tier*.025));g.addColorStop(1,tint(rgb,0));
  c.fillStyle=g;c.fillRect(-90,-90,180,180);
  c.lineJoin="round";c.lineCap="round";
  const stroke=(width=1.4,alpha=.85,glow=9)=>{
    c.lineWidth=width;c.strokeStyle=tint(rgb,alpha);c.shadowColor=tint(rgb,.95);c.shadowBlur=glow*(tier>=4?1.45:1.15);c.stroke();c.shadowBlur=0;
  };
  const dot=(x,y,r=2,alpha=1)=>{
    c.beginPath();c.arc(x,y,r,0,TAU);c.fillStyle=tint(rgb,alpha);c.shadowColor=tint(rgb,.75);c.shadowBlur=8;c.fill();c.shadowBlur=0;
  };
  const circle=(r,width=1,alpha=.5)=>{c.beginPath();c.arc(0,0,r,0,TAU);stroke(width,alpha,6)};
  const polar=(r,a)=>[Math.cos(a)*r,Math.sin(a)*r];
  const gem=(x,y,r)=>{
    c.beginPath();c.moveTo(x,y-r);c.lineTo(x+r*.55,y);c.lineTo(x,y+r);c.lineTo(x-r*.55,y);c.closePath();
    c.fillStyle=tint(rgb,.17);c.fill();stroke(1.3,.95,10);
  };
  if(kind==="pearl"){
    circle(25,1.6,.72);
    c.beginPath();c.arc(0,0,16,0,TAU);
    const pg=c.createRadialGradient(-6,-7,1,0,0,17);pg.addColorStop(0,tint(white,.95));pg.addColorStop(.5,tint(rgb,.6));pg.addColorStop(1,tint(rgb,.15));
    c.fillStyle=pg;c.fill();stroke(1.2,.8,7);
    c.beginPath();c.ellipse(0,0,36,11,-.48,0,TAU);stroke(.9,.45,5);
    dot(-31,15,1.9,.8);dot(29,-16,1.5,.6);
  }else if(kind==="frond"){
    // Paired curling sea fern leaves, with a bead on each growing tip.
    for(const side of [-1,1]){
      c.save();c.scale(side,1);
      c.beginPath();c.moveTo(0,48);c.bezierCurveTo(18,30,5,-15,24,-48);stroke(2,.92,9);
      for(let i=0;i<5;i++){
        const y=27-i*13,x=9+i*2;
        c.beginPath();c.moveTo(x,y);c.quadraticCurveTo(x+31,y-3,x+25,y-18);c.quadraticCurveTo(x+12,y-15,x,y);c.closePath();
        c.fillStyle=tint(rgb,.12);c.fill();stroke(1.15,.9,6);dot(x+25,y-18,1.8,.85);
      }
      c.restore();
    }
    dot(0,48,3,.8);circle(58,.65,.23);dot(0,-57,2,.9);
  }else if(kind==="lantern"){
    // A lantern jelly: ridged translucent bell and five filament ribbons.
    c.beginPath();c.moveTo(-36,-4);c.bezierCurveTo(-36,-62,36,-62,36,-4);c.quadraticCurveTo(0,9,-36,-4);c.closePath();
    const jelly=c.createLinearGradient(0,-48,0,9);jelly.addColorStop(0,tint(rgb,.38));jelly.addColorStop(1,tint(rgb,.05));c.fillStyle=jelly;c.fill();stroke(2,.98,15);
    for(const x of [-24,-12,0,12,24]){
      c.beginPath();c.moveTo(x,-1);c.quadraticCurveTo(x*1.2,-37,0,-45);stroke(.9,.67,6);
      c.beginPath();c.moveTo(x,3);c.bezierCurveTo(x+13,20,x-12,33,x+5,50+Math.abs(x)*.18);stroke(1.4,.85,8);
      dot(x+5,50+Math.abs(x)*.18,1.7,.9);
    }
    dot(0,-16,4,.95);dot(-12,-19,1.6,.8);dot(12,-19,1.6,.8);
  }else if(kind==="bloom"){
    // A radial radiolarian-like organism, with eight pointed living petals.
    circle(18,1.5,.8);circle(10,1,.6);
    for(let n=0;n<8;n++){
      const a=n*TAU/8;c.save();c.rotate(a);
      c.beginPath();c.moveTo(0,-15);c.bezierCurveTo(-22,-24,-13,-48,0,-64);c.bezierCurveTo(13,-48,22,-24,0,-15);c.closePath();
      const petal=c.createLinearGradient(0,-14,0,-64);petal.addColorStop(0,tint(white,.65));petal.addColorStop(.33,tint(rgb,.65));petal.addColorStop(1,tint(rgb,.22));c.fillStyle=petal;c.fill();stroke(2,1,15);
      c.beginPath();c.moveTo(0,-18);c.quadraticCurveTo(-9,-40,0,-57);stroke(.9,.7,8);
      dot(0,-64,2.2,.9);c.restore();
      const [x,y]=polar(47,a+TAU/16);dot(x,y,2.0,.65);
    }
    gem(0,0,11);dot(0,0,3,1);circle(73,.65,.35);
  }else if(kind==="crown"){
    // An abyssal crystalline crown: three broad crescent wings encircle a
    // suspended central diamond and a dotted orbit, not a literal trophy.
    for(let n=0;n<3;n++){
      c.save();c.rotate(n*TAU/3);
      c.beginPath();c.moveTo(0,-13);c.bezierCurveTo(-40,-18,-57,-50,-31,-65);c.bezierCurveTo(-34,-39,-10,-40,0,-59);c.bezierCurveTo(10,-40,34,-39,31,-65);c.bezierCurveTo(57,-50,40,-18,0,-13);c.closePath();
      const wing=c.createLinearGradient(0,-13,0,-65);wing.addColorStop(0,tint(white,.78));wing.addColorStop(.45,tint(rgb,.64));wing.addColorStop(1,tint(rgb,.21));c.fillStyle=wing;c.fill();stroke(2.2,1,16);
      c.beginPath();c.moveTo(-31,-65);c.quadraticCurveTo(-20,-32,0,-23);c.quadraticCurveTo(20,-32,31,-65);stroke(.9,.8,8);
      dot(0,-59,2.5,1);c.restore();
    }
    circle(71,1,.5);circle(23,1.1,.65);
    for(let i=0;i<18;i++){const [x,y]=polar(77,i*TAU/18);dot(x,y,i%3===0?2.2:1,.7)}
    gem(0,0,18);dot(0,0,4,1);
  }
  return true;
}
