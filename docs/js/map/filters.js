import {$, sayCount} from '../dom.js?v=ce8892f89f';
import {esc} from '../format.js?v=ce8892f89f';
import {T} from '../i18n.js?v=ce8892f89f';
import {LOC} from '../lang.js?v=ce8892f89f';
import {placedClubs, unplacedClubs} from '../model/places.js?v=ce8892f89f';
import {S} from '../state.js?v=ce8892f89f';
import {byName} from './marks.js?v=ce8892f89f';

/* What the reader picked. The pins, the chip's count and the lists all read it
   through the two functions below, which is what stops them disagreeing: every
   filter narrows the same set rather than its own copy. */
const F={div:'',q:'',restrict:'',online:false};
let redraw=()=>{};

export const shownPlaced=()=>placedClubs(S.geo,F);
export const shownUnplaced=()=>unplacedClubs(S.geo,S.l,F).sort(byName);
export const searching=()=>!!F.q.trim();

/* A filter carried across a district change can empty the new district's
   map on arrival, which reads as a broken section rather than a filter. */
export function resetFilters(){ F.restrict='';F.online=false; }

/* Wired once; `onChange` redraws the section. */
export function bindFilters(onChange){
  redraw=onChange;
  const q=$('mpq');
  let t=null;
  q.oninput=()=>{clearTimeout(t);t=setTimeout(()=>{F.q=q.value;redraw();},180);};
  bindToggles();
}

export function drawFilters(){ syncToggles(); buildDivisions(); }

/* One button per division, for the district on screen. */
function buildDivisions(){
  const divs=[...new Set((S.geo.clubs||[]).map(c=>c.d).filter(Boolean))]
    .sort((a,b)=>a.localeCompare(b,LOC()));
  const box=$('mpDiv');
  // One division is not a choice, and no division at all is not a filter.
  if(divs.length<2){box.innerHTML='';return;}
  box.innerHTML=[['',T('All divisions')]].concat(divs.map(d=>[d,T('Division {d}',{d})]))
    .map(([v,lbl])=>`<button type="button" data-div="${esc(v)}" aria-pressed="${
      v===F.div}">${esc(lbl)}</button>`).join('');
  box.onclick=e=>{
    const b=e.target.closest('button[data-div]'); if(!b) return;
    F.div=b.dataset.div;
    [...box.querySelectorAll('button')].forEach(x=>
      x.setAttribute('aria-pressed',String(x===b)));
    redraw();
  };
}

/* Membership is one of three, so a click presses one and releases the rest.
   Online is a single toggle, so a click flips it. Both are wired once, not
   rebuilt per district: unlike the divisions, their choices never change. */
function bindToggles(){
  const rst=$('mpRestrict');
  rst.onclick=e=>{
    const b=e.target.closest('button[data-rst]'); if(!b) return;
    F.restrict=b.dataset.rst;
    [...rst.querySelectorAll('button')].forEach(x=>
      x.setAttribute('aria-pressed',String(x===b)));
    redraw();
    sayCount(shownPlaced().length);
  };
  const onl=$('mpOnline');
  onl.onclick=e=>{
    const b=e.target.closest('button'); if(!b) return;
    F.online=!F.online;
    b.setAttribute('aria-pressed',String(F.online));
    redraw();
    sayCount(shownPlaced().length);
  };
}

/* The chips are in the markup, so after a district change the state and the
   buttons have to be put back in step. */
function syncToggles(){
  [...$('mpRestrict').querySelectorAll('button')].forEach(b=>
    b.setAttribute('aria-pressed',String(b.dataset.rst===F.restrict)));
  $('mpOnline').querySelector('button')
    .setAttribute('aria-pressed',String(F.online));
}
