/* Which clubs the map section shows. `f` is what the reader picked:
   {div, q, restrict, online}, each empty when it narrows nothing. */

const matches=(c,f)=>{
  const q=f.q.trim().toLowerCase();
  return (!f.div||c.d===f.div)&&(!q||c.m.toLowerCase().includes(q)||c.n.includes(q));
};

/* The clubs with a pin. `r` says the club restricts who may join, and nothing
   about which kind: a company club and an advanced club carry it alike. */
export const placedClubs=(geo,f)=>((geo&&geo.clubs)||[]).filter(c=>
  matches(c,f)&&!(f.restrict==='restricted'&&!c.r)&&!(f.restrict==='open'&&c.r)
  &&!(f.online&&!c.v));

/* Active clubs in the roster that have no pin: online-only, or no address on
   file. The division filter and the search narrow them too, so a club found by
   name is found whether or not it has a pin. Online-only clubs are the bulk of
   them, so "Meets online" leaves them showing; the membership filters need
   data these clubs do not carry, so while one is on they stand down. */
export function unplacedClubs(geo,live,f){
  if(f.restrict) return [];
  const placed=new Set(((geo&&geo.clubs)||[]).map(c=>c.n));
  return ((live&&live.clubs)||[]).filter(c=>
    c.status==='Active'&&!placed.has(c.n)&&matches(c,f));
}
