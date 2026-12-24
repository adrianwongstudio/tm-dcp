/* Which clubs the map section shows. `f` is what the reader picked:
   {div, q, restrict, online, day, time}, each empty when it narrows nothing. */

const DAY=/\b(monday|mon|tuesday|tues|tue|wednesday|weds|wed|thursday|thurs|thur|thu|friday|fri|saturday|sat|sunday|sun)s?\b/g;

/* The weekdays named in a club's free-text meeting day, as 'mon'..'sun'. */
export const meetingDays=text=>
  [...new Set(((text||'').toLowerCase().match(DAY)||[]).map(d=>d.slice(0,3)))];

/* 'morning' (before 11), 'lunch' (11 to before 2), 'evening' (5 on) or '',
   judged by the first time written in the club's free-text meeting time. */
export function meetingSlot(text){
  const s=(text||'').toLowerCase();
  if(s.includes('noon')) return 'lunch';
  const m=s.match(/(\d{1,2})(?:[:.h]?\d\d|(?=\s*(?:-|–|to\b|[ap]\.?m)))/);
  if(!m) return '';
  let h=+m[1];
  const rest=s.slice(m.index+m[0].length);
  const half=rest.match(/([ap])\.?m/);
  // "11:00 - 1:00 pm" and "12 - 1 PM": the pm belongs to the end of the range.
  if(half&&h<=12){
    const am=half[1]==='a'||(h===11&&/(-|–|to)\s*(12|0?[1-9])\b/.test(rest));
    h=h%12+(am?0:12);
  }
  return h>=17?'evening':h>=11&&h<14?'lunch':h>=5&&h<11?'morning':'';
}

const onDay=(c,day)=>meetingDays(c.day).some(d=>
  day==='weekend'?d==='sat'||d==='sun':d===day);

const matches=(c,f)=>{
  const q=f.q.trim().toLowerCase();
  return (!f.div||c.d===f.div)&&(!q||c.m.toLowerCase().includes(q)||c.n.includes(q));
};

/* The clubs with a pin. `r` says the club restricts who may join, and nothing
   about which kind: a company club and an advanced club carry it alike. */
export const placedClubs=(geo,f)=>((geo&&geo.clubs)||[]).filter(c=>
  matches(c,f)&&(!f.day||onDay(c,f.day))&&(!f.time||meetingSlot(c.t)===f.time)
  &&!(f.restrict==='restricted'&&!c.r)&&!(f.restrict==='open'&&c.r)
  &&!(f.online&&!c.v));

/* Active clubs in the roster that have no pin: online-only, or no address on
   file. The division filter and the search narrow them too, so a club found by
   name is found whether or not it has a pin. Online-only clubs are the bulk of
   them, so "Meets online" leaves them showing; the membership, day and time
   filters need data these clubs do not carry, so while one is on they stand
   down. */
export function unplacedClubs(geo,live,f){
  if(f.restrict||f.day||f.time) return [];
  const placed=new Set(((geo&&geo.clubs)||[]).map(c=>c.n));
  return ((live&&live.clubs)||[]).filter(c=>
    c.status==='Active'&&!placed.has(c.n)&&matches(c,f));
}
