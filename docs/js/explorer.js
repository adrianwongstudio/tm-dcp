import {$} from './dom.js?v=3d205967e5';
import {T} from './i18n.js?v=4c3c02f080';
import {S} from './state.js?v=3d205967e5';
import {dprefix, historyXlsx, saveBlob} from './workbooks.js?v=3d205967e5';
import {clubYear, districtClubs, tableYears} from './model/clubs.js?v=3d205967e5';

/* ---------- explorer ---------- */
export const districtName=did=>{
  const e=S.index&&S.index.districts&&S.index.districts[did];
  return (e&&e.name)||`District ${did}`;
};

/* The workbook that carries every club's run, year by year. The table it used
   to sit under now lives in the club table beside the board, which draws the
   same scores as a trace. */
export function wireHistory(){
  const hb=$('histXlsx'); if(!hb) return;
  const all=districtClubs(S.d,S.l), Y=tableYears(S.d,S.l);
  hb.onclick=()=>saveBlob(historyXlsx(),
    `${dprefix()}_YearByYear.xlsx`,
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
  const rows=all.reduce((n,c)=>n+Y.filter(y=>clubYear(c,y,S.l).rec).length,0);
  const m=$('histMeta');
  if(m) m.textContent=Y.length===1
    ? T('Excel workbook · {clubs} clubs · {pairs} club-years · {years} year',
        {clubs:all.length,pairs:rows,years:Y.length})
    : T('Excel workbook · {clubs} clubs · {pairs} club-years · {years} years',
        {clubs:all.length,pairs:rows,years:Y.length});
}
