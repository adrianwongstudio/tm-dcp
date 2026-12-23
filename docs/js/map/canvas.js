import {T} from '../i18n.js?v=cbc1ea7d81';
import {openLiveDetail} from '../detail.js?v=cbc1ea7d81';
import {findClub} from '../model/clubs.js?v=cbc1ea7d81';
import {S} from '../state.js?v=cbc1ea7d81';
import {mapScore, mapSig, worstSig} from './marks.js?v=cbc1ea7d81';
import {clusterPopup, mapPopup} from './popups.js?v=cbc1ea7d81';

/* ---------- the Leaflet map ----------
   The one module that talks to Leaflet: the basemap, the pins and where the
   view is. `L` is Leaflet's own global. */
let map=null, layer=null, markers=new Map();

export const canDraw=()=>typeof L!=='undefined'&&!!L.markerClusterGroup;
export const hasMap=()=>!!map;
export const viewBounds=()=>map&&map.getBounds();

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

const addTiles=()=>L.tileLayer(mapDark()?TILE_DARK:TILE_LIGHT,
  {subdomains:'abcd',maxZoom:19,attribution:TILE_CREDIT}).addTo(map);

/* `onView` runs whenever the view has moved. The section must be on screen
   first: Leaflet measures its container when it is created, and a hidden one
   measures zero, which draws one tile in the top corner and nothing else. */
export function createMap(onView){
  map=L.map('mpCanvas',{scrollWheelZoom:false,worldCopyJump:true,zoomControl:false})
    .setView([20,0],2);
  L.control.zoom({zoomInTitle:T('Zoom in'),zoomOutTitle:T('Zoom out')}).addTo(map);
  // Scroll belongs to the page until a reader has chosen the map; a board
  // is read by scrolling past it far more often than by zooming it.
  map.on('click',()=>map.scrollWheelZoom.enable());
  map.on('mouseout',()=>map.scrollWheelZoom.disable());
  addTiles();

  layer=L.markerClusterGroup({
    maxClusterRadius:48, showCoverageOnHover:false, chunkedLoading:true,
    iconCreateFunction:cl=>{
      const kids=cl.getAllChildMarkers(), n=kids.length;
      const sg=worstSig(kids.map(m=>m.sg||'x'));
      return L.divIcon({className:'',
        html:`<div class="mapclu ${sg}${n>99?' lg':''}">${n}</div>`,
        iconSize:n>99?[42,42]:[34,34]});
    }
  });
  map.addLayer(layer);

  // A pin's popup opens the same club drawer the rest of the board uses,
  // so the map is a way into the detail rather than a dead end. A cluster
  // popup lists more than one, so every one of its buttons is wired, not
  // just the first.
  map.on('popupopen',e=>{
    e.popup.getElement().querySelectorAll('.mappop-open[data-club]').forEach(btn=>{
      btn.onclick=()=>{
        map.closePopup();zoomToClub(btn.dataset.club);openLiveDetail(btn.dataset.club);
      };
    });
  });

  // moveend fires once when a pan or a zoom settles, not per frame. resize
  // because the section is unhidden and the map created before the container
  // has a size, so the first bounds it reports are of a box one pixel wide.
  map.on('moveend',onView);
  map.on('resize',onView);
}

export function drawPins(clubs){
  layer.clearLayers();

  markers=new Map();
  layer.addLayers(clubs.map(c=>{
    const sg=mapSig(mapScore(c.n));
    const m=L.marker([c.lat,c.lng],{
      icon:L.divIcon({className:'',html:`<div class="mappin ${sg}"></div>`,
        iconSize:[17,17],iconAnchor:[8,17],popupAnchor:[0,-17]}),
      title:c.m, alt:c.m
    });
    m.sg=sg;
    m.club=c;
    m.bindPopup(()=>mapPopup(c));
    markers.set(c.n,m);
    return m;
  }));
}

export function fitPins(){
  if(!markers.size) return;
  try{map.fitBounds(L.latLngBounds([...markers.values()].map(m=>m.getLatLng())),
    {padding:[40,40],maxZoom:12});}catch(e){}
}

/* The container had no size while the section was hidden. */
export const remeasure=()=>map.invalidateSize();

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
export function zoomToClub(no,done){
  const c=findClub(S.geo,no);
  if(!c||!map) return;
  // Cuts short whatever the map was still doing — the page's own initial
  // fit, say — so a moveend fired while that is unwinding is never mistaken
  // for this fly's own.
  map.stop();
  const target=L.latLng(c.lat,c.lng);
  map.flyToBounds(target.toBounds(6000),{duration:1});
  if(!done) return;
  // Still not enough on its own: nothing stops a late, unrelated moveend
  // from landing in between, so this keeps listening until the map is
  // actually centred near the club, not just until something moved.
  const onMoveEnd=()=>{
    if(map.getCenter().distanceTo(target)>1000) return;
    map.off('moveend',onMoveEnd);
    done();
  };
  map.on('moveend',onMoveEnd);
}

/* A row in the list is a name, same as a pin is a dot: clicking either should
   land on the same popup, not skip straight to the full drawer one click
   over. The fly is animated — the popup has to wait for moveend, or it
   opens on whatever the map was still showing when the click happened. */
export function openClubPopup(no){
  const m=markers.get(no);
  if(!m) return;
  const parent=layer.getVisibleParent(m);
  if(parent===m){m.openPopup();return;}
  parent.bindPopup(()=>clusterPopup(parent.getAllChildMarkers())).openPopup();
}

/* The basemap is the one colour on the page that is not a token, so the
   theme toggle has to reach in and change it. The layer is replaced rather
   than restyled: these are two different sets of images. */
export function retileMap(){
  if(!map) return;
  map.eachLayer(l=>{if(l instanceof L.TileLayer) map.removeLayer(l);});
  addTiles();
}
