import {$} from './dom.js?v=4c9695d523';
import {coachMark, esc, coachCells} from './format.js?v=4c9695d523';
import {T} from './i18n.js?v=4c9695d523';
import {S} from './state.js?v=4c9695d523';
import {openDetail, openLiveDetail} from './detail.js?v=4c9695d523';
import {buildXlsx, dprefix, saveBlob} from './workbooks.js?v=4c9695d523';

/* ---------- clubs under 8 members on October 1st ----------
   live.json's oct1 block: [this year, last year] member counts per club, for
   every club short this year. A null last-year count means the club was not on
   that report.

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
const base=n=>(S.l.clubs.find(c=>c.n===n)||{}).mb;

/* The open year first, as the club search does; a club that has left the live
   roster has only its finished years to open. */
export function openClub(n){
  if(S.l.clubs.some(c=>c.n===n)) return openLiveDetail(n);
  const i=(S.d.clubs||[]).findIndex(c=>c.n===n);
  if(i>=0) openDetail(i);
}

export function drawSmall(){
  const o=S.l.oct1, sec=$('small8');
  if(!o){sec.hidden=true;return;}
  sec.hidden=false;
  const [y0,y1]=o.years;
  $('s8Chip').textContent=T('{n} clubs',{n:o.clubs.length});
  $('s8Table').innerHTML=`<thead><tr><th>${esc(T('Club'))}</th><th>${esc(T('Division'))}</th><th>${esc(T('Area'))}</th>
    <th class="num">${esc(T('Base'))}</th>
    <th class="num">${esc(T('Oct 1st {y}',{y:y0}))}</th><th class="num">${esc(T('Oct 1st {y}',{y:y1}))}</th></tr></thead>
    <tbody>${o.clubs.map(c=>`<tr data-n="${esc(c.n)}" style="cursor:pointer"><td>${esc(c.m)}${coachMark(c.n)}</td><td>${esc(c.d)}</td><td>${esc(c.a)}</td>
      ${cell(base(c.n),o.limit)}${cell(c.c[0],o.limit)}${cell(c.c[1],o.limit)}</tr>`).join('')}</tbody>`;
  $('s8Table').querySelectorAll('tbody tr').forEach(tr=>{tr.onclick=()=>openClub(tr.dataset.n);});
  $('s8Xlsx').onclick=()=>saveBlob(smallXlsx(o),`${dprefix()}_BelowEight_Oct1_${y0}.xlsx`,
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
}

function smallXlsx(o){
  const [y0,y1]=o.years, H=t=>({v:t,s:5});
  const rows=[[{v:T('Clubs Below Eight Members'),s:6}],[],
    [H(T('Club')),H(T('Club number')),H(T('Division')),H(T('Area')),H(T('Base')),
     H(T('Oct 1st {y}',{y:y0})),H(T('Oct 1st {y}',{y:y1})),H(T('Club coach')),H(T('Coach began'))],
    ...o.clubs.map(c=>[c.m,c.n,c.d,c.a,xcell(base(c.n),o.limit),
      ...c.c.map(n=>xcell(n,o.limit)),...coachCells(c.n)])];
  /* The sheet name is translated like the rest of the workbook, which is what
     standing.js already does with its table titles. It is a short form rather
     than the section heading: "Clubs Below Eight Members" runs to 38 characters
     in German and 34 in Arabic, over the 31 Excel allows, so reusing that key
     would have cost the end of the name in two languages. sheetName() in
     workbooks.js caps and cleans whatever arrives here, and
     scripts/i18n_extract.py --check fails on a translation over the limit. */
  return buildXlsx([{name:T('Below Eight on Oct 1'),rows,
    widths:[44,14,10,8,16,16,16,34,22]}]);
}
