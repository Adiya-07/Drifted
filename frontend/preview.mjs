import {renderTrail, renderLastReceipt, renderScoreSummary, scaled} from "./result.mjs";
const $ = id => document.getElementById(id);
// Illustrative receipts only; this page never calls the game API or stores scores.
const results=[
  [1,"Chennai","common",100,"Meh, da!",150],
  [2,"Idukki","rare",500,"Adipoli, chetta!",12],
  [3,"Petta","familiar",250,"Parledu!",45],
  [4,"Veera","deep_cut",750,"Sakkath, guru!",1],
  [5,"Kantara","familiar",250,"Parledu!",40],
  [6,"Jigarthanda","rare",500,"Adipoli, chetta!",10],
  [7,"Sagara Sangamam","kodi",1000,"Oru kodi!",0],
  [8,"Jersey","rare",500,"Adipoli, chetta!",12]
].map(([position,name,tier_id,points,label,count])=>({
  position,outcome:"accepted",answer:{name},rarity:{tier_id,points,label,count,sample_size:500}
}));
const card={date:"2026-12-19",question_count:8,ranked_questions:8,accepted:8,
  total_points:results.reduce((sum,r)=>sum+r.rarity.points,0),results,completion_reason:"all_resolved",timed_out:0};
const game={...card,accepted:3,total_points:850,results:results.slice(0,3),current_question:{position:4}};
function show(screen){
  for(const id of ["landing","game","results"])$(id).hidden=id!==screen;
  document.querySelectorAll("[data-screen]").forEach(button=>button.setAttribute("aria-pressed",String(button.dataset.screen===screen)));
  if(screen==="game"){
    $("game-date").textContent="Sat, 19 Dec 2026";
    $("score").textContent=scaled(game.total_points);
    $("timer").textContent="03:42";
    $("timer-fill").style.width="74%";
    $("position").textContent="Question 4 of 8";
    $("question-category").textContent="Cinema";
    $("prompt").textContent="Name a Rajinikanth film released between 1990 and 2025.";
    $("scope").textContent="Any original language. Feature films only.";
    $("progress-summary").textContent="3 correct · 3/8 answered";
    $("coverage").textContent="8/8 questions ranked";
    renderTrail($("tiles"),game);
    renderLastReceipt($("last-result"),game.results.at(-1));
  }else if(screen==="results"){
    $("result-date").textContent="Sat, 19 Dec 2026";
    renderScoreSummary(card,$);
  }else{
    $("today-date").textContent="Sat, 19 Dec 2026";
    $("start-button").disabled=false;$("start-button").textContent="Play daily →";
  }
}
document.querySelectorAll("[data-screen]").forEach(button=>button.addEventListener("click",()=>show(button.dataset.screen)));
$("start-button").addEventListener("click",()=>show("game"));
$("daily-nav").addEventListener("click",()=>show("landing"));
$("help-button").addEventListener("click",()=>$("help").showModal());
$("answer-form").addEventListener("submit",e=>{e.preventDefault();show("results")});
$("pass-button").addEventListener("click",()=>show("results"));
$("share-button").addEventListener("click",()=>{
  $("share-status").hidden=false;
  $("share-status").textContent="Preview only — play the actual daily to share.";
});
$("locale").disabled=true;
show("game");
