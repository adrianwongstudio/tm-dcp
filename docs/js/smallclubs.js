import {$} from './dom.js?v=c005d85724';
import {coachMark, esc, coachCells} from './format.js?v=c005d85724';
import {T} from './i18n.js?v=c005d85724';
import {S} from './state.js?v=c005d85724';
import {openDetail, openLiveDetail} from './detail.js?v=c005d85724';
import {dprefix} from './district.js?v=c005d85724';
import {findClub} from './model/clubs.js?v=c005d85724';
import {buildXlsx, saveBlob} from './workbooks/xlsx.js?v=c005d85724';

/* ---------- clubs under 12 members ----------
   Current membership picks the list. live.json's oct1 block adds the October 1st
   counts, [this year, last year], for every club short now or then. A null count
   means the club was not on that report.

   The table is named for what it counts, not for a status. Policy 2.0 section 4
   makes a club paid and in good standing when World Headquarters has dues for
   at least eight members, three of them members in the previous renewal
   period — a second test this table never checks, and one the Dues Renewals
   table is closer to. Toastmasters' own deficient-club reports measure the
   start-of-year base rather than a current count. A title borrowing either term
   would promise a list this one does not hold. */
const cell=(n,limit)=>n==null?'<td class="num none">—</td>'
  :`<td class="num${n<limit?' low':''}">${n}</td>`;
const xcell=(n,limit)=>n==null?'':{v:n,s:n<limit?3:0};

/* The membership base is the club's paid membership on 30 June: fixed for the
   whole program year and already on the live club row, so it is read there
   rather than carried a second time in the oct1 block. The column then shows up
   in every district without rebuilding a single live.json. A base under the
   limit says the club was already short when the year began, which is the
   distinction the house reports draw across two separate lists. */
const base=n=>(findClub(S.l,n)||{}).mb;

const members=n=>(findClub(S.l,n)||{}).md;

/* A club with no members is not running, and is left out as everywhere else. */
const atRisk=o=>o.clubs.filter(c=>members(c.n)>0&&members(c.n)<o.limit);

/* The open year first, as the club search does; a club that has left the live
   roster has only its finished years to open. */
export function openClub(n){
  if(findClub(S.l,n)) return openLiveDetail(n);
  openDetail(n);
}

export function drawSmall(){
  const o=S.l.oct1, sec=$('small8');
  if(!o){sec.hidden=true;return;}
  sec.hidden=false;
  const [y0,y1]=o.years, clubs=atRisk(o);
  $('s8Chip').textContent=T('{n} clubs',{n:clubs.length});
  $('s8Table').innerHTML=`<thead><tr><th>${esc(T('Club'))}</th><th>${esc(T('Division'))}</th><th>${esc(T('Area'))}</th>
    <th class="num">${esc(T('Members'))}</th><th class="num">${esc(T('Base'))}</th>
    <th class="num">${esc(T('Oct 1st {y}',{y:y0}))}</th><th class="num">${esc(T('Oct 1st {y}',{y:y1}))}</th></tr></thead>
    <tbody>${clubs.map(c=>`<tr data-n="${esc(c.n)}" style="cursor:pointer"><td><button class="rowbtn" type="button" translate="no">${esc(c.m)}${coachMark(c.n)}</button></td><td>${esc(c.d)}</td><td>${esc(c.a)}</td>
      <td class="num">${members(c.n)}</td>${cell(base(c.n),o.limit)}${cell(c.c[0],o.limit)}${cell(c.c[1],o.limit)}</tr>`).join('')}</tbody>`;
  $('s8Table').querySelectorAll('tbody tr').forEach(tr=>{tr.onclick=()=>openClub(tr.dataset.n);});
  $('s8Xlsx').onclick=()=>saveBlob(smallXlsx(o),`${dprefix()}_AtRisk_${y0}.xlsx`,
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
}

function smallXlsx(o){
  const [y0,y1]=o.years, H=t=>({v:t,s:5});
  const rows=[[{v:T('At-Risk Clubs'),s:6}],[],
    [H(T('Club')),H(T('Club number')),H(T('Division')),H(T('Area')),H(T('Members')),H(T('Base')),
     H(T('Oct 1st {y}',{y:y0})),H(T('Oct 1st {y}',{y:y1})),H(T('Club coach')),H(T('Coach began'))],
    ...atRisk(o).map(c=>[c.m,c.n,c.d,c.a,members(c.n),xcell(base(c.n),o.limit),
      ...c.c.map(n=>xcell(n,o.limit)),...coachCells(c.n)])];
  /* The sheet name is translated like the rest of the workbook. It says what the
     sheet counts, so it keeps its own key rather than the section heading.
     scripts/i18n_extract.py --check fails on a translation over Excel's 31. */
  return buildXlsx([{name:T('Fewer Than 12 Members'),rows,
    widths:[44,14,10,8,16,16,16,16,34,22]}]);
}
