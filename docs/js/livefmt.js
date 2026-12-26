import {esc, ink} from './format.js?v=c88da66978';
import {T} from './i18n.js?v=c88da66978';
import {S} from './state.js?v=c88da66978';
import {LOC} from './lang.js?v=c88da66978';
import {cspRank} from './model/clubs.js?v=c88da66978';

/* ---------- in-year text and cells ----------
   The open year's dates, roster and membership cells, as every view that
   lists clubs prints them. Nothing here draws a section, so any module can
   use it without reaching back into the one that draws the live view. */
/* The dashboard's own snapshot date — when Toastmasters last published the
   figures, which is not when this page last built and is usually a day behind
   it. Said in the reader's locale, like every other date on the page, and
   falling back to the format the export uses if a cached document predates
   the ISO field. */
export function asofText(){
  const L=S.l; if(!L) return '\u2014';
  if(!L.asof_iso) return L.asof||'\u2014';
  return new Date(L.asof_iso+'T00:00:00')
    .toLocaleDateString(LOC(),{year:'numeric',month:'short',day:'numeric'});
}

export const fmtDate=iso=>{if(!iso)return'—';
  // built from the parts rather than parsed, so a date never slips a day on a
  // zone boundary; the month name is the locale's
  const [y,m,d]=iso.split('-').map(Number);
  return new Date(y,m-1,d).toLocaleDateString(LOC(),{day:'numeric',month:'short',year:'numeric'});};
export const daysTo=iso=>{if(!iso)return null;
  return Math.round((new Date(iso+'T00:00:00')-new Date(S.l.today+'T00:00:00'))/864e5);};

/* The board and the five-year table both list clubs the district has since
   lost. live.json carries today's roster, so a club absent from it is no
   longer the district's — closed, merged or moved out. The two files are
   fetched independently, so until live.json lands nothing is marked: an
   unmarked club is never a wrong claim, a marked one would be. */
export function goneFromRoster(n){
  if(!S.l||!S.l.clubs) return false;
  if(!S.roster) S.roster=new Set(S.l.clubs.map(c=>c.n));
  return !S.roster.has(n);
}
/* A function, not a constant: the catalogue is not loaded when this file is
   evaluated, only by the time anything draws. */
export const goneNote=()=>T('no longer in the district roster');

/* The best level whose membership requirement a club meets, in words. */
const memRule=level=>level?T(', meets the membership rule for {level}',{level:T(level)})
  :T(', short of 20 members and of +3 net growth');

/* Members, at the right of each board row. The lamp is the signal and this is
   the number an area director reaches for next: how big is the club, and is it
   growing. It reads as reference rather than alarm, so the count stays ink and
   only the direction of travel carries colour \u2014 the same deal the in-year
   table makes. A finished year never recorded whether the club met the
   membership rule, so only the open year's tooltip says. */
export function memWord(md,ng,memok,level){
  if(md==null) return '';
  const g=(ng==null||ng===0)?''
    :ng>0?T(', up {n}',{n:Math.abs(ng)}):T(', down {n}',{n:Math.abs(ng)});
  // one member and many are different words in most languages, and in some
  // the number itself changes the ending, so the whole phrase is translated
  return (md===1?T(' \u2014 {n} member',{n:md}):T(' \u2014 {n} members',{n:md}))+g+(memok==null?'':memRule(level));
}

/* Net growth as the cells print it: '+3' green, '-2' red, and nothing for no
   change, or "23" and "0" read as "230". */
const growth=ng=>[(ng==null||ng===0)?'':(ng>0?'+'+ng:String(ng)),
  ng>0?'var(--green)':ng<0?'var(--red)':'var(--muted)'];

export function memCell2(r){
  if(r.md==null) return '<span class="cm"></span>';
  const [g,gcol]=growth(r.ng);
  return `<span class="cm" aria-hidden="true"><b>${r.md}</b>`+
    `<i style="color:${ink(gcol)}">${g}</i></span>`;
}

export function memCell(c){
  if(c.md==null) return '<span class="lvmem"><span class="memn" style="color:var(--muted)">—</span></span>';
  // the count is ink; only the direction of travel carries colour, and it sits
  // in a fixed box so the counts stay in one column whether or not it is there
  const [g,gcol]=growth(c.ng);
  const vars={n:c.md,base:c.mb};
  const tip=c.memok==null?T('{n} members, base {base}',vars)
    :T('{n} members now, base {base}',vars)+memRule(c.memlv);
  return `<span class="lvmem" title="${esc(tip)}">`+
    `<span class="memn">${c.md}</span>`+
    `<span class="memg" style="color:${ink(gcol)}">${g}</span></span>`;
}
export function cspMark(v,closed){
  const r=cspRank(v);
  if(r===2) return `<span class="csp" data-v="u" title="${esc(T('Not tracked this year'))}"><span class="cspd">?</span>—</span>`;
  const y=r===0;
  // "Not yet" only reads right while the year can still change
  return `<span class="csp" data-v="${y?'y':'n'}"><span class="cspd">${y?'\u2713':'\u2715'}</span>${
    esc(y?T('Submitted'):(closed?T('Not submitted'):T('Not yet')))}</span>`;
}
