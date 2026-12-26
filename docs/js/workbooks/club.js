import {districtName} from '../district.js?v=c88da66978';
import {fetchAway} from '../away.js?v=c88da66978';
import {shortYr, visCells} from '../format.js?v=c88da66978';
import {asofText, fmtDate} from '../livefmt.js?v=c88da66978';
import {GOAL10, GOALROWS, ROWGOAL, TARGETS, clubYears, findClub} from '../model/clubs.js?v=c88da66978';
import {S} from '../state.js?v=c88da66978';
import {B, H, TTL, buildXlsx} from './xlsx.js?v=c88da66978';

/* ---------- one club, as a workbook ----------
   What an area director opens next to a club officer: where the club stands
   in the open year, which goals are still reachable, and the five closed
   years behind it. */

/* Every finished year this club has, wherever it was earned, oldest first.
   Three sources in order of authority: this district's own archive, the
   records crosslink carried onto it, and any other district's document handed
   in by the caller.

   The third matters for a club that transferred in this program year. Its new
   district has no archive row for it at all \u2014 4,664 such clubs in the thirty
   districts created this year and 1,204 more in established ones \u2014 while the
   drawer has been showing those years as chips the whole time. A workbook that
   said "no finished years" was contradicting the screen it came from. */
function clubHistory(ref,D,away){
  const hist=findClub(D,ref.n);
  const out={};
  clubYears(D).forEach(y=>{
    const r=hist&&(hist.y||{})[y];
    if(r&&r.f!=null) out[y]={rec:r,from:null};
  });
  Object.keys((hist&&hist.ay)||{}).forEach(y=>{
    if(!out[y]) out[y]={rec:hist.ay[y],from:hist.ay[y].x};
  });
  Object.keys(away||{}).forEach(src=>{
    const doc=away[src];
    const rec=findClub(doc,ref.n);
    if(!rec) return;
    Object.keys(rec.y||{}).forEach(y=>{
      const r=rec.y[y];
      if(!out[y]&&r&&r.f!=null) out[y]={rec:r,from:src};
    });
  });
  return Object.keys(out).sort().map(y=>({y,rec:out[y].rec,from:out[y].from}));
}

/* The other districts' documents this club's workbook needs. Only fetched when
   the district's own archive has nothing for the club, which is the only case
   that needs them; everywhere else crosslink has already carried the records. */
export function clubAwayDocs(ref,D){
  const hist=findClub(D,ref.n);
  const own=hist&&((D.years||[]).some(y=>(hist.y||{})[y])||Object.keys(hist.ay||{}).length);
  const o=(hist&&hist.o)||ref.o||[];
  if(own||!o.length) return Promise.resolve(null);
  const srcs=[...new Set(o.map(p=>p[0]))];
  return Promise.all(srcs.map(d=>fetchAway(d).then(r=>[d,r.d]).catch(()=>[d,null])))
    .then(pairs=>{const m={};pairs.forEach(([d,doc])=>{if(doc)m[d]=doc;});return m;});
}

/* One club, as a workbook: what it still has to do this year, then its run of
   finished years. `ref` need only carry a club number - the history record and
   the live one are both looked up, so this works from either drawer, and from
   a district that has no finished years at all. */
export function clubXlsx(ref,D,L,away){
  D=D||S.d; L=L===undefined?S.l:L;
  const live=findClub(L,ref.n);
  const hist=findClub(D,ref.n);
  const c=hist||ref;
  const Y=hist?(D.years||[]):[];
  const G12=(D&&D.goals)||(L&&L.rows)||[];
  const rows=[];
  rows.push([TTL(c.m)]);
  rows.push([`Club ${Number(c.n)}`,`Division ${c.d||'\u2014'}`,`Area ${c.a||'\u2014'}`]);
  (S.coaches[c.n]||[]).forEach(([name,began])=>rows.push(['Club coach',name,`began ${began}`]));
  rows.push([]);

  if(live){
    const TG=L.targets||TARGETS, g10=L.goals||GOAL10, r12=L.rows||G12;
    /* Every goal the club has not met yet, with the shortfall spelled out per
       report row: a paired goal can be half done, and "4 more" against the
       wrong window is advice a club cannot act on. */
    /* a club electing once a year had to file its officer list before the year began */
    const actBy=r=>r===11&&!live.twice?`${L.py.slice(0,4)}-06-30`:L.acts[r];
    const todo=[],shut=[];
    g10.forEach((g,j)=>{
      if(live.st[j]==='m') return;
      const short=(GOALROWS[j]||[]).map(r=>{
        const have=live.v[r]??0, need=TG[r];
        return have>=need?null:{r,have,need,gap:need-have};
      }).filter(Boolean);
      if(!short.length) return;
      const pair=(GOALROWS[j]||[]).length>1;
      const rec={g,
        what:short.map(s=>pair?`${r12[s.r]}: ${s.gap} more`:`${s.gap} more`).join(' \u00b7 '),
        have:short.map(s=>s.have).join(' / '),
        need:short.map(s=>s.need).join(' / '),
        by:fmtDate(short.map(s=>actBy(s.r)).filter(Boolean).sort()[0])};
      (live.st[j]==='d'?shut:todo).push(rec);
    });

    rows.push([B(`What is left this year \u2014 ${L.py}`)]);
    rows.push([`${L.days} days to 30 June ${L.py.slice(-4)}. ${live.met} of 10 goals met so far. `+
      `Best still possible: ${live.best?live.best+' Distinguished':'no recognition'}. `+
      `Snapshot ${asofText()}.`]);
    rows.push([]);
    if(todo.length){
      rows.push([H('Goal'),H('Still needed'),H('To date'),H('Needs'),H('Act by')]);
      todo.forEach(r=>rows.push([r.g,r.what,r.have,r.need,r.by]));
    }else{
      rows.push(['Nothing is outstanding on a goal that is still open.']);
    }
    rows.push([]);
    if(shut.length){
      rows.push([B('No longer possible this year')]);
      rows.push([H('Goal'),H('Short by'),H('Window closed')]);
      shut.forEach(r=>rows.push([{v:r.g,s:3},{v:r.what,s:3},{v:r.by,s:3}]));
      rows.push([]);
    }
    if(live.vis){
      rows.push([B('Area director visits')]);
      rows.push([H('November'),H('May')]);
      rows.push(visCells(live.vis));
      rows.push([]);
    }
    rows.push([B('Membership')]);
    rows.push([`${live.md} members against a base of ${live.mb}, ${
      live.ng>0?'+':''}${live.ng} net. `+(live.memok
        ?`Meets the membership rule for ${live.memlv}.`
        :'Short of the membership rule \u2014 20 members, or three net new \u2014 which gates every recognition level, whatever the goal count.')]);
    rows.push(["Distinguished needs 20 members or three net new, Select 20 or five net new, President's 20, Smedley 25."]);
    rows.push([]);

    rows.push([B(`Every goal, ${L.py}`)]);
    rows.push([H('Goal'),H('Needs'),H('To date'),H('Status'),H('Act by')]);
    // the twelve printed rows, mapped onto the ten goals they earn
    (r12||[]).forEach((g,j)=>{
      const need=TG[j], v=live.v[j], st=live.st[ROWGOAL[j]];
      const met=v!=null&&v>=need;
      const style=met?2:(st==='d'?4:3);
      rows.push([{v:g,s:style},{v:need,s:style},{v:v==null?'\u2014':v,s:style},
        {v:met?'met':(st==='d'?'window closed':'still reachable'),s:style},
        {v:met?'':fmtDate(actBy(j)),s:style}]);
    });
    rows.push([]);
    rows.push(['Rows 9 and 10 together earn one goal, and so do rows 11 and 12.']);
    rows.push([`That is why "goals met" is ${live.met} of 10, not a count of ticks above.`]);
    rows.push([]);
  }

  rows.push([B('Year by year')]);
  const held=clubHistory(ref,D,away);
  if(!held.length){
    rows.push([(D&&D.years||[]).length
      ? `No finished years for this club. ${(D&&D.district)||'This district'} has an archive back to ${
          D.years[0]}, no year in it records this club, and no other district holds one either.`
      : `No finished years. ${(D&&D.district)||'This district'} was created for ${
          (L&&L.py)||'the year now running'}, and Toastmasters fills a district's archive only once a program year has closed.`]);
    rows.push([]);
  }else{
    rows.push([H('Year'),H('Goals met'),H('Status'),H('Members'),H('Base'),H('Net growth'),H('Recorded by')]);
    held.forEach(({y,rec:d,from})=>{
      const net=(d.md!=null&&d.mb!=null)?d.md-d.mb:null;
      const s=from?4:0;
      rows.push([{v:y,s},{v:d.f==null?'\u2014':d.f,s},{v:d.st||'\u2014',s},
                 {v:d.md==null?'\u2014':d.md,s},{v:d.mb==null?'\u2014':d.mb,s},
                 {v:net==null?'\u2014':net,s},
                 {v:from?districtName(from):(D&&D.district)||'this district',s}]);
    });
    rows.push([]);
    rows.push([B('Goal detail, year by year')]);
    rows.push([H('Goal'),H('Needs'),...held.map(h=>H(shortYr(h.y)))]);
    G12.forEach((g,j)=>{
      const need=TARGETS[j];
      rows.push([g,need,...held.map(({rec:d})=>{
        if(!d||!d.g)return '';
        const v=d.g[j];
        return {v:v==null?'\u2014':v,s:(v!=null&&v>=need)?2:3};
      })]);
    });
    rows.push([]);
    if(held.some(h=>h.from)){
      rows.push(['A shaded year was earned in another district. The club number survives a']);
      rows.push(['realignment and the district does not, so the record follows the club.']);
      rows.push([]);
    }
  }
  rows.push(['Source: dashboards.toastmasters.org \u00b7 '+(L?L.generated:'')]);

  const widths=[46,30,11,17,12,10,13,22];
  return buildXlsx([{name:'Club',rows,widths}]);
}
