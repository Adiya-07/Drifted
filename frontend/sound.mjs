// Original prerecorded UI cues. No continuous loop, random noise or autoplay.
const CUES=Object.freeze(["submit","pearl","frond","lantern","bloom","crown"]);
export function createSound({
  AudioContext=globalThis.AudioContext||globalThis.webkitAudioContext,
  fetchAudio=globalThis.fetch?.bind(globalThis)
}={}){
  let ctx=null,master=null,filter=null,enabled=false,loading=false,depthM=0;
  const buffers=new Map(),active=new Set();
  function depth(m){
    if(!Number.isFinite(m))return;
    depthM=Math.max(0,Math.min(7000,m));
    if(filter)filter.frequency.setTargetAtTime(16000-9000*depthM/7000,ctx.currentTime,.18);
  }
  function setup(){
    if(ctx)return;
    ctx=new AudioContext();
    master=ctx.createGain();master.gain.value=0;master.connect(ctx.destination);
    filter=ctx.createBiquadFilter();filter.type="lowpass";filter.Q.value=0;
    filter.frequency.value=16000-9000*depthM/7000;filter.connect(master);
  }
  async function loadCues(){
    await Promise.allSettled(CUES.filter(kind=>!buffers.has(kind)).map(async kind=>{
      const response=await fetchAudio(new URL("./audio/"+kind+".mp3",import.meta.url).href);
      if(!response.ok)throw Error("Sound cue unavailable");
      const buffer=await ctx.decodeAudioData(await response.arrayBuffer());
      buffers.set(kind,buffer);
    }));
  }
  async function toggle(){
    if(loading)return enabled;
    if(enabled){
      enabled=false;master.gain.setTargetAtTime(0,ctx.currentTime,.012);
      for(const source of active){try{source.stop(ctx.currentTime+.05)}catch{/* Already ended. */}}
      return false;
    }
    if(!AudioContext||!fetchAudio)return false;
    loading=true;
    try{
      setup();await ctx.resume();
      if(ctx.state!=="running")return false;
      await loadCues();
      enabled=buffers.size===CUES.length;
      if(enabled)master.gain.setTargetAtTime(.72,ctx.currentTime,.025);
    }catch{enabled=false}
    finally{loading=false}
    return enabled;
  }
  function effect(kind){
    if(!enabled||ctx.state!=="running"||!buffers.has(kind))return;
    try{
      // Prevent a pileup of sounds even if the player submits repeatedly.
      if(active.size>=4){const oldest=active.values().next().value;active.delete(oldest);try{oldest.stop()}catch{}}
      const source=ctx.createBufferSource();source.buffer=buffers.get(kind);
      source.connect(filter);active.add(source);
      source.onended=()=>{active.delete(source);source.disconnect()};
      source.start();
    }catch{/* Audio cannot interrupt the dive. */}
  }
  return {toggle,depth,effect,isEnabled:()=>enabled};
}
