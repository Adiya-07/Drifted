// The scorecard comes from the server; the animation never awards points.
export function teaOutcome(rawScore) {
  if (rawScore === null || rawScore === undefined) {
    return {score:null, stage:"practice", sugar:0, title:"Practice complete.", description:"Rarity scores are still being calibrated. Your correct answers help us learn.", asset:"tea-full-sugar", depth:-36};
  }
  if (typeof rawScore !== "number" || !Number.isFinite(rawScore) || rawScore < 0) {
    throw new TypeError("Invalid game score");
  }
  const score=rawScore/10;
  // A continuous position, limited to the glass even on longer curated rounds.
  const depth=-53+Math.min(score,800)/800*53;
  if(score>=800)return {score,stage:"full",sugar:100,title:"Perfect tea.",description:"Every grain dissolved. You made it.",asset:"tea-dissolved",depth};
  if(score>=700)return {score,stage:"half",sugar:50,title:"Halfway sweet.",description:"Half the sugar dissolved.",asset:"tea-half",depth};
  if(score>=600)return {score,stage:"partial",sugar:25,title:"Getting sweeter.",description:"A quarter of the sugar dissolved.",asset:"tea-partial",depth};
  return {score,stage:"low",sugar:0,title:"Needs another stir.",description:"The spoon couldn't reach the sugar properly. Come back tomorrow.",asset:"tea-full-sugar",depth};
}

export function remainingMilliseconds(deadline, serverTime, receivedAt, currentTime){
  if(!deadline)return null;
  const delta=Date.parse(deadline)-Date.parse(serverTime);
  if(!Number.isFinite(delta))return 0;
  return Math.max(0,delta-Math.max(0,currentTime-receivedAt));
}

export class TeaAnimation {
  constructor(stage) {
    this.stage=stage;
    this.spoon=stage.querySelector(".spoon");
    this.after=stage.querySelector(".after-tea");
    this.status=stage.querySelector(".tea-status");
    this.timers=[];
    this.serial=0;
  }
  later(fn,ms,id){this.timers.push(setTimeout(()=>{if(this.serial===id)fn()},ms));}
  stop(){this.serial++; this.timers.forEach(clearTimeout);this.timers=[]}
  play(outcome){
    this.stop();const id=this.serial;
    this.stage.classList.remove("dissolved","stirring");
    this.spoon.className="spoon";
    this.spoon.style.setProperty("--depth",outcome.depth+"%");
    this.spoon.style.transform="";
    this.after.src="/static/assets/"+outcome.asset+".webp";
    this.status.textContent="";
    const practice=outcome.stage==="practice";
    this.spoon.hidden=practice;
    if(practice){this.status.textContent="Practice round";return}
    const reduced=globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const finish=()=>{
      this.stage.classList.remove("stirring");
      this.spoon.className="spoon settled";
      this.stage.classList.add("dissolved");
      this.status.textContent=outcome.sugar?outcome.sugar+"% dissolved":"Sugar untouched";
    };
    if(reduced){finish();return}
    // Force the reset style to take effect, then lower the spoon.
    void this.spoon.offsetWidth;
    this.later(()=>{
      this.spoon.classList.add("lowering");
      this.spoon.style.transform="translateY("+outcome.depth+"%)";
    },100,id);
    this.later(()=>{
      if(!outcome.sugar){this.spoon.style.transform="";finish();return}
      this.spoon.style.transform="";
      this.spoon.className="spoon stirring";
      this.stage.classList.add("stirring");
      this.later(()=>this.stage.classList.add("dissolved"),280,id);
      this.later(finish,2700,id);
    },1800,id);
  }
}
