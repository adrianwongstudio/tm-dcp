// Unit tests for docs/js/model/, without a browser:  node --test tests/model_test.mjs
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {LIVE} from '../docs/js/year.js';
import * as M from '../docs/js/model/clubs.js';
import {meetingDays, meetingSlot, placedClubs, unplacedClubs} from '../docs/js/model/places.js';

const doc=p=>JSON.parse(readFileSync(new URL(`../docs/d/${p}`,import.meta.url)));

test('a goal fed by two rows is met only when both are', ()=>{
  const g=[4,2,2,2,1,1,4,4,4,0,1,1];
  const st=M.closedStates(g);
  assert.equal(st.length,10);
  assert.equal(st[8],'d');
  assert.equal(st.filter(s=>s==='m').length,9);
  assert.deepEqual(M.closedStates(Array(12).fill(null)),Array(10).fill('d'));
});

test('recognition ranks best first', ()=>{
  const order=['Smedley Distinguished',"President's Distinguished",'Select Distinguished','Distinguished',''];
  assert.deepEqual(order.map(M.stRank),[0,1,2,3,4]);
  assert.equal(M.stRank(null),4);
});

test('the success plan reads Y and N, and anything else as unknown', ()=>{
  assert.deepEqual(['Y','n',' yes','N','','Met',null].map(M.cspRank),[0,1,0,1,2,2,2]);
});

test('club years fall back to cyears for a district with no archive', ()=>{
  assert.deepEqual(M.clubYears({years:['a','b'],cyears:['c']}),['a','b']);
  assert.deepEqual(M.clubYears({years:[],cyears:['c']}),['c']);
  assert.deepEqual(M.clubYears(null),[]);
  assert.deepEqual(M.tableYears({years:['a']},{py:'b'}),['a',LIVE]);
  assert.deepEqual(M.tableYears({years:['a']},null),['a']);
});

test("a club's year is its own record, else the one another district kept", ()=>{
  const c={n:'1',y:{'2023-2024':{f:6},'2024-2025':{f:null}},ay:{'2024-2025':{f:3,x:'121'}}};
  assert.deepEqual(M.clubYear(c,'2023-2024'),{rec:{f:6},away:null});
  assert.deepEqual(M.clubScore(c,'2024-2025'),{f:3,away:'121'});
  assert.deepEqual(M.clubScore(c,'2022-2023'),{f:null,away:null});
  const L={clubs:[{n:'1',met:4,now:'Select',mb:20,md:22,v:[],csp:'Y'}]};
  assert.equal(M.clubYear(c,LIVE,L).rec.st,'Select Distinguished');
  assert.equal(M.clubScore(c,LIVE,L).f,4);
  assert.equal(M.clubYear({n:'9'},LIVE,L).rec,null);
});

test('district clubs add the live roster newcomers once', ()=>{
  const D={clubs:[{n:'1',m:'A',y:{}}]};
  const L={clubs:[{n:'1',m:'A'},{n:'2',m:'B',d:'C',a:'3'}]};
  assert.deepEqual(M.districtClubs(D,L).map(c=>c.n),['1','2']);
  assert.deepEqual(M.districtClubs(null,null),[]);
});

test('away years merge both documents by district', ()=>{
  const D={clubs:[{n:'1',o:[['121',['2021-2022','2022-2023']]]}]};
  const L={clubs:[{n:'1',o:[['121',['2022-2023']],['227',['2026-2027']]]}]};
  const away=M.awayYears(D,L,'1');
  assert.deepEqual(Object.keys(away).sort(),['121','227']);
  assert.deepEqual([...away['121']].sort(),['2021-2022','2022-2023']);
  assert.deepEqual(M.awayYears(D,L,'nope'),{});
});

test("District 21's archive: goal rows never claim more than the dashboard scored", ()=>{
  const D=doc('21/data.json');
  let years=0;
  for(const c of D.clubs) for(const y of D.years){
    const r=(c.y||{})[y];
    if(!r||!r.g||r.f==null) continue;
    years++;
    const met=M.closedStates(r.g).filter(s=>s==='m').length;
    assert.ok(met<=r.f,`${c.n} ${y}: rows say ${met}, dashboard ${r.f}`);
  }
  assert.ok(years>400,`only ${years} club-years read`);
});

test('retention is the base over everyone on the roster this year, rounded down', ()=>{
  const club=(mb,a,b)=>({mb,v:[0,0,0,0,0,0,a,b,0,0,0,0]});
  assert.equal(M.retention(club(37,4,6)),78);
  assert.equal(M.retention(club(20,null,null)),100);
  assert.equal(M.retention(club(0,3,0)),null);
  assert.equal(M.retention(club(null,0,0)),null);
});

test('a club is found by number in either document, or not at all', ()=>{
  const doc={clubs:[{n:'1'},{n:'2',m:'B'}]};
  assert.equal(M.findClub(doc,'2').m,'B');
  assert.equal(M.findClub(doc,'3'),undefined);
  assert.equal(M.findClub(null,'2'),undefined);
  assert.equal(M.findClub({},'2'),undefined);
});

test('each report row knows the goal it helps earn', ()=>{
  assert.deepEqual(M.ROWGOAL,[0,1,2,3,4,5,6,7,8,8,9,9]);
});

test('goal shares count the clubs that met each row', ()=>{
  const all=[4,2,2,2,1,1,4,4,4,4,1,1], none=Array(12).fill(null);
  assert.deepEqual(M.goalShares([all,none]),Array(12).fill(50));
  assert.equal(M.goalShares([all,[...all.slice(0,11),0]])[11],50);
  assert.deepEqual(M.goalShares([]),Array(12).fill(0));
});

test('goal rows leave out clubs with no members', ()=>{
  const D={clubs:[{n:'1',y:{a:{g:[1],md:20}}},{n:'2',y:{a:{g:[2],md:0}}},{n:'3',y:{}}]};
  const L={clubs:[{n:'1',md:9,v:[3]},{n:'2',md:0,v:[4]}]};
  assert.deepEqual(M.goalRows(D,L,'a'),[[1]]);
  assert.deepEqual(M.goalRows(D,L,LIVE),[[3]]);
});

test("the open year's table keeps a club the district has lost", ()=>{
  const D={clubs:[{n:'1',m:'A',y:{}},{n:'2',m:'B',d:'C',a:'3',y:{}}]};
  const L={clubs:[{n:'1',m:'A',met:4,st:['m'],md:20}]};
  const rows=M.tableRows(D,L,LIVE);
  assert.deepEqual(rows.map(r=>[r.n,r.met,r.gone]),[['1',4,false],['2',null,true]]);
  assert.equal(rows[0].goals,M.GOAL10);
  assert.deepEqual(M.tableRows(null,L,LIVE).map(r=>r.n),['1']);
});

test("a finished year's table reads that year's record", ()=>{
  const g=[4,2,2,2,1,1,4,4,null,4,1,1];
  const D={clubs:[{n:'1',m:'A',d:'Z',a:'9',y:{a:{f:10,g,md:22,mb:20,st:'Distinguished',d:'C',a:'3'}}},
                  {n:'2',m:'B',y:{a:{f:null}}}]};
  const [row,...rest]=M.tableRows(D,{clubs:[]},'a');
  assert.equal(rest.length,0);
  assert.deepEqual([row.d,row.a,row.met,row.ng,row.short,row.gone],['C','3',10,2,1,true]);
  assert.equal(M.tableRows(D,null,'a')[0].gone,false);   // unknown until the roster lands
});

test('meeting days are read from free text', ()=>{
  assert.deepEqual(meetingDays('2nd & 4th Wednesdays'),['wed']);
  assert.deepEqual(meetingDays('1st and 3rd Tuesday of the Month'),['tue']);
  assert.deepEqual(meetingDays('Tues and Thurs'),['tue','thu']);
  assert.deepEqual(meetingDays('mercredi'),[]);
  assert.deepEqual(meetingDays(undefined),[]);
});

test('the start time decides morning, lunch or evening', ()=>{
  const slots=list=>list.map(meetingSlot);
  assert.deepEqual(slots(['7:00 am - 8:10 am','10:00 am']),['morning','morning']);
  assert.deepEqual(slots(['12:05 pm','11:00 - 1:00 pm','noon','12 - 1 PM']),['lunch','lunch','lunch','lunch']);
  assert.deepEqual(slots(['7:00-8:30pm','19:00','2nd: 7:30-9:00 pm','6-8 pm','5:00 PM','1830']),Array(6).fill('evening'));
  assert.deepEqual(slots(['2:00 PM','',undefined]),['','','']);
});

const pick=over=>({div:'',q:'',restrict:'',online:false,day:'',time:'',...over});
const GEO={clubs:[{n:'0012',m:'Alpha',d:'A',r:1,v:1},{n:'0034',m:'Beta',d:'B'}]};
const nos=list=>list.map(c=>c.n);

test('each map filter narrows the pins, and they stack', ()=>{
  const shown=over=>nos(placedClubs(GEO,pick(over)));
  assert.deepEqual(shown(),['0012','0034']);
  assert.deepEqual(shown({div:'B'}),['0034']);
  assert.deepEqual(shown({q:' ALPHA '}),['0012']);
  assert.deepEqual(shown({q:'34'}),['0034']);
  assert.deepEqual(shown({restrict:'restricted'}),['0012']);
  assert.deepEqual(shown({restrict:'open'}),['0034']);
  assert.deepEqual(shown({restrict:'open',online:true}),[]);
  assert.deepEqual(placedClubs(null,pick()),[]);
});

test('active clubs with no pin are listed, unless a membership filter is on', ()=>{
  const live={clubs:[{n:'0012',m:'Alpha',status:'Active'},{n:'0056',m:'Gamma',d:'A',status:'Active'},
                     {n:'0078',m:'Delta',d:'A',status:'Suspended'}]};
  const shown=over=>nos(unplacedClubs(GEO,live,pick(over)));
  assert.deepEqual(shown(),['0056']);
  assert.deepEqual(shown({online:true}),['0056']);
  assert.deepEqual(shown({div:'B'}),[]);
  assert.deepEqual(shown({restrict:'open'}),[]);
  assert.deepEqual(unplacedClubs(GEO,null,pick()),[]);
});

test('day and time filters stack, and stand down clubs with no pin', ()=>{
  const geo={clubs:[{n:'1',m:'A',day:'Tuesdays',t:'7:00 pm'},{n:'2',m:'B',day:'Saturday',t:'10:00 am'},
                    {n:'3',m:'C'}]};
  const shown=over=>nos(placedClubs(geo,pick(over)));
  assert.deepEqual(shown({day:'tue'}),['1']);
  assert.deepEqual(shown({day:'weekend'}),['2']);
  assert.deepEqual(shown({time:'evening'}),['1']);
  assert.deepEqual(shown({day:'tue',time:'morning'}),[]);
  const live={clubs:[{n:'9',m:'Z',status:'Active'}]};
  assert.deepEqual(unplacedClubs(geo,live,pick({day:'tue'})),[]);
  assert.deepEqual(unplacedClubs(geo,live,pick({time:'lunch'})),[]);
});
