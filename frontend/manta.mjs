// Each wing is a ribbon. The shoulder leads the tip through the stroke.
export const skins=["#e5a14c","#20dbc6","#ed639c","#9980ff","#78cc45",
  "#39aeff","#ff764a","#e8da37","#d16cf3","#9eddea"];

export function fin(u,phase,glide,side){
  const wave=Math.sin(phase-1.85*u+side*.09);
  const bend=u*u*wave*(.55+.24*glide);
  const x=.06+1.72*u-.23*u*u*wave*wave;
  const top=-.63+.64*u-.22*Math.sin(Math.PI*u)+bend;
  const bottom=top+1.35*(1-u)**1.65;
  return {x,top,bottom};
}

export function paintManta(c,x,y,size,time,slot=0,glide=0,bank=0,deep=0){
  const ink=skins[slot],phase=time/510+slot*2.4;
  c.save();c.translate(x,y);c.rotate(bank);c.scale(size,size);
  c.lineCap="round";c.lineJoin="round";
  // The tail wave travels from the spine out to a tapering tip.
  c.beginPath();c.moveTo(-.07,.54);
  for(const side of [-1,1])for(let i=0;i<=22;i++){
    const u=side<0?i/22:1-i/22;
    const offset=u*(.34*Math.sin(phase-4.7*u)+.16*Math.sin(phase*.63-2*u));
    c.lineTo(offset+side*.068*(1-u),.54+u*2.05);
  }
  c.fillStyle="#102139";c.fill();c.strokeStyle=ink+"bb";c.lineWidth=.023;c.stroke();
  for(const side of [-1,1]){
    c.save();c.scale(side,1);
    const ribs=Array.from({length:17},(_,i)=>fin(i/16,phase,glide,side));
    const tip=ribs[ribs.length-1];
    const satin=c.createLinearGradient(.18,-.44,tip.x,tip.top+.4);
    satin.addColorStop(0,"#152842");satin.addColorStop(.32,ink);
    satin.addColorStop(.66+.12*Math.sin(phase),ink);satin.addColorStop(1,"#153351");
    c.beginPath();
    for(const r of ribs)c.lineTo(r.x,r.top);
    for(let i=15;i>=0;i--)c.lineTo(ribs[i].x,ribs[i].bottom);
    c.closePath();c.fillStyle=satin;c.fill();
    c.lineWidth=.035;c.strokeStyle=ink;c.stroke();
    c.save();c.clip();
    const shade=c.createLinearGradient(0,-.75,.14,.58);
    shade.addColorStop(0,"#ffffff99");shade.addColorStop(.38,"#ffffff00");
    shade.addColorStop(1,"#041835cc");c.fillStyle=shade;c.fillRect(0,-2,2,4);
    c.restore();
    c.beginPath();
    for(const r of ribs)c.lineTo(r.x,r.top+.14*(r.bottom-r.top));
    c.lineWidth=.026;c.strokeStyle="#fffbe8cf";c.stroke();
    c.shadowColor=ink;c.shadowBlur=2+deep*4;
    for(let j=1;j<=11;j++){
      const r=ribs[j];
      c.globalAlpha=.6+.2*deep+.2*Math.sin(phase-j*.52);
      c.fillStyle="#ecffff";c.beginPath();
      c.arc(r.x,r.top+(r.bottom-r.top)*(.4+.14*Math.sin(j*.85)),.05-j*.002,0,Math.PI*2);c.fill();
    }
    c.restore();
  }
  c.beginPath();c.moveTo(0,.9);
  for(const d of [1,-1]){
    if(d===-1)c.moveTo(0,.9);
    c.bezierCurveTo(.23*d,.47,.63*d,-.12,.36*d,-.66);
    c.quadraticCurveTo(.27*d,-.82,0,-.68);
  }
  c.fillStyle=ink;c.fill();
  const light=c.createRadialGradient(.17*Math.sin(phase),-.45,.02,0,0,.76);
  light.addColorStop(0,"#fff9dca8");light.addColorStop(.56,"#ffffff00");light.addColorStop(1,"#051a31bf");
  c.fillStyle=light;c.fill();
  for(const d of [-1,1]){
    c.beginPath();c.moveTo(.38*d,-.56);
    c.quadraticCurveTo(.37*d,-.88,.16*d,-.98);
    c.quadraticCurveTo(.26*d,-.77,.13*d,-.59);
    c.fillStyle=ink+"df";c.fill();c.strokeStyle="#fff2cf9c";c.lineWidth=.026;c.stroke();
    c.beginPath();c.arc(.245*d,-.43,.086,0,Math.PI*2);c.fillStyle="#081b2d";c.fill();
    c.beginPath();c.arc(.245*d-.022,-.458,.027,0,Math.PI*2);c.fillStyle="white";c.fill();
  }
  c.restore();
}
