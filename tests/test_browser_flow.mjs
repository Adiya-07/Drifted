// Real Drifted controller, mocked DOM and API. Python tests exercise the actual API.
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
class Element {
  constructor(){this.open=false;this.hidden=false;this.disabled=false;this.value="";this.textContent="";this.children=[];this.listeners={};this.style={setProperty(k,v){this[k]=v}};this.attributes={};this.parentElement={hidden:false};this.classList={toggle(){}}}
  replaceChildren(...items){this.children=items}
  append(...items){this.children.push(...items)}
  addEventListener(name,fn){this.listeners[name]=fn}
  querySelectorAll(){return this.children}
  get lastElementChild(){return this.children.at(-1)}
  getAttribute(k){return this.attributes[k]}
  removeAttribute(k){delete this.attributes[k]}
  setAttribute(k,v){this.attributes[k]=v}
  focus(){}
  showModal(){this.open=true}
  close(){this.open=false}
}
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const date="2026-12-24",challenge_id="a".repeat(64),server_time=date+"T12:00:00Z";
const base={date,server_time,deadline_at:date+"T12:00:25Z",ends_at:"2026-12-24T18:30:00Z",challenge_id,question_count:2,ranked_questions:2,timer_mode:"question",question_duration_seconds:25,accepted:0,resolved:0,total_points:0,results:[],status:"in_progress",current_question:{position:1,category:"geography",prompt:"Name a district in Tamil Nadu.",ranked:true,accepted_scope:"Current districts."}};
const receipt={position:1,prompt:base.current_question.prompt,outcome:"accepted",answer:{name:"Coimbatore"},rarity:{tier_id:"deep_cut",points:750,count:1,sample_size:500}};
const second={...base,server_time:date+"T12:00:05Z",deadline_at:date+"T12:00:30Z",accepted:1,resolved:1,total_points:750,results:[receipt],current_question:{position:2,category:"geography",prompt:"Name a district in Kerala.",ranked:true}};
const done={...second,status:"completed",current_question:null,deadline_at:null,resolved:2,results:[receipt,{position:2,prompt:second.current_question.prompt,outcome:"passed",points:0}]};


async function withApp(testName,respond,fn,{animated=false,audio=false,nativeShare=false,mobile=false,savedStorage=new Map()}={}){
  const ids=[...readFileSync(new URL("../index.html",import.meta.url),"utf8").matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  const elements=new Map(ids.map(id=>[id,new Element()]));const $=id=>elements.get(id);
  if(testName==="legacy-exit")$("exit-dialog").showModal=$("exit-dialog").close=undefined;
  const old={document:globalThis.document,window:globalThis.window,localStorage:globalThis.localStorage,fetch:globalThis.fetch,setInterval:globalThis.setInterval};
  const timeDesc=Object.getOwnPropertyDescriptor(globalThis,"performance"),navDesc=Object.getOwnPropertyDescriptor(globalThis,"navigator"),audioDesc=Object.getOwnPropertyDescriptor(globalThis,"AudioContext");
  let now=0,clockTick,shared="",nativeShared=null,frame;
  const canvasKeys=["innerWidth","innerHeight","devicePixelRatio","addEventListener","matchMedia","requestAnimationFrame"],saved=canvasKeys.map(k=>[k,Object.getOwnPropertyDescriptor(globalThis,k)]);
  const gradient={addColorStop(){}},ctx=new Proxy({},{get(obj,k){if(k==="createLinearGradient"||k==="createRadialGradient")return()=>gradient;return obj[k]??(()=>{})}});
  $("rarity-emblem").getContext=()=>ctx;
  if(animated){
    $("sea").getContext=()=>ctx;
    for(const [k,v] of Object.entries({innerWidth:1280,innerHeight:800,devicePixelRatio:1,addEventListener(){},matchMedia:()=>({matches:false}),requestAnimationFrame:f=>{frame=f}}))Object.defineProperty(globalThis,k,{configurable:true,writable:true,value:v});
  }
  globalThis.document={getElementById:$,createElement:()=>new Element(),addEventListener(){}};
  const viewportListeners={};
  const visualViewport={height:844,scale:1,addEventListener:(event,fn)=>{viewportListeners[event]=fn}};
  globalThis.window={scrollTo(){},...(mobile?{innerWidth:390,innerHeight:844,visualViewport}:{})};globalThis.localStorage={getItem:k=>savedStorage.get(k)??null,setItem:(k,v)=>savedStorage.set(k,String(v)),removeItem:k=>savedStorage.delete(k)};
  globalThis.setInterval=cb=>{clockTick=cb;return 1};
  Object.defineProperty(globalThis,"performance",{configurable:true,value:{now:()=>now}});
  Object.defineProperty(globalThis,"navigator",{configurable:true,value:{clipboard:{writeText:async s=>{shared=s}},...(nativeShare?{share:async payload=>{nativeShared=payload}}:{})}});
  const calls=[],sounds=[];
  if(audio){
    class AudioMock {
      state="running";destination={};
      decodeAudioData(){return Promise.resolve({duration:24})}
      createBuffer(channels,length,rate){const data=new Float32Array(length);return {duration:length/rate,getChannelData:()=>data,synthetic:true}}
      createGain(){return {gain:{},connect(){},disconnect(){}}}
      createBufferSource(){return {playbackRate:{value:1},connect(){},disconnect(){},start(_,offset,length){sounds.push({offset,length,synthetic:!!this.buffer.synthetic})},stop(){this.onended?.()}}}
    }
    Object.defineProperty(globalThis,"AudioContext",{configurable:true,writable:true,value:AudioMock});
  }
  globalThis.fetch=async(url,options)=>{
    if(audio&&url.endsWith("/audio/drifted-effects.mp3"))return {ok:true,arrayBuffer:async()=>new ArrayBuffer(1)};
    const path=url.slice("/api/v1".length),body=options.body?JSON.parse(options.body):undefined;
    calls.push({path,body,headers:options.headers});
    const data=path==="/practice/themes?pool=regional"&&testName!=="theme-dive"
      ?{themes:[]}:await respond(path,body);
    return {ok:true,json:async()=>data};
  };
  try{await import("../frontend/app.mjs?"+testName);await tick();await fn({$,calls,clock:ms=>{now=ms;if(animated)frame(now);clockTick()},shared:()=>shared,nativeShared:()=>nativeShared,viewportResize:(height,scale=1)=>{visualViewport.height=height;visualViewport.scale=scale;viewportListeners.resize?.()},sounds})}
  finally{
    Object.assign(globalThis,old);
    if(animated)for(const [k,d] of saved){if(d)Object.defineProperty(globalThis,k,d);else delete globalThis[k]}
    if(timeDesc)Object.defineProperty(globalThis,"performance",timeDesc);else delete globalThis.performance;
    if(navDesc)Object.defineProperty(globalThis,"navigator",navDesc);else delete globalThis.navigator;
    if(audioDesc)Object.defineProperty(globalThis,"AudioContext",audioDesc);else delete globalThis.AudioContext;
  }
}
test("daily controller: autofill a single correction, confirm by Enter, skip, share",async()=>{
  let attempts=0;
  await withApp("daily",async(path,body)=>{
    switch(path){
      case "/daily":return {...base,status:"published"};
      case "/session":return {token:"guest-test"};
      case "/daily/start":return base;
      case "/daily/answer":
        assert.equal(body.position,1);assert.ok(!("points" in body));attempts++;
        if(attempts===1)return {server_time,submission_status:"unresolved",scorecard:base,match:{status:"confirm",message:"Did you mean Coimbatore?",candidates:[{name:"Coimbatore"}]}};
        return {server_time:second.server_time,submission_status:"accepted",scorecard:second};
      case "/daily/report":assert.equal(body.answer,"Coimbatoree");return {status:"submitted"};
      case "/daily/pass":assert.equal(body.position,2);return {server_time,submission_status:"passed",scorecard:done};
      default:throw Error(path);
    }
  },async({$,calls,shared})=>{
    assert.equal($("go").disabled,false);assert.equal($("top").hidden,true);await $("go").listeners.click();await tick();
    assert.equal($("s-play").hidden,false);assert.equal($("pcount").textContent,"Prompt 1 of 2");assert.equal($("secs").textContent,"25s");
    assert.equal($("prompt-track").children.length,2);assert.equal($("prompt-track").children[0].className,"current");
    $("ans").value="Coimbatoree";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("suggestions").children.length,1);assert.equal($("suggestions").children[0].textContent,"Coimbatore");assert.equal($("report").hidden,false);
    assert.equal($("ans").value,"Coimbatore");assert.equal($("sub").textContent,"Confirm");
    assert.equal($("correction-panel").hidden,false);
    assert.equal($("correction-from").textContent,"“Coimbatoree” →");
    assert.equal($("suggestions").children[0].textContent,"Coimbatore");
    assert.match($("hint").textContent,/Press Enter/);
    assert.equal(calls.filter(c=>c.path==="/daily/answer").length,1);
    await $("report").listeners.click();assert.equal($("report").hidden,true);
    $("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal(calls.filter(c=>c.path==="/daily/answer").at(-1).body.answer,"Coimbatore");
    assert.equal($("sub").textContent,"Drop it");
    assert.equal($("pcount").textContent,"Prompt 2 of 2");assert.equal($("secs").textContent,"25s");
    assert.match($("legacy-feedback").textContent,/Rare.*75 points/);assert.equal($("ans").disabled,false);
    assert.equal($("prompt-track").children[0].className,"ranked");assert.equal($("prompt-track").children[0].style["--slot"],"var(--t4)");
    assert.equal($("prompt-track").children[1].attributes["aria-current"],"step");assert.equal($("depth").textContent,"750 m");assert.equal($("score").textContent,"75");
    await $("skip").listeners.click();await tick();
    assert.equal($("s-end").hidden,false);assert.equal($("rows").children.length,2);
    assert.equal($("result-track").children[1].className,"passed");assert.equal($("stage").attributes["data-screen"],"end");
    await $("copy").listeners.click();assert.match(shared(),/75\/200 points/);assert.ok(!shared().includes("Coimbatore"));
    assert.equal(calls.find(c=>c.path==="/daily/start").headers.Authorization,"Bearer guest-test");
  });
});
test("expiry advances on server without resetting or blocking the next prompt",async()=>{
  let reads=0;const expired={...second,total_points:0,accepted:0,server_time:date+"T12:00:25Z",deadline_at:date+"T12:00:50Z",results:[{position:1,prompt:base.current_question.prompt,outcome:"timed_out"}]};
  await withApp("timer",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/daily/start")return base;
    if(path.startsWith("/daily/scorecard")){reads++;return expired}
    throw Error(path);
  },async({$,clock})=>{
    await $("go").listeners.click();$("ans").value="not submitted";
    clock(24000);assert.equal($("secs").textContent,"1s");
    clock(25000);assert.equal($("ans").disabled,true);await tick();
    assert.equal(reads,1);assert.equal($("pcount").textContent,"Prompt 2 of 2");assert.equal($("secs").textContent,"25s");
    assert.match($("legacy-feedback").textContent,/Time’s up/);
    assert.equal($("ans").value,"");assert.equal($("ans").disabled,false);
    assert.equal($("prompt-track").children[0].className,"timed_out");
    clock(26000);assert.equal($("secs").textContent,"24s");assert.equal(reads,1);
  });
});
test("practice uses verified rewards and shows reveal before the next prompt",async()=>{
  await withApp("practice",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"spare",prompt:"Practice question",category:"cinema"},{question_id:"spare2",prompt:"Another question"}]};
    if(path==="/practice/check"){assert.equal(body.question_id,"spare");return {match:{status:"accepted",answer:{name:"Correct"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"deep_cut",points:750,policy_id:"editorial-recognition-v1"},game_points:75,points_basis:"estimate"}}
    throw Error(path);
  },async({$,calls,clock})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();assert.equal($("pprac").textContent,"Explore · Regional");
    $("ans").value="Correct";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("s-reveal").hidden,false);assert.equal($("s-play").hidden,true);
    assert.equal($("depth").textContent,"750 m");assert.equal($("score").textContent,"75");assert.match($("rpts").textContent,/75 points.*750 m/);
    assert.equal($("stamp").textContent,"Rare");assert.equal($("reveal").attributes["data-impact"],"rare");
    assert.equal($("reveal").attributes["data-emblem"],"bloom");assert.equal($("rarity-emblem").hidden,false);
    assert.equal($("progress-hud").hidden,false);assert.equal($("prompt-track").children[0].className,"ranked");
    assert.equal($("stamp").style.color,"var(--t4)");assert.equal($("dive-word").textContent,"Correct");assert.equal($("dive-progress").style["--answer-ink"],"var(--t4)");
    clock(120000);assert.equal($("s-reveal").hidden,false);
    await $("next").listeners.click();assert.equal($("pcount").textContent,"Prompt 2 of 2");assert.equal($("secs").textContent,"25s");
    await $("skip").listeners.click();assert.equal($("s-reveal").hidden,false);assert.equal($("depth").textContent,"750 m");assert.equal($("rarity-emblem").hidden,true);assert.equal($("prompt-track").children[1].className,"passed");
    await $("next").listeners.click();assert.equal($("s-end").hidden,false);assert.equal($("e-head").textContent,"750 m");assert.equal($("e-score").textContent,"75 / 200");assert.equal($("e-best").textContent,"Rare");assert.equal($("e-correct").textContent,"1 / 2");
    assert.ok(!calls.some(c=>c.path==="/daily/start"||c.path==="/daily/answer"));
  });
});
test("new daily reveal holds the next question until Continue and matches score with depth",async()=>{
  const initial={...base,reveal_mode:true,phase:"question",ranked_questions:0,total_points:null,game_score:0,starter_answers:0,current_question:{...base.current_question,ranked:false}};
  const answer={...receipt,gem:{name:"Nilgiris",note:"A mountain district."},rarity:{tier_id:"unranked",points:null},game_points:10,points_basis:"starter"};
  const after={...initial,phase:"reveal",next_position:2,deadline_at:null,current_question:null,accepted:1,resolved:1,game_score:10,starter_answers:1,results:[answer]};
  const active={...after,phase:"question",current_question:{...second.current_question,ranked:false},server_time:date+"T12:02:00Z",deadline_at:date+"T12:02:25Z"};
  const complete={...after,status:"completed",phase:"complete",results:[answer,{...done.results[1],game_points:0,points_basis:"none"}]};
  await withApp("modern",async(path,body)=>{
    if(path==="/daily")return {...initial,status:"published"};
    if(path==="/session")return {token:"guest-test"};
    if(path==="/daily/start")return initial;
    if(path==="/daily/answer")return {server_time,submission_status:"accepted",scorecard:after};
    if(path==="/daily/next"){assert.equal(body.position,2);return active}
    if(path==="/daily/pass")return {server_time,submission_status:"passed",scorecard:complete};
    throw Error(path);
  },async({$,shared,calls,clock})=>{
    await $("go").listeners.click();assert.equal($("depth").textContent,"0 m");
    $("ans").value="Coimbatore";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("s-reveal").hidden,false);assert.equal($("depth").textContent,"100 m");assert.equal($("score").textContent,"10");
    assert.equal($("s-play").hidden,true);assert.equal($("stamp").textContent,"Starter");assert.match($("rdeep").textContent,/unmeasured/);
    assert.equal($("round-gem").hidden,false);
    assert.match($("gem-answer").textContent,/Nilgiris/);
    assert.equal($("gem-note").textContent,"A mountain district.");
    clock(120000);assert.ok(!calls.some(c=>c.path==="/daily/next"));
    await $("next").listeners.click();assert.equal($("pcount").textContent,"Prompt 2 of 2");assert.equal($("secs").textContent,"25s");
    await $("skip").listeners.click();assert.equal($("s-reveal").hidden,false);assert.equal($("depth").textContent,"100 m");
    await $("next").listeners.click();await $("copy").listeners.click();assert.match(shared(),/100 m · 10\/200 points/);assert.match(shared(),/starter answers/);
    assert.equal($("round-gem").hidden,true);
    assert.doesNotMatch(shared(),/Nilgiris|mountain district/);
  });
});


test("animated accepted word sinks and sways in its tier color before revealing",async()=>{
  await withApp("wobble",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"q1",prompt:"Name a title."}]};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"Jailer"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"common",points:100,policy_id:"editorial-recognition-v1"},game_points:10,points_basis:"estimate"};
    throw Error(path);
  },async({$,clock})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();$("ans").value="Jailer";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("dive-word").textContent,"Jailer");
    assert.equal($("dive-progress").hidden,false);assert.equal($("reveal").hidden,true);assert.equal($("next").hidden,true);
    assert.equal($("dive-progress").style["--answer-ink"],"var(--t1)");assert.equal($("stage").attributes["data-pressure"],"none");
    assert.equal($("progress-hud").hidden,false);assert.equal($("prompt-track").children[0].className,"current");
    assert.equal($("score").textContent,"0");assert.equal($("stage").attributes["data-descent"],"moving");
    const heights=[],swings=[];
    for(let ms=225;ms<1800;ms+=225){
      clock(ms);heights.push(parseFloat($("dive-progress").style["--word-y"]));swings.push(parseFloat($("dive-progress").style["--word-x"]));assert.equal($("reveal").hidden,true);
    }
    assert.ok(heights.at(-1)>heights[0]+40);assert.ok(swings.some(x=>x< -2)&&swings.some(x=>x>2));
    clock(1800);
    assert.equal($("dive-progress").hidden,true);assert.equal($("reveal").hidden,false);
    assert.equal($("stamp").textContent,"Obvious");assert.equal($("stamp").style.color,"var(--t1)");
    assert.equal($("progress-hud").hidden,false);assert.equal($("prompt-track").children[0].className,"ranked");
    assert.equal($("reveal").attributes["data-emblem"],"pearl");assert.equal($("stage").attributes["data-descent"],"settled");
    assert.equal($("depth").textContent,"100 m");assert.equal($("score").textContent,"10");
    assert.equal($("rdeep").textContent,"Estimated rarity");
  },{animated:true});
});


test("practice typo is filled without a click, stays editable, and does not reset the timer",async()=>{
  let attempts=0;
  await withApp("practice-correction",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"casual-fruits",prompt:"Name a fruit."}]};
    if(path==="/practice/check"){
      attempts++;
      if(attempts===1)return {match:{status:"confirm",candidates:[{name:"Mango"}]}};
      assert.equal(body.answer,"Mango");
      return {match:{status:"accepted",answer:{name:"Mango"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"common",points:100,policy_id:"editorial-recognition-v1"},game_points:10,points_basis:"estimate"};
    }
    throw Error(path);
  },async({$,calls,clock})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();clock(12000);
    $("ans").value="mngo";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("ans").value,"Mango");
    assert.equal($("sub").textContent,"Confirm");
    assert.equal($("s-play").hidden,false);
    assert.equal($("secs").textContent,"13s");
    assert.equal(calls.filter(c=>c.path==="/practice/check").length,1);
    $("ans").value="Mango";$("ans").listeners.input();
    assert.equal($("sub").textContent,"Drop it");assert.equal($("hint").textContent,"");assert.equal($("correction-panel").hidden,true);
    clock(13000);assert.equal($("secs").textContent,"12s");
    $("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("s-reveal").hidden,false);
    assert.equal($("score").textContent,"10");
  });
});

test("ambiguous alternatives never silently replace the submitted text",async()=>{
  let attempts=0;
  await withApp("ambiguous-correction",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"q",prompt:"Name an answer."}]};
    if(path==="/practice/check"){
      attempts++;
      if(attempts===1)return {match:{status:"confirm",message:"Choose the answer you meant.",candidates:[{name:"Honey"},{name:"Pony"}]}};
      assert.equal(body.answer,"Honey");
      return {match:{status:"accepted",answer:{name:"Honey"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"common",points:100,policy_id:"editorial-recognition-v1"},game_points:10,points_basis:"estimate"};
    }
    throw Error(path);
  },async({$,calls})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();$("ans").value="hony";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("ans").value,"hony");assert.equal($("suggestions").children.length,2);
    $("suggestions").children[0].listeners.click();
    assert.equal($("ans").value,"Honey");assert.equal($("sub").textContent,"Confirm");
    assert.equal(calls.filter(c=>c.path==="/practice/check").length,1);
    $("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("s-reveal").hidden,false);
  });
});


test("single visible spelling correction is an explicit clickable submission",async()=>{
  let attempts=0;
  await withApp("click-correction",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"fruit",prompt:"Name a fruit."}]};
    if(path==="/practice/check"){
      attempts++;
      if(attempts===1)return {match:{status:"confirm",candidates:[{name:"Mango"}],message:"Confirm the suggested spelling."}};
      assert.equal(body.answer,"Mango");
      return {match:{status:"accepted",answer:{name:"Mango"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"common",points:100,policy_id:"editorial-recognition-v2"},game_points:10,points_basis:"estimate"};
    }
    throw Error(path);
  },async({$,calls})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();
    $("ans").value="mngo";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal(attempts,1);assert.equal($("suggestions").children[0].textContent,"Mango");
    assert.equal($("correction-from").textContent,"“mngo” →");
    assert.equal($("correction-panel").hidden,false);
    $("suggestions").children[0].listeners.click();await tick();
    assert.equal(attempts,2);assert.equal($("stamp").textContent,"Obvious");
  });
});


test("correction notice is separate from and above the answer dock",()=>{
  const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");
  assert.ok(html.indexOf('id="hint"')<html.indexOf('id="ansrow"'));
  assert.ok(html.indexOf('id="correction-panel"')<html.indexOf('id="suggestions"'));
  assert.ok(html.indexOf('id="hint"')<html.indexOf('class="answer-dock"'));
  assert.ok(html.indexOf('id="suggestions"')<html.indexOf('class="answer-dock"'));
});

test("Trench reveal has a distinct emblem, completes without waiting on celebration, and preserves progress",async()=>{
  await withApp("trench-reveal",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"q",prompt:"Name an answer."},{question_id:"q2",prompt:"Next question"}]};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"A valid answer"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"kodi",points:1000,policy_id:"editorial-recognition-v2"},game_points:100,points_basis:"estimate"};
    throw Error(path);
  },async({$,clock})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();$("ans").value="A valid answer";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("progress-hud").hidden,false);assert.equal($("pcount").textContent,"Prompt 1 of 2");
    assert.equal($("prompt-track").children[0].className,"current");assert.equal($("score").textContent,"0");assert.equal($("stage").attributes["data-pressure"],"none");
    clock(3500);assert.equal($("next").hidden,true);
    clock(4700);assert.equal($("next").hidden,false);assert.equal($("next").disabled,false);
    assert.equal($("reveal").attributes["data-impact"],"trench");assert.equal($("reveal").attributes["data-emblem"],"crown");
    assert.equal($("rarity-emblem").hidden,false);assert.equal($("score").textContent,"100");assert.equal($("depth").textContent,"1,000 m");
    assert.equal($("prompt-track").children[0].style["--slot"],"var(--t5)");
    await $("next").listeners.click();assert.equal($("pcount").textContent,"Prompt 2 of 2");assert.equal($("secs").textContent,"25s");
  },{animated:true});
});

test("progress lives in the persistent header; reveal has no dedicated reward-card surface",()=>{
  const html=readFileSync(new URL("../index.html",import.meta.url),"utf8");
  const css=readFileSync(new URL("../frontend/style.css",import.meta.url),"utf8");
  assert.ok(html.indexOf('id="prompt-track"')<html.indexOf('</header>'));
  assert.ok(html.includes('id="rarity-emblem"'));assert.ok(!html.includes('reward-mark'));
  const revealRules=[...css.matchAll(/[^{}]*\.reveal-result[^{}]*\{([^{}]*)\}/g)].map(m=>m[1]).join("\n");
  assert.doesNotMatch(revealRules,/(?:^|;)\s*(?:background(?:-color)?|border(?:-radius)?|box-shadow)\s*:/);
});

test("journal opens at the surface, shows unlocked finds only after reveal, and returns to results",async()=>{
  await withApp("journal",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"q1",prompt:"Name a fruit."}]};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"Correct"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"kodi",points:1000,policy_id:"editorial-recognition-v2"},game_points:100,points_basis:"estimate"};
    throw Error(path);
  },async({$,calls,clock})=>{
    $("journal-open").listeners.click();
    assert.equal($("s-journal").hidden,false);assert.equal($("s-intro").hidden,true);
    assert.equal($("journal-total").textContent,"0 / 12");assert.equal($("journal-groups").children.length,3);
    assert.equal($("journal-groups").children[0].children[1].children[0].className,"specimen locked");
    $("journal-back").listeners.click();assert.equal($("s-intro").hidden,false);
    await $("practice").listeners.click();await $("explore-random").listeners.click();$("ans").value="Correct";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("encounter-notice").hidden,true);assert.equal($("journal-count").textContent,"0 / 12");
    clock(4700);assert.equal($("encounter-notice").hidden,false);assert.match($("encounter-text").textContent,/Siphonophore/);
    assert.equal($("score").textContent,"100");assert.equal($("journal-count").textContent,"6 / 12");
    await $("next").listeners.click();assert.equal($("s-end").hidden,false);
    assert.equal($("dive-discovery-list").children.length,6);
    $("journal-from-end").listeners.click();assert.equal($("s-journal").hidden,false);
    assert.equal($("journal-progress").attributes["aria-valuenow"],"6");
    assert.equal($("journal-groups").children[0].children[1].children[0].className,"specimen unlocked");
    $("journal-back").listeners.click();assert.equal($("s-end").hidden,false);assert.equal($("sharetxt").textContent.includes("100/100 points"),true);
    assert.ok(!calls.some(c=>c.path==="/daily/answer"||c.path==="/daily/start"));
    // A second identical dive cannot award the same creature again.
    await $("again").listeners.click();$("ans").value="Correct";$("f").listeners.submit({preventDefault(){}});await tick();
    clock(9400);assert.equal($("encounter-notice").hidden,true);
    await $("next").listeners.click();assert.equal($("dive-discovery-list").children.length,0);assert.match($("discovery-summary").textContent,/No new species/);
  },{animated:true});
});

test("practice permits reporting missing answers without advancing or restarting the clock",async()=>{
  await withApp("practice-report",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"spare",prompt:"Name a fruit.",category:"food"}]};
    if(path==="/practice/check")return {match:{status:"not_found",message:"Not found"}};
    if(path==="/practice/report"){assert.deepEqual(body,{question_id:"spare",answer:"Missing fruit"});return {status:"submitted"}}
    throw Error(path);
  },async({$,calls,clock})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();clock(6000);
    $("ans").value="Missing fruit";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("report").hidden,false);assert.match($("hint").textContent,/report it/);
    await $("report").listeners.click();await tick();
    clock(7000);
    assert.equal($("secs").textContent,"18s");
    assert.equal($("report").hidden,true);assert.equal($("pcount").textContent,"Prompt 1 of 1");
    assert.equal($("score").textContent,"0");
    assert.match($("hint").textContent,/review this answer/);
    assert.equal(calls.filter(c=>c.path==="/practice/report").length,1);
    assert.equal(calls.filter(c=>c.path==="/daily/report").length,0);
  });
});

test("new guest can open and close an empty dive log without creating a session",async()=>{
  await withApp("empty-history",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    throw Error(path);
  },async({$,calls})=>{
    await $("history-open").listeners.click();
    assert.equal($("s-history").hidden,false);assert.equal($("top").hidden,true);
    assert.equal($("history-completed").textContent,"0");
    assert.equal($("history-deepest").textContent,"—");
    assert.match($("history-status").textContent,/Complete a daily dive/);
    assert.equal($("history-more").hidden,true);
    assert.ok(!calls.some(c=>c.path==="/session"||c.path==="/history"));
    $("history-back").listeners.click();assert.equal($("s-intro").hidden,false);
  });
});

test("dive log uses authenticated history, pages older dives, and returns to the saved result",async()=>{
  const stats={deepest_depth_m:1000,deepest_date:"2026-12-24",current_streak:2,best_streak:2,
    trench_answers:1,measured_trench_answers:0,provisional_trench_answers:1,completed_rounds:2,accepted_answers:1};
  const entries=[{date:"2026-12-24",score:100,depth_m:1000,score_kind:"game",question_count:2,accepted:1,slots:[{outcome:"accepted",tier:"kodi",basis:"estimate"},{outcome:"passed",tier:null,basis:"none"}]},
    {date:"2026-12-23",score:null,depth_m:null,score_kind:"legacy_unranked",question_count:1,accepted:0,slots:[{outcome:"timed_out",tier:null,basis:"none"}]}];
  await withApp("history",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"history-guest"};
    if(path==="/daily/start")return done;
    if(path==="/history")return {date,stats,dives:[entries[0]],next_before:"2026-12-24"};
    if(path==="/history?before=2026-12-24")return {date,stats,dives:[entries[1]],next_before:null};
    if(path==="/history/explore?date=2026-12-23")return {questions:[{prompt:"Name a fruit",your_answer:null,examples:[{name:"Mango",tier:"common",basis:"estimate"}]}]};
    throw Error(path);
  },async({$,calls})=>{
    await $("go").listeners.click();
    assert.equal($("s-end").hidden,false);
    const originalResult=$("e-sub").textContent;
    await $("history-from-end").listeners.click();
    assert.equal($("s-history").hidden,false);
    assert.equal($("history-deepest").textContent,"1,000 m");
    assert.equal($("history-streak").textContent,"2 days");
    assert.match($("history-trench-basis").textContent,/0 measured · 1 provisional/);
    assert.equal($("history-list").children.length,1);
    const row=$("history-list").children[0],slot=row.children[2].children[0];
    assert.equal(slot.style["--slot"],"var(--t5)");
    assert.match(slot.attributes["aria-label"],/Trench.*estimated/);
    assert.equal(row.children[1].children[0].style.width,"10%");
    assert.match(row.children[3].textContent,/after midnight/);
    assert.equal($("history-more").hidden,false);
    await $("history-more").listeners.click();assert.equal($("history-list").children.length,2);
    assert.equal($("history-more").hidden,true);
    assert.equal($("history-list").children[1].children[0].children[1].children[0].textContent,"Unranked");
    const oldRow=$("history-list").children[1];
    await oldRow.children[3].listeners.click();
    assert.equal(oldRow.children[4].hidden,false);
    assert.equal(oldRow.children[4].children[0].children[2].children[0].children[0].textContent,"Mango");
    assert.ok(calls.filter(c=>c.path.startsWith("/history")).every(c=>c.headers.Authorization==="Bearer history-guest"));
    $("history-back").listeners.click();assert.equal($("s-end").hidden,false);
    assert.equal($("e-sub").textContent,originalResult);
    assert.equal(calls.filter(c=>c.path==="/daily/start").length,1);
  });
});


test("sound events follow correction, warning, accepted descent, settled reward, and mute",async()=>{
  let tries=0;
  await withApp("sound-timing",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"s1",prompt:"Name a title."},{question_id:"s2",prompt:"Name a city."}]};
    if(path==="/practice/check"&&++tries===1)return {match:{status:"not_found",message:"Not in this answer bank yet."}};
    if(path==="/practice/check"&&tries===2)return {match:{status:"confirm",candidates:[{name:"Jailer"}]}};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"Jailer"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"deep_cut",points:750,policy_id:"editorial-recognition-v2"},game_points:75,points_basis:"estimate"};
    throw Error(path);
  },async({$,clock,sounds})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();await tick();
    assert.ok(sounds.some(c=>c.synthetic&&c.length<.18));
    $("ans").value="not a title";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.ok(sounds.some(c=>c.synthetic&&c.length>.19));
    assert.ok(!sounds.some(c=>!c.synthetic&&c.offset===4));
    $("ans").value="Jalr";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("ans").value,"Jailer");assert.ok(sounds.some(c=>c.synthetic&&Math.abs(c.length-.115)<.0001));assert.ok(!sounds.some(c=>!c.synthetic&&c.offset===2));
    clock(20200);clock(20300);assert.equal(sounds.filter(c=>c.offset===22).length,1);
    $("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("reveal").hidden,true);assert.equal($("stage").attributes["data-pressure"],"rare");assert.equal($("stage").attributes["data-trench-gather"],"none");assert.equal(sounds.at(-1).offset,6);
    clock(22500);assert.equal($("reveal").hidden,true);assert.equal($("stage").attributes["data-pressure"],"rare");assert.ok(!sounds.some(c=>c.offset===16));
    clock(24500);assert.equal($("reveal").hidden,false);assert.equal($("stage").attributes["data-pressure"],"none");assert.equal(sounds.at(-1).offset,16);
    assert.equal($("score").textContent,"75");
    $("sound-top").listeners.click();assert.equal($("sound-top").attributes["aria-pressed"],"false");
    const before=sounds.length;await $("next").listeners.click();assert.equal(sounds.length,before);
    assert.equal($("pcount").textContent,"Prompt 2 of 2");
  },{animated:true,audio:true});
});

test("Trench arrival starts the canyon celebration and reward audio without blocking the next prompt",async()=>{
  await withApp("trench-canyon-arrival",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"s1",prompt:"Name a fruit."},{question_id:"s2",prompt:"Name an instrument."}]};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"Wood apple"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"kodi",points:1000,policy_id:"editorial-recognition-v2"},game_points:100,points_basis:"estimate"};
    throw Error(path);
  },async({$,clock,sounds})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();$("ans").value="Wood apple";
    $("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("stage").attributes["data-celebration"],"none");
    assert.equal($("stage").attributes["data-pressure"],"none");
    assert.equal($("stage").attributes["data-trench-gather"],"approach");
    assert.equal($("reveal").hidden,true);
    assert.equal($("next").hidden,true);
    clock(2000);assert.ok(!sounds.some(c=>c.offset===19));assert.equal($("score").textContent,"0");
    clock(4700);
    assert.equal($("stage").attributes["data-celebration"],"crown");
    assert.equal($("stage").attributes["data-trench-gather"],"none");
    assert.equal($("stamp").textContent,"Trench");assert.equal($("score").textContent,"100");
    assert.equal($("depth").textContent,"1,000 m");
    assert.equal(sounds.filter(c=>c.offset===19).length,1);
    assert.equal($("next").disabled,false);
    await $("next").listeners.click();assert.equal($("pcount").textContent,"Prompt 2 of 2");
    clock(8000);assert.equal(sounds.filter(c=>c.offset===19).length,1);
  },{animated:true,audio:true});
});

test("free archive date picker, published replay, correction, result and repeat stay outside daily routes",async()=>{
  const past="2026-12-23",old="2026-12-22",challenge="b".repeat(64);
  let checks=0;
  await withApp("free-archive",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/archive")return {dates:[{date:past,source:"published"}],earliest_date:"2026-12-01",latest_date:past,next_before:past};
    if(path==="/archive?before="+past)return {dates:[{date:old,source:"planned"}],earliest_date:"2026-12-01",latest_date:past,next_before:null};
    if(path==="/archive/start"){assert.equal(body.date,past);return {date:past,source:"published",challenge_id:challenge,question_duration_seconds:25,questions:[{question_id:"archive-fruit",prompt:"Name a fruit.",category:"food",position:1},{question_id:"archive-pet",prompt:"Name a pet.",category:"nature",position:2}]}}
    if(path==="/archive/check"){
      assert.equal(body.date,past);assert.equal(body.challenge_id,challenge);assert.equal(body.position,1);
      if(++checks===1)return {match:{status:"confirm",candidates:[{name:"Mango"}]}};
      return {match:{status:"accepted",answer:{name:"Mango"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"common",points:100,policy_id:"editorial-recognition-v2"},game_points:10,points_basis:"estimate"};
    }
    throw Error(path);
  },async({$,calls,clock})=>{
    await $("archive-open").listeners.click();
    assert.equal($("s-archive").hidden,false);assert.equal($("archive-date").value,past);
    assert.equal($("archive-date").attributes.max,past);assert.equal($("archive-list").children.length,1);
    await $("archive-more").listeners.click();assert.equal($("archive-list").children.length,2);assert.equal($("archive-more").hidden,true);
    $("archive-date-form").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("s-play").hidden,false);assert.equal($("score-label").textContent,"Archive score");assert.equal($("secs").textContent,"25s");
    assert.match($("pprac").textContent,/Archive/);
    $("ans").value="mngo";$("f").listeners.submit({preventDefault(){}});await tick();assert.equal($("ans").value,"Mango");
    $("f").listeners.submit({preventDefault(){}});await tick();assert.equal($("score").textContent,"10");
    await $("next").listeners.click();assert.equal($("q").textContent,"Name a pet.");assert.equal($("secs").textContent,"25s");
    clock(25100);assert.equal($("stamp").textContent,"Time’s up");
    await $("next").listeners.click();
    assert.equal($("s-end").hidden,false);assert.match($("e-kick").textContent,/Archive.*Original daily/);
    assert.match($("sharetxt").textContent,/Archive replay · not a daily score/);assert.equal($("again").textContent,"Replay this date");
    await $("again").listeners.click();assert.equal($("s-play").hidden,false);assert.equal($("score").textContent,"0");
    assert.ok(calls.every(c=>!c.path.startsWith("/daily/")&&!c.path.startsWith("/practice/")));
  });
});

test("results hero displays actual points and best rarity; native share contains no answer spoilers",async()=>{
  await withApp("results-share",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"fruit",prompt:"Name a fruit."}]};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"Wood apple"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"kodi",points:1000,policy_id:"editorial-recognition-v2"},game_points:100,points_basis:"estimate"};
    throw Error(path);
  },async({$,nativeShared,shared})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();$("ans").value="Wood apple";
    $("f").listeners.submit({preventDefault(){}});await tick();
    await $("next").listeners.click();
    assert.equal($("e-head").textContent,"1,000 m");
    assert.equal($("e-zone").textContent,"Midnight zone");
    assert.equal($("e-score").textContent,"100 / 100");
    assert.equal($("e-best").textContent,"Trench");
    assert.equal($("rarity-breakdown").children[0].textContent,"Trench ×1");
    assert.equal($("share-native").hidden,false);
    await $("share-native").listeners.click();
    assert.match(nativeShared().text,/🟨/);assert.match(nativeShared().text,/Trench ×1/);
    assert.doesNotMatch(nativeShared().text,/Wood apple|Name a fruit/);
    assert.match(nativeShared().text,/Explore · Regional/);
    await $("copy").listeners.click();assert.equal(shared(),nativeShared().text);
    const full=shared();
    $("short-share").onclick();
    await $("share-native").listeners.click();
    assert.equal(nativeShared().text,$("sharetxt").textContent);
    assert.match(nativeShared().text,/1\/1 correct/);
    assert.doesNotMatch(nativeShared().text,/Wood apple|Name a fruit|Trench ×1/);
    assert.match(nativeShared().text,/100\/100 points/);
    assert.ok(nativeShared().text.length<full.length);
    $("short-share").onclick();
    assert.equal($("sharetxt").textContent,full);
    navigator.clipboard=undefined;
    await $("copy").listeners.click();
    assert.match($("copymsg").textContent,/Press and hold/);
  },{nativeShare:true});
});

test("all five animations settle exactly once and the next prompt receives its full local timer",async()=>{
  const tiers=[["common",10,1800],["familiar",25,2250],["rare",50,2800],["deep_cut",75,3750],["kodi",100,4650]];
  let i=0;
  await withApp("all-five-dive",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:tiers.map((_,j)=>({question_id:"q"+j,prompt:"Name an answer."}))};
    if(path==="/practice/check"){
      const [tier,points]=tiers[i++];
      return {match:{status:"accepted",answer:{name:"Answer "+i}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:tier,points:points*10,policy_id:"editorial-recognition-v2"},game_points:points,points_basis:"estimate"};
    }
    throw Error(path);
  },async({$,clock,calls})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();let now=0,total=0;
    for(const [tier,points,ms] of tiers){
      assert.equal($("secs").textContent,"25s");
      $("ans").value="Answer";$("f").listeners.submit({preventDefault(){}});await tick();
      clock(now+ms-100);assert.equal($("next").hidden,true);
      assert.equal($("score").textContent,String(total));
      assert.equal($("stage").attributes["data-trench-gather"],tier==="kodi"?"approach":"none");
      now+=ms;total+=points;clock(now);
      assert.equal($("score").textContent,String(total));assert.equal($("next").disabled,false);
      await $("next").listeners.click();
    }
    assert.equal($("e-head").textContent,"2,600 m");assert.equal($("e-score").textContent,"260 / 500");
    assert.equal($("e-best").textContent,"Trench");assert.equal($("rarity-breakdown").children.length,5);
    assert.equal(calls.filter(c=>c.path==="/practice/check").length,5);
  },{animated:true});
});
test("keyboard viewport changes keep correction visible and never reset the timer",async()=>{
  await withApp("mobile-keyboard",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"fruit",prompt:"Name a fruit."}]};
    if(path==="/practice/check")return {match:{status:"confirm",candidates:[{name:"Apple"}]}};
    throw Error(path);
  },async({$,viewportResize,clock})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();clock(5000);
    viewportResize(365);assert.equal($("stage").attributes["data-keyboard"],"open");assert.equal($("stage").style["--keyboard-height"],"365px");
    $("stage").scrollHeight=460;
    $("correction-panel").scrollTop=75;
    $("ans").value="aple";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("stage").scrollTop,460);
    assert.equal($("correction-panel").scrollTop,0);
    assert.equal($("correction-panel").hidden,false);assert.equal($("ans").value,"Apple");assert.equal($("secs").textContent,"20s");
    viewportResize(344,2);assert.equal($("stage").attributes["data-keyboard"],"closed");
    viewportResize(844);clock(6000);assert.equal($("secs").textContent,"19s");
    assert.equal($("correction-panel").hidden,false);
  },{mobile:true});
});
test("restored daily reveal starts from the score before the last answer",async()=>{
  const initial={...base,reveal_mode:true,phase:"reveal",next_position:2,deadline_at:null,current_question:null,accepted:1,resolved:1,total_points:750,results:[receipt]};
  const previous={...receipt,position:1},last={...receipt,position:2};
  const restored={...initial,question_count:3,ranked_questions:3,next_position:3,accepted:2,resolved:2,total_points:1500,results:[previous,last]};
  await withApp("restore-earned-depth",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/daily/start")return restored;
    throw Error(path);
  },async({$,clock})=>{
    await $("go").listeners.click();
    assert.equal($("depth").textContent,"750 m");assert.equal($("score").textContent,"75");
    clock(3750);assert.equal($("depth").textContent,"1,500 m");assert.equal($("score").textContent,"150");
  },{animated:true});
});

test("hamburger Explore chooses one theme, reuses practice and labels replay/share",async()=>{
  const theme={id:"science",name:"Science",question_count:1,dive_length:1};
  await withApp("theme-dive",async(path,body)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest-test"};
    if(path==="/practice/themes?pool=regional")return {themes:[theme,{id:"sports",name:"Sports",question_count:0,dive_length:0}]};
    if(path==="/practice/prompts?theme=science&pool=regional")return {questions:[{question_id:"bone",prompt:"Name a bone.",category:"science"}]};
    if(path==="/practice/check"){assert.equal(body.question_id,"bone");return {match:{status:"accepted",answer:{name:"Femur"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"deep_cut",points:750,policy_id:"editorial-recognition-v2"},game_points:75,points_basis:"estimate"}}
    throw Error(path);
  },async({$,calls})=>{
    $("menu-toggle").listeners.click();
    assert.equal($("menu-panel").hidden,false);
    assert.equal($("menu-toggle").attributes["aria-expanded"],"true");
    await $("explore-open").listeners.click();
    assert.equal($("menu-panel").hidden,true);
    assert.equal($("s-explore").hidden,false);
    assert.equal($("theme-list").children.length,1);
    const [science]=$("theme-list").children;
    assert.equal(science.attributes["data-theme"],"science");
    assert.equal(science.children[0].className,"theme-art");
    assert.equal(science.children[0].attributes["aria-hidden"],"true");
    assert.equal(science.children[1].children[0].children[0].textContent,"Science");
    assert.equal(science.children[1].children[0].children[1].textContent,"1 available · 1 per dive");
    await $("theme-list").children[0].listeners.click();
    assert.equal($("s-play").hidden,false);
    assert.equal($("surface-menu").hidden,true);
    assert.equal($("pprac").textContent,"Explore · Regional · Science");
    assert.equal($("score-label").textContent,"Explore score");
    $("ans").value="Femur";$("f").listeners.submit({preventDefault(){}});await tick();
    await $("next").listeners.click();
    assert.equal($("s-end").hidden,false);
    assert.match($("sharetxt").textContent,/Explore · Regional · Science/);
    assert.equal($("again").textContent,"Dive again");
    await $("again").listeners.click();
    assert.equal(calls.filter(c=>c.path==="/practice/prompts?theme=science&pool=regional").length,2);
    assert.ok(calls.every(c=>!c.path.startsWith("/daily/")));
  });
});

test("Dataset Lab keeps the token in memory, tests without scoring, and queues only explicit reports",async()=>{
  const ids=[...readFileSync(new URL("../operator/lab.html",import.meta.url),"utf8").matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  const elements=new Map(ids.map(id=>[id,new Element()])),$=id=>elements.get(id);
  for(const el of elements.values())el.removeAttribute=k=>delete el.attributes[k];
  const old={document:globalThis.document,fetch:globalThis.fetch,Option:globalThis.Option,localStorage:globalThis.localStorage};
  globalThis.document={getElementById:$,createElement:()=>new Element()};
  globalThis.Option=class {constructor(text,value){this.textContent=text;this.value=value}};
  globalThis.localStorage={setItem(){throw Error("Lab must not store token")},getItem(){throw Error("Lab must not use storage")}};
  const calls=[];let reported=0;
  globalThis.fetch=async(url,opts)=>{
    const path=url.replace("/api/v1/lab/",""),body=opts.body?JSON.parse(opts.body):null;
    calls.push({path,body,headers:opts.headers});
    assert.equal(opts.headers.Authorization,"Bearer test-secret");
    if(path==="questions")return {ok:true,json:async()=>({themes:[{id:"food",name:"Food"}],questions:[{question_id:"pulse",prompt:"Name a pulse",theme:"food",version:1,answer_count:10,reviewed_alias_count:3,pending_reports:reported,historical_pending:0,report_occurrences:reported}]})};
    if(path==="check")return {ok:true,json:async()=>({match:body.answer==="Lentil"?{status:"accepted",answer:{name:"Lentil"}}:{status:"not_found",message:"Missing"}})};
    if(path==="report"){reported++;assert.equal(body.answer,"Missing pulse");return {ok:true,json:async()=>({status:"submitted"})}}
    throw Error(path);
  };
  try{
    await import("../operator/lab.mjs?test");
    $("lab-token").value="test-secret";$("lab-login").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("lab-workspace").hidden,false);assert.equal($("lab-token").value,"");
    assert.equal($("lab-questions").children.length,1);
    $("lab-questions").children[0].listeners.click();
    $("lab-answer").value="Lentil";$("lab-test").listeners.submit({preventDefault(){}});await tick();
    assert.match($("lab-result").textContent,/ACCEPTED · Lentil/);
    assert.equal($("lab-report").hidden,true);
    $("lab-answer").value="Missing pulse";$("lab-test").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("lab-report").hidden,false);
    assert.equal(reported,0);
    $("lab-report").listeners.submit({preventDefault(){}});await tick();
    assert.equal(reported,1);assert.equal($("lab-report").hidden,true);
    assert.match($("lab-meta").textContent,/1 pending/);
    assert.match($("lab-session").textContent,/2 attempts/);
    assert.ok(calls.every(c=>["questions","check","report"].includes(c.path)));
  }finally{Object.assign(globalThis,old)}
});

test("local duel waits for handoff and reuses prompts without sharing answers",async()=>{
  await withApp("duel",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"q",prompt:"Name a fruit."}]};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"Mango"}},rarity:{tier_id:"common",points:100},game_points:10,points_basis:"rarity"};
    throw Error(path);
  },async({$,calls,clock})=>{
    await $("practice").listeners.click();$("duel").checked=true;
    await $("explore-random").listeners.click();
    assert.match($("pprac").textContent,/Player 1/);
    $("ans").value="Mango";$("f").listeners.submit({preventDefault(){}});await tick();
    await $("next").listeners.click();clock(50000);
    assert.equal($("s-pass").hidden,false);
    assert.equal($("top").hidden,true);
    $("pass-start").listeners.click();
    assert.match($("pprac").textContent,/Player 2/);
    assert.equal($("ans").value,"");
    assert.equal($("score").textContent,"0");
    await $("skip").listeners.click();await $("next").listeners.click();
    assert.match($("duel-result").textContent,/Player 1 wins/);
    assert.doesNotMatch($("sharetxt").textContent,/Mango/);
    assert.equal(calls.filter(c=>c.path.startsWith("/practice/prompts")).length,1);
  });
});

test("Daily exit can be cancelled, then resumes the saved score and original deadline",async()=>{
  let starts=0;
  const savedStorage=new Map(),resumed={...second,server_time:date+"T12:00:15Z"};
  await withApp("exit-daily",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/daily/start")return ++starts===1?second:resumed;
    throw Error(path);
  },async({$,calls,clock})=>{
    await $("go").listeners.click();
    assert.equal($("leave-dive").hidden,false);
    assert.equal($("pcount").textContent,"Prompt 2 of 2");
    $("leave-dive").listeners.click();
    assert.equal($("exit-dialog").open,true);
    assert.match($("exit-message").textContent,/timer keeps running/);
    $("ans").value="Kollam";
    clock(2000);assert.equal($("secs").textContent,"23s");
    $("exit-cancel").listeners.click();
    assert.equal($("exit-dialog").open,false);
    assert.equal($("ans").value,"Kollam");
    $("home").listeners.click();$("exit-confirm").listeners.click();
    assert.equal($("s-intro").hidden,false);
    assert.equal($("exit-dialog").open,false);
    assert.equal($("go-label").textContent,"Continue Daily Dive");
    assert.equal(savedStorage.get("drifted-daily-left"),challenge_id);
    clock(10000);assert.equal($("s-intro").hidden,false);
    await $("go").listeners.click();
    assert.equal($("s-play").hidden,false);
    assert.equal($("pcount").textContent,"Prompt 2 of 2");
    assert.equal($("score").textContent,"75");
    assert.equal($("secs").textContent,"15s");
    assert.equal(savedStorage.has("drifted-daily-left"),false);
    assert.ok(!calls.some(c=>c.path==="/daily/pass"||c.path==="/daily/answer"));
  },{savedStorage});
});

test("Reload after leaving Daily stays at the surface until explicit resume",async()=>{
  const savedStorage=new Map([["drifted-guest","guest"],["drifted-daily-left",challenge_id]]);
  const expired={...second,reveal_mode:true,phase:"reveal",next_position:2,current_question:null,deadline_at:null};
  await withApp("exit-reload",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path.startsWith("/daily/scorecard"))return expired;
    if(path==="/daily/start")return expired;
    throw Error(path);
  },async({$,calls})=>{
    assert.equal($("s-intro").hidden,false);
    assert.equal($("go-label").textContent,"Continue Daily Dive");
    await $("go").listeners.click();
    assert.equal($("s-reveal").hidden,false);
    assert.equal($("leave-dive").hidden,false);
    $("leave-dive").listeners.click();$("exit-confirm").listeners.click();
    assert.equal($("s-intro").hidden,false);
    assert.ok(!calls.some(c=>c.path==="/daily/next"));
  },{savedStorage});
});

test("Explore exit during descent discards the run and starts a fresh dive",async()=>{
  let prompts=0;
  await withApp("exit-explore",async(path)=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/practice/prompts?pool=regional")return {questions:[{question_id:"q"+(++prompts),prompt:"Question "+prompts}]};
    if(path==="/practice/check")return {match:{status:"accepted",answer:{name:"Correct"}},rarity:{tier_id:"unranked",points:null},estimated_rarity:{tier_id:"deep_cut",points:750,policy_id:"editorial-recognition-v1"},game_points:75,points_basis:"estimate"};
    throw Error(path);
  },async({$,calls,clock})=>{
    await $("practice").listeners.click();await $("explore-random").listeners.click();
    $("ans").value="Correct";$("f").listeners.submit({preventDefault(){}});await tick();
    assert.equal($("stage").attributes["data-descent"],"moving");
    $("leave-dive").listeners.click();assert.match($("exit-message").textContent,/discarded/);
    $("exit-confirm").listeners.click();assert.equal($("s-intro").hidden,false);
    clock(100000);assert.equal($("s-intro").hidden,false);assert.equal($("exit-dialog").open,false);
    await $("practice").listeners.click();await $("explore-random").listeners.click();
    assert.equal($("q").textContent,"Question 2");assert.equal($("score").textContent,"0");
    assert.equal($("depth").textContent,"0 m");assert.equal($("secs").textContent,"25s");
    assert.equal(calls.filter(c=>c.path==="/practice/check").length,1);
    assert.ok(!calls.some(c=>c.path.startsWith("/daily/answer")));
  },{animated:true});
});

test("legacy exit fallback dismisses without discarding the answer",async()=>{
  await withApp("legacy-exit",async path=>{
    if(path==="/daily")return {...base,status:"published"};
    if(path==="/session")return {token:"guest"};
    if(path==="/daily/start")return base;
    throw Error(path);
  },async({$})=>{
    await $("go").listeners.click();
    $("ans").value="Madurai";
    $("leave-dive").listeners.click();
    assert.equal($("stage").attributes["aria-hidden"],"true");
    $("exit-cancel").listeners.click();
    assert.equal($("stage").attributes["aria-hidden"],undefined);
    assert.equal($("ans").value,"Madurai");
    $("leave-dive").listeners.click();
    $("exit-confirm").listeners.click();
    assert.equal($("exit-dialog").open,false);
    assert.equal($("s-intro").hidden,false);
  });
});
