import {$, S, T, esc} from './core.js?v=77fefe50b5';
import {LOC} from './lang.js?v=77fefe50b5';

/* The district's progress to each recognition level, as Toastmasters' own
   district page published it, for a chosen program year. A finished year
   (distyears.json) shows where it stood on June 30. Under each goal's bar, a
   table of July to June: the figure on the last day of each month, on the
   Sunday refresh for the month still running, blank for a month still to come
   or never reported, and the change over the month before. */
export function drawDistrictGoals(){
  const now=S.l.distgoals, ends=S.l.distmonths||[];
  const figs=now&&!ends.some(g=>g.asof_iso===now.asof_iso)?[now,...ends]:ends;
  $('distGoals').hidden=!figs.length;
  if(!figs.length) return;
  const past=S.distyears||{};
  const year=past[S.dgYear]?S.dgYear:S.l.py;
  drawYearTabs(Object.keys(past).sort(),year);
  const old=year===S.l.py?null:past[year];
  const last=old&&old.months.find(g=>g.asof_iso===`${year.slice(5)}-06-30`);
  const reqs=old?old.reqs:S.l.distreqs;
  drawReqs(reqs,!!old,old?levelOf(last,reqs):T('TBD'));
  $('dgAsOf').hidden=!old;
  if(old){
    const june=new Date(+year.slice(5),5,30);
    $('dgAsOf').textContent=last
      ?T('As at {date}',{date:june.toLocaleDateString(LOC(),{month:'long',day:'numeric',year:'numeric'})})
      :T('No June 30 report for this year.');
    if(last&&last.dist_source) $('dgAsOf').textContent+=' '+T('Distinguished clubs counted from the club list.');
    $('dgRows').innerHTML=last?goalRows(last,monthsOf(year,old.months),false):'';
    return;
  }
  $('dgRows').innerHTML=goalRows(figs[0],monthsOf(year,figs),true);
}

/* July to June, each with the figure saved for it, if any. */
function monthsOf(year,figs){
  const y0=+year.slice(0,4);
  return Array.from({length:12},(_,i)=>{
    const d=new Date(y0,6+i,1), key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;
    const g=figs.find(g=>g.asof_iso.startsWith(key));
    return {key,g,day:g?new Date(g.asof_iso+'T00:00:00'):new Date(y0,7+i,0)};
  });
}

function drawYearTabs(past,year){
  $('dgYears').hidden=!past.length;
  const items=past.map(y=>[y,y]).concat([[S.l.py,S.l.py+' \u00b7 '+T('now')]]);
  $('dgYears').innerHTML=items.map(([y,label])=>
    `<button class="yr${y===S.l.py?' now':''}" data-y="${esc(y)}" aria-pressed="${y===year}">${
      esc(label)}</button>`).join('');
  $('dgYears').querySelectorAll('.yr').forEach(b=>b.onclick=()=>{
    S.dgYear=b.dataset.y;
    drawDistrictGoals();
    $('dgYears').querySelector('[aria-pressed="true"]').focus();
  });
}

/* One goal's month table: a column per month headed by its date, the total
   on that day, and the change over the month before. July counts from where
   the year starts: the base for paid clubs, nothing for payments and
   distinguished clubs, which count afresh each year. */
function monthTable(k,months,at30,open){
  const num=n=>n.toLocaleString(LOC());
  const sign=n=>n>0?'+'+num(n):n<0?'\u2212'+num(-n):'0';
  const latest=open?at30:null;
  const cls=g=>g&&g===latest?' class="last"':'';
  const th=months.map(({key,g,day})=>`<th data-m="${key}"${cls(g)}>${
    esc(day.toLocaleDateString(LOC(),{month:'short',day:'numeric'}))}</th>`).join('');
  let prev=k==='paid'?at30[k].base:0;
  const total=months.map(({g})=>`<td${cls(g)}>${g?num(g[k].now):''}</td>`).join('');
  const change=months.map(({g})=>{
    // after a month with no report there is nothing to count the change from
    const was=prev; prev=g?g[k].now:null;
    return `<td${cls(g)}>${g&&was!=null?sign(g[k].now-was):''}</td>`;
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

/* Where each tick's number sits. The numbers share one line above the bar, so
   goals only a club or two apart are spread until they can be read; the ticks
   stay where they are. */
function apart(xs){
  const gap=.06, out=[...xs];
  for(let i=1;i<out.length;i++) out[i]=Math.max(out[i],out[i-1]+gap);
  out[out.length-1]=Math.min(out[out.length-1],1);
  for(let i=out.length-2;i>=0;i--) out[i]=Math.min(out[i],out[i+1]-gap);
  return out;
}

const levelNames=()=>[T('Distinguished'),T('Select'),T("President's"),T('Smedley')];

/* The level a finished year reached: the highest all three goals met on June
   30, or none where a requirement was missed. A dash with no June 30 report. */
function levelOf(g,reqs){
  if(!g) return '\u2014';
  const met=Math.min(...['paid','payments','dist'].map(k=>g[k].goals.filter(n=>g[k].now>=n).length));
  const missed=Object.values(reqs||{}).includes(false);
  return met&&!missed?levelNames()[met-1]:T('None');
}

function goalRows(g,months,open){
  const num=n=>n.toLocaleString(LOC());
  const levels=levelNames();
  return [
    [T('Paid clubs'),'paid'],[T('Membership payments'),'payments'],[T('Distinguished clubs'),'dist']
  ].map(([label,k])=>{
    const m=g[k];
    const pos=at(m), share=x=>(x*100).toFixed(2)+'%', pct=n=>share(pos(n));
    const labs=apart(m.goals.map(pos));
    const inside=pos(m.now)>=.12, now=`<b class="dgnow">${num(m.now)}</b>`;
    return `<div class="dgrow">
      <div class="dghead"><span>${esc(label)} <small>${esc(T('base {n}',{n:num(m.base)}))}</small></span></div>
      <div class="dgtrack"><i class="dgfill" style="width:${pct(m.now)}">${inside?now:''}</i>${
        m.goals.map((n,i)=>`<i class="dgmark" data-l="${i}" style="inset-inline-start:${pct(n)}" aria-hidden="true"></i>
          <span class="dglab" data-g="${i}" style="inset-inline-start:${share(labs[i])}">${num(n)}</span>`).join('')}
        ${inside?'':`<b class="dgnow out" style="inset-inline-start:${pct(m.now)}">${num(m.now)}</b>`}</div>
      <div class="dgkey">${m.goals.map((n,i)=>
        `<span><i data-l="${i}"></i>${esc(levels[i])} <b>${num(n)}</b></span>`).join('')}</div>${monthTable(k,months,g,open)}</div>`;
  }).join('');
}

/* The district's level, then the recognition requirements the dashboard marks
   Y or N, in one row. A year did not publish every one of them; those say so
   rather than read as missed. */
function drawReqs(r={},finished,level){
  const state=k=>k in r?(r[k]?T('Complete'):finished?T('Not completed'):T('Not yet'))
    :finished?T('Not tracked'):T('Not published yet');
  $('dgReqs').innerHTML=`<span class="dgreq dglevel"><b>${esc(T('Distinguished Status'))}</b><span>${
    esc(level)}</span></span>`+[['dsp',T('District Success Plan (DSP)')],['training',T('District Officer Training')],
    ['mkt',T('Marketing Plan')],['comm',T('Communication Plan')],['ra',T('Region Advisor Meetings')]]
    .map(([k,label])=>`<span class="dgreq${r[k]?' met':''}" data-r="${k}"><b>${esc(label)}</b><span>${
      esc(state(k))}</span></span>`).join('');
}
