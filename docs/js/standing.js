import {$} from './dom.js?v=ce8892f89f';
import {coachMark, esc, coachCells} from './format.js?v=ce8892f89f';
import {T} from './i18n.js?v=ce8892f89f';
import {S} from './state.js?v=ce8892f89f';
import {LOC} from './lang.js?v=ce8892f89f';
import {openClub} from './smallclubs.js?v=ce8892f89f';
import {dprefix} from './district.js?v=ce8892f89f';
import {findClub} from './model/clubs.js?v=ce8892f89f';
import {buildXlsx, saveBlob} from './workbooks/xlsx.js?v=ce8892f89f';

/* ---------- dues, officer lists, success plan ----------
   standing.json holds one row per club and report: {n, m, d, a, s, mo, y}. */
const TABLES=[
  {key:'dues',id:'dues',title:'Dues Renewals',month:true,file:'DuesRenewals'},
  {key:'officers',id:'ofl',title:'Club Officer Lists',month:true,file:'OfficerLists'},
  {key:'plan',id:'plan',title:'Club Success Plan',month:false,file:'SuccessPlan'},
];
const monthName=r=>new Date(r.y,r.mo-1).toLocaleDateString(LOC(),{month:'long',year:'numeric'});
const heads=t=>[T('Division'),T('Area'),...(t.month?[T('Month')]:[]),T('Status')];

/* The daily reports answer in English and standing.json keeps the status as the
   report wrote it, so it is mapped here: the Status column was the one part of
   these three tables that stayed English in every other language, and
   i18n_extract cannot see a string that arrives in the data. These are the
   report's own words, kept verbatim as catalogue keys, so the English column
   still reads like the report a district officer has open beside it. ARRAYS in
   scripts/i18n_extract.py names this array so the keys are collected.
   An unmapped status is shown as it arrived, which reads as untranslated
   rather than as missing. */
const STATUS=['Renewals not here','Low - Minimum requirement not yet met',
  'Ineligible - Minimum requirement not yet met',
  'List Not Here','Not Submitted'];

/* "New Club" carries the charter date, which the report writes US-style
   (11/10/2026). That reads as a different day to most of the board's readers,
   so the date is parsed and formatted through LOC() like every other date. */
function statusText(s){
  if(s.startsWith('New Club')){
    const m=s.match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/);
    return m?T('New club, chartered {date}',{date:new Date(+m[3],+m[1]-1,+m[2])
      .toLocaleDateString(LOC(),{year:'numeric',month:'long',day:'numeric'})}):T('New club');
  }
  const hit=STATUS.find(k=>s.startsWith(k));
  return hit?T(hit):s;
}

/* Division and area as the board writes them; the report's own for a club the
   board does not have. */
function values(t,r,raw){
  const c=findClub(S.l,r.n)||r;
  return [c.d,c.a,...(t.month?[monthName(r)]:[]),raw?r.s:statusText(r.s)];
}

export function drawStanding(){
  if(!S.standing) return;
  TABLES.forEach(t=>draw(t,S.standing[t.key]));
}

function draw(t,rows){
  $(t.id).hidden=false;
  $(`${t.id}Chip`).textContent=T('{n} clubs',{n:new Set(rows.map(r=>r.n)).size});
  const table=$(`${t.id}Table`);
  table.innerHTML=`<thead><tr>${[T('Club'),...heads(t)].map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead>
    <tbody>${rows.map(r=>`<tr data-n="${esc(r.n)}" style="cursor:pointer"><td><button class="rowbtn" type="button" translate="no">${esc(r.m)}${coachMark(r.n)}</button></td>
      ${values(t,r).map(v=>`<td>${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody>`;
  table.querySelectorAll('tbody tr').forEach(tr=>{tr.onclick=()=>openClub(tr.dataset.n);});
  $(`${t.id}Xlsx`).onclick=()=>saveBlob(xlsx(t,rows),`${dprefix()}_${t.file}.xlsx`,
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
}

function xlsx(t,rows){
  const head=[T('Club'),T('Club number'),...heads(t),T('Club coach'),T('Coach began')];
  const out=[[{v:T(t.title),s:6}],[],head.map(v=>({v,s:5})),
    ...rows.map(r=>[r.m,r.n,...values(t,r,true),...coachCells(r.n)])];
  const widths=[44,14,10,8,...(t.month?[18]:[]),38,34,22];
  return buildXlsx([{name:T(t.title),rows:out,widths}]);
}
