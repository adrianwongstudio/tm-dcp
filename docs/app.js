import {drawBoard, drawMv, drawScrub} from './js/board.js?v=da94e33ca0';
import {SHORT, drawGoalGap, drawTrend} from './js/charts.js?v=da94e33ca0';
import {wireContact} from './js/contact.js?v=da94e33ca0';
import {$, assetUrl, getJSON} from './js/dom.js?v=da94e33ca0';
import {esc, shortYr, spanYr} from './js/format.js?v=da94e33ca0';
import {T} from './js/i18n.js?v=da94e33ca0';
import {S} from './js/state.js?v=da94e33ca0';
import {drawCoach, openAskedClub} from './js/detail.js?v=da94e33ca0';
import {DKEY, buildDistrictNav, dName, pickDistrict} from './js/district.js?v=da94e33ca0';
import {wireHistory} from './js/explorer.js?v=da94e33ca0';
import {boardUrl, buildLangNav, langPicked, loadLang} from './js/lang.js?v=da94e33ca0';
import {drawDistrictGoals} from './js/districtgoals.js?v=da94e33ca0';
import {drawLive} from './js/live.js?v=da94e33ca0';
import {drawMap, drawMapNames, loadGeo, standDownMap} from './js/map.js?v=da94e33ca0';
import {applySiteConfig, setEyebrow, setOpenYearRouter, setYearPhrase} from './js/masthead.js?v=da94e33ca0';
import {drawSmall} from './js/smallclubs.js?v=da94e33ca0';
import {drawStanding} from './js/standing.js?v=da94e33ca0';
import {LIVE, onYear, setYear} from './js/year.js?v=da94e33ca0';
import {TARGETS} from './js/model/clubs.js?v=da94e33ca0';

onYear(()=>{
  drawScrub(); drawBoard();
  if(S.d&&S.d.years.length) drawGoalGap();
});

/* ---------- boot ---------- */
/* live.json and data.json are fetched together and land in either order.
   Each landing draws what needs only its own document, then render() draws
   everything that reads both. render() redraws from S, so running it again
   when the second document lands is what brings the two together. */

/* Everything that reads both documents, or either. Safe to run twice. */
function render(){
  const L=S.l, d=S.d;
  setEyebrow(); setYearPhrase();
  // today's roster when it has landed, else the archive's clubs
  const hc=$('hClubs');
  if(hc&&L&&L.clubs) hc.textContent=L.clubs.length;
  else if(hc&&d&&d.years.length) hc.textContent=d.clubs.length;
  if(d&&!S.yearPicked){
    // the board opens on the year still running, once there is one to offer;
    // a district created this program year has no other year to show
    S.year=(!d.years.length||(L&&L.py))?LIVE:d.years[d.years.length-1];
  }
  if(d&&(d.years.length||L)){
    drawScrub();drawBoard();drawGoalGap();drawTrend();wireHistory();
    if(L) setOpenYearRouter();
  }
  openAskedClub();
}

/* What needs only live.json. */
function landLive(L){
  S.l=L;
  drawLive();
  const rd=$('rDays'); if(rd) rd.textContent=L.days;
  // the map may have drawn before any club had a score; it has them now
  S.livebyno=null;
  if(S.geo||S.geoNone) drawMap();
  render();
}

/* Who Climbed, and Who Slipped compares one of a club's years against the
   next. A district created this program year has no years of its own, but
   crosslink has put its clubs' years on them as `cyears`, and they are a claim
   about clubs, so they stand. With fewer than two there is nothing to
   compare, and the section goes. */
function setMovement(d){
  const Y=d.years.length?d.years:(d.cyears||[]);
  if(Y.length<2){const mv=$('movement'); if(mv) mv.hidden=true; return;}
  const pairs=Y.slice(1).map((y,i)=>[Y[i],y]);
  S.mv=pairs[pairs.length-1].join('|');
  $('mvyear').innerHTML=pairs.map(([a,b])=>
    `<option value="${a}|${b}">${shortYr(a)} \u2192 ${shortYr(b)}</option>`).join('');
  $('mvyear').value=S.mv;
  $('mvyear').onchange=e=>{S.mv=e.target.value;drawMv();};
  drawMv();
}

/* The router's figures for the last finished year. */
function setRouter(d){
  if(!d.years.length){
    // a district created this program year cannot count last year's clubs:
    // a route to a figure it cannot compute is a dead end
    document.querySelectorAll('.router a[href="#board"]').forEach(a=>{
      const n=a.querySelector('.routen'); if(n&&n.textContent.trim()==='\u2014') a.remove();});
    return;
  }
  const ly=d.years[d.years.length-1];
  /* The card counts clubs under three goals in the last finished year, and
     the board opens on the year still running, so following it sets the year
     it was counting. */
  document.querySelectorAll('.router a[href="#board"]').forEach(a=>a.addEventListener('click',()=>{
    setYear(ly);}));
  const fin=d.clubs.map(c=>(c.y[ly]||{}).f).filter(v=>v!=null);
  const ry=$('rYears'); if(ry) ry.innerHTML=`${d.years.length}<u>${esc(T('yr'))}</u>`;
  const rr=$('rRed'); if(rr) rr.textContent=fin.filter(v=>v<3).length;
  const gr=d.clubs.map(c=>c.y[ly]).filter(v=>v&&v.g);
  if(gr.length){
    const worst=Math.min(...SHORT.map((_,j)=>
      gr.filter(r=>r.g[j]!=null&&r.g[j]>=TARGETS[j]).length/gr.length*100));
    const rg=$('rGap'); if(rg) rg.innerHTML=Math.round(worst)+'<u>%</u>';
  }
}

/* What needs only data.json. */
function landHistory(d){
  S.d=d;
  applySiteConfig(d);
  wireContact();
  setMovement(d);
  setRouter(d);
  render();
}

/* The small files that add to what the two documents draw. Nothing waits for
   them: each is drawn in when it lands, and one that fails leaves only its own
   part out. */
function loadSide(name,hash,redraw){
  if(!hash) return;
  getJSON(`d/${S.did}/${name}.json?v=${hash}`).then(v=>{S[name]=v; redraw();})
    .catch(e=>console.error(`${name}.json failed`,e));
}

/* A coach's mark sits beside the club's name wherever clubs are listed. */
function landCoaches(){
  drawCoach();
  if(S.l){drawSmall(); drawStanding();}
  if(S.year) drawBoard();
  if(S.mv) drawMv();
  if(S.geo||S.geoNone) drawMapNames();
}

function loadLive(req){
 return req.then(landLive).catch(e=>{
  console.error('in-year view failed',e);
  $('inyear').innerHTML=`<p role="alert" style="color:var(--muted);padding:20px 0">${
    esc(T('The in-year view could not load (live.json: {error}). The other sections are unaffected.',
          {error:e.message}))}</p>`;
 });
}

function loadHistory(req){
 return req.then(landHistory).catch(e=>{
  console.error('finished years failed',e);
  document.querySelector('main').insertAdjacentHTML('afterbegin',
   `<div class="wrap"><p role="alert" style="color:var(--red-ink);padding:20px 0">${
     esc(T('Could not load data.json. {error}',{error:e.message}))}</p></div>`);
 });
}

/* A district that no longer exists has no live.json to fetch. Fetching one
   anyway would land in the in-year error path, which tells a reader the data
   failed to load — the opposite of the truth, which is that there is none. */
function showGone(meta){
  const iy=$('inyear'); if(iy) iy.hidden=true;
  $('small8').hidden=true;
  const nav=$('mastnav');
  if(nav) nav.querySelectorAll('a[href="#inyear"]').forEach(a=>a.remove());
  document.querySelectorAll('.router a[href="#inyear"]').forEach(a=>a.remove());
  const gd=$('gonedistrict');
  if(gd){
    gd.hidden=false;
    const set=(id,t)=>{const e=$(id); if(e) e.textContent=t;};
    set('gdChip',dName(meta.name||''));
    set('gdName',dName(meta.name)||T('This district'));
    set('gdLast',meta.last?spanYr(meta.last):T('its final year'));
  }
}

async function boot(){
  // Before anything draws: the catalogue decides what every section is
  // labelled, and the direction the page runs in.
  await loadLang();
  buildLangNav();
  // A language the board has no catalogue for must not stay in the address,
  // for the same reason a stale ?d= must not: the bar would be claiming
  // something the page is not doing.
  const askedLang=new URLSearchParams(location.search).get('lang');
  if(askedLang&&askedLang!==langPicked()&&history.replaceState){
    try{history.replaceState(null,'',boardUrl({lang:langPicked()}));}catch(e){}
  }
  let index;
  try{
    index=await getJSON(assetUrl('districts.json'));
  }catch(e){
    document.querySelector('main').insertAdjacentHTML('afterbegin',
     `<div class="wrap"><p role="alert" style="color:var(--red-ink);padding:20px 0">${
       esc(T('Could not load the district list. {error}',{error:e.message}))}</p></div>`);
    return;
  }
  S.index=index;
  const did=S.did=pickDistrict(index);
  S.askedClub=(new URLSearchParams(location.search).get('c')||'').trim()||null;
  try{localStorage.setItem(DKEY,did);}catch(e){}
  // An id that resolved to a different district must not stay in the URL: the
  // bar saying ?d=121 beside a wordmark saying District 227 reads as a fault.
  const asked=new URLSearchParams(location.search).get('d');
  if(asked&&asked!==did&&history.replaceState){
    try{history.replaceState(null,'',boardUrl({d:did}));}catch(e){}
  }
  buildDistrictNav(index,did);
  const meta=index.districts[did]||{};
  // versioned from the index, so a deploy cannot serve new markup with stale data
  const v=h=>h?`?v=${h}`:'';
  const live=meta.gone?null:getJSON(`d/${did}/live.json${v(meta.v)}`);
  const hist=getJSON(`d/${did}/data.json${v(meta.vd)}`);
  const geo=meta.vg?getJSON(`d/${did}/geo.json?v=${meta.vg}`):null;
  const drawGoals=()=>{if(S.l) drawDistrictGoals();};
  loadSide('coaches',meta.vc,landCoaches);
  if(!meta.gone){
    loadSide('standing',meta.vs,()=>{if(S.l) drawStanding();});
    loadSide('distyears',meta.vy,drawGoals);
    loadSide('forecast',meta.vf,drawGoals);
  }
  if(meta.gone) showGone(meta); else loadLive(live);
  loadHistory(hist);
  // A third document on its own monthly schedule. Only fetched when the
  // district has one — meta.vg is written by stamp_assets only for a district
  // with a geo.json — so a district without locations costs no request and
  // the section simply never appears.
  if(geo) loadGeo(geo); else standDownMap('');
}
boot();
