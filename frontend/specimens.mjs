// Original illuminated field-guide illustrations, drawn at a common scale.
// These are stylised game specimens, not scientific identification plates.
const TAU=Math.PI*2;
const color=(rgb,a)=>"rgba("+rgb.join(",")+","+a+")";
export function paintSpecimen(canvas,id,rgb,locked=false){
  const c=canvas?.getContext?.("2d");if(!c)return false;
  canvas.width=480;canvas.height=300;
  c.setTransform(2,0,0,2,240,150);c.clearRect(-120,-75,240,150);
  const ink=locked?[105,148,168]:rgb;
  const light=c.createRadialGradient(0,0,4,0,0,90);
  light.addColorStop(0,color(ink,locked?.045:.18));light.addColorStop(1,color(ink,0));
  c.fillStyle=light;c.fillRect(-120,-75,240,150);
  c.lineCap="round";c.lineJoin="round";
  const stroke=(w=1.3,a=.9)=>{
    c.lineWidth=w;c.strokeStyle=color(ink,locked?a*.24:a);c.shadowColor=color(ink,locked?0:.65);c.shadowBlur=locked?0:6;c.stroke();c.shadowBlur=0;
  };
  const fill=(a=.15)=>{c.fillStyle=color(ink,locked?.045:a);c.fill()};
  const dot=(x,y,r=1.6,a=.9)=>{c.beginPath();c.arc(x,y,r,0,TAU);c.fillStyle=color(ink,locked?a*.19:a);c.shadowColor=color(ink,locked?0:.8);c.shadowBlur=locked?0:7;c.fill();c.shadowBlur=0};
  const oval=(x,y,rx,ry,a=0,w=1.3)=>{c.beginPath();c.ellipse(x,y,rx,ry,a,0,TAU);fill();stroke(w)};
  const move=(x,y)=>{c.beginPath();c.moveTo(x,y)};
  const end=(a=.15,w=1.4)=>{c.closePath();fill(a);stroke(w)};
  if(id==="moon-jelly"){
    move(-54,5);c.bezierCurveTo(-52,-68,52,-68,54,5);c.quadraticCurveTo(0,17,-54,5);end(.2,1.7);
    for(let i=-4;i<=4;i++){const x=i*11;move(x,8);c.bezierCurveTo(x+14,25,x-12,40,x+5,55);stroke(.95,.7)}
    for(let i=0;i<4;i++){c.save();c.rotate(i*TAU/4);oval(0,-12,7,12,0,1);c.restore()}
    for(let x=-36;x<=36;x+=9)dot(x,3,1.3);
  }else if(id==="manta"){
    move(0,-26);c.bezierCurveTo(-24,-51,-67,-35,-92,-1);c.quadraticCurveTo(-55,-11,-27,18);c.quadraticCurveTo(0,35,27,18);c.quadraticCurveTo(55,-11,92,-1);c.bezierCurveTo(67,-35,24,-51,0,-26);end(.22,1.8);
    for(const side of [-1,1]){move(side*9,-22);c.quadraticCurveTo(side*26,-7,side*75,-3);stroke(1,.7);dot(side*10,-15,2.4);move(side*8,-24);c.quadraticCurveTo(side*18,-42,side*2,-36);stroke(1.4)}
    move(0,28);c.bezierCurveTo(-15,40,25,55,8,68);stroke(1.6);
  }else if(id==="lanternfish"){
    move(65,0);c.bezierCurveTo(30,-31,-22,-25,-48,-6);c.lineTo(-78,-25);c.lineTo(-67,0);c.lineTo(-78,25);c.lineTo(-48,6);c.bezierCurveTo(-20,25,38,25,65,0);end(.21,1.6);
    move(-10,-16);c.lineTo(-26,-38);c.lineTo(18,-20);stroke(1.2);
    oval(39,-4,7,7,0,1.6);dot(41,-4,2.5,1);
    for(let i=0;i<9;i++)dot(-42+i*10,9+4*Math.sin(i*.6),2,1);
    move(-38,-4);c.quadraticCurveTo(0,4,27,-2);stroke(.8,.5);
  }else if(id==="vampire-squid"){
    move(0,-60);c.bezierCurveTo(-21,-56,-40,-32,-38,-10);c.quadraticCurveTo(-67,-18,-62,-40);c.quadraticCurveTo(-47,-62,-23,-42);c.bezierCurveTo(-17,-59,17,-59,23,-42);c.quadraticCurveTo(47,-62,62,-40);c.quadraticCurveTo(67,-18,38,-10);c.bezierCurveTo(40,-32,21,-56,0,-60);end(.18,1.3);
    move(-36,-10);c.bezierCurveTo(-64,21,-41,49,-55,57);c.quadraticCurveTo(-25,40,-16,31);c.quadraticCurveTo(-12,47,0,64);c.quadraticCurveTo(12,47,16,31);c.quadraticCurveTo(25,40,55,57);c.bezierCurveTo(41,49,64,21,36,-10);end(.22,1.7);
    for(let i=-3;i<=3;i++){move(i*10,0);c.quadraticCurveTo(i*13,32,i*17,48+Math.abs(i)*2);stroke(.9,.7)}
    dot(-14,-13,5);dot(14,-13,5);dot(-14,-13,2,1);dot(14,-13,2,1);
  }else if(id==="dumbo"){
    oval(-39,-24,24,15,-.5,1.6);oval(39,-24,24,15,.5,1.6);
    move(-29,15);c.bezierCurveTo(-54,-45,54,-45,29,15);c.quadraticCurveTo(0,39,-29,15);end(.25,1.8);
    for(let i=-3;i<=3;i++){let x=i*8;move(x,21);c.bezierCurveTo(x*2,48,x*2-8,59,x*2+8,47);stroke(3,.8)}
    dot(-13,4,3);dot(13,4,3);
  }else if(id==="sea-pig"){
    oval(0,-2,52,29,.08,1.8);
    for(let i=0;i<5;i++){let x=-37+i*18;move(x,13);c.quadraticCurveTo(x-8,37,x-2,45);stroke(5,.68);dot(x-2,45,3,.75)}
    for(const side of [-1,1]){move(side*22,-21);c.quadraticCurveTo(side*32,-51,side*23,-55);stroke(3,.8);dot(side*23,-55,2)}
    for(let i=0;i<8;i++)dot(-40+i*11,-11+Math.sin(i)*8,1.7,.7);
  }else if(id==="comb-jelly"){
    move(0,-58);c.bezierCurveTo(-49,-38,-48,23,0,49);c.bezierCurveTo(48,23,49,-38,0,-58);end(.13,1.7);
    for(let i=-3;i<=3;i++){
      const x=i*13;move(0,-52);c.bezierCurveTo(x,-28,x,24,0,44);stroke(1.1,.7);
      for(let j=0;j<12;j++){const t=j/12;dot(x*Math.sin(t*Math.PI)*.83,-50+t*94,1.6,.9)}
    }
    for(const side of [-1,1]){move(side*3,43);c.bezierCurveTo(side*24,48,side*28,68,side*48,62);stroke(1,.7)}
  }else if(id==="anglerfish"){
    move(44,-10);c.bezierCurveTo(30,-50,-54,-41,-67,-4);c.lineTo(-88,-29);c.lineTo(-79,4);c.lineTo(-89,29);c.lineTo(-59,18);c.bezierCurveTo(-24,53,35,32,57,10);c.lineTo(3,11);c.quadraticCurveTo(24,-1,44,-10);end(.2,1.7);
    move(-16,-32);c.bezierCurveTo(-9,-66,53,-65,64,-40);stroke(1.6);dot(64,-40,5,1);
    dot(20,-13,5,1);dot(21,-13,2,1);
    for(let i=0;i<6;i++){let x=12+i*6;move(x,11);c.lineTo(x+3,2);c.lineTo(x+6,11);stroke(.8)}
  }else if(id==="siphonophore"){
    move(-76,-49);c.bezierCurveTo(-3,-66,-22,32,67,55);stroke(2,.7);
    for(let i=0;i<10;i++){let t=i/9,x=-76+143*t+Math.sin(t*TAU)*10,y=-49+104*t;
      oval(x,y,13,9,.6,1.25);dot(x,y,3);
      move(x,y+6);c.bezierCurveTo(x-13,y+19,x+15,y+23,x+3,y+31);stroke(1,.7)}
  }else if(id==="gulper-eel"){
    move(-77,-20);c.bezierCurveTo(-38,-58,5,-14,0,3);c.bezierCurveTo(30,33,48,-12,84,35);c.quadraticCurveTo(40,3,7,15);c.bezierCurveTo(-24,61,-69,39,-80,6);c.lineTo(-20,3);c.closePath();fill(.22);stroke(1.7);
    move(-76,-19);c.quadraticCurveTo(-50,-3,-20,3);stroke(1.2,.8);
    dot(-64,-14,3);dot(84,35,2.2);
  }else if(id==="glass-sponge"){
    move(-45,-48);c.quadraticCurveTo(0,-65,45,-48);c.quadraticCurveTo(24,22,12,52);c.quadraticCurveTo(0,62,-12,52);c.quadraticCurveTo(-24,22,-45,-48);end(.1,1.7);
    oval(0,-48,45,10,0,1.25);
    for(let i=-4;i<=4;i++){move(i*10,-48);c.lineTo(i*3,51);stroke(.8,.7)}
    for(let y=-40;y<=40;y+=12){const w=41-(y+40)*.32;move(-w,y);c.quadraticCurveTo(0,y+12,w,y);stroke(.75,.6)}
    for(let i=0;i<7;i++){move(-8+i*2,53);c.quadraticCurveTo(-20+i*6,62,-27+i*9,67);stroke(.8)}
  }else if(id==="nautilus"){
    oval(-5,0,49,48,.1,1.8);
    c.beginPath();for(let i=0;i<=100;i++){const t=i/100,a=t*TAU*2.1,r=46*Math.exp(-2.9*t);const x=-5+Math.cos(a)*r,y=Math.sin(a)*r;i?c.lineTo(x,y):c.moveTo(x,y)}stroke(1.9,1);
    for(let i=0;i<12;i++){const a=i*TAU/12;move(-5+Math.cos(a)*48,Math.sin(a)*48);c.lineTo(-5+Math.cos(a+.28)*35,Math.sin(a+.28)*35);stroke(1,.6)}
    oval(43,15,15,12,.4,1.3);dot(49,11,2.8);
    for(let i=0;i<6;i++){move(47,15+i*2);c.bezierCurveTo(64,10+i*6,80,35+i*3,68+i*4,48+i);stroke(1.25,.85)}
  }else{return false}
  return true;
}
