// Unit tests for docs/js/model/clubs.js, without a browser:  node --test tests/model_test.mjs
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {LIVE} from '../docs/js/year.js';
import * as M from '../docs/js/model/clubs.js';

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
