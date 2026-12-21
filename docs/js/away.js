import {getJSON} from './dom.js?v=c72309585a';
import {S} from './state.js?v=c72309585a';

/* The club's record in another district, read into the drawer already open.
   This used to be a navigation — ?d=227&c=… — which answered a question about one
   club by swapping the board, the wordmark and the URL for a district the
   reader never asked to visit. The drawer is the only thing on this page
   scoped to a club rather than a district, so it is where a year belonging to
   neither should land. Both documents are fetched because the year wanted may
   be that district's open one or a finished one, and kept because a reader
   following a club tends to look at more than one of its years. */
const AWAY={};
export function fetchAway(did){
  if(AWAY[did]) return AWAY[did];
  const meta=(S.index&&S.index.districts&&S.index.districts[did])||{};
  // timed like the startup files, so a stalled district falls back like a failed one
  const one=(name,hash)=>getJSON(`d/${did}/${name}?v=${hash}`).catch(()=>null);
  // stamp_assets only hashes a file that exists, so a missing hash is a
  // missing document: a dissolved district has no open year, and asking for
  // one is a 404 in the console for an answer we already have
  return AWAY[did]=Promise.all([
    meta.vd?one('data.json',meta.vd):Promise.resolve(null),
    meta.v ?one('live.json',meta.v ):Promise.resolve(null),
  ]).then(([d,l])=>({d,l}));
}
