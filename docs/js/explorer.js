import {$} from './dom.js?v=19537b82d4';
import {T} from './i18n.js?v=19537b82d4';
import {S} from './state.js?v=19537b82d4';
import {dprefix} from './district.js?v=19537b82d4';
import {historyXlsx} from './workbooks/history.js?v=19537b82d4';
import {saveBlob} from './workbooks/xlsx.js?v=19537b82d4';
import {clubYear, districtClubs, tableYears} from './model/clubs.js?v=19537b82d4';

/* ---------- explorer ---------- */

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
