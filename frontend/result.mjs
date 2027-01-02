// Score display only. New daily and practice rewards are supplied by the API.
export const MAX_DEPTH=10000;
export const METRES_PER_POINT=10;
export const ZONES=[{at:0,name:"Sunlight"},{at:200,name:"Twilight"},{at:1000,name:"Midnight"},{at:4000,name:"Abyssal"},{at:6000,name:"Hadal"}];
export const TIERS=Object.freeze({
  common:{name:"Obvious",emblem:"pearl",color:"var(--t1)",rgb:[170,190,205],bar:"▁",points:10},
  familiar:{name:"Familiar",emblem:"frond",color:"var(--t2)",rgb:[45,255,129],bar:"▂",points:25},
  rare:{name:"Uncommon",emblem:"lantern",color:"var(--t3)",rgb:[36,211,255],bar:"▄",points:50},
  deep_cut:{name:"Rare",emblem:"bloom",color:"var(--t4)",rgb:[255,53,175],bar:"▆",points:75},
  kodi:{name:"Trench",emblem:"crown",color:"var(--t5)",rgb:[255,215,61],bar:"█",points:100}
});
export const fmt=n=>Math.round(n).toLocaleString("en-US");
export function zoneOf(depth){return ZONES.reduce((zone,next)=>depth>=next.at?next:zone,ZONES[0])}
export const metres=points=>points*METRES_PER_POINT;
export function remainingMilliseconds(deadline,serverTime,receivedAt,currentTime){
  if(!deadline)return null;
  const delta=Date.parse(deadline)-Date.parse(serverTime);
  return Number.isFinite(delta)?Math.max(0,delta-Math.max(0,currentTime-receivedAt)):0;
}
export function receiptView(receipt){
  if(receipt.outcome!=="accepted"){
    if(receipt.game_points!==undefined&&receipt.game_points!==0)throw new TypeError("Invalid non-answer reward");
    return {name:receipt.outcome==="timed_out"?"Time’s up":"Skipped",color:"var(--muted)",rgb:[127,149,168],bar:"·",points:0,answer:"",frequency:"",ranked:false,basis:"none"};
  }
  const rarity=receipt.rarity??{},answer=receipt.answer?.name??"Correct answer";
  const study=rarity.source==="voluntary-blind-recall";
  if(receipt.points_basis==="blended"){
    const game=receipt.game_rarity,tier=game&&Object.prototype.hasOwnProperty.call(TIERS,game.tier_id)?TIERS[game.tier_id]:null;
    if(!tier||game.policy_id!=="game-calibration-v1"||game.points!==tier.points*10||receipt.game_points!==tier.points||
       !Number.isFinite(game.measured_weight)||game.measured_weight<0||game.measured_weight>=1||!Object.prototype.hasOwnProperty.call(TIERS,game.editorial_tier)||
       !Object.prototype.hasOwnProperty.call(TIERS,rarity.tier_id)||rarity.points!==TIERS[rarity.tier_id].points*10)throw new TypeError("Invalid calibration reward");
    return {...tier,ranked:false,basis:"blended",answer,frequency:(study?"Playtest calibration · ":"Calibrating rarity · ")+Math.round(game.measured_weight*100)+"% measured weighting"};
  }
  if(rarity.points===null||rarity.points===undefined){
    if(receipt.points_basis==="estimate"){
      const est=receipt.estimated_rarity,tier=est&&Object.prototype.hasOwnProperty.call(TIERS,est.tier_id)?TIERS[est.tier_id]:null;
      if(!tier||!["editorial-recognition-v1","editorial-recognition-v2","explore-familiarity-v1"].includes(est.policy_id)||est.points!==tier.points*10||receipt.game_points!==tier.points)throw new TypeError("Invalid estimated reward");
      return {...tier,ranked:false,basis:"estimate",answer,frequency:"Estimated rarity"};
    }
    if(receipt.points_basis==="starter"){
      if(receipt.game_points!==10)throw new TypeError("Invalid starter reward");
      return {...TIERS.common,name:"Starter",emblem:null,bar:"○",answer,frequency:"Rarity unmeasured",ranked:false,basis:"starter"};
    }
    if(receipt.game_points!==undefined)throw new TypeError("Missing reward basis");
    return {name:"Correct",color:"var(--foam)",rgb:[111,221,218],bar:"○",points:0,answer,frequency:"Historical unranked answer",ranked:false,basis:"none"};
  }
  const tier=Object.prototype.hasOwnProperty.call(TIERS,rarity.tier_id)?TIERS[rarity.tier_id]:null;
  if(!tier||rarity.points!==tier.points*10)throw new TypeError("Invalid rarity receipt");
  if(receipt.game_points!==undefined&&(receipt.game_points!==tier.points||receipt.points_basis!=="rarity"))throw new TypeError("Invalid game reward");
  return {...tier,ranked:true,basis:"rarity",answer,frequency:Number.isInteger(rarity.count)&&Number.isInteger(rarity.sample_size)?rarity.count+" of "+rarity.sample_size+(study?" playtest answers":" previous answers"):""};
}
export function summary(card){
  const n=card.question_count,ranked=card.ranked_questions,raw=card.total_points;
  if(!Number.isInteger(n)||n<1||n>10||!Number.isInteger(ranked)||ranked<0||ranked>n)throw new TypeError("Invalid round length");
  if(ranked===0?raw!==null:!Number.isFinite(raw)||raw<0||raw>ranked*1000)throw new TypeError("Invalid score");
  const modern=card.game_score!==undefined;
  let points=raw===null?null:raw/10,starter=0,estimated=0,blended=0;
  if(modern){
    const views=card.results.map(receiptView);
    const total=views.reduce((sum,v)=>sum+v.points,0);
    starter=views.filter(v=>v.basis==="starter").length;
    estimated=views.filter(v=>v.basis==="estimate").length;
    blended=views.filter(v=>v.basis==="blended").length;
    if(!Number.isInteger(card.game_score)||card.game_score<0||card.game_score>n*100||card.game_score!==total||card.starter_answers!==starter||(card.estimated_answers??0)!==estimated||(card.blended_answers??0)!==blended)throw new TypeError("Invalid game score");
    points=card.game_score;
  }
  return {count:n,ranked,points,maximum:n*100,available:ranked*100,depth:metres(points??0),accepted:card.accepted,unranked:points===null,starter,estimated,blended};
}
export function diveHighlights(card){
  const views=card.results.map(receiptView),ranked=views.filter(v=>v.emblem);
  const best=ranked.reduce((a,v)=>!a||v.points>a.points?v:a,null);
  const groups=Object.values(TIERS).map(t=>({...t,count:ranked.filter(v=>v.emblem===t.emblem).length})).filter(t=>t.count>0);
  return {best,groups};
}
const SHARE_MARKS={pearl:"⬜",frond:"🟩",lantern:"🟦",bloom:"🟪",crown:"🟨"};
export function shareText(card,{practice=false,demo=false,compact=false}={}){
  const s=summary(card),bars=card.results.map(r=>{
    const v=receiptView(r);
    return r.outcome==="timed_out"?"✕":r.outcome==="passed"?"–":SHARE_MARKS[v.emblem]??"○";
  }).join(" ");
  const tiers=compact?"":diveHighlights(card).groups.map(t=>t.name+" ×"+t.count).join(" · ");
  const label=demo?"layout demo":card.archive_source?"archive "+card.date+(card.archive_source==="reconstructed"?" (reconstructed)":""):practice?(card.theme?"Explore · "+card.theme:"practice dive"):card.date;
  if(compact){
    const score=s.unranked?"unranked":fmt(s.depth)+" m · "+s.points+"/"+s.maximum+" points";
    const note=s.estimated||s.blended?" · provisional rarity":s.starter?" · includes starter points":"";
    return "Drifted · "+label+"\n"+s.accepted+"/"+s.count+" correct · "+score+note+"\n"+bars;
  }
  return "Drifted · "+label+"\n"+
    (s.unranked?s.accepted+"/"+s.count+" correct · unranked":fmt(s.depth)+" m · "+s.points+"/"+s.maximum+" points")+
    "\n"+bars+(tiers?"\n"+tiers:"")+(s.starter?"\n"+s.starter+" starter answers (rarity unmeasured)":"")+(s.estimated?"\n"+s.estimated+" estimated rarity answers":"")+(s.blended?"\n"+s.blended+" calibrating rarity answers":"")+(card.archive_source?"\nArchive replay · not a daily score":practice?(card.theme?"\nExplore only · not a daily score":"\nPractice only"):"");
}
export function profileMarkup(card,{compact=false}={}){
  const s=summary(card),W=compact?360:720,H=compact?250:320,L=compact?40:52,R=compact?65:118,T=12,B=28,pw=W-L-R,ph=H-T-B;
  const maxDepth=metres(s.maximum),X=j=>L+j*pw/s.count,Y=d=>T+d/maxDepth*ph;
  let svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Depth in metres after each prompt">';
  for(const z of ZONES.slice(1).filter(z=>z.at<maxDepth)){const y=Y(z.at);svg+='<line class="zl" x1="'+L+'" x2="'+(L+pw)+'" y1="'+y+'" y2="'+y+'"/><text class="zt" x="'+(L+pw+8)+'" y="'+(y+3)+'">'+(compact?fmt(z.at)+' m':z.name+' '+fmt(z.at))+'</text>'}
  svg+='<line class="ax" x1="'+L+'" x2="'+L+'" y1="'+T+'" y2="'+(T+ph)+'"/><text class="zt" x="'+(L-8)+'" y="'+(T+4)+'" text-anchor="end">0</text><text class="zt" x="'+(L-8)+'" y="'+(T+ph+4)+'" text-anchor="end">'+fmt(maxDepth)+'</text>';
  let pts=0;const path=[[X(0),Y(0)]];
  for(const r of card.results){pts+=receiptView(r).points;path.push([X(r.position),Y(metres(pts))])}
  svg+='<path class="path" d="M'+path.map(p=>p.map(v=>v.toFixed(1)).join(" ")).join(" L")+'"/>';
  for(let i=0;i<card.results.length;i++){const p=path[i+1],r=receiptView(card.results[i]);svg+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="5" style="fill:'+r.color+';stroke:#02070f;stroke-width:2"/>'}
  for(let i=0;i<=s.count;i++)svg+='<text class="zt" x="'+X(i)+'" y="'+(H-8)+'" text-anchor="middle">'+i+'</text>';
  return svg+'</svg>';
}
export function promptProgress(count,results,current=null){
  if(!Number.isInteger(count)||count<1||count>10)throw new TypeError("Invalid prompt count");
  const byPosition=new Map(results.map(r=>[r.position,r]));
  return Array.from({length:count},(_,i)=>{
    const position=i+1,r=byPosition.get(position);
    if(r){
      const v=receiptView(r),symbol=r.outcome==="timed_out"?"×":r.outcome==="passed"?"–":v.ranked||v.basis==="estimate"||v.basis==="blended"?v.bar:"○";
      return {position,state:r.outcome==="accepted"?(v.ranked||v.basis==="estimate"||v.basis==="blended"?"ranked":"correct"):r.outcome,color:v.color,symbol,label:"Prompt "+position+": "+v.name};
    }
    return {position,state:position===current?"current":"pending",color:"var(--foam)",symbol:String(position),label:"Prompt "+position+(position===current?": current":": upcoming")};
  });
}

// A sinking answer moves with the same depth interpolation as the ocean.
// Entire grapheme clusters/words stay intact (including Tamil, Telugu, etc.).
export function driftWordPose(progress){
  const p=Math.max(0,Math.min(1,Number.isFinite(progress)?progress:0));
  const damp=Math.sin(Math.PI*p);
  return {x:Math.sin(p*Math.PI*5)*20*damp,y:18+56*p,tilt:Math.sin(p*Math.PI*4)*5*damp,scale:1-.13*p};
}
