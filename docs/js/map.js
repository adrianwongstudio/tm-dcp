import {$, sayCount} from './dom.js?v=4492589d0e';
import {coachMark, esc, sig} from './format.js?v=4492589d0e';
import {T} from './i18n.js?v=4492589d0e';
import {S} from './state.js?v=4492589d0e';
import {drawSite, openLiveDetail} from './detail.js?v=4492589d0e';
import {LOC} from './lang.js?v=4492589d0e';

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

/* Toastmasters publishes no basemap, so this is the one thing on the page
   fetched from somewhere else at read time. CARTO's Positron carries
   OpenStreetMap's data, and both are credited in the corner because the
   licence requires it. CARTO stopped serving these tiles unkeyed in September
   2026, so each request now names a key. It sits here in the open rather than
   in a secret because the browser has to send it with every tile it asks for;
   it is free, rate-limited by CARTO, and carries nothing but the basemap. */
const TILE_KEY='cb1_55eh_1_a2185ed2909312a0a80adafb';
const TILE_LIGHT='https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png?key='+TILE_KEY;
const TILE_DARK ='https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png?key='+TILE_KEY;
const TILE_CREDIT='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'+
  ' &copy; <a href="https://carto.com/attributions">CARTO</a>';

const mapDark=()=>document.documentElement.getAttribute('data-theme')==='dark'||
  (!document.documentElement.getAttribute('data-theme')&&
   matchMedia('(prefers-color-scheme: dark)').matches);

/* A club's score for the year still running. The map is drawn as soon as
   geo.json lands, which may be before live.json; an unscored pin is grey and
   says so, rather than claiming a club met nothing. */
function mapScore(n){
  if(!S.l||!S.l.clubs) return null;
  if(!S.livebyno) S.livebyno=new Map(S.l.clubs.map(c=>[c.n,c]));
  const c=S.livebyno.get(n);
  return c?c.met:null;
}
const mapSig=v=>v==null?'x':sig(v);
/* Worst club wins, so a cluster never hides a club in trouble behind nine
   that are fine. */
const WORST={r:3,a:2,g:1,x:0};
const worstSig=sigs=>sigs.reduce((w,s)=>WORST[s]>WORST[w]?s:w,'x');

function mapPopup(c){
  const met=mapScore(c.n), sg=mapSig(met);
  const row=(k,v)=>`<div class="mappop-row"><dt>${esc(k)}</dt><dd>${v}</dd></div>`;
  const where=[c.ad,c.co].filter(Boolean).map(esc).join('<br>');
  const when=[c.day,c.t].filter(Boolean).map(esc).join(' · ');
  const score=met==null?T('No score this year')
    :met===1?T('{n} goal met',{n:met}):T('{n} goals met',{n:met});
  return `<p class="mappop-name">${esc(c.m)}${coachMark(c.n)}</p>
    <p class="mappop-no">${esc(c.n)}</p>
    <dl style="margin:0">
      ${c.d?row(T('Area'),esc(T('Division {d}, Area {a}',{d:c.d,a:c.a}))):''}
      ${when?row(T('Meets'),when):''}
      ${where?row(T('Where'),where):''}
      ${c.v?row(T('Online'),esc(T('Also meets online'))):''}
    </dl>
    <span class="mappop-score ${sg}">${esc(score)}</span>
    ${S.l?`<button type="button" class="mappop-open" data-club="${esc(c.n)}">${
      esc(T('Open this club'))} &rarr;</button>`:''}
    ${c.w?`<a class="mappop-open" href="${esc(c.w)}" target="_blank" rel="noopener">${
      esc(T("Club Website"))} &rarr;</a>`:''}`;
}

/* The one place that decides what this section shows. The pins, the chip's
   count and the list beside the map all read it, which is what stops them
   disagreeing: every filter narrows the same set rather than its own copy. */
function mapVisible(){
  const q=S.mapQ.trim().toLowerCase();
  return (S.geo.clubs||[]).filter(c=>{
    if(S.mapDiv&&c.d!==S.mapDiv) return false;
    // `r` says the club restricts who may join, and nothing about which kind:
    // a company club and an advanced club carry it alike.
    if(S.mapRestrict==='restricted'&&!c.r) return false;
    if(S.mapRestrict==='open'&&c.r) return false;
    if(S.mapOnline&&!c.v) return false;
    if(!q) return true;
    return c.m.toLowerCase().includes(q)||c.n.includes(q);
  });
}

function buildMapFilters(){
  const divs=[...new Set((S.geo.clubs||[]).map(c=>c.d).filter(Boolean))]
    .sort((a,b)=>a.localeCompare(b,LOC()));
  const box=$('mpDiv');
  // One division is not a choice, and no division at all is not a filter.
  if(divs.length<2){box.innerHTML='';return;}
  box.innerHTML=[['',T('All divisions')]].concat(divs.map(d=>[d,T('Division {d}',{d})]))
    .map(([v,lbl])=>`<button type="button" data-div="${esc(v)}" aria-pressed="${
      v===S.mapDiv}">${esc(lbl)}</button>`).join('');
  box.onclick=e=>{
    const b=e.target.closest('button[data-div]'); if(!b) return;
    S.mapDiv=b.dataset.div;
    [...box.querySelectorAll('button')].forEach(x=>
      x.setAttribute('aria-pressed',String(x===b)));
    drawMapPins(true);
  };
}

/* Membership is one of three, so a click presses one and releases the rest.
   Online is a single toggle, so a click flips it. Both are wired once, not
   rebuilt per district: unlike the divisions, their choices never change. */
function bindMapToggles(){
  const rst=$('mpRestrict');
  rst.onclick=e=>{
    const b=e.target.closest('button[data-rst]'); if(!b) return;
    S.mapRestrict=b.dataset.rst;
    [...rst.querySelectorAll('button')].forEach(x=>
      x.setAttribute('aria-pressed',String(x===b)));
    drawMapPins(true);
    sayCount(mapVisible().length);
  };
  const onl=$('mpOnline');
  onl.onclick=e=>{
    const b=e.target.closest('button'); if(!b) return;
    S.mapOnline=!S.mapOnline;
    b.setAttribute('aria-pressed',String(S.mapOnline));
    drawMapPins(true);
    sayCount(mapVisible().length);
  };
}

/* The chips are in the markup, so after a district change the state and the
   buttons have to be put back in step. */
function syncMapToggles(){
  [...$('mpRestrict').querySelectorAll('button')].forEach(b=>
    b.setAttribute('aria-pressed',String(b.dataset.rst===S.mapRestrict)));
  $('mpOnline').querySelector('button')
    .setAttribute('aria-pressed',String(S.mapOnline));
}

/* The map written out, alphabetically. Bounds rather than the filters alone,
   because the question it answers is "what am I looking at" — a club that is
   inside a collapsed cluster is still in view and still belongs here. */
function drawMapList(){
  if(!S.map||!$('mpListRows')) return;
  const b=S.map.getBounds();
  const inView=mapVisible()
    .filter(c=>b.contains([c.lat,c.lng]))
    .sort((x,y)=>x.m.localeCompare(y.m,LOC()));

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
  const nomap=unplacedVisible();
  $('mpNoMapHead').hidden=!nomap.length;
  $('mpNoMapHead').textContent=T('No map location');
  $('mpNoMapRows').innerHTML=nomap.map(c=>
    `<li><button type="button" class="maprow" data-nomap data-club="${esc(c.n)}">`+
    `<span class="maprow-name">${esc(c.m)}${coachMark(c.n)}</span>`+
    `<span class="maprow-meta">${esc(T('Division {d}, Area {a}',{d:c.d,a:c.a}))}</span>`+
    `</button></li>`).join('');
}

/* Opening a club from the map should show where it is, not just what it is.
   6km keeps the location from losing its surroundings: close enough to pick
   the pin out from its neighbours, wide enough that a street-level jump never
   hides which part of the district it's actually in. toBounds(6000) is a 6km
   square centred on the club; flyToBounds never shows less of it than that,
   only more, if the map's own aspect ratio demands it.

   Left to itself flyToBounds picks its own duration from how far it has to
   travel, so a club clicked straight from the world view takes noticeably
   longer to arrive than one clicked from a division already zoomed in. One
   second, named outright, makes the trip feel the same regardless of where
   it started from. */
function zoomToClub(no,done){
  const c=(S.geo.clubs||[]).find(x=>x.n===no);
  if(!c||!S.map) return;
  // Cuts short whatever the map was still doing — the page's own initial
  // fit, say — so a moveend fired while that is unwinding is never mistaken
  // for this fly's own.
  S.map.stop();
  const target=L.latLng(c.lat,c.lng);
  S.map.flyToBounds(target.toBounds(6000),{duration:1});
  if(!done) return;
  // Still not enough on its own: nothing stops a late, unrelated moveend
  // from landing in between, so this keeps listening until the map is
  // actually centred near the club, not just until something moved.
  const onMoveEnd=()=>{
    if(S.map.getCenter().distanceTo(target)>1000) return;
    S.map.off('moveend',onMoveEnd);
    done();
  };
  S.map.on('moveend',onMoveEnd);
}

/* A cluster that still exists at zoomToClub's own 6km can only mean two
   clubs meet close enough together — the same building, say — that no view
   wide enough to keep the 6km of context can tell their pins apart; that is
   a property of the ground, not of the zoom, so no amount of further
   zooming fixes it. A short list by name does what the pins cannot. */
function clusterPopup(markers){
  const items=(markers||[]).map(m=>m.club).filter(Boolean)
    .sort((a,b)=>a.m.localeCompare(b.m,LOC()));
  return `<p class="mappop-name">${esc(T('{n} clubs',{n:items.length}))}</p>
    <ul class="mappop-cluster">${items.map(c=>
      `<li><button type="button" class="maprow mappop-open" data-club="${esc(c.n)}">`+
      `<i class="mappin ${mapSig(mapScore(c.n))}" aria-hidden="true"></i>`+
      `<span class="maprow-name">${esc(c.m)}${coachMark(c.n)}</span></button></li>`).join('')}</ul>`;
}

/* A row in the list is a name, same as a pin is a dot: clicking either should
   land on the same popup, not skip straight to the full drawer one click
   over. The fly is animated — the popup has to wait for moveend, or it
   opens on whatever the map was still showing when the click happened. */
function openClubPopup(no){
  const m=S.mapMarkers&&S.mapMarkers.get(no);
  if(!m) return;
  const parent=S.mapLayer.getVisibleParent(m);
  if(parent===m){m.openPopup();return;}
  parent.bindPopup(()=>clusterPopup(parent.getAllChildMarkers())).openPopup();
}

/* Active clubs in the roster that have no pin: online-only, or no address on
   file. Listed by name so the map never hides a club the reports show. */
function unplacedClubs(){
  const placed=new Set(((S.geo&&S.geo.clubs)||[]).map(c=>c.n));
  return ((S.l&&S.l.clubs)||[]).filter(c=>c.status==='Active'&&!placed.has(c.n))
    .sort((a,b)=>a.m.localeCompare(b.m,LOC()));
}

/* The division filter and the search narrow the unmapped clubs too, so a club
   found by name is found whether or not it has a pin. Online-only clubs are the
   bulk of them, so "Meets online" leaves them showing; the membership filters
   need data these clubs do not carry, so while one is on they stand down. */
function unplacedVisible(){
  const q=(S.mapQ||'').trim().toLowerCase();
  return S.mapRestrict?[]:unplacedClubs().filter(c=>
    (!S.mapDiv||c.d===S.mapDiv)&&(!q||c.m.toLowerCase().includes(q)||c.n.includes(q)));
}

function drawUnplaced(){
  const box=$('mpUnplaced');
  const q=(S.mapQ||'').trim();
  const rows=unplacedVisible();
  box.hidden=!rows.length;
  if(q&&rows.length) box.open=true;
  $('mpUnplacedSum').textContent=(rows.length===1?T('{n} club with no map location',{n:1}):T('{n} clubs with no map location',{n:rows.length}));
  $('mpUnplacedList').innerHTML=rows.map(c=>
    `<li><button type="button" class="maprow" data-club="${esc(c.n)}">`+
    `<span class="maprow-name">${esc(c.m)}${coachMark(c.n)}</span>`+
    `<span class="maprow-meta">${esc(T('Division {d}, Area {a}',{d:c.d,a:c.a}))}</span>`+
    `</button></li>`).join('');
}

function drawMapPins(fit){
  if(!S.map||!S.mapLayer) return;
  const clubs=mapVisible();
  S.mapLayer.clearLayers();

  S.mapMarkers=new Map();
  const markers=clubs.map(c=>{
    const sg=mapSig(mapScore(c.n));
    const m=L.marker([c.lat,c.lng],{
      icon:L.divIcon({className:'',html:`<div class="mappin ${sg}"></div>`,
        iconSize:[17,17],iconAnchor:[8,17],popupAnchor:[0,-17]}),
      title:c.m, alt:c.m
    });
    m.sg=sg;
    m.club=c;
    m.bindPopup(()=>mapPopup(c));
    S.mapMarkers.set(c.n,m);
    return m;
  });
  S.mapLayer.addLayers(markers);

  const total=(S.geo.clubs||[]).length;
  const roster=S.l&&S.l.clubs?S.l.clubs.length:null;
  $('mpLeads').hidden=String(S.did)!=='21';
  $('mpChip').textContent=clubs.length===total
    ? T('{n} clubs',{n:total}) : T('{n} of {all}',{n:clubs.length,all:total});
  // The gap between the roster and the map is the honest part of this
  // section: a club with no published address has no pin, and saying so is
  // better than a reader counting pins and finding the district short.
  $('mpNote').textContent = roster==null ? ''
    : roster>total
      ? T('{n} of the district’s {all} clubs have published an address. The rest meet online or have not filled one in.',
          {n:total,all:roster})
      : T('Locations from Toastmasters’ Find a Club listing, refreshed monthly.');

  drawUnplaced();

  if(fit&&markers.length){
    try{S.map.fitBounds(L.latLngBounds(markers.map(m=>m.getLatLng())),
      {padding:[40,40],maxZoom:12});}catch(e){}
  }
  // fitBounds fires moveend, which draws the list again; this is for the
  // times it does not move, when the filter changed but the view did not.
  drawMapList();
}

/* The lists beside and below the map, redrawn without moving the view. */
export function drawMapNames(){ drawMapList(); drawUnplaced(); }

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
  $('mpList').hidden=true;
  const fb=$('mpFallback'); fb.hidden=false; fb.textContent=why;
}

/* A district with no pins at all, every club online or unaddressed, still
   has clubs the reports show: the section becomes just the list, open. */
function drawUnplacedOnly(){
  const sec=$('map');
  if(!sec||!S.l||!unplacedClubs().length){standDownMap('');return;}
  sec.hidden=false;
  for(const el of [$('mpCanvas'),$('mpDiv'),$('mpq'),$('mpRestrict'),$('mpOnline'),
    $('mpList'),$('mpChip'),$('mpLeads'),$('mpNote'),$('mpFallback'),
    sec.querySelector('.maplegend'),sec.querySelector('.howto')]) if(el) el.hidden=true;
  drawUnplaced();
  $('mpUnplaced').open=true;
}

export function drawMap(){
  const sec=$('map');
  if(!sec||!S.geo||!(S.geo.clubs||[]).length){drawUnplacedOnly();return;}
  if(typeof L==='undefined'||!L.markerClusterGroup){
    standDownMap(T('The map could not load in this browser. Every club on it is also in the club table above.'));
    return;
  }

  sec.hidden=false;
  // Leaflet measures its container when it is created, and a hidden section
  // measures zero — which draws one tile in the top corner and nothing else.
  // So the section is unhidden first and the map created after.
  if(!S.map){
    S.map=L.map('mpCanvas',{scrollWheelZoom:false,worldCopyJump:true,zoomControl:false})
      .setView([20,0],2);
    L.control.zoom({zoomInTitle:T('Zoom in'),zoomOutTitle:T('Zoom out')}).addTo(S.map);
    // Scroll belongs to the page until a reader has chosen the map; a board
    // is read by scrolling past it far more often than by zooming it.
    S.map.on('click',()=>S.map.scrollWheelZoom.enable());
    S.map.on('mouseout',()=>S.map.scrollWheelZoom.disable());
    L.tileLayer(mapDark()?TILE_DARK:TILE_LIGHT,
      {subdomains:'abcd',maxZoom:19,attribution:TILE_CREDIT}).addTo(S.map);

    S.mapLayer=L.markerClusterGroup({
      maxClusterRadius:48, showCoverageOnHover:false, chunkedLoading:true,
      iconCreateFunction:cl=>{
        const kids=cl.getAllChildMarkers(), n=kids.length;
        const sg=worstSig(kids.map(m=>m.sg||'x'));
        return L.divIcon({className:'',
          html:`<div class="mapclu ${sg}${n>99?' lg':''}">${n}</div>`,
          iconSize:n>99?[42,42]:[34,34]});
      }
    });
    S.map.addLayer(S.mapLayer);

    // A pin's popup opens the same club drawer the rest of the board uses,
    // so the map is a way into the detail rather than a dead end. A cluster
    // popup lists more than one, so every one of its buttons is wired, not
    // just the first.
    S.map.on('popupopen',e=>{
      e.popup.getElement().querySelectorAll('.mappop-open[data-club]').forEach(btn=>{
        btn.onclick=()=>{
          S.map.closePopup();zoomToClub(btn.dataset.club);openLiveDetail(btn.dataset.club);
        };
      });
    });

    const q=$('mpq');
    let t=null;
    q.oninput=()=>{clearTimeout(t);t=setTimeout(()=>{
      S.mapQ=q.value;drawMapPins(true);},180);};

    bindMapToggles();

    // moveend fires once when a pan or a zoom settles, not per frame, so the
    // list is redrawn as often as the view actually changes.
    // moveend when the view settles; resize because the section is unhidden
    // and the map created before the container has a size, so the first
    // bounds the map reports are of a box one pixel wide.
    S.map.on('moveend',drawMapList);
    S.map.on('resize',drawMapList);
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

  $('mpList').hidden=false;
  $('mpRestrict').hidden=false;
  $('mpOnline').hidden=false;
  syncMapToggles();
  buildMapFilters();
  drawMapPins(true);
  // The container had no size while the section was hidden.
  setTimeout(()=>{try{S.map.invalidateSize();drawMapList();}catch(e){}},0);
}

/* The basemap is the one colour on the page that is not a token, so the
   theme toggle has to reach in and change it. The layer is replaced rather
   than restyled: these are two different sets of images. */
export function retileMap(){
  if(!S.map) return;
  S.map.eachLayer(l=>{if(l instanceof L.TileLayer) S.map.removeLayer(l);});
  L.tileLayer(mapDark()?TILE_DARK:TILE_LIGHT,
    {subdomains:'abcd',maxZoom:19,attribution:TILE_CREDIT}).addTo(S.map);
}

export function loadGeo(req){
 return req.then(g=>{
  S.geo=g;
  drawSite();
  // A filter carried across a district change can empty the new district's
  // map on arrival, which reads as a broken section rather than a filter.
  S.mapRestrict='';S.mapOnline=false;
  drawMap();
 }).catch(e=>{
  // The section goes, which is all a reader needs; the console says why.
  console.error('map failed',e);
  standDownMap('');
 });
}
