import {renderLastReceipt,renderScoreSummary} from "./result.mjs";
import {renderDrop} from "./drop.mjs";
const $=id=>document.getElementById(id);
// Layout-only demo: any non-empty submission advances. The scores are illustrative,
// not estimates of real answer rarity, and this file never contacts the server.
const questions=[
  ["Name a Rajinikanth film released between 1990 and 2025.","Any original language. Feature films only."],
  ["Name a district in Tamil Nadu.","Current district names."],
  ["Name a district in Kerala.","Current district names."],
  ["Name a district in Karnataka.","Current district names."],
  ["Name a district in Andhra Pradesh.","Current district names."],
  ["Name a district in Telangana.","Current district names."],
  ["Name an Anirudh Ravichander film soundtrack.","Tamil feature films."],
  ["Name an S. S. Rajamouli film.","Feature films only."]
];
const tiers=[
  ["common",10,"Meh, da!"],["familiar",25,"Parledu!"],
  ["rare",50,"Adipoli, chetta!"],["deep_cut",75,"Sakkath, guru!"],
  ["kodi",100,"Oru kodi!"],["deep_cut",75,"Sakkath, guru!"],
  ["kodi",100,"Oru kodi!"],["rare",50,"Adipoli, chetta!"]
];
let results=[],deadline=0,running=false;
function view(screen){
  for(const id of ["landing","game","results"])$(id).hidden=id!==screen;
  $("site-header").hidden=$("site-footer").hidden=screen==="game";
}
const QUESTION_MS=25000;
function finish(){
  running=false;
  const timedOut=results.at(-1)?.outcome==="timed_out";
  const card={date:"2026-12-19",question_count:questions.length,ranked_questions:questions.length,
    accepted:results.filter(r=>r.outcome==="accepted").length,
    total_points:results.reduce((sum,r)=>sum+(r.rarity?.points||0),0),results,
    completion_reason:timedOut?"timeout":"all_resolved",timed_out:results.filter(r=>r.outcome==="timed_out").length};
  view("results");$("result-date").textContent="Layout demo";
  renderScoreSummary(card,$);
  $("result-description").textContent=card.accepted+"/"+card.question_count+" demo answers";
  $("result-coverage").textContent="Illustrative scores only — no game data recorded.";
  renderDrop($("result-drop"),card,{replay:true});
  $("replay-button").onclick=()=>renderDrop($("result-drop"),card,{replay:true});
}
function question(){
  if(results.length===questions.length){finish();return}
  view("game");
  $("position").textContent="Question "+(results.length+1)+" of "+questions.length;
  $("prompt").textContent=questions[results.length][0];
  $("scope").textContent=questions[results.length][1];
  $("answer").value="";
  renderLastReceipt($("last-result"),results.at(-1));
  $("answer").focus({preventScroll:true});
}
function tick(){
  if(!running)return;
  const now=performance.now();
  let expired=false;
  while(running&&now>=deadline&&results.length<questions.length){
    results.push({position:results.length+1,outcome:"timed_out",points:0});
    deadline+=QUESTION_MS;expired=true;
  }
  if(expired){question();if(!running)return}
  const seconds=Math.max(0,Math.ceil((deadline-now)/1000));
  $("timer").textContent=String(Math.floor(seconds/60)).padStart(2,"0")+":"+String(seconds%60).padStart(2,"0");
  $("timer").classList.toggle("urgent",seconds<=5);
}
function start(){results=[];deadline=performance.now()+QUESTION_MS;running=true;question();tick()}
function submit(skip=false){
  if(!running)return;
  if(performance.now()>=deadline){tick();return}
  const name=$("answer").value.trim();
  if(!skip&&!name)return;
  const position=results.length+1;
  if(skip)results.push({position,outcome:"passed",points:0});
  else {
    const [tier_id,points,label]=tiers[position-1];
    results.push({position,outcome:"accepted",answer:{name},rarity:{tier_id,points:points*10,label:"Demo · "+label}});
  }
  deadline=performance.now()+QUESTION_MS;question();tick();
}
$("start-button").disabled=false;$("start-button").textContent="Play demo";
$("start-button").addEventListener("click",start);
$("daily-nav").addEventListener("click",()=>{running=false;view("landing");$("today-date").textContent="Layout preview · not real scores"});
$("help-button").addEventListener("click",()=>$("help").showModal());
$("answer-form").addEventListener("submit",e=>{e.preventDefault();submit()});
$("pass-button").addEventListener("click",()=>submit(true));
$("share-button").addEventListener("click",start);
$("locale").disabled=true;
setInterval(tick,250);
start();
