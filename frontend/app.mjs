import "./compat.mjs";
import {fmt,zoneOf,metres,summary,receiptView,shareText,profileMarkup,remainingMilliseconds,promptProgress,driftWordPose,TIERS,diveHighlights} from "./result.mjs";
import {createOcean,depthDuration} from "./ocean.mjs";
import {createSound,rewardCue} from "./sound.mjs";
import {paintEmblem} from "./emblems.mjs";
import {createJournal,nextGoal,SPECIMENS,GROUPS} from "./journal.mjs";
import {paintSpecimen} from "./specimens.mjs";

const $=id=>document.getElementById(id);
const storage={get(k){try{return localStorage.getItem(k)}catch{return null}},set(k,v){try{v===null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch{}}};
const sound=createSound({storage});
function soundLabel(){for(const id of ["sound-intro","sound-top"]){$(id).textContent=sound.enabled?"Sound on":"Sound off";$(id).setAttribute("aria-pressed",String(sound.enabled))}}
function soundToggle(){sound.setEnabled(!sound.enabled);soundLabel()}
const journal=createJournal({getItem:k=>localStorage.getItem(k),setItem:(k,v)=>localStorage.setItem(k,v)});
const S={exploreReturn:"intro",archiveReturn:"intro",archiveCursor:null,archiveBounds:null,journalReturn:"intro",historyReturn:"intro",historyCursor:null,diveDiscoveries:new Set(),token:storage.get("drifted-guest")||storage.get("niche-guest"),daily:null,card:null,clock:null,busy:false,mode:"daily",screen:"intro",report:null,retry:null,expiry:false,practice:null,dayClock:null,lastReceiptKey:null,lastPromptKey:null,trackKey:null,pending:null,visibleDepth:0,clockWarned:false};
function paintDepth(text,zone,depth){
  S.visibleDepth=depth;
  $("depth").textContent=text+" m";$("zone").textContent=zone;
  if(S.screen==="reveal"&&S.pending&&!S.pending.ready){
    const {startDepth,endDepth}=S.pending;
    positionWord(endDepth>startDepth?(depth-startDepth)/(endDepth-startDepth):1);
  }
}
function positionWord(progress){
  const pose=driftWordPose(progress),el=$("dive-progress");
  el.style.setProperty("--word-y",pose.y+"%");
  el.style.setProperty("--word-x",pose.x+"px");
  el.style.setProperty("--word-tilt",pose.tilt+"deg");
  el.style.setProperty("--word-scale",String(pose.scale));
}
const ocean=createOcean(paintDepth);
let practiceWorld=0;
const diveNumber=date=>Math.round((Date.parse(date+"T00:00:00Z")-Date.UTC(2026,11,1))/864e5)+1;
function updateDepth(card,{deferScore=false,kind=null}={}){
  const v=summary(card);
  $("depth-label").textContent="Depth";$("score-label").textContent=S.mode==="archive"?"Archive score":S.mode==="practice"?(S.practice?.pool?"Explore score":"Practice score"):"Score";
  if(!deferScore)$("score").textContent=String(v.points??0);
  ocean.setDepth(v.depth,kind);
}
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
function closeMenu(focus=false){$("menu-panel").hidden=true;$("menu-toggle").setAttribute("aria-expanded","false");$("menu-toggle").setAttribute("aria-label","Open navigation");if(focus)$("menu-toggle").focus()}
const activeDive=screen=>["play","reveal","pass"].includes(screen);
function show(screen){closeMenu();if(!activeDive(screen)&&$("exit-dialog").open)$("exit-dialog").close();$("leave-dive").hidden=!activeDive(screen);$("surface-menu").hidden=!["intro","end"].includes(screen);if(screen!=="reveal"){$("stage").setAttribute("data-pressure","none");$("stage").setAttribute("data-trench-gather","none")}if(S.screen!==screen){S.screen=screen;window.scrollTo(0,0)}$("stage").setAttribute("data-screen",screen);$("top").hidden=["intro","journal","history","archive","explore","pass"].includes(screen);$("progress-hud").hidden=!(screen==="play"||screen==="reveal");for(const id of ["intro","play","reveal","end","journal","history","archive","explore","pass"])$("s-"+id).hidden=id!==screen;ocean.setScreen(screen)}
function notice(text="",retry=null){S.retry=retry;$("notice").hidden=!text;$("notice-text").textContent=text;$("retry").hidden=!retry}
function hint(text="",err=false){
  $("hint").textContent=text;$("hint").classList.toggle("err",err);
  $("correction-panel").hidden=!text;
  $("correction-panel").scrollTop=0;
  if(text&&$("stage").getAttribute("data-keyboard")==="open"){
    // Wait until candidate buttons and the report link have been inserted.
    queueMicrotask(()=>{
      const stage=$("stage");
      if(S.screen==="play"&&!$("correction-panel").hidden)stage.scrollTop=stage.scrollHeight;
    });
  }
}
function clearAnswer(clear=true){$("sub").textContent="Drop it";S.report=null;$("report").hidden=true;$("suggestions").replaceChildren();$("correction-from").hidden=true;$("correction-from").textContent="";hint();if(clear)$("ans").value=""}
function remaining(){
  if(S.mode!=="daily"&&S.practice)return S.practice.deadline===null?null:Math.max(0,S.practice.deadline-performance.now());
  if(!S.clock)return null;return remainingMilliseconds(S.clock.deadline,S.clock.server,S.clock.received,performance.now());
}
function controls(){
  const active=S.screen==="play"&&!S.busy&&remaining()!==0;
  for(const id of ["ans","sub","skip","report"])$(id).disabled=!active;
  for(const btn of $("suggestions").children)btn.disabled=!active;
  $("go").disabled=S.busy||!S.daily;$("practice").disabled=S.busy||!S.daily;
  $("again").disabled=S.busy;$("home").disabled=S.busy;$("leave-dive").disabled=S.busy;$("leave-pass").disabled=S.busy;$("exit-confirm").disabled=S.busy;$("back").disabled=S.busy;$("next").disabled=S.busy||!S.pending?.ready;
  for(const id of ["journal-open","journal-from-end","journal-back","history-open","history-from-end","history-back","history-more","archive-open","archive-from-end","archive-back","archive-more","archive-date","archive-play-date"])$(id).disabled=S.busy;
  for(const button of $("archive-list").children)button.disabled=S.busy;
  $("archive-play-date").disabled=S.busy||!S.archiveBounds?.latest_date;
  for(const id of ["menu-toggle","explore-open","explore-back","explore-random","pool-regional","pool-global","duel"])$(id).disabled=S.busy;
  $("menu-today").disabled=S.busy||!S.daily;
  for(const button of $("theme-list").children)button.disabled=S.busy||!button.available;
}
async function run(task,retry=null){
  if(S.busy)return;
  S.busy=true;controls();notice();
  try{await task()}
  catch(err){
    if(err.status===401){storeToken(null);S.card=null;S.practice=null;S.mode="daily";renderIntro();notice("Guest session expired. Cast off again.")}
    else if(err.code?.startsWith("archive_"))notice(err.message,retry);
    else if(err.status===409&&S.mode==="daily"){notice(err.message+" Refresh to continue.",()=>refresh())}
    else if(err.code==="practice_unavailable"){const theme=S.practice?.theme??null,pool=S.practice?.pool??null;S.practice=null;renderIntro();notice(err.message,()=>startPractice(theme,pool))}
    else notice(err.message||"Connection lost. Try again.",retry||(()=>refresh()));
  }finally{S.busy=false;controls();if(S.screen==="play"&&!$("exit-dialog").open&&remaining()!==0&&!$("ans").disabled)$("ans").focus({preventScroll:true})}
}
function updateDay(daily){
  S.daily=daily;
  S.dayClock={deadline:daily.ends_at,server:daily.server_time,received:performance.now()};
}
function renderIntro(){
  sound.stopAll();
  S.diveDiscoveries.clear();S.mode="daily";S.practice=null;S.clock=null;S.expiry=false;S.pending=null;show("intro");ocean.setSeed("surface");ocean.reset();clearAnswer();S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;
  const done=S.card?.status==="completed"&&S.card.date===S.daily?.date;
  const resumable=S.card?.status==="in_progress"&&S.card.date===S.daily?.date;
  $("go-label").textContent=done?"Today’s results":resumable?"Continue Daily Dive":"Daily Dive";
  $("go-action").textContent=done?"View results ↑":resumable?"Resume dive ↓":"Cast off ↓";
  updateJournalCount();controls();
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
  return [S.mode,S.mode==="archive"?S.practice?.challenge_id:S.mode==="practice"?"practice":S.card?.challenge_id,r.position,r.outcome,(r.game_rarity??r.estimated_rarity??r.rarity)?.tier_id].join(":");
}
function reactToReceipt(r,view){
  const key=receiptKey(r);
  if(key===S.lastReceiptKey)return false;
  S.lastReceiptKey=key;
  if(r.outcome==="accepted")ocean.react(view.rgb,view.ranked||view.basis==="estimate"||view.basis==="blended",view.emblem);
  return true;
}
function finishReveal(){
  if(S.screen!=="reveal"||!S.pending||S.pending.ready||!ocean.isSettled())return;
  S.pending.ready=true;
  // The visual payoff lands with the score reveal, not before it.
  const last=S.pending.card.results[S.pending.card.results.length-1],view=receiptView(last);
  sound.stop("descent");
  ocean.releasePressure();
  $("stage").setAttribute("data-pressure","none");
  $("stage").setAttribute("data-trench-gather","none");
  if(reactToReceipt(last,view)){const cue=rewardCue(view,last.outcome);if(cue)void sound.play(cue);}
  const gem=last.gem;
  $("round-gem").hidden=!gem;
  $("gem-answer").textContent=gem?(view.answer===gem.name?"✦ You found the gem · ":"✦ Dive gem · ")+gem.name:"";
  $("gem-note").textContent=gem?.note||"";
  const fresh=logDiscoveries(S.pending.card,S.pending.practice);
  $("encounter-notice").hidden=!fresh.length;
  if(fresh.length){
    const featured=fresh[fresh.length-1];
    $("encounter-art").hidden=!paintSpecimen($("encounter-art"),featured.id,featured.color);
    $("encounter-text").textContent="Discovered: "+featured.name+(fresh.length>1?" + "+(fresh.length-1)+" more":"");
  }else $("encounter-text").textContent="";
  const score=$("score");score.textContent=String(summary(S.pending.card).points??0);
  $("stage").setAttribute("data-descent","settled");
  $("stage").setAttribute("data-celebration",view.emblem||"none");
  $("stage").style.setProperty("--reward-ink",view.color);
  if(view.points>0){score.classList.toggle("score-bump",false);void score.offsetWidth;score.classList.toggle("score-bump",true)}
  renderTrack($("prompt-track"),S.pending.card.question_count,S.pending.card.results);
  $("dive-progress").hidden=true;$("reveal").hidden=false;$("next").hidden=false;
  $("reveal").classList.toggle("fresh",false);void $("reveal").offsetWidth;$("reveal").classList.toggle("fresh",true);
  controls();if(!$("exit-dialog").open)$("next").focus({preventScroll:true});
}
function showReveal(card,{practice=false}={}){
  const r=card.results[card.results.length-1];
  if(!r){renderEnd(card,{practice});return}
  const view=receiptView(r),key=receiptKey(r);
  if(S.screen==="reveal"&&S.pending?.key===key){S.pending.card=card;finishReveal();return}
  // A restored reveal starts at the actual depth before this answer, not
  // at the surface or an intermediate animation frame after a reload.
  const endDepth=summary(card).depth,startDepth=Math.max(0,endDepth-metres(view.points));
  if(Math.abs(S.visibleDepth-startDepth)>.001)ocean.reset(startDepth);
  S.pending={card,practice,key,ready:false,startDepth,endDepth};
  show("reveal");$("ans").blur?.();clearAnswer();$("dive-progress").hidden=false;
  $("stage").setAttribute("data-descent","moving");
  const pressure=r.outcome==="accepted"&&view.emblem==="bloom"&&S.pending.endDepth>S.pending.startDepth;
  $("stage").setAttribute("data-pressure",pressure?"rare":"none");
  ocean.beginPressure(pressure?"bloom":null);
  const gathering=r.outcome==="accepted"&&view.emblem==="crown"&&S.pending.endDepth>S.pending.startDepth;
  $("stage").setAttribute("data-trench-gather",gathering?"approach":"none");
  ocean.beginTrenchGather(gathering);
  $("stage").setAttribute("data-celebration","none");
  $("score").classList.toggle("score-bump",false);
  $("score").textContent=String(Math.max(0,(summary(card).points??0)-view.points));
  $("pcount").textContent="Prompt "+r.position+" of "+card.question_count;
  renderTrack($("prompt-track"),card.question_count,card.results.slice(0,-1),r.position);
  S.trackKey=null;
  $("answer-lock").hidden=r.outcome!=="accepted";
  $("round-gem").hidden=true;
  $("dive-word").textContent=view.answer||view.name;
  $("dive-progress").style.setProperty("--answer-ink",view.color);
  positionWord(0);
  $("reveal").hidden=true;$("next").hidden=true;$("encounter-notice").hidden=true;$("encounter-text").textContent="";
  const el=$("reveal");el.style.setProperty("--answer-ink",view.color);
  el.setAttribute("data-impact",view.emblem==="crown"?"trench":view.emblem==="bloom"?"rare":"normal");
  el.setAttribute("data-emblem",view.emblem||"none");
  const emblem=$("rarity-emblem");emblem.hidden=!view.emblem||!paintEmblem(emblem,view.emblem,view.rgb);
  $("stamp").textContent=view.name;$("stamp").style.color=view.color;
  $("rans").textContent=view.answer;
  $("rpts").textContent="+"+view.points+" points · +"+fmt(metres(view.points))+" m";
  $("rdeep").textContent=view.frequency;
  $("next").textContent=card.status==="completed"?(S.practice?.player===1?"Pass device":"View results"):"Next prompt";
  updateDepth(card,{deferScore:true,kind:view.emblem||(view.points>0?"pearl":null)});
  if(!ocean.isSettled()&&view.points>0)void sound.play("descent",{duration:depthDuration(S.pending.startDepth,S.pending.endDepth,view.emblem||"pearl")});
  finishReveal();controls();
}
async function nextPrompt(){
  const pending=S.pending;if(S.busy||S.screen!=="reveal"||!pending?.ready)return;
  sound.stopAll();void sound.play("launch");
  if(pending.card.status==="completed"&&S.practice?.player===1){
    S.pending=null;clearAnswer();show("pass");controls();$("pass-start").focus();return;
  }
  if(pending.card.status==="completed"){S.pending=null;renderEnd(pending.card,{practice:pending.practice});return}
  if(pending.practice){S.pending=null;practiceQuestion();return}
  await run(async()=>{
    const next=await api("/daily/next",{method:"POST",body:{challenge_id:pending.card.challenge_id,position:pending.card.next_position,locale:"en"}});
    S.pending=null;applyCard(next,next.server_time,{clear:true});
  },()=>nextPrompt());
}
function question(q,n,ranked,receipt){
  S.pending=null;show("play");$("stage").setAttribute("data-celebration","none");$("stage").setAttribute("data-descent","settled");$("pcount").textContent="Prompt "+q.position+" of "+n;
  $("pprac").hidden=S.mode==="daily";$("pprac").textContent=S.mode==="archive"?"Archive · "+historyDate(S.practice.date)+(S.practice.source==="reconstructed"?" · Reconstructed":""):S.practice?.pool?"Explore · "+poolLabel(S.practice.pool)+(S.practice.theme?" · "+S.practice.theme.name:""):"Practice";
  const qel=$("q"),key=[S.mode,S.mode==="archive"?S.practice?.challenge_id:S.card?.challenge_id,q.position,q.question_id].join(":");
  qel.textContent=q.prompt;qel.classList.toggle("long",q.prompt.length>85);$("scope").textContent=q.accepted_scope||"";$("scope-details").hidden=!q.accepted_scope;$("scope-details").open=false;
  if(key!==S.lastPromptKey){
    $("stage").scrollTop=0;
    qel.parentElement.scrollTop=0;
    S.clockWarned=false;S.lastPromptKey=key;qel.classList.toggle("fresh",false);void qel.offsetWidth;qel.classList.toggle("fresh",true)}
  const results=S.mode!=="daily"?S.practice.results:S.card.results;
  const trackKey=key+":"+results.map(r=>r.outcome+":"+(r.game_rarity??r.estimated_rarity??r.rarity)?.tier_id).join(",");
  if(trackKey!==S.trackKey){S.trackKey=trackKey;renderTrack($("prompt-track"),n,results,q.position)}
  const feedback=$("legacy-feedback");feedback.hidden=!receipt||S.mode!=="daily"||S.card?.reveal_mode;
  if(!feedback.hidden){const v=receiptView(receipt);feedback.textContent=v.name+(v.answer?" · "+v.answer:"")+" · +"+v.points+" points"}
  updateClock();controls();
}
function applyCard(card,serverTime,{clear=false,revealFinal=false}={}){
  const previous=S.card;
  S.mode="daily";S.card=card;S.practice=null;
  ocean.setSeed("daily:"+(card.challenge_id??card.date));
  S.clock=card.deadline_at?{deadline:card.deadline_at,server:serverTime,received:performance.now()}:null;
  if(previous?.current_question?.position!==card.current_question?.position||previous?.challenge_id!==card.challenge_id||remaining()>0)S.expiry=false;
  const changed=previous?.current_question?.position!==card.current_question?.position||previous?.challenge_id!==card.challenge_id;
  if(clear||changed)clearAnswer();
  if(card.status==="in_progress"){
    if(card.reveal_mode&&card.phase==="reveal"){showReveal(card);return}
    logDiscoveries(card,false);updateDepth(card);question(card.current_question,card.question_count,card.current_question.ranked,card.results[card.results.length-1]);
  }else if(card.status==="completed"){
    if(card.reveal_mode&&(revealFinal||S.screen==="reveal"&&S.pending?.key===receiptKey(card.results[card.results.length-1])))showReveal(card);
    else renderEnd(card);
  }
  else renderIntro();
}
async function refresh(){
  await run(async()=>{
    const daily=await api("/daily",{auth:false});updateDay(daily);
    if(!S.token){S.card=null;renderIntro();return}
    const old=S.card?.status==="in_progress"&&S.card.date!==daily.date?S.card.date:null;
    const card=await api("/daily/scorecard?locale=en"+(old?"&date="+encodeURIComponent(old):""));
    if(card.status==="in_progress"&&S.screen==="intro"&&storage.get("drifted-daily-left")===card.challenge_id){S.card=card;renderIntro()}
    else if(card.status==="in_progress")applyCard(card,card.server_time,{clear:false});
    else if(["play","reveal"].includes(S.screen)&&card.status==="completed")applyCard(card,card.server_time,{clear:true,revealFinal:true});
    else {S.card=card;renderIntro()}
  },()=>refresh());
}
async function startDaily(){
  void sound.prepare();void sound.play("launch");
  await run(async()=>{
    S.mode="daily";await guest();const card=await api("/daily/start",{method:"POST",body:{locale:"en"}});
    storage.set("drifted-daily-left",null);S.diveDiscoveries.clear();ocean.reset();S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;applyCard(card,card.server_time,{clear:true});
  },()=>refresh());
}
function unresolved(match,raw,body){
  void sound.play(match.status==="confirm"||match.status==="ambiguous"?"correction":"invalid");
  clearAnswer(false);
  const candidates=match.candidates||[];
  if(match.status==="confirm"&&candidates.length===1){
    // Never award points for a guess: fill the suggested canonical answer
    // and leave the player in control of their next explicit submission.
    const corrected=candidates[0].name||candidates[0].answer?.name;
    if(corrected){
      $("ans").value=corrected;
      $("sub").textContent="Confirm";
      $("correction-from").textContent="“"+raw+"” →";
      $("correction-from").hidden=false;
      hint("Press Enter to confirm, or edit your answer.");
      const chip=node("button","suggestion-primary",corrected);
      chip.type="button";
      chip.setAttribute("aria-label","Confirm suggested answer "+corrected);
      chip.addEventListener("click",()=>{
        if(S.busy||remaining()===0||S.screen!=="play")return;
        $("ans").value=corrected;
        void submit();
      });
      $("suggestions").append(chip);
    }
  }else{
    hint(match.status==="not_found"?"Not in this answer bank yet. Try another or report it.":match.message,true);
    for(const candidate of candidates){
      const btn=document.createElement("button");btn.type="button";btn.textContent=candidate.name||candidate.answer?.name;
      btn.addEventListener("click",()=>{
        if(S.busy||remaining()===0)return;
        $("ans").value=btn.textContent;
        $("suggestions").replaceChildren();
        $("correction-from").hidden=true;
        $("sub").textContent="Confirm";
        hint("Selected: "+btn.textContent+" · Press Enter to confirm or edit.");
        $("ans").focus({preventScroll:true});
      });
      $("suggestions").append(btn);
    }
  }
  if(["not_found","confirm","ambiguous"].includes(match.status)){
    S.report=S.mode==="daily"?{challenge_id:body.challenge_id,position:body.position,answer:raw}:S.mode==="archive"?{date:body.date,challenge_id:body.challenge_id,position:body.position,answer:raw}:{question_id:body.question_id,answer:raw};
    $("report").hidden=false;
  }
}

async function submit(skip=false){
  if(S.busy||$("exit-dialog").open||S.screen!=="play"||remaining()===0)return;
  const raw=$("ans").value.trim();if(!skip&&!raw)return;
  if(S.mode!=="daily")return practiceSubmit(skip,raw);
  if(S.card?.status!=="in_progress")return;
  const body={challenge_id:S.card.challenge_id,position:S.card.current_question.position,locale:"en"};
  if(!skip)body.answer=raw;
  await run(async()=>{
    const data=await api("/daily/"+(skip?"pass":"answer"),{method:"POST",body});
    applyCard(data.scorecard,data.server_time,{clear:data.submission_status!=="unresolved",revealFinal:data.submission_status!=="unresolved"});
    if(data.submission_status==="unresolved"&&data.scorecard.status==="in_progress"&&data.scorecard.current_question?.position===body.position)unresolved(data.match,raw,body);
  },()=>refresh());
}
async function report(){
  if(S.busy||!S.report||remaining()===0)return;
  const body=S.report;await run(async()=>{
    await api(S.mode==="archive"?"/archive/report":S.mode==="practice"?"/practice/report":"/daily/report",{method:"POST",body});clearAnswer(false);hint("Thanks! We’ll review this answer. Try another or skip.");
  },()=>report());
}
function updateClock(){
  if(S.screen==="play"){
    const ms=remaining(),seconds=ms===null?null:Math.ceil(ms/1000);
    const duration=S.mode!=="daily"?(S.practice?.duration??25000):S.card.timer_mode==="round"?S.card.duration_seconds*1000:(S.card.question_duration_seconds??25)*1000;
    const f=ms===null?1:Math.max(0,Math.min(1,ms/duration));
    $("sfill").style.transform="scaleX("+f+")";$("secs").textContent=seconds===null?"Untimed":seconds+"s";
    const low=seconds!==null&&seconds<=(S.card?.timer_mode==="round"&&S.mode==="daily"?30:5);$("sline").classList.toggle("low",low);$("timer").classList.toggle("low",low);
    if(seconds!==null&&seconds>0&&low&&!S.clockWarned){S.clockWarned=true;void sound.play("warning")}
    if(ms===0&&!S.busy){
      if(S.mode!=="daily")expirePractice();
      else if(!S.expiry){S.expiry=true;void refresh()}
    }
  }
  if(S.screen==="reveal")finishReveal();
  if(S.dayClock){
    const ms=remainingMilliseconds(S.dayClock.deadline,S.dayClock.server,S.dayClock.received,performance.now());
    if(ms!==null){const sec=Math.ceil(ms/1000),h=Math.floor(sec/3600),m=Math.floor(sec%3600/60),s=sec%60;$("nextt").textContent="Next dive opens in "+[h,m,s].map(v=>String(v).padStart(2,"0")).join(":")+" (midnight IST)"}
  }
}
const poolLabel=pool=>pool==="regional"?"Regional":"Global";
let explorePool=storage.get("drifted-explore-pool")==="global"?"global":"regional";
async function openExplore(){
  if(S.busy||!["intro","end"].includes(S.screen))return;
  S.exploreReturn=S.screen;show("explore");for(const key of ["regional","global"])$("pool-"+key).setAttribute("aria-pressed",String(key===explorePool));$("explore-title").focus();
  $("explore-back").textContent=S.exploreReturn==="end"?"← Back to dive results":"← Back to surface";
  return loadThemes();
}
async function loadThemes(){
  $("theme-list").replaceChildren();$("explore-status").textContent="Loading themes…";
  await run(async()=>{
    await guest();const data=await api("/practice/themes?pool="+explorePool);
    for(const theme of data.themes){
      if(!theme.question_count)continue;
      const button=node("button","theme-card");button.type="button";
      button.setAttribute("data-theme",theme.id);button.available=theme.question_count>0;button.setAttribute("data-available",String(theme.question_count));
      const art=node("span","theme-art");art.setAttribute("aria-hidden","true");
      const info=node("span","theme-info"),details=node("span","theme-copy");
      details.append(node("strong","theme-name",theme.name),
        node("span","theme-detail",theme.question_count?theme.question_count+" available · "+theme.dive_length+" per dive":"No spare prompts today"));
      info.append(details,node("span","theme-arrow",theme.question_count?"Dive ↗":"Unavailable"));
      button.append(art,info);
      button.disabled=!theme.question_count;
      button.addEventListener("click",()=>startPractice(theme,explorePool));
      $("theme-list").append(button);
    }
    $("explore-status").textContent=$("theme-list").children.length?"":"No themes are available in this mode today.";
  },()=>loadThemes());
  if($("explore-status").textContent==="Loading themes…")$("explore-status").textContent="Could not load themes.";
}
function closeExplore(){
  if(S.busy||S.screen!=="explore")return;
  show(S.exploreReturn==="end"?"end":"intro");controls();$("menu-toggle").focus();
}
async function startPractice(theme=null,pool=null){
  void sound.prepare();void sound.play("launch");
  await run(async()=>{
    await guest();const params=new URLSearchParams();if(theme)params.set("theme",theme.id);if(pool)params.set("pool",pool);
    const data=await api("/practice/prompts"+(params.size?"?"+params:""));
    if(!data.questions.length){notice("No spare practice prompts are available today.");return}
    S.diveDiscoveries.clear();S.mode="practice";S.practice={questions:data.questions,results:[],deadline:null,theme,pool,player:pool&&$("duel").checked?1:0};S.expiry=false;S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;ocean.setSeed("practice:"+Date.now()+":"+(++practiceWorld));ocean.reset();practiceQuestion();
  },()=>startPractice(theme,pool));
}
$("pass-start").addEventListener("click",()=>{
  const first=S.practice;
  if(S.screen!=="pass"||first?.player!==1||S.busy)return;
  S.practice={...first,player:2,firstScore:practiceCard().game_score,results:[],deadline:null};
  S.diveDiscoveries.clear();S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;
  ocean.reset();void sound.play("launch");practiceQuestion();
});
function practiceQuestion(){
  const p=S.practice,q=p.questions[p.results.length];clearAnswer();
  if(!q){renderEnd(practiceCard(),{practice:true});return}
  p.deadline=performance.now()+(p.duration??25000);updateDepth(practiceCard());
  question({...q,position:p.results.length+1},p.questions.length,false,null);
  if(p.player)$("pprac").textContent="Player "+p.player+" · "+$("pprac").textContent;
  $("ans").focus({preventScroll:true});
}
function practiceCard(){
  const p=S.practice,ranked=p.results.filter(r=>r.rarity?.points!=null);
  return {date:p.date??S.daily?.date,...(p.pool?{theme:poolLabel(p.pool)+(p.theme?" · "+p.theme.name:"")}:p.theme?{theme:p.theme.name}:{}),...(S.mode==="archive"?{archive_source:p.source,challenge_id:p.challenge_id}:{}),question_count:p.questions.length,ranked_questions:ranked.length,
    total_points:ranked.length?ranked.reduce((n,r)=>n+r.rarity.points,0):null,
    game_score:p.results.reduce((n,r)=>n+r.game_points,0),starter_answers:p.results.filter(r=>r.points_basis==="starter").length,estimated_answers:p.results.filter(r=>r.points_basis==="estimate").length,blended_answers:p.results.filter(r=>r.points_basis==="blended").length,
    accepted:p.results.filter(r=>r.outcome==="accepted").length,results:p.results,status:p.results.length===p.questions.length?"completed":"in_progress"};
}
function recordPractice(outcome,data=null){
  const p=S.practice,q=p.questions[p.results.length];if(!q)return;
  const reward=outcome==="accepted"?{answer:data.match.answer,rarity:data.rarity,estimated_rarity:data.estimated_rarity,game_rarity:data.game_rarity,game_points:data.game_points,points_basis:data.points_basis}:{game_points:0,points_basis:"none"};
  const r={position:p.results.length+1,prompt:q.prompt,category:q.category,outcome,...reward};receiptView(r);
  p.results.push(r);p.deadline=null;showReveal(practiceCard(),{practice:true});
}
function expirePractice(){if(S.practice&&S.practice.deadline!==null)recordPractice("timed_out")}
async function practiceSubmit(skip,raw){
  const p=S.practice,q=p.questions[p.results.length],position=p.results.length;
  if(skip){recordPractice("passed");return}
  await run(async()=>{
    const archived=S.mode==="archive";
    const body=archived?{date:p.date,challenge_id:p.challenge_id,position:position+1,answer:raw,locale:"en"}:{question_id:q.question_id,answer:raw};
    const data=await api(archived?"/archive/check":"/practice/check",{method:"POST",body});
    if(p!==S.practice||position!==p.results.length)return;
    if(performance.now()>=p.deadline){expirePractice();return}
    if(data.match.status==="accepted"){recordPractice("accepted",data)}
    else unresolved(data.match,raw,body);
  },()=>{if(remaining()===0)expirePractice();else void practiceSubmit(false,raw)});
}
function node(tag,cls,text){const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el}
function updateJournalCount(){
  const entries=journal.read(),count=Object.keys(entries).length,total=SPECIMENS.length;
  $("journal-count").textContent=count+" / "+total;
  $("end-journal-count").textContent=count+" / "+total+" found";
  return entries;
}
function logDiscoveries(card,practice){
  const {fresh}=journal.record(card,{practice});
  for(const s of fresh)S.diveDiscoveries.add(s.id);
  updateJournalCount();
  return fresh;
}
function specimenArt(specimen,locked=false){
  const art=node("canvas","specimen-art");art.setAttribute("aria-hidden","true");
  paintSpecimen(art,specimen.id,specimen.color,locked);
  return art;
}
function specimenCard(specimen,entry){
  const item=node("article","specimen"+(entry?" unlocked":" locked"));
  item.style.setProperty("--specimen-ink","rgb("+specimen.color.join(",")+")");
  const visual=node("div","specimen-visual");
  visual.append(specimenArt(specimen,!entry));
  if(!entry)visual.append(node("span","specimen-unknown","?"));
  const detail=node("div","specimen-detail");
  detail.append(node("h4","",entry?specimen.name:"Undiscovered species"),node("p","specimen-goal",specimen.goal));
  if(entry)detail.append(node("p","specimen-description",specimen.description),node("small","specimen-log","Found in "+entry.mode+" · "+entry.date+" · "+fmt(entry.depth)+" m"));
  item.append(visual,detail);return item;
}
function renderJournal(){
  const entries=updateJournalCount(),count=Object.keys(entries).length,total=SPECIMENS.length;
  $("journal-total").textContent=count+" / "+total;
  $("journal-progress").setAttribute("aria-valuemax",String(total));$("journal-progress").setAttribute("aria-valuenow",String(count));
  $("journal-fill").style.width=(count/total*100)+"%";
  $("journal-storage").textContent=journal.isPersistent()?"Saved in this browser only. Discoveries do not affect scores.":"Browser storage unavailable. Discoveries may be lost on reload.";
  const groups=$("journal-groups");groups.replaceChildren();
  for(const group of GROUPS){
    const specimens=SPECIMENS.filter(s=>s.group===group.id),section=node("section","journal-group"),heading=node("div","journal-group-heading"),grid=node("div","specimen-grid");
    heading.append(node("h3","",group.name),node("span","",specimens.filter(s=>entries[s.id]).length+" / "+specimens.length));
    for(const s of specimens)grid.append(specimenCard(s,entries[s.id]));
    section.append(heading,grid);groups.append(section);
  }
}
function openJournal(){
  if(S.busy||!["intro","end"].includes(S.screen))return;
  S.journalReturn=S.screen;show("journal");renderJournal();
  $("journal-back").textContent=S.journalReturn==="end"?"← Back to dive results":"← Back to surface";
  $("journal-title").focus({preventScroll:true});controls();
}
function closeJournal(){
  if(S.busy||S.screen!=="journal")return;
  const back=S.journalReturn==="end"?"end":"intro";
  show(back);updateJournalCount();controls();
  $(back==="end"?"journal-from-end":"menu-toggle").focus({preventScroll:true});
}
const historyNumber=(value)=>value===null?"—":fmt(value);
const historyDate=(day)=>new Intl.DateTimeFormat("en-IN",{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"}).format(new Date(day+"T00:00:00Z"));
function renderArchive(data,{append=false}={}){
  S.archiveBounds=data;S.archiveCursor=data.next_before??null;
  const list=$("archive-list");if(!append)list.replaceChildren();
  const input=$("archive-date");input.setAttribute("min",data.earliest_date);
  input.setAttribute("max",data.latest_date??data.earliest_date);
  if(!append)input.value=data.latest_date??"";
  $("archive-date-form").hidden=!data.latest_date;
  for(const entry of data.dates){
    const button=node("button","archive-row");button.type="button";
    const dateLabel=node("span","archive-date-label",historyDate(entry.date));
    const status=node("small","archive-source",entry.source==="published"?"Original daily":entry.source==="reconstructed"?"Reconstructed": "Reconstruct on play");
    const detail=node("span","archive-row-date");detail.append(dateLabel,status);
    button.append(detail,node("span","archive-play","Play →"));
    button.addEventListener("click",()=>startArchive(entry.date));
    list.append(button);
  }
  $("archive-status").textContent=list.children.length?"":"No past dives are available yet.";
  $("archive-more").hidden=!S.archiveCursor;
}
async function loadArchive(before=null){
  if(S.screen!=="archive"||S.busy)return;
  $("archive-status").textContent="Loading past dives…";
  await run(async()=>{
    await guest();
    const data=await api("/archive"+(before?"?before="+encodeURIComponent(before):""));
    renderArchive(data,{append:before!==null});
  },()=>loadArchive(before));
  if(S.screen==="archive"&&$("archive-status").textContent==="Loading past dives…")$("archive-status").textContent="Could not load the archive.";
}
function openArchive(){
  if(S.busy||!["intro","end"].includes(S.screen))return;
  S.archiveReturn=S.screen;S.archiveCursor=null;S.archiveBounds=null;
  $("archive-list").replaceChildren();$("archive-more").hidden=true;$("archive-date-form").hidden=true;
  $("archive-back").textContent=S.archiveReturn==="end"?"← Back to dive results":"← Back to surface";
  show("archive");$("archive-title").focus({preventScroll:true});controls();
  return loadArchive();
}
function closeArchive(){
  if(S.busy||S.screen!=="archive")return;
  show(S.archiveReturn==="end"?"end":"intro");controls();
  $(S.archiveReturn==="end"?"archive-from-end":"menu-toggle").focus({preventScroll:true});
}
async function startArchive(date){
  if(S.busy||!/^\d{4}-\d{2}-\d{2}$/.test(date??""))return;
  void sound.prepare();void sound.play("launch");
  await run(async()=>{
    await guest();
    const data=await api("/archive/start",{method:"POST",body:{date}});
    if(!data.questions.length)throw Error("No prompts for this archive dive.");
    S.diveDiscoveries.clear();S.mode="archive";
    S.practice={questions:data.questions,results:[],deadline:null,date:data.date,source:data.source,
        challenge_id:data.challenge_id,duration:data.question_duration_seconds*1000};
    S.expiry=false;S.lastReceiptKey=null;S.lastPromptKey=null;S.trackKey=null;
    ocean.setSeed("archive:"+data.challenge_id);ocean.reset();practiceQuestion();
  },()=>startArchive(date));
}
function historySlot(slot){
  const tier=Object.prototype.hasOwnProperty.call(TIERS,slot.tier)?TIERS[slot.tier]:null;
  let name,color,state,symbol;
  if(slot.outcome!=="accepted"){
    state=slot.outcome;name=slot.outcome==="timed_out"?"Time’s up":"Skipped";symbol=slot.outcome==="timed_out"?"×":"–";color="var(--muted)";
  }else if(tier){
    state="ranked";name=tier.name;symbol=tier.bar;color=tier.color;
    if(slot.basis==="estimate")name+=" (estimated)";
    else if(slot.basis==="blended")name+=" (calibrating)";
  }else{
    state="correct";name=slot.basis==="starter"?"Starter":"Correct · unranked";symbol="○";color="var(--foam)";
  }
  const item=node("li",state,symbol);
  item.style.setProperty("--slot",color);item.title=name;item.setAttribute("aria-label",name);
  return item;
}
function historyRow(dive,today){

  const item=node("article","log-row"),main=node("div","log-row-main"),identity=node("div","log-row-identity"),depth=node("div","log-row-depth");
  const time=node("time","",historyDate(dive.date));time.setAttribute("datetime",dive.date);
  identity.append(time,node("small","",dive.accepted+"/"+dive.question_count+" correct"));
  depth.append(node("b","",dive.depth_m===null?"Unranked":fmt(dive.depth_m)+" m"));
  if(dive.score_kind==="legacy_partial")depth.append(node("small","","Partially ranked"));
  main.append(identity,depth);item.append(main);
  const track=node("div","log-depth-track");track.setAttribute("aria-hidden","true");
  const fill=node("div","log-depth-fill");fill.style.width=Math.max(0,Math.min(100,(dive.depth_m??0)/100))+"%";
  track.append(fill);item.append(track);
  const slots=node("ol","prompt-track log-tier-track");slots.setAttribute("aria-label","Answer rarity progression");
  for(const slot of dive.slots)slots.append(historySlot(slot));
  item.append(slots);
  if(dive.date>=today){
    item.append(node("small","log-explore-lock","Answer exploration opens after midnight IST."));
  }else{
    const button=node("button","textlink log-explore-button","Explore answers");
    button.type="button";button.setAttribute("aria-expanded","false");
    const panel=node("div","log-explore");panel.hidden=true;
    let loaded=false;
    button.addEventListener("click",async()=>{
      if(!panel.hidden){panel.hidden=true;button.setAttribute("aria-expanded","false");return}
      panel.hidden=false;button.setAttribute("aria-expanded","true");
      if(loaded)return;
      button.disabled=true;panel.textContent="Loading examples…";
      try{
        const data=await api("/history/explore?date="+encodeURIComponent(dive.date));
        panel.replaceChildren();
        for(const q of data.questions){
          const section=node("section","log-explore-question");
          section.append(node("h4","",q.prompt),node("small","",q.your_answer?"Your answer: "+q.your_answer:"No accepted answer"));
          const list=node("ul","log-explore-list");
          for(const example of q.examples){
            const tier=TIERS[example.tier],row=node("li","log-explore-example");
            const basis={estimate:"Estimated",blended:"Calibrating",rarity:"Measured",unranked:"Unranked"}[example.basis];
            const label=node("span","",(tier?tier.name+" · ":"")+basis);
            if(tier)label.style.color=tier.color;
            row.append(node("span","",example.name),label);list.append(row);
          }
          if(!q.examples.length)section.append(node("small","","No alternative examples."));
          section.append(list);panel.append(section);
        }
        loaded=true;
      }catch(err){panel.textContent=err.message||"Could not load examples.";panel.append(node("small",""," Close and reopen to retry."))}
      finally{button.disabled=false}
    });
    item.append(button,panel);
  }
  return item;
}
function showHistoryData(data,{append=false}={}){
  const stats=data.stats;
  $("history-deepest").textContent=stats.deepest_depth_m===null?"—":fmt(stats.deepest_depth_m)+" m";
  $("history-best-date").textContent=stats.deepest_date?historyDate(stats.deepest_date):"No scored dive yet";
  $("history-streak").textContent=historyNumber(stats.current_streak)+(stats.current_streak===1?" day":" days");
  $("history-best-streak").textContent="Best: "+historyNumber(stats.best_streak)+" days";
  $("history-trench").textContent=historyNumber(stats.trench_answers);
  $("history-trench-basis").textContent=fmt(stats.measured_trench_answers)+" measured · "+fmt(stats.provisional_trench_answers)+" provisional";
  $("history-completed").textContent=historyNumber(stats.completed_rounds);
  $("history-correct").textContent=fmt(stats.accepted_answers)+" correct answers";
  const list=$("history-list");if(!append)list.replaceChildren();
  for(const dive of data.dives)list.append(historyRow(dive,data.date));
  $("history-content").hidden=false;
  $("history-list-heading").hidden=!list.children.length;
  $("history-status").textContent=list.children.length?"":"Complete a daily dive to start your log.";
  S.historyCursor=data.next_before??null;$("history-more").hidden=!S.historyCursor;
}
const emptyHistory=()=>({stats:{deepest_depth_m:null,deepest_date:null,current_streak:0,best_streak:0,trench_answers:0,measured_trench_answers:0,provisional_trench_answers:0,completed_rounds:0,accepted_answers:0},dives:[],next_before:null});
async function loadHistory(before=null){
  if(S.screen!=="history"||S.busy)return;
  if(!S.token){showHistoryData(emptyHistory());return}
  $("history-status").textContent="Loading dive log…";
  await run(async()=>{
    const data=await api("/history"+(before?"?before="+encodeURIComponent(before):""));
    showHistoryData(data,{append:before!==null});
  },()=>loadHistory(before));
  if(S.screen==="history"&&$("history-status").textContent==="Loading dive log…")$("history-status").textContent="Couldn’t load the dive log.";
}
function openHistory(){
  if(S.busy||!["intro","end"].includes(S.screen))return;
  S.historyReturn=S.screen;S.historyCursor=null;
  $("history-list").replaceChildren();$("history-content").hidden=true;$("history-more").hidden=true;
  $("history-back").textContent=S.historyReturn==="end"?"← Back to dive results":"← Back to surface";
  show("history");$("history-title").focus({preventScroll:true});controls();
  return loadHistory();
}
function closeHistory(){
  if(S.busy||S.screen!=="history")return;
  const back=S.historyReturn==="end"?"end":"intro";
  show(back);controls();$(back==="end"?"history-from-end":"menu-toggle").focus({preventScroll:true});
}
function renderDiveDiscoveries(card,practice){
  logDiscoveries(card,practice);
  const entries=updateJournalCount(),fresh=SPECIMENS.filter(s=>S.diveDiscoveries.has(s.id));
  const list=$("dive-discovery-list");list.replaceChildren();
  $("discovery-summary").textContent=fresh.length?fresh.length+" new species discovered.":
    Object.keys(entries).length===SPECIMENS.length?"Collection complete.":"No new species this dive. Find your next encounter in the journal.";
  const goal=nextGoal(entries,card),panel=$("next-goal");
  panel.hidden=!goal;
  panel.replaceChildren();
  if(goal){
    const {species,current,limit,feasible}=goal;
    const progress=node("progress","");
    progress.max=limit;progress.value=current;
    progress.setAttribute("aria-label",species.name+" progress this dive");
    const unit=species.metric==="depth"?" m":"";
    panel.append(node("strong","","Next discovery · "+species.name),node("span","",species.goal+"."));
    if(feasible)panel.append(progress,node("small","","This dive · "+fmt(current)+" / "+fmt(limit)+unit+" · Progress resets each dive."));
    else panel.append(node("small","","Try a full seven-prompt scored dive for this goal."));
  }
  for(const s of fresh){
    const item=node("div","dive-specimen");item.append(specimenArt(s),node("span","",s.name));list.append(item);
  }
}
function renderEnd(card,{practice=false}={}){
  const s=summary(card),archived=Boolean(card.archive_source);S.pending=null;show("end");updateDepth(card);
  const duel=S.mode==="practice"&&S.practice?.player===2;
  $("duel-result").hidden=!duel;
  if(duel){
    const a=S.practice.firstScore,b=card.game_score;
    const winner=a===b?"Draw":a>b?"Player 1 wins":"Player 2 wins";
    $("duel-result").textContent=winner+" · Player 1  "+a+" pts  /  Player 2  "+b+" pts";
  }
  const latest=card.results[card.results.length-1];if(latest)reactToReceipt(latest,receiptView(latest));
  renderTrack($("result-track"),s.count,card.results);renderDiveDiscoveries(card,practice);
  $("again").textContent=archived?"Replay archive":S.mode==="practice"&&S.practice?.pool?"Dive again":"Explore";
  $("e-kick").textContent=archived?"Archive · "+historyDate(card.date)+" · "+(card.archive_source==="published"?"Original daily":"Reconstructed"):practice?(card.theme?card.theme+" · Explore dive":"Practice dive")+" · not counted":"Drifted Nº "+diveNumber(card.date)+" · descent complete";
  $("e-head").textContent=s.unranked?"Descent logged":fmt(s.depth)+" m";
  $("e-zone").textContent=s.unranked?"Historical unranked round":zoneOf(s.depth).name+" zone";
  $("e-score").textContent=s.unranked?"—":s.points+" / "+s.maximum;
  $("e-correct").textContent=s.accepted+" / "+s.count;
  const highlights=diveHighlights(card);
  $("e-best").textContent=highlights.best?.name??"—";
  $("e-best").style.setProperty("--best-ink",highlights.best?.color??"var(--muted)");
  const breakdown=$("rarity-breakdown");breakdown.replaceChildren();
  for(const group of highlights.groups){
    const chip=node("span","rarity-count",group.name+" ×"+group.count);
    chip.style.setProperty("--chip-ink",group.color);breakdown.append(chip);
  }
  breakdown.hidden=!highlights.groups.length;
  $("share-native").hidden=typeof navigator.share!=="function";
  $("e-sub").textContent=s.unranked?"No measured depth is available for this round.":(s.starter?" "+s.starter+" starter "+(s.starter===1?"answer":"answers")+" (rarity unmeasured).":"")+(s.estimated?" "+s.estimated+" estimated rarity "+(s.estimated===1?"answer.":"answers."):"")+(s.blended?" "+s.blended+" calibrating rarity "+(s.blended===1?"answer.":"answers."):"");
  $("e-sub").hidden=!$("e-sub").textContent;
  $("prof").parentElement.hidden=s.unranked;$("prof").innerHTML=s.unranked?"":profileMarkup(card,{compact:window.innerWidth<=650});
  const rows=$("rows");rows.replaceChildren();
  for(const r of card.results){
    const v=receiptView(r),row=node("div","row"),details=node("div","t"),chip=node("span","chip",v.name);
    chip.style.color=v.color;details.append(node("small","",r.prompt||"Prompt "+r.position),node("span","",r.outcome==="accepted"?v.answer:"No answer logged"));
    if(v.frequency)details.append(node("small","",v.frequency));row.append(node("span","n",String(r.position).padStart(2,"0")),details,chip,node("span","p","+"+v.points));rows.append(row);
  }
  const toggle=$("short-share");
  toggle.hidden=duel;
  toggle.setAttribute("aria-pressed","false");
  $("sharetxt").textContent=shareText(card,{practice});
  toggle.onclick=()=>{
    const compact=toggle.getAttribute("aria-pressed")!=="true";
    toggle.setAttribute("aria-pressed",String(compact));
    $("sharetxt").textContent=shareText(card,{practice,compact});
    $("copymsg").textContent="";
  };
  $("again").textContent=archived?"Replay this date":card.theme?"Dive again":"Practice dive";$("copymsg").textContent="";$("nextt").hidden=practice;
  if(duel){
    $("e-kick").textContent="Player 2 · "+card.theme;
    $("sharetxt").textContent="Drifted · "+card.theme+" · "+$("duel-result").textContent;
    $("again").textContent="Rematch";
  }
  $("result-fine").textContent=archived?"Archive replay does not affect daily scores, votes or streaks. "+(card.archive_source==="reconstructed"?"This date is a reconstructed dive. New replays may use corrected answer banks. ":"")+"Estimated and calibrating tiers are provisional.":practice?"Practice does not affect daily scores, counts or streaks. Estimated and calibrating tiers are provisional.":"Measured tiers use player responses; estimated and calibrating tiers are provisional.";
  $("e-head").focus({preventScroll:true});controls();
}
async function share(){
  if(typeof navigator.share!=="function")return copy();
  try{await navigator.share({title:"Drifted",text:$("sharetxt").textContent});$("copymsg").textContent="Shared."}
  catch(err){if(err?.name!=="AbortError")await copy()}
}
async function copy(){
  const text=$("sharetxt").textContent;
  try{await navigator.clipboard.writeText(text);$("copymsg").textContent="Copied."}
  catch{
    $("copymsg").textContent="Press and hold the result or select the text to copy.";
    try{
      const range=document.createRange(),sel=window.getSelection();
      range.selectNodeContents($("sharetxt"));
      sel.removeAllRanges();sel.addRange(range);
      $("copymsg").textContent="Result selected. Choose Copy or press Ctrl/Cmd+C.";
    }catch{/* Manual selection still works without the Selection API. */}
  }
}
// Older mobile browsers may render <dialog> as an unknown element.
const exit=$("exit-dialog");
if(typeof exit.showModal!=="function"||typeof exit.close!=="function"){
  exit.setAttribute("role","dialog");
  exit.setAttribute("aria-modal","true");
  let previous;
  exit.showModal=()=>{
    previous=document.activeElement;
    exit.open=true;exit.setAttribute("open","");
    exit.setAttribute("data-fallback","true");
    $("exit-cancel").focus();
    $("stage").setAttribute("aria-hidden","true");
  };
  exit.close=()=>{
    exit.open=false;exit.removeAttribute("open");
    $("stage").removeAttribute("aria-hidden");
    previous?.focus?.();
  };
  document.addEventListener("keydown",event=>{
    if(!exit.open)return;
    if(event.key==="Escape"){event.preventDefault();exit.close()}
    if(event.key==="Tab"){
      event.preventDefault();
      (document.activeElement===$("exit-cancel")&&!$("exit-confirm").disabled?$("exit-confirm"):$("exit-cancel")).focus();
    }
  });
}
function surface(){
  if(S.busy)return;
  if(activeDive(S.screen)){
    $("exit-message").textContent=S.mode==="daily"
      ?"Your submitted answers are saved. If a question is active, its timer keeps running while you’re away."
      :"This dive will be discarded. You can start a fresh dive anytime.";
    if(!$("exit-dialog").open)$("exit-dialog").showModal();
    return;
  }
  returnToSurface();
}
function returnToSurface(){
  if(S.mode==="daily"&&S.card?.status==="in_progress"&&activeDive(S.screen))storage.set("drifted-daily-left",S.card.challenge_id);
  renderIntro();notice();$("go").focus({preventScroll:true});
  if(S.daily&&remainingMilliseconds(S.dayClock.deadline,S.dayClock.server,S.dayClock.received,performance.now())===0)void refresh();
}
soundLabel();
for(const id of ["sound-intro","sound-top"])$(id).addEventListener("click",soundToggle);
document.addEventListener("pointerdown",()=>{void sound.prepare()},{passive:true});
document.addEventListener("keydown",()=>{void sound.prepare()});
$("go").addEventListener("click",startDaily); $("practice").addEventListener("click",openExplore);$("again").addEventListener("click",()=>S.mode==="archive"?startArchive(S.practice?.date):S.practice?.pool?startPractice(S.practice.theme,S.practice.pool):openExplore());
$("menu-toggle").addEventListener("click",()=>{
  if(S.busy)return;
  if(!$("menu-panel").hidden){closeMenu(true);return}
  $("menu-panel").hidden=false;$("menu-toggle").setAttribute("aria-expanded","true");$("menu-toggle").setAttribute("aria-label","Close navigation");
  $("menu-today").focus();
});
$("menu-today").addEventListener("click",()=>{closeMenu();void startDaily()});
$("explore-open").addEventListener("click",openExplore);$("explore-back").addEventListener("click",closeExplore);
$("explore-random").addEventListener("click",()=>startPractice(null,explorePool));
for(const pool of ["regional","global"])$("pool-"+pool).addEventListener("click",()=>{
  if(S.busy||pool===explorePool)return;explorePool=pool;storage.set("drifted-explore-pool",pool);
  for(const key of ["regional","global"])$("pool-"+key).setAttribute("aria-pressed",String(key===pool));
  void loadThemes();
});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("menu-panel").hidden)closeMenu(true)});
document.addEventListener("pointerdown",e=>{if(!$("menu-panel").hidden&&!$("surface-menu").contains(e.target))closeMenu()});
$("journal-open").addEventListener("click",openJournal);$("journal-from-end").addEventListener("click",openJournal);$("journal-back").addEventListener("click",closeJournal);
$("archive-open").addEventListener("click",openArchive);$("archive-from-end").addEventListener("click",openArchive);$("archive-back").addEventListener("click",closeArchive);
$("archive-more").addEventListener("click",()=>S.archiveCursor&&loadArchive(S.archiveCursor));
$("archive-date-form").addEventListener("submit",e=>{e.preventDefault();void startArchive($("archive-date").value)});
$("history-open").addEventListener("click",openHistory);$("history-from-end").addEventListener("click",openHistory);$("history-back").addEventListener("click",closeHistory);$("history-more").addEventListener("click",()=>S.historyCursor&&loadHistory(S.historyCursor));
for(const id of ["home","back","leave-dive","leave-pass"])$(id).addEventListener("click",surface);
$("exit-cancel").addEventListener("click",()=>$("exit-dialog").close());
$("exit-confirm").addEventListener("click",()=>{if(!S.busy&&$("exit-dialog").open)returnToSurface()});
$("ans").addEventListener("input",()=>clearAnswer(false));
$("f").addEventListener("submit",e=>{e.preventDefault();void submit()});$("skip").addEventListener("click",()=>submit(true));$("report").addEventListener("click",report);
$("next").addEventListener("click",nextPrompt);$("retry").addEventListener("click",()=>S.retry?.());$("copy").addEventListener("click",copy);$("share-native").addEventListener("click",share);
// On mobile, the software keyboard can shrink only the visual viewport.
const viewport=window.visualViewport;
function fitKeyboard(){
  const height=viewport?.height,layoutHeight=window.innerHeight;
  const keyboard=Number.isFinite(height)&&viewport.scale===1&&layoutHeight-height>100;
  $("stage").setAttribute("data-keyboard",keyboard?"open":"closed");
  if(keyboard)$("stage").style.setProperty("--keyboard-height",Math.round(height)+"px");
}
viewport?.addEventListener?.("resize",fitKeyboard);
viewport?.addEventListener?.("scroll",fitKeyboard,{passive:true});
fitKeyboard();
setInterval(updateClock,100);
document.addEventListener("visibilitychange",()=>{if(document.hidden){sound.stopAll();return}if(!document.hidden&&["play","reveal"].includes(S.screen)&&S.mode==="daily"&&!S.busy)void refresh();else if(!document.hidden)updateClock()});
updateJournalCount();void refresh();
