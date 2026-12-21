import {drawDistrictGoals} from './districtgoals.js?v=c72309585a';
import {$} from './dom.js?v=c72309585a';
import {band, esc, ink, shortYr} from './format.js?v=c72309585a';
import {T} from './i18n.js?v=c72309585a';
import {S} from './state.js?v=c72309585a';
import {drawStanding} from './standing.js?v=c72309585a';
import {drawSmall} from './smallclubs.js?v=c72309585a';
import {dprefix} from './workbooks.js?v=c72309585a';
import {asofText, fmtDate} from './livefmt.js?v=c72309585a';

/* ---------- in-year / live ---------- */
const LVL=[[10,"Smedley"],[9,"President's"],[7,"Select"],[5,"Distinguished"]];

/** A count of clubs for a tally tile: the number at full size, the word
    "clubs" beside it smaller, in whatever order the language puts them. */
export function tallyClubs(v){
  return esc(T('{n} clubs',{n:'\u0000'})).split('\u0000')
    .map(w=>w&&`<span class="tallyu">${w}</span>`).join(String(v));
}

export function drawLive(){
  const L=S.l,a=L.agg;
  $('lvPy').textContent=shortYr(L.py);
  // the snapshot date leads both in-year headings: it is the first thing an
  // area director needs before trusting a figure on either
  const up=$('lvUpd'); if(up) up.textContent=asofText();

  $('lvTally').innerHTML=[
    [T('5+ DCP points'),tallyClubs(a.dist_now),a.dist_now?'var(--green)':'var(--muted)'],
    [T('On the way to 5+ DCP'),tallyClubs(a.dist_live),'var(--ink)'],
    [T('Cannot reach Distinguished'),tallyClubs(a.dist_out),a.dist_out?'var(--red)':'var(--muted)'],
    [T('Average DCP score in the District'),a.avg_met.toFixed(2),'var(--ink)'],
    [T('Meet the membership rule'),tallyClubs(a.memok+'/'+a.clubs),'var(--ink)']
  ].map(([k,v,c])=>`<div class="tallyitem"><div class="tallyn" style="color:${ink(c)}">${v}</div>
    <div class="tallyl">${esc(k)}</div></div>`).join('');

  $('lvDl').innerHTML=(a.close||[]).map(c=>{
    const u=!c.open?0:c.days<=14?1:c.days<=60?2:0;
    return `<div class="dlrow" data-u="${u}">
      <span class="dldays">${esc(T('{n}d',{n:c.days}))}</span>
      <span class="dlname">${esc(T(c.lbl))}<small>${esc(T('closes {date}',{date:fmtDate(c.date)}))}${
        c.open?'':' · '+esc(T('opens {date}',{date:fmtDate(c.opens)}))}</small></span>
      <span class="dlcnt">${c.open?`<b>${c.clubs}</b>${esc(T('clubs short'))}`
        :`<span style="opacity:.7">${esc(T('not open yet'))}</span>`}</span></div>`;}).join('')
    ||`<p style="color:var(--muted);font-size:13.5px">${esc(T('Nothing else closes before 30 June.'))}</p>`;

  // how many clubs sit at each goal count, worst first
  const cnt={};L.clubs.filter(c=>c.md).forEach(c=>{cnt[c.met]=(cnt[c.met]||0)+1;});
  const max=Math.max(...Object.values(cnt));
  $('lvBars').innerHTML=Object.keys(cnt).map(Number).sort((x,y)=>x-y).map(k=>{
    const col=band(k);
    return `<div class="barrow"><div class="barlab">${
      esc(k===1?T('{n} goal met',{n:k}):T('{n} goals met',{n:k}))}</div>
      <div class="bartrack"><div class="barfill" style="width:${(cnt[k]/max*100).toFixed(1)}%;background:${col}"></div></div>
      <div class="barval">${cnt[k]}</div></div>`;}).join('');

  drawDistrictGoals();
  drawSmall();
  drawStanding();
  $('lvXlsx').href=`d/${S.did}/inyear.xlsx`;
  $('lvXlsx').setAttribute('download',`${dprefix()}_InYear_${L.py}.xlsx`);
  $('lvXlsxMeta').textContent=T('Excel workbook · {clubs} clubs · snapshot {date}',
    {clubs:L.clubs.length,date:asofText()});
}


