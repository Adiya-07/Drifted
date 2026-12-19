// Display helpers. Only the game server computes earned rarity points.
export const TIERS = Object.freeze({
  common:"Common", familiar:"Familiar", rare:"Rare", deep_cut:"Deep cut",
  kodi:"Oru kodi!", unranked:"Practice", passed:"Skipped", timed_out:"Time up"
});
export const GLYPHS = Object.freeze({
  common:"⬜", familiar:"🟩", rare:"🟦", deep_cut:"🟪", kodi:"🟨",
  unranked:"▫️", passed:"⬛", timed_out:"⏱️"
});

export function scaled(raw){
  return raw === null || raw === undefined ? "—" : String(raw/10);
}

export function scoreSummary(card){
  const {total_points:raw,ranked_questions:ranked,question_count:count,accepted}=card;
  if(!Number.isInteger(count)||count<1||!Number.isInteger(ranked)||ranked<0||ranked>count||
    !Number.isInteger(accepted)||accepted<0||accepted>count)
    throw new TypeError("Invalid scorecard totals");
  if(raw===null){
    if(ranked!==0)throw new TypeError("Ranked round requires a numerical score");
    return {practice:true,score:accepted,max:count,percentage:null,description:accepted+"/"+count+" correct"};
  }
  if(!ranked||typeof raw!=="number"||!Number.isFinite(raw)||raw<0||raw>ranked*1000)
    throw new TypeError("Invalid ranked score");
  return {practice:false,score:raw/10,max:ranked*100,percentage:100*raw/(ranked*1000),description:accepted+"/"+count+" correct"};
}

export function receiptTier(receipt){
  if(!receipt)return null;
  const id=receipt.outcome==="accepted"?receipt.rarity?.tier_id:receipt.outcome;
  return Object.hasOwn(TIERS,id)?id:null;
}
export function receiptPoints(receipt){
  if(!receipt)return "·";
  return scaled(receipt.outcome==="accepted"?receipt.rarity?.points:receipt.points);
}
export function observedFrequency(receipt){
  const r=receipt?.rarity;
  if(!r||r.points===null||!Number.isInteger(r.count)||!Number.isInteger(r.sample_size)||
    r.sample_size<=0||r.count<0||r.count>r.sample_size)return "";
  return r.count+" of "+r.sample_size+" previous answers";
}
export function shareMessage(card){
  const icons=card.results.map(r=>GLYPHS[receiptTier(r)]||"▫️").join("");
  const summary=scoreSummary(card);
  return "Niche · "+card.date+"\n"+icons+"\n"+summary.description+" · "+(summary.practice
    ?"Practice round":summary.score+"/"+summary.max+" points · "+card.ranked_questions+"/"+card.question_count+" ranked");
}
export function remainingMilliseconds(deadline, serverTime, receivedAt, currentTime){
  if(!deadline)return null;
  const delta=Date.parse(deadline)-Date.parse(serverTime);
  if(!Number.isFinite(delta))return 0;
  return Math.max(0,delta-Math.max(0,currentTime-receivedAt));
}

function element(tag,className,content){
  const item=document.createElement(tag);
  item.className=className;
  if(content!==undefined)item.textContent=content;
  return item;
}
export function renderTrail(target,card){
  target.replaceChildren();
  target.style.setProperty("--slots",card.question_count);
  const results=new Map(card.results.map(r=>[r.position,r]));
  for(let pos=1;pos<=card.question_count;pos++){
    const receipt=results.get(pos);
    const tier=receiptTier(receipt);
    const current=card.current_question?.position===pos;
    const slot=element("div","trail-slot",receiptPoints(receipt));
    if(tier)slot.classList.add("resolved",tier);
    if(current)slot.classList.add("active");
    slot.setAttribute("aria-label","Question "+pos+": "+(tier?TIERS[tier]+", "+receiptPoints(receipt):current?"current":"not answered"));
    target.append(slot);
  }
}
function receiptDetails(receipt){
  const tier=receiptTier(receipt);
  const accepted=receipt.outcome==="accepted";
  const details=element("div","receipt-text");
  details.append(
    element("p","receipt-name",accepted?receipt.answer?.name||"Accepted answer":TIERS[tier]||"Unresolved"),
    element("p","receipt-rarity",accepted?(tier==="unranked"?"Correct · practice":receipt.rarity?.label||TIERS[tier]):tier==="timed_out"?"Time ran out":"No answer submitted")
  );
  return details;
}
export function renderLastReceipt(target,receipt){
  target.replaceChildren();
  target.hidden=!receipt;
  if(!receipt)return;
  target.className="last-result";
  const tier=receiptTier(receipt);
  if(tier)target.classList.add(tier);
  target.append(element("span","receipt-label","Last answer"),receiptDetails(receipt));
  const points=receiptPoints(receipt);
  target.append(element("span","receipt-points",points==="—"?points:"+"+points));
}
export function renderAnswerList(target,card){
  target.replaceChildren();
  for(const receipt of card.results){
    const tier=receiptTier(receipt);
    const row=element("div","answer-row");
    if(tier)row.classList.add(tier);
    const details=receiptDetails(receipt);
    const frequency=observedFrequency(receipt);
    if(frequency)details.append(element("p","frequency",frequency));
    row.append(element("span","row-number",String(receipt.position).padStart(2,"0")),details,
      element("span","receipt-points",receiptPoints(receipt)));
    target.append(row);
  }
}
export function renderScoreSummary(card,lookup){
  const s=scoreSummary(card);
  lookup("result-title").textContent=card.completion_reason==="timeout"?"Time's up.":"Daily complete.";
  lookup("final-score").textContent=String(s.score);
  lookup("score-max").textContent="/ "+s.max+(s.practice?" correct":"");
  lookup("result-description").textContent=s.practice?"Practice round":s.description;
  lookup("score-meter").hidden=s.practice;
  lookup("score-meter").setAttribute("aria-valuenow",String(s.percentage??0));
  lookup("score-meter-fill").style.width=(s.percentage??0)+"%";
  lookup("result-coverage").textContent=s.practice?"Rarity scoring is waiting for more player responses.":card.ranked_questions+"/"+card.question_count+" questions ranked.";
  lookup("final-summary").textContent=s.description+(card.timed_out?" · "+card.timed_out+" timed out":"");
  renderAnswerList(lookup("result-tiles"),card);
}
