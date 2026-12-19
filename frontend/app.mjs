import {teaOutcome,TeaAnimation,remainingMilliseconds} from "./result.mjs";

const $=id=>document.getElementById(id);
const locales=["mixed","ta","ml","te","kn","en"];
const storage={
  get(key){try{return localStorage.getItem(key)}catch{return null}},
  set(key,value){try{value===null?localStorage.removeItem(key):localStorage.setItem(key,value)}catch{}}
};
const state={token:storage.get("niche-guest"),locale:storage.get("niche-locale"),busy:false,card:null,daily:null,clock:null,retry:null,report:null,completedKey:null,outcome:null,expiryAttempted:false};
if(!locales.includes(state.locale))state.locale="mixed";
$("locale").value=state.locale;
const animation=new TeaAnimation($("tea-stage"));
const tiers={common:"Common",familiar:"Familiar",rare:"Rare",deep_cut:"Deep cut",kodi:"Oru kodi!",unranked:"Practice",passed:"Skipped",timed_out:"Time up"};
const glyphs={common:"⬜",familiar:"🟩",rare:"🟦",deep_cut:"🟪",kodi:"🟨",unranked:"▫️",passed:"⬛",timed_out:"⏱️"};
const number=n=>String(n);
const dateLabel=date=>date?new Intl.DateTimeFormat("en-IN",{weekday:"short",day:"numeric",month:"long",year:"numeric",timeZone:"UTC"}).format(new Date(date+"T00:00:00Z")):"Daily challenge";
const scaled=raw=>raw===null||raw===undefined?"—":number(raw/10);
function storeToken(token){state.token=token;storage.set("niche-guest",token)}
async function api(path,{method="GET",body,auth=true}={}){
  const headers={};
  if(auth&&state.token)headers.Authorization="Bearer "+state.token;
  if(body!==undefined)headers["Content-Type"]="application/json";
  const response=await fetch("/api/v1"+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
  const data=await response.json();
  if(!response.ok){
    const error=new Error(data.error?.message||"The game is temporarily unavailable.");error.status=response.status;error.code=data.error?.code;throw error;
  }
  return data;
}
function view(name){
  for(const id of ["landing","game","results"])$(id).hidden=id!==name;
  if(name!=="results")animation.stop();
}
function globalMessage(message="",retry=null){
  state.retry=retry;$("global-message").hidden=!message;$("global-text").textContent=message;$("retry-button").hidden=!retry;
}
function feedback(message="",error=false){$("feedback").textContent=message;$("feedback").classList.toggle("error",error)}
function setBusy(busy){
  state.busy=busy;
  $("start-button").disabled=busy||!state.daily;
  $("locale").disabled=busy;
  $("daily-nav").disabled=busy;
  const ended=state.card?.status!=="in_progress"||remaining()===0;
  for(const id of ["answer","submit-button","pass-button","report-button"])$(id).disabled=busy||ended;
}
function resetAnswer(clear=true){
  state.report=null;$("report-button").hidden=true;$("suggestions").replaceChildren();feedback();
  if(clear)$("answer").value="";
}
function remaining(){return state.clock?remainingMilliseconds(state.clock.deadline,state.clock.server,state.clock.received,performance.now()):null}
function renderLanding(){
  state.card=null;state.clock=null;resetAnswer();view("landing");
  $("today-date").textContent=dateLabel(state.daily?.date);
  $("question-count").textContent=(state.daily?.question_count??8)+" questions";
  $("duration").textContent=Math.round((state.daily?.duration_seconds??300)/60)+" minutes";
  $("start-button").textContent="Start today's challenge";
}
function appendText(parent,tag,className,content){
  const el=document.createElement(tag);el.className=className;el.textContent=content;parent.append(el);return el;
}
function renderTiles(target,card,showAnswers=false){
  target.replaceChildren();target.style.setProperty("--slots",card.question_count);
  const results=new Map(card.results.map(r=>[r.position,r]));
  for(let pos=1;pos<=card.question_count;pos++){
    const receipt=results.get(pos);
    const type=receipt?(receipt.outcome==="accepted"?receipt.rarity.tier_id:receipt.outcome):"";
    const tile=document.createElement("div");tile.className="tile";
    if(Object.hasOwn(tiers,type))tile.classList.add(type);
    if(card.current_question?.position===pos)tile.classList.add("active");
    appendText(tile,"span","num",String(pos).padStart(2,"0"));
    const value=receipt?(receipt.outcome==="accepted"?scaled(receipt.rarity.points):scaled(receipt.points)):"·";
    appendText(tile,"span","value",value);
    appendText(tile,"span","tier",tiers[type]||(card.current_question?.position===pos?"Current":"Waiting"));
    if(showAnswers&&receipt?.answer)appendText(tile,"span","answer-name",receipt.answer.name);
    target.append(tile);
  }
}
function updateClock(){
  if(state.card?.status!=="in_progress")return;
  const ms=remaining();
  const seconds=ms===null?null:Math.ceil(ms/1000);
  $("timer").textContent=seconds===null?"—":String(Math.floor(seconds/60)).padStart(2,"0")+":"+String(seconds%60).padStart(2,"0");
  $("timer").classList.toggle("urgent",seconds!==null&&seconds<=30);
  $("timer-fill").style.width=(seconds===null?100:Math.min(100,100*seconds/(state.card.duration_seconds||300)))+"%";
  if(ms===0&&!state.busy&&!state.expiryAttempted){
    state.expiryAttempted=true;
    void refresh(false);
  }
}
function renderGame(card){
  view("game");
  const question=card.current_question;
  $("game-date").textContent=dateLabel(card.date);
  $("position").textContent="Question "+question.position+" of "+card.question_count;
  $("question-category").textContent=question.question_id.startsWith("district-")?"Geography":question.question_id.startsWith("cinema-")?"Cinema":"General knowledge";
  $("prompt").textContent=question.prompt;
  $("scope").textContent=question.accepted_scope;
  $("score").textContent=scaled(card.total_points);
  $("coverage").textContent=card.ranked_questions?card.ranked_questions+"/"+card.question_count+" questions ranked":"Practice · collecting answers";
  const latest=card.results.at(-1);
  $("last-reaction").textContent=latest?.rarity?.label||"";
  $("progress-summary").textContent=card.accepted+" correct · "+card.resolved+"/"+card.question_count+" answered";
  renderTiles($("tiles"),card);updateClock();
}
function renderResult(card,play=true){
  view("results");
  const outcome=teaOutcome(card.total_points);
  const key=card.challenge_id+":"+card.completed_at;
  const changed=state.completedKey!==key;
  state.completedKey=key;state.outcome=outcome;
  $("result-date").textContent=dateLabel(card.date);
  $("result-heading").textContent=card.completion_reason==="timeout"?"Time's up · your tea":"Your tea";
  $("result-title").textContent=outcome.title;
  $("final-score").textContent=outcome.score===null?number(card.accepted):number(outcome.score);
  $("score-max").textContent=outcome.score===null?"/ "+card.question_count+" correct":"/ "+(card.question_count*100);
  $("result-description").textContent=outcome.description;
  $("result-coverage").textContent=card.ranked_questions?card.ranked_questions+"/"+card.question_count+" questions ranked. "+card.unranked_accepted+" practice answers.":"No rarity score yet; this round is unranked.";
  $("final-summary").textContent=card.accepted+"/"+card.question_count+" correct"+(card.timed_out?" · "+card.timed_out+" timed out":"");
  $("replay-button").hidden=outcome.stage==="practice";
  renderTiles($("result-tiles"),card,true);
  if(changed||play)animation.play(outcome);
  if(changed){$("share-status").textContent="";$("result-title").focus({preventScroll:true});void updateStreak()}
}
function applyCard(card,serverTime,{clear=false,play=false,focus=false}={}){
  const previous=state.card;
  state.card=card;
  state.clock=card.deadline_at?{deadline:card.deadline_at,server:serverTime,received:performance.now()}:null;
  if(previous?.challenge_id!==card.challenge_id||previous?.current_question?.position!==card.current_question?.position||remaining()>0)state.expiryAttempted=false;
  if(clear)resetAnswer();
  if(card.status==="in_progress"){renderGame(card);if(focus)$("answer").focus({preventScroll:true})}
  else if(card.status==="completed")renderResult(card,play);
  else renderLanding();
}
async function updateStreak(){
  if(!state.token)return;
  const token=state.token;
  try{const s=await api("/streak");if(token!==state.token)return;$("streak").textContent=s.current_streak+" day streak";$("streak").hidden=s.current_streak===0}catch{}
}
async function run(task,retry){
  if(state.busy)return;
  setBusy(true);globalMessage();
  try{await task()}
  catch(error){
    if(error.status===401){storeToken(null);$("streak").hidden=true;renderLanding();globalMessage("Guest session expired. Start again when ready.")}
    else if(error.status===409){globalMessage(error.message+" Refresh to continue.",()=>refresh(true))}
    else globalMessage(error.message||"Connection lost. Try again.",retry||(()=>refresh(true)));
  }finally{setBusy(false)}
}
async function refresh(clear=false){
  await run(async()=>{
    state.daily=await api("/daily",{auth:false});
    if(!state.token){renderLanding();return}
    // Preserve a completed old date if the active round expired at midnight.
    let data=await api("/daily/scorecard?locale="+state.locale+(state.card?.status==="in_progress"&&state.card.date!==state.daily.date?"&date="+state.card.date:""));
    applyCard(data,data.server_time,{clear:clear||data.current_question?.position!==state.card?.current_question?.position,focus:false});
    void updateStreak();
  },()=>refresh(true));
}
async function start(){
  await run(async()=>{
    if(!state.token){const guest=await api("/session",{method:"POST",body:{},auth:false});storeToken(guest.token)}
    const card=await api("/daily/start",{method:"POST",body:{locale:state.locale}});
    applyCard(card,card.server_time,{clear:true,focus:true,play:true});void updateStreak();
  },()=>refresh(true));
  if(state.card?.status==="in_progress"&&!$("answer").disabled)$("answer").focus({preventScroll:true});
}
async function submit(pass=false){
  if(state.busy||state.card?.status!=="in_progress"||remaining()===0)return;
  const raw=$("answer").value.trim();
  if(!pass&&!raw)return;
  const body={challenge_id:state.card.challenge_id,position:state.card.current_question.position,locale:state.locale};
  if(!pass)body.answer=raw;
  await run(async()=>{
    const data=await api("/daily/"+(pass?"pass":"answer"),{method:"POST",body});
    if(data.submission_status==="unresolved"){
      applyCard(data.scorecard,data.server_time);
      resetAnswer(false);
      const match=data.match;
      feedback(match.message,match.status==="not_found"||match.status==="invalid_input");
      for(const candidate of match.candidates||[]){
        const answer=candidate.answer||candidate;
        const button=document.createElement("button");button.type="button";button.textContent=answer.name;
        button.addEventListener("click",()=>{$("answer").value=answer.name;$("answer").focus()});
        $("suggestions").append(button);
      }
      if(["not_found","confirm","ambiguous"].includes(match.status)){
        state.report={challenge_id:body.challenge_id,position:body.position,answer:raw};
        $("report-button").hidden=false;
      }
      return;
    }
    applyCard(data.scorecard,data.server_time,{clear:true,focus:true,play:true});
    if(data.scorecard.status==="in_progress"){
      const receipt=data.scorecard.results.find(r=>r.position===body.position);
      if(receipt?.outcome==="accepted")feedback(receipt.answer.name+" ✓ · "+receipt.rarity.label+(receipt.rarity.points===null?"":" · +"+scaled(receipt.rarity.points)));
      else feedback("Skipped.");
    }
  },()=>refresh(true));
  if(state.card?.status==="in_progress"&&!$("answer").disabled)$("answer").focus({preventScroll:true});
}
async function report(){
  if(!state.report||state.busy)return;
  const body=state.report;
  await run(async()=>{
    await api("/daily/report",{method:"POST",body});
    state.report=null;$("report-button").hidden=true;feedback("Thanks! We’ll review this answer. Try another answer or skip.");
  },()=>report());
}
async function share(){
  const card=state.card;if(card?.status!=="completed")return;
  const icons=card.results.map(r=>glyphs[r.outcome==="accepted"?r.rarity.tier_id:r.outcome]).join("");
  const message="Niche · "+card.date+"\n"+icons+"\n"+card.accepted+"/"+card.question_count+" correct · "+(card.total_points===null?"Practice round":scaled(card.total_points)+" points · "+card.ranked_questions+"/"+card.question_count+" ranked");
  try{
    if(navigator.share){await navigator.share({text:message});$("share-status").textContent="Shared."}
    else if(navigator.clipboard){await navigator.clipboard.writeText(message);$("share-status").textContent="Copied to clipboard."}
    else window.prompt("Copy your result:",message);
  }catch(error){if(error.name!=="AbortError")window.prompt("Copy your result:",message)}
}
$("start-button").addEventListener("click",start);
$("answer-form").addEventListener("submit",event=>{event.preventDefault();void submit()});
$("pass-button").addEventListener("click",()=>submit(true));
$("report-button").addEventListener("click",report);
$("daily-nav").addEventListener("click",()=>{if(state.card?.status==="completed"&&state.card.date!==state.daily?.date){state.completedKey=null;renderLanding()}void refresh(true)});
$("retry-button").addEventListener("click",()=>state.retry?.());
$("help-button").addEventListener("click",()=>$("help").showModal());
$("replay-button").addEventListener("click",()=>{if(state.outcome)animation.play(state.outcome)});
$("share-button").addEventListener("click",share);
$("locale").addEventListener("change",()=>{
  state.locale=$("locale").value;storage.set("niche-locale",state.locale);void refresh(false);
});
setInterval(updateClock,250);
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&state.card?.status==="in_progress"&&!state.busy)void refresh(false)});
void refresh(true);
