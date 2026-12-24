// Exercise the real app controller against a deliberately small DOM and mocked API.
// The separate Python API tests exercise the real server, not this fixture.
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

class Element {
  constructor(){
    this.hidden=false;this.disabled=false;this.value="";this.textContent="";this.children=[];
    this.attributes={};this.listeners={};const classes=new Set();
    this.classList={add:(...items)=>items.forEach(x=>classes.add(x)),remove:(...items)=>items.forEach(x=>classes.delete(x)),toggle:(x,on)=>on?classes.add(x):classes.delete(x),contains:x=>classes.has(x)};
    this.style={setProperty:(k,v)=>this.style[k]=v};
  }
  replaceChildren(...items){this.children=items}
  append(...items){this.children.push(...items)}
  addEventListener(name,fn){this.listeners[name]=fn}
  setAttribute(key,value){this.attributes[key]=value}
  focus(){}
  showModal(){}
}
const tick=()=>new Promise(resolve=>setImmediate(resolve));

test("game controller: start, correction, report, valid answer, skip, share",async()=>{
  const ids=[...readFileSync(new URL("../frontend/index.html",import.meta.url),"utf8").matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  const elements=new Map(ids.map(id=>[id,new Element()]));
  const $=id=>elements.get(id);
  const data=new Map();let shared="";
  const old={document:globalThis.document,localStorage:globalThis.localStorage,fetch:globalThis.fetch,setInterval:globalThis.setInterval};
  const navDescriptor=Object.getOwnPropertyDescriptor(globalThis,"navigator");
  globalThis.document={getElementById:$,createElement:()=>new Element(),createTextNode:s=>s,addEventListener(){}};
  globalThis.localStorage={getItem:k=>data.get(k)||null,setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)};
  globalThis.setInterval=()=>1;
  Object.defineProperty(globalThis,"navigator",{configurable:true,value:{clipboard:{writeText:async s=>{shared=s}}}});
  const date="2026-12-19",server_time=date+"T12:00:00Z",deadline_at=date+"T12:00:25Z";
  const challenge_id="a".repeat(64);
  const base={date,server_time,deadline_at,challenge_id,question_count:2,ranked_questions:2,timer_mode:"question",question_duration_seconds:25,duration_seconds:null,accepted:0,resolved:0,total_points:0,results:[],status:"in_progress",
    current_question:{position:1,question_id:"district-tn",prompt:"Name a district in Tamil Nadu.",accepted_scope:"Current districts."}};
  const receipt={position:1,outcome:"accepted",answer:{name:"Coimbatore"},rarity:{tier_id:"deep_cut",points:750,label:"Sakkath, guru!",count:1,sample_size:500}};
  const second={...base,deadline_at:date+"T12:00:30Z",server_time:date+"T12:00:05Z",accepted:1,resolved:1,total_points:750,results:[receipt],current_question:{position:2,question_id:"district-kl",prompt:"Name a district in Kerala.",accepted_scope:"Current districts."}};
  const completed={...second,status:"completed",resolved:2,completed_at:server_time,completion_reason:"all_resolved",timed_out:0,results:[receipt,{position:2,outcome:"passed",points:0}]};
  let attempts=0;
  const calls=[];
  globalThis.fetch=async(url,options)=>{
    assert.ok(url.startsWith("/api/v1/"));
    const path=url.slice("/api/v1".length),body=options.body?JSON.parse(options.body):undefined;
    calls.push({path,body,headers:options.headers});
    let payload;
    switch(path){
      case "/daily": payload={...base,status:"published"};break;
      case "/session": payload={token:"guest-test-token"};break;
      case "/daily/start": payload=base;break;
      case "/streak": payload={current_streak:1};break;
      case "/daily/answer":
        attempts++;
        assert.equal(body.position,1);assert.equal(body.challenge_id,challenge_id);
        assert.ok(!("points" in body));
        if(attempts===1)payload={server_time,submission_status:"unresolved",scorecard:base,match:{status:"confirm",message:"Did you mean Coimbatore?",candidates:[{name:"Coimbatore"}]}};
        else {assert.equal(body.answer,"Coimbatore");payload={server_time:second.server_time,submission_status:"accepted",scorecard:second}}
        break;
      case "/daily/report":
        assert.equal(body.answer,"Coimbatoree");payload={status:"submitted"};break;
      case "/daily/pass":
        assert.equal(body.position,2);payload={server_time,submission_status:"passed",scorecard:completed};break;
      default: throw new Error("Unexpected request "+path);
    }
    return {ok:true,json:async()=>payload};
  };
  try{
    await import("../frontend/app.mjs");
    await tick();
    assert.equal($("landing").hidden,false);assert.equal($("start-button").disabled,false);
    await $("start-button").listeners.click();await tick();
    assert.equal($("game").hidden,false);
    assert.equal($("prompt").textContent,base.current_question.prompt);
    assert.equal($("position").textContent,"Question 1 of 2");
    assert.equal($("timer").textContent,"00:25");
    assert.equal($("site-header").hidden,true);assert.equal($("site-footer").hidden,true);
    assert.equal($("game-drop"),undefined);assert.equal($("tiles"),undefined);
    assert.equal(calls.find(c=>c.path==="/daily/start").headers.Authorization,"Bearer guest-test-token");
    $("answer").value="Coimbatoree";
    $("answer-form").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("suggestions").children.length,1);assert.equal($("report-button").hidden,false);
    await $("report-button").listeners.click();assert.equal($("report-button").hidden,true);
    $("suggestions").children[0].listeners.click();
    assert.equal($("answer").value,"Coimbatore");
    $("answer-form").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("position").textContent,"Question 2 of 2");
    assert.equal($("timer").textContent,"00:25");
    assert.equal($("last-result").children.at(-1).textContent,"+75");
    assert.equal($("last-result").hidden,false);assert.ok($("last-result").classList.contains("deep_cut"));
    assert.equal($("feedback").hidden,true);
    await $("pass-button").listeners.click();await tick();
    assert.equal($("results").hidden,false);assert.equal($("game").hidden,true);
    assert.equal($("site-header").hidden,false);assert.equal($("site-footer").hidden,false);
    assert.equal($("final-score").textContent,"75");assert.equal($("score-max").textContent,"/ 200");
    assert.equal($("result-tiles").children.length,2);assert.equal($("result-drop").attributes["aria-valuenow"],"75");
    await $("share-button").listeners.click();
    assert.ok(shared.includes("75/200 points"));assert.ok(!shared.includes("Coimbatore"));
    assert.equal($("global-message").hidden,true);
  }finally{
    Object.assign(globalThis,old);
    if(navDescriptor)Object.defineProperty(globalThis,"navigator",navDescriptor);
    else delete globalThis.navigator;
  }
});

test("drop animation starts at zero, descends to earned position, and replays",async()=>{
  const oldDocument=globalThis.document;
  const oldFrame=globalThis.requestAnimationFrame;
  const oldMedia=globalThis.matchMedia;
  const frames=[];
  globalThis.document={createElement:()=>new Element()};
  globalThis.requestAnimationFrame=fn=>{frames.push(fn);return frames.length};
  globalThis.matchMedia=()=>({matches:false});
  try{
    const {renderDrop}=await import("../frontend/drop.mjs");
    const board=new Element();
    const card={total_points:6000,question_count:8,ranked_questions:8};
    renderDrop(board,card,{replay:true});
    const lane=board.children[1].children[0],fill=lane.children[0],token=lane.children[1];
    assert.equal(token.style.top,"0%");
    frames.shift()();frames.shift()();
    assert.equal(token.style.top,"75%");assert.equal(fill.style.height,"75%");
    renderDrop(board,{...card,total_points:7000});
    assert.equal(token.style.top,"87.5%");
    renderDrop(board,{...card,total_points:8000},{replay:true});
    assert.equal(token.style.top,"0%");
    frames.shift()();frames.shift()();
    assert.equal(token.style.top,"100%");
    renderDrop(board,{...card,total_points:null,ranked_questions:0});
    assert.equal(token.style.top,"0%");assert.equal(board.attributes["aria-valuetext"],"Practice, no ranked score");
  }finally{
    globalThis.document=oldDocument;
    globalThis.requestAnimationFrame=oldFrame;
    globalThis.matchMedia=oldMedia;
  }
});

test("timer expiry refreshes server state and advances to the next question",async()=>{
  const ids=[...readFileSync(new URL("../frontend/index.html",import.meta.url),"utf8").matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  const elements=new Map(ids.map(id=>[id,new Element()]));
  const $=id=>elements.get(id);
  const old={document:globalThis.document,localStorage:globalThis.localStorage,fetch:globalThis.fetch,setInterval:globalThis.setInterval};
  const timeDescriptor=Object.getOwnPropertyDescriptor(globalThis,"performance");
  let now=0,clockTick;
  globalThis.document={getElementById:$,createElement:()=>new Element(),createTextNode:s=>s,addEventListener(){}};
  globalThis.localStorage={getItem:()=>null,setItem(){},removeItem(){}};
  globalThis.setInterval=cb=>{clockTick=cb;return 1};
  Object.defineProperty(globalThis,"performance",{configurable:true,value:{now:()=>now}});
  const date="2026-12-19",server_time=date+"T12:00:00Z";
  const base={date,server_time,deadline_at:date+"T12:00:25Z",challenge_id:"b".repeat(64),timer_mode:"question",question_duration_seconds:25,question_count:2,ranked_questions:0,results:[],status:"in_progress",current_question:{position:1,prompt:"First question"}};
  const second={...base,server_time:date+"T12:00:25Z",deadline_at:date+"T12:00:50Z",resolved:1,timed_out:1,results:[{position:1,outcome:"timed_out"}],current_question:{position:2,prompt:"Second question"}};
  let reads=0;
  globalThis.fetch=async url=>{
    const path=url.slice("/api/v1".length);
    let payload;
    if(path==="/daily")payload={...base,status:"published"};
    else if(path==="/session")payload={token:"guest-test"};
    else if(path==="/daily/start")payload=base;
    else if(path.startsWith("/daily/scorecard?")){reads++;payload=second}
    else if(path==="/streak")payload={current_streak:0};
    else throw new Error("Unexpected request "+path);
    return {ok:true,json:async()=>payload};
  };
  try{
    await import("../frontend/app.mjs?timer-test");await tick();
    await $("start-button").listeners.click();await tick();
    $("answer").value="not submitted";
    now=24000;clockTick();assert.equal($("timer").textContent,"00:01");
    assert.equal(reads,0);
    now=25000;clockTick();assert.equal($("answer").disabled,true);await tick();
    assert.equal(reads,1);
    assert.equal($("position").textContent,"Question 2 of 2");
    assert.equal($("timer").textContent,"00:25");
    assert.equal($("answer").value,"");
    assert.equal($("answer").disabled,false);
    assert.equal($("last-result").children[0].textContent,"Time’s up");
    now=26000;clockTick();assert.equal($("timer").textContent,"00:24");
    assert.equal(reads,1);
  }finally{
    Object.assign(globalThis,old);
    if(timeDescriptor)Object.defineProperty(globalThis,"performance",timeDescriptor);
    else delete globalThis.performance;
  }
});
