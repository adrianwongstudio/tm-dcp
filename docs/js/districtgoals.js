import {$, S, T, esc} from './core.js?v=32f246219f';
import {LOC} from './lang.js?v=32f246219f';

/* The district's progress to each recognition level, as Toastmasters' own
   district page published it. Each goal's bar shows the latest figures, and
   one table under them the change in each month of the program year, July
   to June: to the last day of a month already over, to the Sunday refresh
   for the month still running, and blank for a month still to come. */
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
  $('dgRows').innerHTML=goalRows(figs[0],months);
}

/* One table for all three goals: a row per goal, a column per month, each
   cell the change over the month before. July counts from where the year
   starts: the base for paid clubs, nothing for payments and distinguished
   clubs, which count afresh each year. The month's total shows on hover. */
function monthTable(goals,months,latest){
  const num=n=>n.toLocaleString(LOC());
  const sign=n=>n>0?'+'+num(n):n<0?'\u2212'+num(-n):'0';
  const th=months.map(({key,d,g})=>{
    const last=g===latest, name=esc(d.toLocaleDateString(LOC(),{month:'short'}));
    return `<th data-m="${key}"${last?' class="last"':''}>${name}${last?` <small>${esc(T('Latest'))}</small>`:''}</th>`;
  }).join('');
  const rows=goals.map(([label,k])=>{
    let prev=k==='paid'?latest[k].base:0;
    const td=months.map(({g})=>{
      if(!g) return '<td></td>';
      const n=g[k].now, ch=n-prev; prev=n;
      return `<td${g===latest?' class="last"':''} title="${esc(num(n))}">${sign(ch)}</td>`;
    }).join('');
    return `<tr><th scope="row">${esc(label)}</th>${td}</tr>`;
  }).join('');
  return `<div class="dgmonths"><table><thead><tr><th></th>${th}</tr></thead><tbody>${rows}</tbody></table></div>`;
}

function goalRows(g,months){
  const num=n=>n.toLocaleString(LOC());
  const levels=[T('Distinguished'),T('Select'),T("President's"),T('Smedley')];
  const goals=[[T('Paid clubs'),'paid'],[T('Membership payments'),'payments'],[T('Distinguished clubs'),'dist']];
  return goals.map(([label,k])=>{
    const m=g[k];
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
  }).join('')+monthTable(goals,months,g);
}

/* The four requirements the dashboard marks Y or N for the district: the
   District Success Plan, officer training, marketing plan and communication
   plan, in one row. Hidden when live.json carries none. */
export function drawDistrictReqs(){
  const r=S.l.distreqs;
  $('dgReqs').hidden=!r;
  if(!r) return;
  $('dgReqs').innerHTML=[['dsp',T('DSP')],['training',T('Training')],['mkt',T('Mkt Plan')],['comm',T('Comm Plan')]]
    .map(([k,label])=>`<span class="dgreq${r[k]?' met':''}" data-r="${k}"><b>${esc(label)}</b>${
      esc(r[k]?T('Met'):T('Not yet'))}</span>`).join('');
}
