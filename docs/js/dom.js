import {T} from './i18n.js?v=c88da66978';

export const $=id=>document.getElementById(id);

/* The largest startup file is about 270 KB, so a request still open after
   this long has stalled. Giving up runs the caller's failure path instead of
   leaving the page waiting. The body is read at once, inside the timeout: a
   response left unread while other files land would be cut off with them. */
const FETCH_TIMEOUT=30000;
export const getJSON=url=>fetch(url,{signal:AbortSignal.timeout(FETCH_TIMEOUT)})
  .then(r=>r.ok?r.json():Promise.reject(new Error(r.status)));

/* Tells a screen reader what a filter, sort or year change did to a list.
   Silent until the reader has done something, so page load announces nothing. */
let touched=false;
['input','change','click','keydown'].forEach(t=>
  addEventListener(t,()=>{touched=true;},{capture:true,once:true}));
function say(text){
  const el=$('srStatus');
  if(touched&&el) el.textContent=text;
}
export const sayCount=n=>say(n?T('{n} clubs shown',{n}):T('No clubs match.'));

/* index.html stamps content hashes onto the data files so a deploy cannot
   leave this script fetching a copy the preload never warmed. Falls back to
   the plain name when nothing stamped it. */
let ASSETS=null;
export function assetUrl(name){
  if(!ASSETS) ASSETS=JSON.parse($('assets').textContent);
  return ASSETS[name]||name;
}
