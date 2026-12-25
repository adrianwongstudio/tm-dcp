import {$} from '../dom.js?v=c005d85724';
import {coachMark, esc} from '../format.js?v=c005d85724';
import {T} from '../i18n.js?v=c005d85724';
import {viewBounds} from './canvas.js?v=c005d85724';
import {searching, shownPlaced, shownUnplaced} from './filters.js?v=c005d85724';
import {byName, mapScore, mapSig} from './marks.js?v=c005d85724';

/* The map written out, alphabetically. Bounds rather than the filters alone,
   because the question it answers is "what am I looking at" — a club that is
   inside a collapsed cluster is still in view and still belongs here. */
export function drawMapList(){
  const b=viewBounds();
  if(!b) return;
  const inView=shownPlaced()
    .filter(c=>b.contains([c.lat,c.lng]))
    .sort(byName);

  $('mpListCount').textContent=inView.length===1
    ? T('{n} club in view',{n:1}) : T('{n} clubs in view',{n:inView.length});
  $('mpListRows').innerHTML=inView.length
    ? inView.map(c=>`<li><button type="button" class="maprow" data-club="${esc(c.n)}">`+
        `<i class="mappin ${mapSig(mapScore(c.n))}" aria-hidden="true"></i>`+
        `<span class="maprow-name">${esc(c.m)}${coachMark(c.n)}</span>`+
        (c.d?`<span class="maprow-meta">${
          esc(T('Division {d}, Area {a}',{d:c.d,a:c.a}))}</span>`:'')+
        `</button></li>`).join('')
    : `<li class="mapempty">${esc(T('No clubs in view.'))}</li>`;
  // Clubs with no pin are never "in view", so they close the panel instead.
  const nomap=shownUnplaced();
  $('mpNoMapHead').hidden=!nomap.length;
  $('mpNoMapHead').textContent=T('No map location');
  $('mpNoMapRows').innerHTML=nomap.map(c=>
    `<li><button type="button" class="maprow" data-nomap data-club="${esc(c.n)}">`+
    `<span class="maprow-name">${esc(c.m)}${coachMark(c.n)}</span>`+
    `<span class="maprow-meta">${esc(T('Division {d}, Area {a}',{d:c.d,a:c.a}))}</span>`+
    `</button></li>`).join('');
}

/* The clubs with no pin, listed by name so the map never hides a club the
   reports show. */
export function drawUnplaced(){
  const box=$('mpUnplaced');
  const rows=shownUnplaced();
  box.hidden=!rows.length;
  if(searching()&&rows.length) box.open=true;
  $('mpUnplacedSum').textContent=(rows.length===1?T('{n} club with no map location',{n:1}):T('{n} clubs with no map location',{n:rows.length}));
  $('mpUnplacedList').innerHTML=rows.map(c=>
    `<li><button type="button" class="maprow" data-club="${esc(c.n)}">`+
    `<span class="maprow-name">${esc(c.m)}${coachMark(c.n)}</span>`+
    `<span class="maprow-meta">${esc(T('Division {d}, Area {a}',{d:c.d,a:c.a}))}</span>`+
    `</button></li>`).join('');
}

/* The lists beside and below the map, redrawn without moving the view. */
export function drawMapNames(){ drawMapList(); drawUnplaced(); }
