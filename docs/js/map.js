import {$} from './dom.js?v=19537b82d4';
import {T} from './i18n.js?v=19537b82d4';
import {S} from './state.js?v=19537b82d4';
import {drawSite, openLiveDetail} from './detail.js?v=19537b82d4';
import {canDraw, createMap, drawPins, fitPins, hasMap, openClubPopup, remeasure, zoomToClub} from './map/canvas.js?v=19537b82d4';
import {bindFilters, drawFilters, resetFilters, shownPlaced, shownUnplaced} from './map/filters.js?v=19537b82d4';
import {drawMapList, drawUnplaced} from './map/list.js?v=19537b82d4';

/* ---------- where the clubs are ----------------------------------------
   The board read geographically, and the only section built from a third
   source: geo.json, written monthly from Toastmasters' own Find a Club
   listing, because the club performance CSV the rest of the board comes from
   carries no address.

   A pin is a club's live score in the board's own three colours, so this is
   the grid above rearranged by where the clubs actually are — not a club
   finder. Everything here stands down quietly when there is nothing to draw:
   a district with no geo.json, a district whose clubs are all online, a
   browser that could not load Leaflet. None of those is an error worth
   putting in front of a district director. */

/* Everything the filters change, drawn from the same set of clubs. */
function redraw(){
  const clubs=shownPlaced();
  drawPins(clubs);
  drawCounts(clubs.length);
  drawUnplaced();
  fitPins();
  // fitBounds fires moveend, which draws the list again; this is for the
  // times it does not move, when the filter changed but the view did not.
  drawMapList();
}

function drawCounts(shown){
  const total=(S.geo.clubs||[]).length;
  const roster=S.l&&S.l.clubs?S.l.clubs.length:null;
  $('mpLeads').hidden=String(S.did)!=='21';
  $('mpChip').textContent=shown===total
    ? T('{n} clubs',{n:total}) : T('{n} of {all}',{n:shown,all:total});
  // The gap between the roster and the map is the honest part of this
  // section: a club with no published address has no pin, and saying so is
  // better than a reader counting pins and finding the district short.
  $('mpNote').textContent = roster==null ? ''
    : roster>total
      ? T('{n} of the district’s {all} clubs have published an address. The rest meet online or have not filled one in.',
          {n:total,all:roster})
      : T('Locations from Toastmasters’ Find a Club listing, refreshed monthly.');
}

export function standDownMap(why){
  const sec=$('map'); if(!sec) return;
  // A district with no locations gets no section at all; a browser that could
  // not load the library gets a line saying so, because the heading is
  // already in the navigation by then.
  if(!why){sec.hidden=true;S.geoNone=true;return;}
  sec.hidden=false;
  $('mpCanvas').hidden=true;
  $('mpDiv').innerHTML='';
  $('mpq').hidden=true;
  $('mpRestrict').hidden=true;
  $('mpOnline').hidden=true;
  $('mpDay').hidden=true;
  $('mpTime').hidden=true;
  $('mpList').hidden=true;
  const fb=$('mpFallback'); fb.hidden=false; fb.textContent=why;
}

/* A district with no pins at all, every club online or unaddressed, still
   has clubs the reports show: the section becomes just the list, open. */
function drawUnplacedOnly(){
  const sec=$('map');
  if(!sec||!S.l||!shownUnplaced().length){standDownMap('');return;}
  sec.hidden=false;
  for(const el of [$('mpCanvas'),$('mpDiv'),$('mpq'),$('mpRestrict'),$('mpOnline'),
    $('mpDay'),$('mpTime'),$('mpList'),$('mpChip'),$('mpLeads'),$('mpNote'),$('mpFallback'),
    sec.querySelector('.maplegend'),sec.querySelector('.howto')]) if(el) el.hidden=true;
  drawUnplaced();
  $('mpUnplaced').open=true;
}

/* The lists' rows outlive every redraw, so their clicks are wired once. */
function bindLists(){
  $('mpUnplacedList').onclick=e=>{
    const b=e.target.closest('.maprow[data-club]');
    if(b) openLiveDetail(b.dataset.club);
  };
  $('mpList').onclick=e=>{
    const b=e.target.closest('.maprow[data-club]'); if(!b) return;
    const no=b.dataset.club;
    if(b.hasAttribute('data-nomap')){openLiveDetail(no);return;}
    zoomToClub(no,()=>openClubPopup(no));
  };
}

export function drawMap(){
  const sec=$('map');
  if(!sec||!S.geo||!(S.geo.clubs||[]).length){drawUnplacedOnly();return;}
  if(!canDraw()){
    standDownMap(T('The map could not load in this browser. Every club on it is also in the club table above.'));
    return;
  }

  sec.hidden=false;
  if(!hasMap()){
    createMap(drawMapList);
    bindFilters(redraw);
    bindLists();
  }

  $('mpList').hidden=false;
  $('mpRestrict').hidden=false;
  $('mpOnline').hidden=false;
  $('mpDay').hidden=false;
  $('mpTime').hidden=false;
  drawFilters();
  redraw();
  setTimeout(()=>{try{remeasure();drawMapList();}catch(e){}},0);
}

export function loadGeo(req){
 return req.then(g=>{
  S.geo=g;
  drawSite();
  resetFilters();
  drawMap();
 }).catch(e=>{
  // The section goes, which is all a reader needs; the console says why.
  console.error('map failed',e);
  standDownMap('');
 });
}
