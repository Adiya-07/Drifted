// Original Drifted effects, with no music or idle noise. Audio never controls
// the clock, scoring, API requests, or the ability to advance to a new prompt.
export const CUES=Object.freeze({
  descent:[6,8.8,.58],pearl:[10,10.8,.44],frond:[12,13.0,.52],
  lantern:[14,15.2,.65],bloom:[16,17.7,.88],crown:[19,21.2,.95],
  warning:[22,22.7,.28]
});
// The old launch/rejection/correction sprite slices sounded like speech in playtesting.
// Replace just those with deterministic, voice-free percussive audio buffers.
const UI_CUES=Object.freeze({
  launch:{duration:.17,from:450,to:790,level:.34},
  correction:{duration:.115,from:1040,to:940,level:.27},
  invalid:{duration:.20,from:290,to:155,level:.32}
});
export function uiCueSamples(name,sampleRate=22050){
  const cue=Object.prototype.hasOwnProperty.call(UI_CUES,name)?UI_CUES[name]:null;if(!cue)return null;
  const count=Math.round(sampleRate*cue.duration),samples=new Float32Array(count);
  for(let i=0;i<count;i++){
    const t=i/sampleRate,u=i/(count-1);
    const phase=2*Math.PI*(cue.from*t+.5*(cue.to-cue.from)*t*t/cue.duration);
    const envelope=Math.min(1,t/.008)*Math.pow(1-u,2.4);
    samples[i]=envelope*(.67*Math.sin(phase)+.12*Math.sin(2*phase));
  }
  return samples;
}
export function rewardCue(view,outcome){
  if(outcome!=="accepted")return outcome==="timed_out"?"invalid":null;
  return Object.prototype.hasOwnProperty.call(CUES,view.emblem)?view.emblem:"pearl";
}
export function createSound({storage,Audio=globalThis.AudioContext??globalThis.webkitAudioContext,fetchFile=globalThis.fetch,now=()=>performance.now(),visible=()=>!globalThis.document?.hidden}={}){
  let enabled=storage?.get("drifted-sfx")!=="off",ctx=null,buffer=null,loading=null,resuming=null,generation=0;
  const voices=new Map(),requests=new Map(),uiBuffers=new Map();
  const url=new URL("./audio/drifted-effects.mp3",import.meta.url);
  function prepare(){
    if(!Audio||!enabled)return Promise.resolve();
    if(!ctx){try{ctx=new Audio()}catch{return Promise.resolve()}}
    // resume must be called inside the pointer/key gesture on mobile.
    if(ctx.state==="suspended"&&!resuming)try{resuming=Promise.resolve(ctx.resume()).catch(()=>{}).finally(()=>{resuming=null})}catch{}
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
  function uiBuffer(name){
    if(!uiBuffers.has(name)){
      const rate=22050,samples=uiCueSamples(name,rate),b=ctx.createBuffer(1,samples.length,rate);
      b.getChannelData(0).set(samples);
      uiBuffers.set(name,b);
    }
    return uiBuffers.get(name);
  }
  async function play(name,{duration}={}){
    const cue=Object.prototype.hasOwnProperty.call(CUES,name)?CUES[name]:null,ui=Object.prototype.hasOwnProperty.call(UI_CUES,name)?UI_CUES[name]:null;
    if(!enabled||!visible()||(!cue&&!ui)||!Audio||!ctx)return false;
    stop(name);
    const version=requests.get(name),epoch=generation,called=now();
    if(ui&&ctx.state==="suspended"&&resuming)await resuming;
    if(!ui&&!buffer&&loading)await loading;
    if(!enabled||!visible()||epoch!==generation||requests.get(name)!==version||(!ui&&!buffer)||ctx.state!=="running"||now()-called>550)return false;
    try{
      const playback=ui?uiBuffer(name):buffer;
      const [start,end,level]=ui?[0,playback.duration,ui.level]:cue,length=Math.min(end,playback.duration)-start;
      if(length<=0)return false;
      const source=ctx.createBufferSource(),gain=ctx.createGain();
      source.buffer=playback;
      // Fit only the glide to the animation; its pitch changes slightly as it sinks.
      if(name==="descent"&&Number.isFinite(duration)&&duration>0)source.playbackRate.value=Math.max(.6,Math.min(1.6,length/(duration/1000)));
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
