import {createOcean} from "./ocean.mjs";

const $ = id => document.getElementById(id);
const sea = createOcean(()=>{});
const motion = matchMedia("(prefers-reduced-motion: no-preference)");
let token = localStorage.getItem("drifted-guest");
let code = sessionStorage.getItem("crew-code") || "";
let state, start, end, busy = false, timer, poll, queued;
$("nickname").value = sessionStorage.getItem("crew-name") || "";
$("pool").value = localStorage.getItem("drifted-explore-pool")==="global"?"global":"regional";
$("leave").hidden = !code;

async function request(path, body){
  const headers = {"Content-Type":"application/json"};
  if(token) headers.Authorization = "Bearer "+token;
  const res = await fetch("/api/v1/"+path, {method:body?"POST":"GET", headers,
    body:JSON.stringify(body), cache:"no-store", signal:AbortSignal.timeout(12000)});
  const data = await res.json();
  if(res.status===401){token=null;localStorage.removeItem("drifted-guest")}
  if(!res.ok){
    if(res.status===409 && !body) reset();
    throw Error(data.message || data.error?.message || "Try again.");
  }
  return data;
}
function reset(){
  sessionStorage.removeItem("crew-code");
  code="";state=null;clearInterval(timer);clearTimeout(poll);
  $("leave").hidden=true;sea.reset();sea.setScreen("intro");
  for(const id of ["setup","lobby","play","final"]) $(id).hidden=id!=="setup";
}
async function sync(action, fields={}){
  if(busy){
    if(action && busy==="poll")queued=[action,fields];
    return;
  }
  busy=action||"poll";clearTimeout(poll);
  try{
    if(!token){
      token=(await request("session",{})).token;
      localStorage.setItem("drifted-guest",token);
    }
    const data=action?await request("rooms",{action,code,...fields}):await request("rooms/"+code);
    $("error").textContent="";
    if(data.phase==="left"){reset();return}
    code=data.code;sessionStorage.setItem("crew-code",code);
    render(data);
    if(action==="skip"&&data.locked)$("locked").textContent="Skipped";
  }catch(err){$("error").textContent=err.message}
  finally{
    busy=false;
    if(queued){
      const args=queued;queued=null;
      if(code)void sync(...args);
    }else if(code)poll=setTimeout(()=>sync(),900);
  }
}
function tick(){
  const now=performance.now(), n=Math.ceil((start-now)/1000);
  $("round").hidden=n>0;
  $("countdown").hidden=n<=0;
  if(n>0 && $("countdown").textContent!==String(n)){
    $("countdown").textContent=n;
    if(motion.matches)$("countdown").animate([{opacity:0,transform:"scale(1.6)"},{opacity:1,transform:"scale(1)",offset:.3},{opacity:.3,transform:"scale(.8)"}],900);
  }
  const left=Math.max(0,end-now);
  $("bar").style.transform="scaleX("+Math.min(1,left/25000)+")";
  $("time").textContent=left?Math.ceil(left/1000)+"s":"Time’s up";
  $("submit").hidden=state.locked||left===0||n>0;
}
function render(data){
  const old=state;
  state=data;
  $("leave").hidden=false;
  for(const id of ["setup","lobby","play","final"])$(id).hidden=data.phase!==id;
  if(data.phase!=="play")clearInterval(timer);
  if(data.phase==="lobby"){
    if(old?.phase!=="lobby"){sea.reset();sea.setScreen("intro")}
    $("mode").textContent=(data.pool==="global"?"Global":"Regional")+" · Private room";
    $("pin").textContent=code;
    if(JSON.stringify(old?.players)!==JSON.stringify(data.players)){
      $("roster").replaceChildren(...data.players.map(name=>{
        const row=document.createElement("li");row.textContent=name;return row;
      }));
    }
    $("start").hidden=!data.host;
    $("start").disabled=data.players.length<2;
    $("waiting").textContent=data.players.length+"/10 divers · "+(!data.host?"Waiting for the host":data.players.length<2?"Invite a friend":"Ready to dive");
  }else if(data.phase==="play"){
    start=performance.now()+data.starts_in*1000;
    end=performance.now()+data.ends_in*1000;
    if(old?.turn!==data.turn){
      sea.setScreen("play");sea.setDepth(data.number*390,"pearl");
      $("progress").textContent="Prompt "+data.number+" / 7";
      $("question").textContent=data.prompt;
      $("answer").value="";$("correction").replaceChildren();
      $("locked").textContent="Locked in";
      clearInterval(timer);timer=setInterval(tick,50);
    }
    if(data.locked&&!old?.locked)sea.react([101,255,226],true,"pearl");
    $("locked").hidden=!data.locked;
    $("ready").textContent=data.count+" of "+data.players.length+" finished";
    if(data.retry&&data.turn===old?.turn){
      const box=$("correction");box.replaceChildren();
      for(const name of data.suggestions.filter(Boolean)){
        const b=document.createElement("button");b.type="button";b.textContent=name;
        b.onclick=()=>{$("answer").value=name;$("submit").requestSubmit()};
        box.append(b);
      }
      if(!box.children.length)box.textContent="Try another answer";
      else if(box.children.length===1)$("answer").value=box.firstChild.textContent;
      $("answer").select();
    }
    tick();
  }else if(data.phase==="final"){
    $("rematch").hidden=!data.host;$("waitHost").hidden=data.host;
    if(old?.phase==="final")return;
    const best=data.results[0].depth;
    sea.setScreen("reveal");sea.setDepth(best,"crown");
    if(best>0)sea.react([255,212,91],true,"crown");
    $("winner").textContent=data.results[1]?.depth===best?"Tied at "+best.toLocaleString()+" m":data.results[0].name+" wins";
    $("board").replaceChildren(...data.results.map(({name,points,depth},i)=>{
      const row=document.createElement("li"),bar=document.createElement("i"),score=document.createElement("b");
      row.style.animationDelay=i*.09+"s";bar.style.animationDelay=i*.09+.18+"s";
      bar.style.width=(best?depth/best*100:0)+"%";
      if(depth===best)row.className="lead";
      score.textContent=depth.toLocaleString()+" m · "+points+" pts";
      row.append(bar,name,score);return row;
    }));
  }
}
$("entry").onsubmit=e=>{
  e.preventDefault();
  const name=$("nickname").value.trim();
  sessionStorage.setItem("crew-name",name);
  if(e.submitter===$("join")||(!e.submitter&&$("code").value))
    sync("join",{name,code:$("code").value.trim().toUpperCase()});
  else sync("host",{name,pool:$("pool").value});
};
$("code").onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();$("join").click()}};
$("copy").onclick=async()=>{
  try{await navigator.clipboard.writeText(code);$("copy").textContent="Copied"}
  catch{$("error").textContent="Share this code with friends — "+code}
};
for(const action of ["start","rematch","leave"])$(action).onclick=()=>sync(action);
$("submit").onsubmit=e=>{e.preventDefault();sync("answer",{turn:state.turn,answer:$("answer").value})};
$("skip").onclick=()=>sync("skip",{turn:state.turn});
$("answer").oninput=()=>$("correction").replaceChildren();
if(code)sync();
