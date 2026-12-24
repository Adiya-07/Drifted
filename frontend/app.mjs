import {fmt,zoneOf,TIERS,MAX_DEPTH,fathoms,summary,receiptView,shareText,profileMarkup,remainingMilliseconds,promptProgress,mapPosition,ZONES} from "./result.mjs";
import {createOcean} from "./ocean.mjs";

const $=id=>document.getElementById(id);
const storage={get(k){try{return localStorage.getItem(k)}catch{return null}},set(k,v){try{v===null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch{}}};
const S={token:storage.get("drifted-guest")||storage.get("niche-guest"),daily:null,card:null,clock:null,busy:false,mode:"daily",screen:"intro",report:null,retry:null,expiry:false,practice:null,dayClock:null,lastReceiptKey:null,lastPromptKey:null,trackKey:null};
function paintDepth(text,zone,depth){
  $("depth").textContent=text;$("zone").textContent=zone;
  $("map-percent").textContent=Math.round(depth/MAX_DEPTH*100)+"%";
  const fraction=mapPosition(depth)+"%";
  $("map-marker").style.top=fraction;$("map-fill").style.height=fraction;
  const active=zoneOf(depth).name.toLowerCase();
  for(const z of ZONES){$("zone-"+z.name.toLowerCase()).classList.toggle("active",z.name.toLowerCase()===active)}
}
const ocean=createOcean(paintDepth);
const category=q=>({geography:"Geography",cinema:"Cinema"}[q?.category]||"Trivia");
const words=["zero","one","two","three","four","five","six","seven","eight","nine","ten"];
const dateText=date=>new Intl.DateTimeFormat("en-IN",{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"}).format(new Date(date+"T00:00:00Z"));
const diveNumber=date=>Math.round((Date.parse(date+"T00:00:00Z")-Date.UTC(2026,11,1))/864e5)+1;
function storeToken(token){S.token=token;storage.set("drifted-guest",token);storage.set("niche-guest",null)}
async function api(path,{method="GET",body,auth=true}={}){
  const headers={};if(auth&&S.token)headers.Authorization="Bearer "+S.token;
  if(body!==undefined)headers["Content-Type"]="application/json";
  const res=await fetch("/api/v1"+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
  let data;try{data=await res.json()}catch{throw Error("The game server is unavailable. Start Drifted with its Python API.")}
  if(!res.ok){const err=Error(data.error?.message||"The dive could not be loaded.");err.status=res.status;err.code=data.error?.code;throw err}
  return data;
}
async function guest(){if(!S.token){const r=await api("/session",{method:"POST",body:{},auth:false});storeToken(r.token)}}
function show(screen){if(S.screen!==screen){S.screen=screen;window.scrollTo(0,0)}for(const id of ["intro","play","end"])$("s-"+id).hidden=id!==screen;$("dive-map").hidden=screen==="end"}
function notice(text="",retry=null){S.retry=retry;$("notice").hidden=!text;$("notice-text").textContent=text;$("retry").hidden=!retry}
function hint(text="",err=false){$("hint").textContent=text;$("hint").classList.toggle("err",err)}
function clearAnswer(clear=true){S.report=null;$("report").hidden=true;$("suggestions").replaceChildren();hint();if(clear)$("ans").value=""}
function remaining(){
  if(S.mode==="practice"&&S.practice)return Math.max(0,S.practice.deadline-performance.now());
  if(!S.clock)return null;return remainingMilliseconds(S.clock.deadline,S.clock.server,S.clock.received,performance.now());
}
function controls(){
  const active=S.screen==="play"&&!S.busy&&remaining()!==0;
  for(const id of ["ans","sub","skip","report"])$(id).disabled=!active;
  $("go").disabled=S.busy||!S.daily;$("practice").disabled=S.busy||!S.daily;
  $("again").disabled=S.busy;$("home").disabled=S.screen==="play"||S.busy;$("back").disabled=S.busy;
}
async function run(task,retry=null){
  if(S.busy)return;
  S.busy=true;controls();notice();
  try{await task()}
  catch(err){
    if(err.status===401){storeToken(null);S.card=null;S.practice=null;S.mode="daily";renderIntro();notice("Guest session expired. Cast off again.")}
    else if(err.status===409&&S.mode==="daily"){notice(err.message+" Refresh to continue.",()=>refresh())}
    else if(err.code==="practice_unavailable"){S.practice=null;renderIntro();notice(err.message,()=>startPractice())}
    else notice(err.message||"Connection lost. Try again.",retry||(()=>refresh()));
  }finally{S.busy=false;controls();if(S.screen==="play"&&remaining()!==0&&!$("ans").disabled)$("ans").focus({preventScroll:true})}
}
function updateDay(daily){
  S.daily=daily;
  S.dayClock={deadline:daily.ends_at,server:daily.server_time,received:performance.now()};
  if(daily.date)$("eyebrow").textContent="Nº "+diveNumber(daily.date)+" · "+dateText(daily.date);
}
function renderIntro(){
  S.mode="daily";S.practice=null;S.clock=null;S.expiry=false;show("intro");ocean.reset();clearAnswer();S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;
  const n=S.daily?.question_count??7,count=words[n]??String(n);
  const timer=S.daily?.timer_mode==="round"?Math.round(S.daily.duration_seconds/60)+" minutes for the dive.":S.daily?.timer_mode==="untimed"?"Untimed.":"Twenty-five seconds each.";
  $("rules").textContent=count[0].toUpperCase()+count.slice(1)+" prompts a day, the same for everyone. "+timer;
  $("intro-fine").textContent="A perfect "+(n*100)+" reaches 6,000 fathoms, about the floor of the Challenger Deep. Rarity comes from previous verified player answers. Prompts without enough observations are unranked.";
  const labels=$("ladder").querySelectorAll("li");
  Object.values(TIERS).forEach((tier,i)=>{labels[i].lastElementChild.textContent="+"+fmt(fathoms(tier.points,n))+" fathoms"});
  const done=S.card?.status==="completed"&&S.card.date===S.daily?.date;
  $("go").textContent=done?"See today's descent":"Cast off";
  $("cta-note").textContent=done?"Today's dive is logged. A new one opens at midnight IST.":S.daily?"About "+Math.ceil(n*25/60)+" minutes. No sign-up.":"Loading today’s dive…";
  controls();
}
function renderTrack(target,count,results,current=null){
  const slots=promptProgress(count,results,current);
  target.replaceChildren();
  for(const slot of slots){
    const item=node("li",slot.state,slot.symbol);
    item.style.setProperty("--slot",slot.color);
    item.setAttribute("aria-label",slot.label);item.title=slot.label;
    if(slot.state==="current")item.setAttribute("aria-current","step");
    target.append(item);
  }
}
function receiptKey(r){
  return [S.mode,S.mode==="practice"?"practice":S.card?.challenge_id,r.position,r.outcome,r.rarity?.tier_id].join(":");
}
function reactToReceipt(r,view){
  const key=receiptKey(r);
  if(key===S.lastReceiptKey)return false;
  S.lastReceiptKey=key;
  if(view.ranked)ocean.react(view.rgb);
  return true;
}
function renderReceipt(r,n){
  const el=$("reveal");el.hidden=!r;if(!r)return;
  const view=receiptView(r),fresh=reactToReceipt(r,view);
  el.style.setProperty("--answer-ink",view.color);
  $("stamp").textContent=view.name;$("stamp").style.color=view.color;
  $("rans").textContent=view.answer;
  $("rpts").textContent=view.ranked?"+"+view.points+" points · +"+fmt(fathoms(view.points,n))+" fathoms":r.outcome==="accepted"?"Correct · no rarity points":"+0 points · you hold your depth";
  $("rdeep").textContent=view.frequency;
  if(fresh){el.classList.toggle("fresh",false);void el.offsetWidth;el.classList.toggle("fresh",true)}
}
function question(q,n,ranked,receipt){
  show("play");$("pcount").textContent="Prompt "+q.position+" of "+n;$("ptag").textContent=category(q);
  $("pprac").hidden=ranked;$("pprac").textContent=S.mode==="practice"?"Practice · not counted":"Unranked";
  const qel=$("q"),key=[S.mode,S.card?.challenge_id,q.position,q.question_id].join(":");
  qel.textContent=q.prompt;qel.classList.toggle("long",q.prompt.length>85);$("scope").textContent=q.accepted_scope||"";
  if(key!==S.lastPromptKey){S.lastPromptKey=key;qel.classList.toggle("fresh",false);void qel.offsetWidth;qel.classList.toggle("fresh",true)}
  const results=S.mode==="practice"?S.practice.results:S.card.results;
  const trackKey=key+":"+results.map(r=>r.outcome+":"+r.rarity?.tier_id).join(",");
  if(trackKey!==S.trackKey){S.trackKey=trackKey;renderTrack($("prompt-track"),n,results,q.position)}
  renderReceipt(receipt,n);updateClock();controls();
}
function applyCard(card,serverTime,{clear=false}={}){
  const previous=S.card;
  S.mode="daily";S.card=card;S.practice=null;
  S.clock=card.deadline_at?{deadline:card.deadline_at,server:serverTime,received:performance.now()}:null;
  if(previous?.current_question?.position!==card.current_question?.position||previous?.challenge_id!==card.challenge_id||remaining()>0)S.expiry=false;
  const changed=previous?.current_question?.position!==card.current_question?.position||previous?.challenge_id!==card.challenge_id;
  if(clear||changed)clearAnswer();
  if(card.status==="in_progress"){
    ocean.setDepth(summary(card).depth);question(card.current_question,card.question_count,card.current_question.ranked,card.results.at(-1));
  }else if(card.status==="completed")renderEnd(card);
  else renderIntro();
}
async function refresh(){
  await run(async()=>{
    const daily=await api("/daily",{auth:false});updateDay(daily);
    if(!S.token){S.card=null;renderIntro();return}
    const old=S.card?.status==="in_progress"&&S.card.date!==daily.date?S.card.date:null;
    const card=await api("/daily/scorecard?locale=en"+(old?"&date="+encodeURIComponent(old):""));
    if(card.status==="in_progress")applyCard(card,card.server_time,{clear:false});
    else if(S.screen==="play"&&card.status==="completed")applyCard(card,card.server_time,{clear:true});
    else {S.card=card;renderIntro()}
  },()=>refresh());
}
async function startDaily(){
  await run(async()=>{
    S.mode="daily";await guest();const card=await api("/daily/start",{method:"POST",body:{locale:"en"}});
    ocean.reset();S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;applyCard(card,card.server_time,{clear:true});
  },()=>refresh());
}
function unresolved(match,raw,body){
  clearAnswer(false);
  hint(match.status==="not_found"?"That's not on this chart. Try another before the line runs out.":match.message,true);
  for(const candidate of match.candidates||[]){
    const btn=document.createElement("button");btn.type="button";btn.textContent=candidate.name||candidate.answer?.name;
    btn.addEventListener("click",()=>{if(S.busy||remaining()===0)return;$("ans").value=btn.textContent;$("ans").focus()});
    $("suggestions").append(btn);
  }
  if(S.mode==="daily"&&["not_found","confirm","ambiguous"].includes(match.status)){
    S.report={challenge_id:body.challenge_id,position:body.position,answer:raw};$("report").hidden=false;
  }
}
async function submit(skip=false){
  if(S.busy||S.screen!=="play"||remaining()===0)return;
  const raw=$("ans").value.trim();if(!skip&&!raw)return;
  if(S.mode==="practice")return practiceSubmit(skip,raw);
  if(S.card?.status!=="in_progress")return;
  const body={challenge_id:S.card.challenge_id,position:S.card.current_question.position,locale:"en"};
  if(!skip)body.answer=raw;
  await run(async()=>{
    const data=await api("/daily/"+(skip?"pass":"answer"),{method:"POST",body});
    applyCard(data.scorecard,data.server_time,{clear:data.submission_status!=="unresolved"});
    if(data.submission_status==="unresolved"&&data.scorecard.status==="in_progress"&&data.scorecard.current_question.position===body.position)unresolved(data.match,raw,body);
  },()=>refresh());
}
async function report(){
  if(S.busy||!S.report||remaining()===0)return;
  const body=S.report;await run(async()=>{
    await api("/daily/report",{method:"POST",body});S.report=null;$("report").hidden=true;hint("Thanks! We’ll review this answer. Try another or skip.");
  },()=>refresh());
}
function updateClock(){
  if(S.screen==="play"){
    const ms=remaining(),seconds=ms===null?null:Math.ceil(ms/1000);
    const duration=S.mode==="practice"?25000:S.card.timer_mode==="round"?S.card.duration_seconds*1000:(S.card.question_duration_seconds??25)*1000;
    const f=ms===null?1:Math.max(0,Math.min(1,ms/duration));
    $("sfill").style.transform="scaleX("+f+")";$("sbob").style.left=(f*100)+"%";$("secs").textContent=seconds===null?"Untimed":seconds+"s";
    $("sline").classList.toggle("low",seconds!==null&&seconds<=(S.card?.timer_mode==="round"&&S.mode==="daily"?30:5));
    if(ms===0&&!S.busy){
      if(S.mode==="practice")expirePractice();
      else if(!S.expiry){S.expiry=true;void refresh()}
    }
  }
  if(S.dayClock){
    const ms=remainingMilliseconds(S.dayClock.deadline,S.dayClock.server,S.dayClock.received,performance.now());
    if(ms!==null){const sec=Math.ceil(ms/1000),h=Math.floor(sec/3600),m=Math.floor(sec%3600/60),s=sec%60;$("nextt").textContent="Next dive opens in "+[h,m,s].map(v=>String(v).padStart(2,"0")).join(":")+" (midnight IST)"}
  }
}
async function startPractice(){
  await run(async()=>{
    await guest();const data=await api("/practice/prompts");
    if(!data.questions.length){notice("No spare practice prompts are available today.");return}
    S.mode="practice";S.practice={questions:data.questions,results:[],deadline:performance.now()+25000};S.expiry=false;S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;ocean.reset();practiceQuestion();
  },()=>startPractice());
}
function practiceQuestion(){
  const p=S.practice,q=p.questions[p.results.length];clearAnswer();
  if(!q){renderEnd(practiceCard(),{practice:true});return}
  question({...q,position:p.results.length+1},p.questions.length,false,p.results.at(-1));
}
function practiceCard(){
  const p=S.practice;return {date:S.daily?.date,question_count:p.questions.length,ranked_questions:0,total_points:null,accepted:p.results.filter(r=>r.outcome==="accepted").length,results:p.results,status:"completed"};
}
function recordPractice(outcome,answer=null,at=performance.now()){
  const p=S.practice,q=p.questions[p.results.length];if(!q)return;
  p.results.push({position:p.results.length+1,prompt:q.prompt,category:q.category,outcome,answer,rarity:outcome==="accepted"?{tier_id:"unranked",points:null}:undefined});
  p.deadline=at+25000;
}
function expirePractice(){
  const p=S.practice;if(!p)return;
  const now=performance.now();
  while(p.results.length<p.questions.length&&now>=p.deadline)recordPractice("timed_out",null,p.deadline);
  practiceQuestion();
}
async function practiceSubmit(skip,raw){
  const p=S.practice,q=p.questions[p.results.length],position=p.results.length;
  if(skip){recordPractice("passed");practiceQuestion();$("ans").focus();return}
  await run(async()=>{
    const data=await api("/practice/check",{method:"POST",body:{question_id:q.question_id,answer:raw}});
    if(p!==S.practice||position!==p.results.length)return;
    if(performance.now()>=p.deadline){expirePractice();return}
    if(data.match.status==="accepted"){recordPractice("accepted",data.match.answer);practiceQuestion()}
    else unresolved(data.match,raw,{});
  },()=>{if(remaining()===0)expirePractice();else void practiceSubmit(false,raw)});
}
function node(tag,cls,text){const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el}
function renderEnd(card,{practice=false}={}){
  const s=summary(card);show("end");ocean.setDepth(s.depth);
  const latest=card.results.at(-1);if(latest)reactToReceipt(latest,receiptView(latest));
  renderTrack($("result-track"),s.count,card.results);
  $("e-kick").textContent=practice?"Practice dive · not counted":"Drifted Nº "+diveNumber(card.date)+" · descent complete";
  $("e-head").textContent=s.unranked?"Descent logged.":s.depth<1?"You never left the surface.":"You reached the "+zoneOf(s.depth).name+" zone.";
  $("e-sub").textContent=s.unranked?s.accepted+" of "+s.count+" correct. "+(practice?"Practice does not award rarity points.":"Rarity is waiting for more player responses."):fmt(s.depth)+" fathoms from "+s.points+" of "+s.maximum+" points, "+Math.round(s.depth/MAX_DEPTH*100)+"% of the way to the Challenger Deep. "+s.accepted+"/"+s.count+" correct."+(s.ranked<s.count?" "+s.ranked+"/"+s.count+" prompts ranked.":"");
  $("prof").parentElement.hidden=s.unranked;$("prof").innerHTML=s.unranked?"":profileMarkup(card);
  const rows=$("rows");rows.replaceChildren();
  for(const r of card.results){
    const v=receiptView(r),row=node("div","row"),details=node("div","t"),chip=node("span","chip",v.name);
    chip.style.color=v.color;details.append(node("small","",r.prompt||"Prompt "+r.position),node("span","",r.outcome==="accepted"?v.answer:"No answer logged"));
    if(v.frequency)details.append(node("small","",v.frequency));row.append(node("span","n",String(r.position).padStart(2,"0")),details,chip,node("span","p",v.ranked?"+"+v.points:r.outcome==="accepted"?"—":"+0"));rows.append(row);
  }
  $("sharetxt").textContent=shareText(card,{practice});$("copymsg").textContent="";$("nextt").hidden=practice;
  $("result-fine").textContent=practice?"Practice answers do not affect daily scores, rarity counts, or streaks.":"Tiers are based on previous verified player answers. Unranked prompts never receive invented points.";
  $("e-head").focus({preventScroll:true});controls();
}
async function copy(){
  const text=$("sharetxt").textContent;
  try{await navigator.clipboard.writeText(text);$("copymsg").textContent="Copied."}
  catch{const range=document.createRange();range.selectNodeContents($("sharetxt"));const sel=getSelection();sel.removeAllRanges();sel.addRange(range);$("copymsg").textContent="Selected. Copy it with your keyboard."}
}
function surface(){if(S.busy||S.screen==="play")return;renderIntro();if(S.daily&&remainingMilliseconds(S.dayClock.deadline,S.dayClock.server,S.dayClock.received,performance.now())===0)void refresh()}
$("go").addEventListener("click",startDaily);$("practice").addEventListener("click",startPractice);$("again").addEventListener("click",startPractice);
$("home").addEventListener("click",surface);$("back").addEventListener("click",surface);
$("f").addEventListener("submit",e=>{e.preventDefault();void submit()});$("skip").addEventListener("click",()=>submit(true));$("report").addEventListener("click",report);
$("retry").addEventListener("click",()=>S.retry?.());$("copy").addEventListener("click",copy);
setInterval(updateClock,100);
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&S.screen==="play"&&S.mode==="daily"&&!S.busy)void refresh();else if(!document.hidden)updateClock()});
void refresh();
