// Presentation only. The backend is the sole authority for scored answers.
export const MAX_DEPTH=6000;
export const ZONES=[{at:0,name:"Sunlight"},{at:109,name:"Twilight"},{at:547,name:"Midnight"},{at:2187,name:"Abyssal"},{at:3281,name:"Hadal"}];
export const TIERS=Object.freeze({
  common:{name:"Obvious",color:"var(--t1)",rgb:[170,190,205],bar:"▁",points:10},
  familiar:{name:"Familiar",color:"var(--t2)",rgb:[87,226,163],bar:"▂",points:25},
  rare:{name:"Uncommon",color:"var(--t3)",rgb:[94,171,255],bar:"▄",points:50},
  deep_cut:{name:"Rare",color:"var(--t4)",rgb:[194,145,255],bar:"▆",points:75},
  kodi:{name:"Trench",color:"var(--t5)",rgb:[255,207,114],bar:"█",points:100}
});
export const fmt=n=>Math.round(n).toLocaleString("en-US");
export function zoneOf(depth){return ZONES.reduce((zone,next)=>depth>=next.at?next:zone,ZONES[0])}
export function fathoms(points,count){return points*MAX_DEPTH/(count*100)}
export function remainingMilliseconds(deadline,serverTime,receivedAt,currentTime){
  if(!deadline)return null;
  const delta=Date.parse(deadline)-Date.parse(serverTime);
  return Number.isFinite(delta)?Math.max(0,delta-Math.max(0,currentTime-receivedAt)):0;
}
export function receiptView(receipt){
  if(receipt.outcome!=="accepted")return {name:"Drifted",color:"var(--muted)",rgb:[127,149,168],bar:"·",points:0,answer:receipt.outcome==="timed_out"?"Time ran out.":"Skipped.",frequency:"",ranked:false};
  const rarity=receipt.rarity??{};
  if(rarity.points===null||rarity.points===undefined)return {name:"Correct",color:"var(--foam)",rgb:[111,221,218],bar:"○",points:0,answer:receipt.answer?.name??"Correct answer",frequency:"Unranked · no rarity points",ranked:false};
  const tier=Object.hasOwn(TIERS,rarity.tier_id)?TIERS[rarity.tier_id]:null;
  if(!tier||rarity.points!==tier.points*10)throw new TypeError("Invalid rarity receipt");
  return {...tier,ranked:true,answer:receipt.answer?.name??"Correct answer",frequency:Number.isInteger(rarity.count)&&Number.isInteger(rarity.sample_size)?rarity.count+" of "+rarity.sample_size+" previous answers":""};
}
export function summary(card){
  const n=card.question_count,ranked=card.ranked_questions,raw=card.total_points;
  if(!Number.isInteger(n)||n<1||!Number.isInteger(ranked)||ranked<0||ranked>n)throw new TypeError("Invalid round length");
  if(ranked===0?raw!==null:!Number.isFinite(raw)||raw<0||raw>ranked*1000)throw new TypeError("Invalid score");
  const points=raw===null?null:raw/10;
  const depth=points===null?0:fathoms(points,n);
  return {count:n,ranked,points,maximum:n*100,available:ranked*100,depth,accepted:card.accepted,unranked:ranked===0};
}
export function shareText(card,{practice=false,demo=false}={}){
  const s=summary(card),bars=card.results.map(r=>receiptView(r).bar).join("");
  return "Drifted · "+(demo?"layout demo":practice?"practice dive":card.date)+"\n"+
    (s.unranked?s.accepted+"/"+s.count+" correct · unranked":fmt(s.depth)+" fathoms · "+s.points+"/"+s.maximum+" points")+
    "\n"+bars+(s.ranked>0&&s.ranked<s.count?"\n"+s.ranked+"/"+s.count+" prompts ranked":"");
}
export function profileMarkup(card){
  const s=summary(card),W=720,H=320,L=44,R=114,T=12,B=32,pw=W-L-R,ph=H-T-B;
  const X=j=>L+j*pw/s.count,Y=d=>T+d/MAX_DEPTH*ph;
  let svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Depth in fathoms after each prompt">';
  for(const z of ZONES.slice(1)){const y=Y(z.at);svg+='<line class="zl" x1="'+L+'" x2="'+(L+pw)+'" y1="'+y+'" y2="'+y+'"/><text class="zt" x="'+(L+pw+8)+'" y="'+(y+3)+'">'+z.name+' '+fmt(z.at)+'</text>'}
  svg+='<line class="ax" x1="'+L+'" x2="'+L+'" y1="'+T+'" y2="'+(T+ph)+'"/><text class="zt" x="'+(L-8)+'" y="'+(T+4)+'" text-anchor="end">0</text><text class="zt" x="'+(L-8)+'" y="'+(T+ph+4)+'" text-anchor="end">6,000</text>';
  let pts=0;const path=[[X(0),Y(0)]];
  for(const r of card.results){pts+=receiptView(r).points;path.push([X(r.position),Y(fathoms(pts,s.count))])}
  svg+='<path class="path" d="M'+path.map(p=>p.map(v=>v.toFixed(1)).join(" ")).join(" L")+'"/>';
  for(let i=0;i<card.results.length;i++){const p=path[i+1],r=receiptView(card.results[i]);svg+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="5" style="fill:'+r.color+';stroke:#02070f;stroke-width:2"/>'}
  for(let i=0;i<=s.count;i++)svg+='<text class="zt" x="'+X(i)+'" y="'+(H-8)+'" text-anchor="middle">'+i+'</text>';
  return svg+'</svg>';
}


// Track slots are derived only from server receipts (or explicit practice outcomes).
export function promptProgress(count,results,current=null){
  if(!Number.isInteger(count)||count<1||count>10)throw new TypeError("Invalid prompt count");
  const byPosition=new Map(results.map(r=>[r.position,r]));
  return Array.from({length:count},(_,i)=>{
    const position=i+1,r=byPosition.get(position);
    if(r){
      const v=receiptView(r),symbol=r.outcome==="timed_out"?"×":r.outcome==="passed"?"–":v.ranked?v.bar:"○";
      return {position,state:r.outcome==="accepted"?(v.ranked?"ranked":"correct"):r.outcome,color:v.color,symbol,label:"Prompt "+position+": "+(r.outcome==="accepted"?v.name:r.outcome==="timed_out"?"Time ran out":"Skipped")};
    }
    return {position,state:position===current?"current":"pending",color:"var(--foam)",symbol:String(position),label:"Prompt "+position+(position===current?": current":": upcoming")};
  });
}

// The overview spaces named zones evenly; depth is interpolated within each labelled interval.
export function mapPosition(depth){
  const marks=[...ZONES.map(z=>z.at),MAX_DEPTH];
  depth=Math.max(0,Math.min(MAX_DEPTH,Number.isFinite(depth)?depth:0));
  for(let i=1;i<marks.length;i++){
    if(depth<=marks[i])return ((i-1)+(depth-marks[i-1])/(marks[i]-marks[i-1]))/(marks.length-1)*100;
  }
  return 100;
}
