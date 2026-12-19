import {teaOutcome,TeaAnimation} from "./result.mjs";
const $=id=>document.getElementById(id);
const animation=new TeaAnimation($("tea-stage"));
const slider=$("demo-slider");
function label(){$("demo-score").textContent=slider.value}
function play(){const o=teaOutcome(Number(slider.value)*10);$("demo-status").textContent=o.title+" "+o.description;animation.play(o)}
slider.addEventListener("input",label);
document.querySelectorAll("[data-score]").forEach(button=>button.addEventListener("click",()=>{slider.value=button.dataset.score;label();play()}));
$("demo-play").addEventListener("click",play);
label();play();
