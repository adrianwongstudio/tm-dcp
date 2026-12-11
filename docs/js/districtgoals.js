import {$, S, T, esc} from './core.js?v=46097a280f';
import {LOC} from './lang.js?v=46097a280f';

/* The district's progress to each recognition level, as Toastmasters' own
   district page published it. Under each goal's bar, a table of the program
   year, July to June: the figure on the last day of each month already over,
   on the Sunday refresh for the month still running, blank for a month still
   to come, and the change over the month before. */
export function drawDistrictGoals(){
  const now=S.l.distgoals, ends=S.l.distmonths||[];
  const figs=now&&!ends.some(g=>g.asof_iso===now.asof_iso)?[now,...ends]:ends;
  $('distGoals').hidden=!figs.length;
  if(!figs.length) return;
  const y0=+S.l.py.slice(0,4);
  const months=Array.from({length:12},(_,i)=>{
    const d=new Date(y0,6+i,1), key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;
    const g=figs.find(g=>g.asof_iso.startsWith(key));
    return {key,g,day:g?new Date(g.asof_iso+'T00:00:00'):new Date(y0,7+i,0)};
  });
  $('dgRows').innerHTML=goalRows(figs[0],months);
}

/* One goal's month table: a column per month headed by its date, the total
   on that day, and the change over the month before. July counts from where
   the year starts: the base for paid clubs, nothing for payments and
   distinguished clubs, which count afresh each year. */
function monthTable(k,months,latest){
  const num=n=>n.toLocaleString(LOC());
  const sign=n=>n>0?'+'+num(n):n<0?'\u2212'+num(-n):'0';
  const cls=g=>g===latest?' class="last"':'';
  const th=months.map(({key,g,day})=>`<th data-m="${key}"${cls(g)}>${
    esc(day.toLocaleDateString(LOC(),{month:'short',day:'numeric'}))}${
    g===latest?` <small>${esc(T('Latest'))}</small>`:''}</th>`).join('');
  let prev=k==='paid'?latest[k].base:0;
  const total=months.map(({g})=>`<td${cls(g)}>${g?num(g[k].now):''}</td>`).join('');
  const change=months.map(({g})=>{
    if(!g) return '<td></td>';
    const ch=g[k].now-prev; prev=g[k].now;
    return `<td${cls(g)}>${sign(ch)}</td>`;
  }).join('');
  return `<div class="dgmonths"><table><thead><tr><th></th>${th}</tr></thead><tbody>
    <tr class="dgtotal"><th scope="row">${esc(T('Total'))}</th>${total}</tr>
    <tr class="dgchange"><th scope="row">${esc(T('Change'))}</th>${change}</tr></tbody></table></div>`;
}

/* Where a figure sits on a goal's bar, 0 to 1. The ticks would crowd into
   the last tenth on a plain scale, so the stretch up to Distinguished takes
   the first 55% and Distinguished to Smedley (or past it) the rest. */
function at(m){
  const g0=m.goals[0], max=Math.max(m.now,m.goals[3]), split=.55;
  return n=>n<=g0?(g0?n/g0*split:0):split+(n-g0)/((max-g0)||1)*(1-split);
}

function goalRows(g,months){
  const num=n=>n.toLocaleString(LOC());
  const levels=[T('Distinguished'),T('Select'),T("President's"),T('Smedley')];
  return [
    [T('Paid clubs'),'paid'],[T('Membership payments'),'payments'],[T('Distinguished clubs'),'dist']
  ].map(([label,k])=>{
    const m=g[k];
    const pos=at(m), pct=n=>(pos(n)*100).toFixed(2)+'%';
    const inside=pos(m.now)>=.12, now=`<b class="dgnow">${num(m.now)}</b>`;
    return `<div class="dgrow">
      <div class="dghead"><span>${esc(label)} <small>${esc(T('base {n}',{n:num(m.base)}))}</small></span></div>
      <div class="dgtrack"><i class="dgfill" style="width:${pct(m.now)}">${inside?now:''}</i>${
        m.goals.map((n,i)=>`<i class="dgmark" data-l="${i}" style="inset-inline-start:${pct(n)}" aria-hidden="true"></i>
          <span class="dglab" data-g="${i}" style="inset-inline-start:${pct(n)}">${num(n)}</span>`).join('')}
        ${inside?'':`<b class="dgnow out" style="inset-inline-start:${pct(m.now)}">${num(m.now)}</b>`}</div>
      <div class="dgkey">${m.goals.map((n,i)=>
        `<span><i data-l="${i}"></i>${esc(levels[i])} <b>${num(n)}</b></span>`).join('')}</div>${monthTable(k,months,g)}</div>`;
  }).join('');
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
      esc(r[k]?T('Complete'):T('Not yet'))}</span>`).join('');
}
