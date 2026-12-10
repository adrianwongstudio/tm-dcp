import {$, S, T, esc} from './core.js?v=391dd71e2b';
import {LOC} from './lang.js?v=391dd71e2b';

/* The district's progress to each recognition level, as Toastmasters' own
   district page publishes it. The bar runs to the Smedley goal; the
   to-date figure sits in the bar and each goal's number by its tick. */
export function drawDistrictGoals(){
  const g=S.l.distgoals;
  $('distGoals').hidden=!g;
  if(!g) return;
  const num=n=>n.toLocaleString(LOC());
  const levels=[T('Distinguished'),T('Select'),T("President's"),T('Smedley')];
  const date=new Date(g.asof_iso+'T00:00:00')
    .toLocaleDateString(LOC(),{year:'numeric',month:'short',day:'numeric'});
  $('dgRows').innerHTML=[
    [T('Paid clubs'),g.paid],[T('Membership payments'),g.payments],[T('Distinguished clubs'),g.dist]
  ].map(([label,m])=>{
    const max=Math.max(m.now,m.goals[3])||1, pct=n=>(n/max*100).toFixed(2)+'%';
    const inside=m.now/max>=.12, now=`<b class="dgnow">${num(m.now)}</b>`;
    return `<div class="dgrow">
      <div class="dghead"><span>${esc(label)} <small>${esc(T('base {n}',{n:num(m.base)}))}</small></span></div>
      <div class="dgtrack"><i class="dgfill" style="width:${pct(m.now)}">${inside?now:''}</i>${
        m.goals.map((n,i)=>`<i class="dgmark" data-l="${i}" style="inset-inline-start:${pct(n)}" aria-hidden="true"></i>
          <span class="dglab" data-g="${i}" style="inset-inline-start:${pct(n)}">${num(n)}</span>`).join('')}
        ${inside?'':`<b class="dgnow out" style="inset-inline-start:${pct(m.now)}">${num(m.now)}</b>`}</div>
      <div class="dgkey">${m.goals.map((n,i)=>
        `<span><i data-l="${i}"></i>${esc(levels[i])} <b>${num(n)}</b></span>`).join('')}</div></div>`;
  }).join('')+`<p class="dgasof">${esc(T('data as of {date}',{date}))}</p>`;
}
