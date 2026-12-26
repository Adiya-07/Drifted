// Original Drifted effects, with no music or idle noise. Audio never controls
// the clock, scoring, API requests, or the ability to advance to a new prompt.
export const CUES=Object.freeze({
  launch:[0,.9,.45],correction:[2,2.9,.42],invalid:[4,4.9,.32],
  descent:[6,8.8,.58],pearl:[10,10.8,.44],frond:[12,13.0,.52],
  lantern:[14,15.2,.65],bloom:[16,17.7,.88],crown:[19,21.2,.95],
  warning:[22,22.7,.28]
});
export function rewardCue(view,outcome){
  if(outcome!=="accepted")return outcome==="timed_out"?"invalid":null;
  return Object.hasOwn(CUES,view.emblem)?view.emblem:"pearl";
}
export function createSound({storage,Audio=globalThis.AudioContext??globalThis.webkitAudioContext,fetchFile=globalThis.fetch,now=()=>performance.now(),visible=()=>!globalThis.document?.hidden}={}){
  let enabled=storage?.get("drifted-sfx")!=="off",ctx=null,buffer=null,loading=null,generation=0;
  const voices=new Map(),requests=new Map();
  const url=new URL("./audio/drifted-effects.mp3",import.meta.url);
  function prepare(){
    if(!Audio||!enabled)return Promise.resolve();
    if(!ctx){try{ctx=new Audio()}catch{return Promise.resolve()}}
    // resume must be called inside the pointer/key gesture on mobile.
    if(ctx.state==="suspended")try{Promise.resolve(ctx.resume()).catch(()=>{})}catch{}
    if(!buffer&&!loading){
      loading=Promise.resolve().then(()=>fetchFile(url.href)).then(res=>{
        if(!res.ok)throw Error("Audio unavailable");
        return res.arrayBuffer();
      }).then(bytes=>ctx.decodeAudioData(bytes)).then(decoded=>{buffer=decoded}).catch(()=>{}).finally(()=>{loading=null});
    }
    return loading??Promise.resolve();
  }
  function stop(name){
    requests.set(name,(requests.get(name)??0)+1);
    const active=voices.get(name);
    if(active){try{active.source.stop()}catch{}voices.delete(name)}
  }
  function stopAll(){
    generation++;
    for(const name of [...voices.keys()])stop(name);
  }
  function setEnabled(next){
    enabled=Boolean(next);storage?.set("drifted-sfx",enabled?"on":"off");
    if(!enabled)stopAll();else void prepare();
    return enabled;
  }
  async function play(name,{duration}={}){
    const cue=CUES[name];
    if(!enabled||!visible()||!cue||!Audio||!ctx)return false;
    stop(name);
    const version=requests.get(name),epoch=generation,called=now();
    if(!buffer&&loading)await loading;
    if(!enabled||!visible()||epoch!==generation||requests.get(name)!==version||!buffer||ctx.state!=="running"||now()-called>550)return false;
    const [start,end,level]=cue,length=Math.min(end,buffer.duration)-start;
    if(length<=0)return false;
    try{
      const source=ctx.createBufferSource(),gain=ctx.createGain();
      source.buffer=buffer;
      // Fit only the glide to the animation; its pitch changes slightly as it sinks.
      if(name==="descent"&&Number.isFinite(duration)&&duration>0)source.playbackRate.value=Math.max(.65,Math.min(1.2,length/(duration/1000)));
      gain.gain.value=level*.55;
      source.connect(gain);gain.connect(ctx.destination);
      const active={source,gain};voices.set(name,active);
      source.onended=()=>{if(voices.get(name)===active)voices.delete(name);try{source.disconnect();gain.disconnect()}catch{}};
      source.start(0,start,length);
      return true;
    }catch{return false}
  }
  return {get enabled(){return enabled},prepare,play,stop,stopAll,setEnabled};
}
