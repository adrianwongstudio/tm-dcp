import {districtName} from '../district.js?v=da94e33ca0';
import {coachCells, shortYr, visCells} from '../format.js?v=da94e33ca0';
import {asofText, goneFromRoster} from '../livefmt.js?v=da94e33ca0';
import {TARGETS, clubYear, clubYears, districtClubs, tableYears} from '../model/clubs.js?v=da94e33ca0';
import {S} from '../state.js?v=da94e33ca0';
import {LIVE} from '../year.js?v=da94e33ca0';
import {H, TTL, buildXlsx} from './xlsx.js?v=da94e33ca0';

/* ---------- every finished year, as a workbook ----------
   The counterpart to the in-year workbook: that one is the open year across
   the district, this is the archive. A club that transferred in carries its
   own score in the year columns, as the table does, and the row names the
   years that came from elsewhere rather than letting them pass as this
   district's. The goal-detail sheet cannot follow it there \u2014 crosslink
   carries the club's score across a district line, not its twelve rows. */
export function historyXlsx(){
  const D=S.d, L=S.l, Y=tableYears(S.d,S.l), CY=clubYears(S.d), G12=D.goals;
  const yl=y=>y===LIVE?`${shortYr(L.py)} so far`:shortYr(y);
  const list=districtClubs(S.d,S.l).sort((a,b)=>
    (a.d||'').localeCompare(b.d||'')||(a.a||'').localeCompare(b.a||'')||a.m.localeCompare(b.m));
  const sheets=[];

  const r1=[];
  r1.push([TTL(`${D.district} \u2014 every club, year by year`)]);
  r1.push([`${list.length} clubs`,`${CY.length} finished years`,
           L?`plus ${L.py} so far, snapshot ${asofText()}`:'',
           `generated ${D.generated||''}`]);
  r1.push([]);
  r1.push([H('Div'),H('Area'),H('Club No'),H('Club'),...Y.map(y=>H(yl(y))),
           H('Latest recognition'),H('Nov visit'),H('May visit'),H('Members'),H('Base'),H('Net growth'),
           H('On the roster now'),H('Years brought from another district'),
           H('Club coach'),H('Coach began')]);
  list.forEach(c=>{
    const latest=Y.slice().reverse().map(y=>clubYear(c,y,S.l).rec).find(Boolean)||{};
    const net=(latest.md!=null&&latest.mb!=null)?latest.md-latest.mb:null;
    const brought=CY.filter(y=>(c.ay||{})[y])
      .map(y=>`${shortYr(y)} ${districtName(c.ay[y].x)}`).join('; ');
    r1.push([c.d||'\u2014',c.a||'\u2014',Number(c.n),c.m,
      ...Y.map(y=>{
        const {rec,away}=clubYear(c,y,S.l);
        if(!rec||rec.f==null) return '\u2014';
        // the open year is a partial score, so it is not shaded as a result
        return {v:rec.f,s:y===LIVE?0:(away?4:(rec.f>=5?2:0))};
      }),
      latest.st||'\u2014',
      ...visCells(L&&(L.clubs.find(x=>x.n===c.n)||{}).vis),
      latest.md==null?'\u2014':latest.md, latest.mb==null?'\u2014':latest.mb,
      net==null?'\u2014':net,
      goneFromRoster(c.n)?'no':'yes', brought, ...coachCells(c.n)]);
  });
  r1.push([]);
  r1.push(['A shaded score was earned in another district. The club number survives a']);
  r1.push(['realignment and the district does not, so the score follows the club.']);
  if(L) r1.push([`The last column is ${L.py}, still running: goals met so far, not a year-end score.`]);
  sheets.push({name:'Year by year',rows:r1,
    widths:[6,7,10,38,...Y.map(()=>9),24,10,10,10,8,11,18,40,34,22]});

  const r2=[];
  r2.push([H('Div'),H('Area'),H('Club No'),H('Club'),H('Year'),H('Closed'),H('Goals met'),
           H('Recognition'),H('Members'),H('Base'),H('Net growth'),
           ...G12.map((g,j)=>H(`${g} (need ${TARGETS[j]})`)),H('Club coach'),H('Coach began')]);
  list.forEach(c=>Y.forEach(y=>{
    const {rec:d}=clubYear(c,y,S.l); if(!d) return;
    const net=(d.md!=null&&d.mb!=null)?d.md-d.mb:null;
    r2.push([d.d||c.d||'\u2014',d.a||c.a||'\u2014',Number(c.n),c.m,
      y===LIVE?L.py:y, y===LIVE?'no':'yes',
      d.f==null?'\u2014':d.f, d.st||'\u2014',
      d.md==null?'\u2014':d.md, d.mb==null?'\u2014':d.mb, net==null?'\u2014':net,
      ...G12.map((g,j)=>{
        const v=d.g?d.g[j]:null, need=TARGETS[j];
        return v==null?'\u2014':{v,s:v>=need?2:3};
      }),...coachCells(c.n)]);
  }));
  sheets.push({name:'Goal detail',rows:r2,
    widths:[6,7,10,38,11,9,10,24,10,8,11,...G12.map(()=>13),34,22]});

  return buildXlsx(sheets);
}
