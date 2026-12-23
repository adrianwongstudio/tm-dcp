import {coachMark, esc} from '../format.js?v=cbc1ea7d81';
import {T} from '../i18n.js?v=cbc1ea7d81';
import {S} from '../state.js?v=cbc1ea7d81';
import {byName, mapScore, mapSig} from './marks.js?v=cbc1ea7d81';

export function mapPopup(c){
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

/* A cluster that still exists at zoomToClub's own 6km can only mean two
   clubs meet close enough together — the same building, say — that no view
   wide enough to keep the 6km of context can tell their pins apart; that is
   a property of the ground, not of the zoom, so no amount of further
   zooming fixes it. A short list by name does what the pins cannot. */
export function clusterPopup(markers){
  const items=(markers||[]).map(m=>m.club).filter(Boolean).sort(byName);
  return `<p class="mappop-name">${esc(T('{n} clubs',{n:items.length}))}</p>
    <ul class="mappop-cluster">${items.map(c=>
      `<li><button type="button" class="maprow mappop-open" data-club="${esc(c.n)}">`+
      `<i class="mappin ${mapSig(mapScore(c.n))}" aria-hidden="true"></i>`+
      `<span class="maprow-name">${esc(c.m)}${coachMark(c.n)}</span></button></li>`).join('')}</ul>`;
}
