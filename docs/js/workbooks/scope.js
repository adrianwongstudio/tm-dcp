import {dprefix} from '../district.js?v=da94e33ca0';
import {coachCells, shortYr, visCells} from '../format.js?v=da94e33ca0';
import {asofText, fmtDate} from '../livefmt.js?v=da94e33ca0';
import {TARGETS, clubYear, clubYears} from '../model/clubs.js?v=da94e33ca0';
import {S} from '../state.js?v=da94e33ca0';
import {B, H, TTL, buildXlsx, saveBlob} from './xlsx.js?v=da94e33ca0';

/* ---------- an area or a division, as a workbook ----------
   The district file is too wide for one conversation and a single club is too
   narrow for a director's patch. This is the middle: every club they are
   responsible for, and the windows about to shut on them. */
function scopeXlsx(kind,label,clubs){
  const L=S.l, Y=clubYears(S.d), G12=S.d.goals, TG=(L&&L.targets)||TARGETS;
  const live=c=>L?L.clubs.find(x=>x.n===c.n):null;
  const inScope=clubs.slice().sort((a,b)=>
    (a.a||'').localeCompare(b.a||'')||a.m.localeCompare(b.m));
  const lv=inScope.map(live).filter(Boolean);
  const sheets=[];

  /* --- clubs --- */
  const r1=[];
  r1.push([TTL(`${kind} ${label}`)]);
  r1.push([`${inScope.length} clubs`,
           L?`open year ${L.py}`:'',
           L?`dashboard snapshot ${asofText()}`:'',
           L?`${L.days} days to 30 June`:'']);
  // clubs realign between program years; a director wants the current list,
  // but should be told when it differs from the board they clicked from
  if(L){
    const yr=Y[Y.length-1];
    const moved=inScope.filter(c=>{
      const l=live(c); if(!l)return false;
      return kind==='Division' ? (c.d||'—')!==(l.d||'—')
                               : (c.d||'—')+(c.a||'—')!==(l.d||'—')+(l.a||'—');
    });
    r1.push([`Roster as it stands in ${L.py}.`]);
    if(moved.length) r1.push([`${moved.length} of these were listed elsewhere in ${yr}: `+
      moved.map(c=>`${c.m} (was ${c.d||'—'}/${c.a||'—'})`).join('; ')]);
  }
  if(lv.length){
    const avg=(lv.reduce((n,c)=>n+c.met,0)/lv.length).toFixed(2);
    r1.push([`Average goals met ${avg}`,
      `5+ DCP points ${lv.filter(c=>c.met>=5).length}`,
      `On the way to 5+ DCP ${lv.filter(c=>c.met<5&&!c.out).length}`,
      `No longer able to ${lv.filter(c=>c.out).length}`]);
  }
  r1.push([]);
  r1.push([H('Area'),H('Club No'),H('Club'),H('Goals met'),H('Of'),H('Ceiling'),
    H('Best still possible'),H('Nov visit'),H('May visit'),H('Members'),H('Base'),H('Net growth'),
    H('Meets membership rule'),H('Next deadline'),H('What closes then'),
    ...G12.map((g,j)=>H(`${g} (need ${TG[j]})`)),H('Club coach'),H('Coach began')]);
  inScope.forEach(c=>{
    const l=live(c);
    if(!l){ r1.push([c.a,Number(c.n),c.m,'no current data']); return; }
    const OWNER=[0,1,2,3,4,5,6,7,8,8,9,9];
    r1.push([l.a||c.a,Number(c.n),c.m,{v:l.met,s:1},10,
      {v:l.ceil,s:l.ceil<5?3:0},l.best||'none',...visCells(l.vis),l.md,l.mb,l.ng,
      {v:l.memok?'yes':'no',s:l.memok?0:3},
      l.nd?fmtDate(l.nd):'',l.ndl||'',
      ...G12.map((g,j)=>{
        const v=l.v[j],need=TG[j],met=v!=null&&v>=need;
        const st=l.st[OWNER[j]];
        return {v:v==null?'—':v,s:met?2:(st==='d'?4:3)};
      }),...coachCells(c.n)]);
  });
  sheets.push({name:'Clubs',rows:r1,
    widths:[7,10,36,10,6,9,17,10,10,10,8,11,20,14,26,...G12.map(()=>13),34,22]});

  /* --- the windows about to shut, and who is short --- */
  if(L&&L.agg.close&&L.agg.close.length){
    const ROWIDX={'Officers trained Jun-Aug':8,'Officers trained Nov-Feb':9,
                  'Renewal dues on time':10,'Officer list on time':11};
    const r2=[];
    r2.push([TTL('What shuts next')]);
    r2.push(['A goal here cannot be recovered once its window closes.']);
    r2.push([]);
    L.agg.close.forEach(w=>{
      const j=ROWIDX[w.lbl]; if(j==null)return;
      const short=lv.filter(c=>c.v[j]!=null&&c.v[j]<TG[j]);
      r2.push([B(w.lbl),
        w.open?`closes ${fmtDate(w.date)} — ${w.days} days`
              :`opens ${fmtDate(w.opens)}, closes ${fmtDate(w.date)}`,
        `${short.length} of ${lv.length} clubs short`]);
      if(!w.open){ r2.push(['','This window has not opened yet.']); r2.push([]); return; }
      if(!short.length){ r2.push(['','Every club here has met it.']); r2.push([]); return; }
      r2.push([H('Area'),H('Club'),H('Has'),H('Needs'),H('Short by'),H('Club coach'),H('Coach began')]);
      short.sort((a,b)=>(a.a||'').localeCompare(b.a||'')||a.m.localeCompare(b.m))
        .forEach(c=>r2.push([c.a,c.m,{v:c.v[j],s:3},TG[j],{v:TG[j]-c.v[j],s:3},...coachCells(c.n)]));
      r2.push([]);
    });
    sheets.push({name:'What shuts next',rows:r2,widths:[8,38,10,10,11,34,22]});
  }

  /* --- the closed years behind them --- */
  if(!Y.length) return buildXlsx(sheets);
  const r3=[], last=Y[Y.length-1];
  r3.push([TTL('Year-end goals met')]);
  r3.push(['A grey score was earned in another district.']);
  r3.push([H('Area'),H('Club'),...Y.map(y=>H(shortYr(y))),H(`Status ${shortYr(last)}`),H('Club coach'),H('Coach began')]);
  inScope.forEach(c=>{
    const l=live(c);
    r3.push([(l&&l.a)||c.a,c.m,...Y.map(y=>{
      const {rec,away}=clubYear(c,y,L);
      return !rec||rec.f==null?'—':{v:rec.f,s:away?4:rec.f>=5?2:3};
    }),(clubYear(c,last,L).rec||{}).st||'—',...coachCells(c.n)]);
  });
  sheets.push({name:'Five years',rows:r3,widths:[8,38,...Y.map(()=>9),26,34,22]});

  return buildXlsx(sheets);
}

export function scopeDownload(kind,label,clubs){
  saveBlob(scopeXlsx(kind,label,clubs),
    `${dprefix()}_${kind}_${String(label).replace(/[^A-Za-z0-9]+/g,'')}_DCP.xlsx`,
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
}
