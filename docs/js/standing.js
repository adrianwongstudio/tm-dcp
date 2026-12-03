import {$, S, T, coachMark, esc, coachCells} from './core.js?v=bc9364807d';
import {LOC} from './lang.js?v=bc9364807d';
import {openClub} from './smallclubs.js?v=bc9364807d';
import {buildXlsx, dprefix, saveBlob} from './workbooks.js?v=bc9364807d';

/* ---------- dues, officer lists, success plan ----------
   standing.json holds one row per club and report: {n, m, d, a, s, mo, y}. */
const TABLES=[
  {key:'dues',id:'dues',title:'Dues Renewals',month:true,file:'DuesRenewals'},
  {key:'officers',id:'ofl',title:'Club Officer Lists',month:true,file:'OfficerLists'},
  {key:'plan',id:'plan',title:'Club Success Plan',month:false,file:'SuccessPlan'},
];
const monthName=r=>new Date(r.y,r.mo-1).toLocaleDateString(LOC(),{month:'long',year:'numeric'});
const heads=t=>[T('Division'),T('Area'),...(t.month?[T('Month')]:[]),T('Status')];

/* Division and area as the board writes them; the report's own for a club the
   board does not have. */
function values(t,r){
  const c=S.l.clubs.find(c=>c.n===r.n)||r;
  return [c.d,c.a,...(t.month?[monthName(r)]:[]),r.s];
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
    <tbody>${rows.map(r=>`<tr data-n="${esc(r.n)}" style="cursor:pointer"><td>${esc(r.m)}${coachMark(r.n)}</td>
      ${values(t,r).map(v=>`<td>${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody>`;
  table.querySelectorAll('tbody tr').forEach(tr=>{tr.onclick=()=>openClub(tr.dataset.n);});
  $(`${t.id}Xlsx`).onclick=()=>saveBlob(xlsx(t,rows),`${dprefix()}_${t.file}.xlsx`,
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
}

function xlsx(t,rows){
  const head=[T('Club'),T('Club number'),...heads(t),T('Club coach'),T('Coach began')];
  const out=[[{v:T(t.title),s:6}],[],head.map(v=>({v,s:5})),
    ...rows.map(r=>[r.m,r.n,...values(t,r),...coachCells(r.n)])];
  const widths=[44,14,10,8,...(t.month?[18]:[]),38,34,22];
  return buildXlsx([{name:T(t.title).slice(0,31),rows:out,widths}]);
}
