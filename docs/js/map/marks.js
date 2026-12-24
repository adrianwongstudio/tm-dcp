import {sig} from '../format.js?v=af6b1c5adb';
import {LOC} from '../lang.js?v=af6b1c5adb';
import {findClub} from '../model/clubs.js?v=af6b1c5adb';
import {S} from '../state.js?v=af6b1c5adb';

/* A club's colour on the map, for its score in the year still running. The map
   is drawn as soon as geo.json lands, which may be before live.json; an
   unscored pin is grey and says so, rather than claiming a club met nothing. */
export function mapScore(n){
  const c=findClub(S.l,n);
  return c?c.met:null;
}
export const mapSig=v=>v==null?'x':sig(v);
/* Worst club wins, so a cluster never hides a club in trouble behind nine
   that are fine. */
const WORST={r:3,a:2,g:1,x:0};
export const worstSig=sigs=>sigs.reduce((w,s)=>WORST[s]>WORST[w]?s:w,'x');

export const byName=(a,b)=>a.m.localeCompare(b.m,LOC());
