import {$, S, T, esc} from './core.js?v=0b086ce070';
import {LOC} from './lang.js?v=0b086ce070';

const OPEN=new Set();

/* The district's progress to each recognition level, as Toastmasters' own
   district page published it, one fold per month from July to June. A month
   already over shows its last day; the month still running shows the Sunday
   refresh; a month still to come is greyed and does not open. The latest month with
   figures opens by itself. */
export function drawDistrictGoals(){
  const now=S.l.distgoals, ends=S.l.distmonths||[];
  const figs=now&&!ends.some(g=>g.asof_iso===now.asof_iso)?[now,...ends]:ends;
  $('distGoals').hidden=!figs.length;
  if(!figs.length) return;
  const y0=+S.l.py.slice(0,4);
  const months=Array.from({length:12},(_,i)=>{
    const d=new Date(y0,6+i,1), key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;
    return {key,d,g:figs.find(g=>g.asof_iso.startsWith(key))};
  });
  if(!OPEN.size) OPEN.add(figs[0].asof_iso.slice(0,7));
  $('dgRows').innerHTML=months.map(monthFold).join('');
  const folds=[...$('dgRows').querySelectorAll('details.divblock')], all=$('dgAll');
  const sync=()=>{all.textContent=folds.every(f=>f.open)?T('Collapse all'):T('Expand all');};
  folds.forEach(f=>f.addEventListener('toggle',()=>{
    f.open?OPEN.add(f.dataset.m):OPEN.delete(f.dataset.m); sync();}));
  all.onclick=()=>{const open=!folds.every(f=>f.open); folds.forEach(f=>{f.open=open;}); sync();};
  sync();
}

function monthFold({key,d,g}){
  const name=d.toLocaleDateString(LOC(),{year:'numeric',month:'long'});
  const sub=g?T('as of {date}',{date:new Date(g.asof_iso+'T00:00:00')
    .toLocaleDateString(LOC(),{month:'short',day:'numeric'})}):T('Not yet');
  const head=`<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"
        stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>
      <span class="dnm dgmonth"><span class="divname">${esc(name)}</span><span class="dsub">${esc(sub)}</span></span>`;
  // a month still to come has nothing to open, so it is a plain greyed row
  if(!g) return `<div class="divblock dgfuture" data-m="${key}"><div class="divsum">${head}</div></div>`;
  return `<details class="divblock" data-m="${key}"${OPEN.has(key)?' open':''}><summary class="divsum">${head}
    </summary><div class="divbody">${goalRows(g)}</div></details>`;
}

function goalRows(g){
  const num=n=>n.toLocaleString(LOC());
  const levels=[T('Distinguished'),T('Select'),T("President's"),T('Smedley')];
  return [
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
  }).join('');
}
