// The vertical drop is presentation only. Never award or infer rarity points here.
const meters=new WeakMap();
const milestoneWords=["Meh, da!","Parledu!","Adipoli!","Sakkath!","Oru kodi!"];

export function dropPosition(raw,questions,ranked){
  if(!Number.isInteger(questions)||questions<1||!Number.isInteger(ranked)||ranked<0||ranked>questions)
    throw new TypeError("Invalid round length");
  const max=questions*100;
  if(raw===null){
    if(ranked!==0)throw new TypeError("Ranked round needs a score");
    return {score:null,max,attainable:0,percent:0,practice:true};
  }
  if(!ranked||!Number.isFinite(raw)||raw<0||raw>ranked*1000)
    throw new TypeError("Invalid server score");
  const score=raw/10;
  return {score,max,attainable:ranked*100,percent:100*score/max,practice:false};
}

function node(tag,cls,value){
  const n=document.createElement(tag);n.className=cls;
  if(value!==undefined)n.textContent=value;
  return n;
}
function mount(target,max){
  target.replaceChildren();
  const header=node("div","drop-heading");
  const title=node("span","drop-title","Depth");
  const value=node("strong","drop-value","0");
  header.append(title,value);
  const viewport=node("div","drop-map");
  const ruler=node("div","drop-ruler");
  const lane=node("div","drop-lane");
  const fill=node("div","drop-fill");
  const token=node("div","drop-token","n");
  lane.append(fill,token);
  for(let i=0;i<5;i++){
    const stop=node("div","drop-stop");
    stop.style.top=(i*25)+"%";
    const points=Math.round(max*i/4);
    const label=node("span","drop-stop-points",String(points));
    const word=node("span","drop-stop-word",milestoneWords[i]);
    stop.append(label,word);
    ruler.append(stop);
  }
  viewport.append(lane,ruler);
  const note=node("p","drop-note");
  target.append(header,viewport,note);
  const m={max,header,value,viewport,lane,fill,token,note,revision:0};
  meters.set(target,m);
  return m;
}
function position(m,p){
  m.fill.style.height=p+"%";
  m.token.style.top=p+"%";
}
export function renderDrop(target,card,{replay=false}={}){
  const d=dropPosition(card.total_points,card.question_count,card.ranked_questions);
  const old=meters.get(target);
  const m=old?.max===d.max?old:mount(target,d.max);
  target.setAttribute("role","meter");
  target.setAttribute("aria-label","Daily score depth");
  target.setAttribute("aria-valuemin","0");
  target.setAttribute("aria-valuemax",String(d.max));
  target.setAttribute("aria-valuenow",String(d.score??0));
  target.setAttribute("aria-valuetext",d.practice?"Practice, no ranked score":d.score+" of "+d.max+" points");
  m.value.textContent=d.practice?"—":String(d.score);
  m.note.textContent=d.practice?"Practice · no rarity score":d.attainable<d.max?d.attainable+" points available from ranked questions":d.score===d.max?"Oru kodi! Maximum depth.":"Every point takes you deeper.";
  target.classList.toggle("practice",d.practice);
  const revision=++m.revision;
  const reduce=globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if((replay||!old)&&!d.practice&&typeof globalThis.requestAnimationFrame==="function"&&!reduce){
    m.viewport.classList.add("reset-drop");
    position(m,0);
    globalThis.requestAnimationFrame(()=>globalThis.requestAnimationFrame(()=>{
      if(m.revision!==revision)return;
      m.viewport.classList.remove("reset-drop");
      position(m,d.percent);
    }));
  }else{
    m.viewport.classList.remove("reset-drop");
    position(m,d.percent);
  }
  return d;
}
