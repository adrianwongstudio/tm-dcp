import {LIVE} from '../year.js?v=c88da66978';

/* The club logic that needs no page: the DCP's rules, and reading a club's
   record out of the two documents. `D` is a district's data.json (its finished
   years), `L` its live.json (the year still running); either may be null. */

/* The twelve report rows' targets. */
export const TARGETS=[4,2,2,2,1,1,4,4,4,4,1,1];
// Rows 9+10 earn one goal, and so do rows 11+12, so ten goals cover twelve rows.
export const GOALROWS=[[0],[1],[2],[3],[4],[5],[6],[7],[8,9],[10,11]];
// The goal each of the twelve rows helps earn.
export const ROWGOAL=TARGETS.map((_,r)=>GOALROWS.findIndex(rs=>rs.includes(r)));
export const GOAL10=["Level 1 awards","Level 2 awards","More Level 2 awards","Level 3 awards",
"Level 4, Path Completion or DTM","A second Level 4, PC or DTM","New members","More new members",
"Club officers trained","Dues & officer list on time"];

/* A club by number in either document, or undefined. */
export const findClub=(doc,n)=>doc&&doc.clubs?doc.clubs.find(c=>c.n===n):undefined;

/* A finished year keeps its twelve report rows, not its ten goals. A goal is
   met only when every row feeding it is: the same rule scripts/dcp.py applies,
   which agrees with the dashboard's own score on all 14,455 clubs of the open
   year. 'm' met, 'd' not. */
export function closedStates(g){
  return GOALROWS.map(rs=>rs.every(r=>g[r]!=null&&g[r]>=TARGETS[r])?'m':'d');
}

/* Recognition, best first: Smedley 0 through none 4. */
export function stRank(s){
  s=String(s||'');
  return /Smedley/.test(s)?0:/President/.test(s)?1:/Select/.test(s)?2:/Distinguished/.test(s)?3:4;
}

/* The export publishes the Club Success Plan as Y or N. 0 has a plan, 1 has
   none, 2 is a year that did not publish the column; sorts and filters lean on
   that order. */
export function cspRank(v){
  const c=String(v||'').trim().toUpperCase().slice(0,1);
  if(c==='Y') return 0;
  if(c==='N') return 1;
  return 2;
}

/* YTD member retention as LEO Board figures it: the base as a share of the base
   plus every new member added this year (report rows 7 and 8). Null when the
   club has no base to measure against. */
export function retention(c){
  if(!c.mb) return null;
  return Math.floor(100*c.mb/(c.mb+(c.v[6]||0)+(c.v[7]||0)));
}

/* The finished years the club-level views span: the district's own archive,
   or for a district created this program year, the years crosslink.py put on
   its clubs (`cyears`). */
export const clubYears=D=>{
  const d=D||{};
  return (d.years&&d.years.length)?d.years:(d.cyears||[]);
};

/* The club table's columns: every finished year, then the one still running. */
export const tableYears=(D,L)=>{
  const a=clubYears(D).slice();
  if(L&&L.py) a.push(LIVE);
  return a;
};

/* A club's record for one year: this district's own, or where it has none,
   the one the district that held the club recorded (`ay`, from crosslink.py).
   `away` names that district. */
export function clubYear(c,y,L){
  if(y===LIVE){
    const l=findClub(L,c.n);
    return l?{rec:{f:l.met,st:l.now?l.now+' Distinguished':'',mb:l.mb,md:l.md,g:l.v,csp:l.csp},
              away:null,live:true}
           :{rec:null,away:null,live:true};
  }
  const own=(c.y||{})[y];
  if(own&&own.f!=null) return {rec:own,away:null};
  const a=(c.ay||{})[y];
  return a?{rec:a,away:a.x}:{rec:null,away:null};
}

export function clubScore(c,y,L){
  const {rec,away}=clubYear(c,y,L);
  return {f:rec?rec.f:null,away};
}

/* Every club the district has had or has. The archive alone misses a club
   that joined this July, so the live roster's newcomers are added. */
export function districtClubs(D,L){
  const out=((D&&D.clubs)||[]).slice();
  const seen=new Set(out.map(c=>c.n));
  ((L&&L.clubs)||[]).forEach(l=>{
    if(seen.has(l.n)) return;
    out.push({n:l.n,m:l.m,d:l.d,a:l.a,y:{}});
  });
  return out;
}

/* The other districts a club has been in, and which years each holds, as
   {district: Set(years)}. crosslink.py writes them onto the club as `o`. */
export function awayYears(D,L,clubNo){
  const h=findClub(D,clubNo), l=findClub(L,clubNo);
  const map={};
  [(h&&h.o)||[],(l&&l.o)||[]].forEach(list=>list.forEach(pair=>{
    const d=pair[0]; map[d]=map[d]||new Set();
    (pair[1]||[]).forEach(y=>map[d].add(y));
  }));
  return map;
}

/* The twelve report rows of every club with members, for one year. */
export function goalRows(D,L,year){
  return year===LIVE?L.clubs.filter(c=>c.md).map(c=>c.v).filter(Boolean)
    :D.clubs.map(c=>c.y[year]).filter(v=>v&&v.g&&v.md).map(v=>v.g);
}

/* The percentage of those clubs that met each row's target. */
export function goalShares(rows){
  return TARGETS.map((t,j)=>rows.length
    ?rows.filter(g=>g[j]!=null&&g[j]>=t).length/rows.length*100:0);
}

/* The club table: one row per club in `year`, from whichever document holds it. */
export const tableRows=(D,L,year)=>year===LIVE?openRows(D,L):closedRows(D,L,year);

function openRows(D,L){
  const now=(L?L.clubs:[]).map(c=>({n:c.n,m:c.m,d:c.d,a:c.a,met:c.met,st:c.st,
    md:c.md,mb:c.mb,ng:c.ng,memok:c.memok,memlv:c.memlv,csp:c.csp,ceil:c.ceil,nd:c.nd,ndl:c.ndl,
    goals:(L.goals||GOAL10),short:0,gone:false,live:true}));
  /* a club the district has lost has no open year, but it is still part of
     the district's record, so it stays in the table marked off roster */
  const here=new Set(now.map(c=>c.n));
  const lost=(D?D.clubs:[]).filter(c=>!here.has(c.n)).map(c=>({n:c.n,m:c.m,d:c.d,a:c.a,
    met:null,st:null,goals:GOAL10,short:0,gone:true,live:true}));
  return now.concat(lost);
}

/* No club is marked gone until the live roster is there to say so. */
function closedRows(D,L,year){
  const roster=L&&L.clubs?new Set(L.clubs.map(c=>c.n)):null;
  const out=[];
  (D?D.clubs:[]).forEach(c=>{
    const y=c.y[year];
    if(!y||y.f==null) return;
    const st=y.g?closedStates(y.g):null;
    out.push({n:c.n,m:c.m,d:y.d||c.d,a:y.a||c.a,met:y.f,st,goals:GOAL10,
      md:y.md,mb:y.mb,ng:(y.md!=null&&y.mb!=null)?y.md-y.mb:null,memok:null,
      csp:y.csp,recog:y.st,
      /* 1,457 of 100,272 archived club-years record fewer met rows than the
         score the dashboard gave the club, almost always a blank Jun-Aug
         training row. The score is the dashboard's own and stands; the squares
         cannot account for it, and saying so beats quietly contradicting it. */
      short:st?Math.max(0,y.f-st.filter(s=>s==='m').length):0,
      gone:!!roster&&!roster.has(c.n),live:false});
  });
  return out;
}
