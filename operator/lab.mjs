const $=id=>document.getElementById(id);
let token="",data=null,selected=null,busy=false,last=null;
const attempts=new Map();
function item(tag,text,cls){const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el}
async function api(route,body){
  const response=await fetch("/api/v1/lab/"+route,{
    method:body?"POST":"GET",headers:{Authorization:"Bearer "+token,...(body?{"Content-Type":"application/json"}:{})},
    body:body?JSON.stringify(body):undefined,cache:"no-store"
  });
  if(!response.ok)throw Error(response.status===401?"Access denied. Check your local token.":response.status===404?"Dataset Lab is disabled or not local.":"The request failed ("+response.status+").");
  return response.json();
}
function lock(value){
  busy=value;
  for(const id of ["lab-token","lab-theme","lab-search","lab-sort","lab-refresh","lab-answer","lab-source","lab-note"])$(id).disabled=value;
  for(const form of [$("lab-login"),$("lab-test"),$("lab-report")])for(const button of form.querySelectorAll("button"))button.disabled=value;
  for(const button of $("lab-questions").children)button.disabled=value;
}
async function work(task){
  if(busy)return;
  lock(true);$("lab-notice").textContent="";
  try{await task()}catch(err){$("lab-notice").textContent=err.message}finally{lock(false)}
}
function visibleQuestions(){
  const theme=$("lab-theme").value,query=$("lab-search").value.trim().toLowerCase(),sort=$("lab-sort").value;
  return data.questions.filter(q=>(!theme||q.theme===theme)&&(!query||(q.prompt+" "+q.question_id).toLowerCase().includes(query)))
    .sort((a,b)=>sort==="smallest"?a.answer_count-b.answer_count||a.prompt.localeCompare(b.prompt):
      sort==="reports"?b.pending_reports-a.pending_reports||b.historical_pending-a.historical_pending||a.prompt.localeCompare(b.prompt):a.prompt.localeCompare(b.prompt));
}
function renderList(){
  if(!data)return;
  const qs=visibleQuestions(),list=$("lab-questions");list.replaceChildren();
  $("lab-totals").textContent=qs.length+" prompts · "+qs.reduce((n,q)=>n+q.answer_count,0).toLocaleString()+" answer entries · "+qs.reduce((n,q)=>n+q.pending_reports,0)+" pending reports (current versions)";
  for(const q of qs){
    const button=item("button",q.prompt,"lab-question");button.type="button";
    button.setAttribute("aria-pressed",String(selected===q.question_id));
    button.append(item("small",q.answer_count+" answers · "+q.reviewed_alias_count+" reviewed aliases · "+q.pending_reports+" pending"+(q.historical_pending?" · "+q.historical_pending+" older":"")));
    button.addEventListener("click",()=>choose(q.question_id));list.append(button);
  }
  if(!qs.length)list.append(item("p","No matching prompts.","fine"));
}
function renderAttempts(){
  const log=attempts.get(selected)||[],counts={};for(const a of log)counts[a.status]=(counts[a.status]||0)+1;
  $("lab-session").textContent=log.length?log.length+" attempts · "+Object.entries(counts).map(([k,v])=>k.replaceAll("_"," ")+": "+v).join(" · "):"No attempts for this prompt yet.";
  $("lab-attempts").replaceChildren(...log.slice().reverse().map(a=>item("div",a.raw+" → "+a.status.replaceAll("_"," ")+(a.name?" · "+a.name:""),"lab-attempt")));
}
function choose(id,{clear=true}={}){
  if(busy&&clear)return;
  const q=data.questions.find(q=>q.question_id===id);if(!q)return;
  selected=id;$("lab-selected-title").textContent=q.prompt;$("lab-scope").textContent=q.accepted_scope;
  $("lab-meta").textContent=q.question_id+" · version "+q.version+" · "+q.answer_count+" answers · "+q.pending_reports+" pending ("+q.report_occurrences+" submissions)";
  $("lab-test").hidden=false;
  if(clear){$("lab-result").textContent="";$("lab-result").removeAttribute("data-status");$("lab-report").hidden=true;$("lab-answer").value="";$("lab-source").value="";$("lab-note").value="";last=null}
  renderAttempts();renderList();
}
async function refresh(){
  data=await api("questions");
  const theme=$("lab-theme"),previous=theme.value;theme.replaceChildren(new Option("All themes",""),...data.themes.map(t=>new Option(t.name,t.id)));theme.value=previous;
  if(selected)choose(selected,{clear:false});else renderList();
}
$("lab-login").addEventListener("submit",e=>{e.preventDefault();void work(async()=>{
  token=$("lab-token").value;await refresh();$("lab-token").value="";$("lab-login").hidden=true;$("lab-workspace").hidden=false;
})});
$("lab-refresh").addEventListener("click",()=>work(refresh));
for(const id of ["lab-theme","lab-search","lab-sort"])$(id).addEventListener("input",renderList);
$("lab-test").addEventListener("submit",e=>{e.preventDefault();void work(async()=>{
  const raw=$("lab-answer").value.trim();if(!raw||!selected)return;
  last=null;$("lab-report").hidden=true;
  const {match}=await api("check",{question_id:selected,answer:raw});
  const name=match.answer?.name??(match.candidates||[]).map(x=>x.name).join(", ");
  const log=attempts.get(selected)||[];log.push({raw,status:match.status,name});attempts.set(selected,log);
  $("lab-result").setAttribute("data-status",match.status);
  $("lab-result").textContent=match.status.replaceAll("_"," ").toUpperCase()+(name?" · "+name:"")+(match.message?" — "+match.message:"");
  if(["not_found","confirm","ambiguous"].includes(match.status)){
    last={question_id:selected,answer:raw};$("lab-report").hidden=false;$("lab-source").value="";$("lab-note").value="";
  }
  renderAttempts();
})});
$("lab-report").addEventListener("submit",e=>{e.preventDefault();void work(async()=>{
  if(!last)return;
  await api("report",{...last,source:$("lab-source").value.trim(),note:$("lab-note").value.trim()});
  last=null;$("lab-report").hidden=true;$("lab-notice").textContent="Queued for review. No answer or score was changed.";
  await refresh();
})});
