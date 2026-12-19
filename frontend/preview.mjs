import {renderTrail, renderLastReceipt, renderScoreSummary, scaled} from "./result.mjs";
import {renderDrop} from "./drop.mjs";
const $=id=>document.getElementById(id);
// Deliberately illustrative, isolated from the real rarity store.
const words={common:"Meh, da!",familiar:"Parledu!",rare:"Adipoli, chetta!",deep_cut:"Sakkath, guru!",kodi:"Oru kodi!"};
const types={10:"common",25:"familiar",50:"rare",75:"deep_cut",100:"kodi"};
const examples=["Chennai","Idukki","Petta","Veera","Kantara","Jigarthanda","Sagara Sangamam","Jersey"];
function receipt(position,points){
  if(points===0)return {position,outcome:"passed",points:0};
  const tier_id=types[points];
  return {position,outcome:"accepted",answer:{name:examples[position-1]},
    rarity:{tier_id,points:points*10,label:words[tier_id]}};
}
function cardAt(score){
  const points=score===700?[75,75,75,75,100,100,100,100]:Array(8).fill(score/8);
  const results=points.map((p,i)=>receipt(i+1,p));
  return {date:"2026-12-19",question_count:8,ranked_questions:8,
    accepted:score===0?0:8,total_points:score*10,results,completion_reason:"all_resolved",timed_out:0};
}
const game={...cardAt(400),accepted:3,total_points:850,results:[receipt(1,10),receipt(2,50),receipt(3,25)],current_question:{position:4}};
let chosen=600;
function show(screen){
  for(const id of ["landing","game","results"])$(id).hidden=id!==screen;
  $("preview-presets").hidden=screen!=="results";
  document.querySelectorAll("[data-screen]").forEach(button=>button.setAttribute("aria-pressed",String(button.dataset.screen===screen)));
  document.querySelectorAll("[data-depth]").forEach(button=>button.setAttribute("aria-pressed",String(Number(button.dataset.depth)===chosen)));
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
    renderDrop($("game-drop"),game,{replay:true});
  }else if(screen==="results"){
    $("result-date").textContent="Sat, 19 Dec 2026";
    const card=cardAt(chosen);
    renderScoreSummary(card,$);
    renderDrop($("result-drop"),card,{replay:true});
  }else{
    $("today-date").textContent="Sat, 19 Dec 2026";
    $("start-button").disabled=false;$("start-button").textContent="Play daily →";
    renderDrop($("landing-drop"),cardAt(0));
  }
}
document.querySelectorAll("[data-screen]").forEach(button=>button.addEventListener("click",()=>show(button.dataset.screen)));
document.querySelectorAll("[data-depth]").forEach(button=>button.addEventListener("click",()=>{chosen=Number(button.dataset.depth);show("results")}));
$("start-button").addEventListener("click",()=>show("game"));
$("daily-nav").addEventListener("click",()=>show("landing"));
$("help-button").addEventListener("click",()=>$("help").showModal());
$("answer-form").addEventListener("submit",e=>{e.preventDefault();show("results")});
$("pass-button").addEventListener("click",()=>show("results"));
$("replay-button").addEventListener("click",()=>renderDrop($("result-drop"),cardAt(chosen),{replay:true}));
$("share-button").addEventListener("click",()=>{
  $("share-status").hidden=false;
  $("share-status").textContent="Preview only — play the actual daily to share.";
});
$("locale").disabled=true;
show("results");
