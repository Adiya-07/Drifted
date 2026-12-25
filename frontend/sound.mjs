// Original non-musical sound effects, synthesized locally. Opt-in only.
export function createSound({AudioContext=globalThis.AudioContext||globalThis.webkitAudioContext,random=Math.random}={}){
  let ctx=null,master=null,ambient=null,filter=null,enabled=false;
  function noise(seconds){
    const count=Math.floor(ctx.sampleRate*seconds),buffer=ctx.createBuffer(1,count,ctx.sampleRate),data=buffer.getChannelData(0);
    let previous=0;
    for(let i=0;i<count;i++){previous=(previous+random()*.16-.08)/1.025;data[i]=previous*3}
    return buffer;
  }
  function setup(){
    if(ctx)return;
    ctx=new AudioContext();master=ctx.createGain();master.gain.value=0;master.connect(ctx.destination);
    ambient=ctx.createBufferSource();ambient.buffer=noise(4);ambient.loop=true;
    filter=ctx.createBiquadFilter();filter.type="lowpass";filter.frequency.value=420;
    const gain=ctx.createGain();gain.gain.value=.045;
    ambient.connect(filter);filter.connect(gain);gain.connect(master);ambient.start();
  }
  async function toggle(){
    if(enabled){enabled=false;master.gain.setTargetAtTime(0,ctx.currentTime,.025);return false}
    if(!AudioContext)return false;
    try{setup();await ctx.resume();enabled=ctx.state==="running";if(enabled)master.gain.setTargetAtTime(.6,ctx.currentTime,.06)}
    catch{enabled=false}
    return enabled;
  }
  function depth(m){
    if(!ctx||!filter)return;
    filter.frequency.setTargetAtTime(420-300*Math.min(1,Math.max(0,m/7000)),ctx.currentTime,.25);
  }
  function effect(kind){
    if(!enabled||ctx.state!=="running")return;
    try{
      const config={submit:[.12,1700,.18],pearl:[.16,700,.16],frond:[.22,950,.19],lantern:[.3,1300,.22],bloom:[.56,1550,.26],crown:[.85,1900,.29]}[kind];
      if(!config)return;
      const [duration,hz,volume]=config,now=ctx.currentTime;
      const source=ctx.createBufferSource(),band=ctx.createBiquadFilter(),gain=ctx.createGain();
      source.buffer=noise(duration);band.type="bandpass";band.frequency.setValueAtTime(hz,now);band.frequency.exponentialRampToValueAtTime(Math.max(90,hz*.2),now+duration);band.Q.value=.75;
      gain.gain.setValueAtTime(.001,now);gain.gain.linearRampToValueAtTime(volume,now+.025);gain.gain.exponentialRampToValueAtTime(.001,now+duration);
      source.connect(band);band.connect(gain);gain.connect(master);source.start();source.stop(now+duration);
      source.onended=()=>{source.disconnect();band.disconnect();gain.disconnect()};
    }catch{/* Audio cannot interrupt a dive. */}
  }
  return {toggle,depth,effect,isEnabled:()=>enabled};
}
