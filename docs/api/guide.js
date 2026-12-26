/* The API guide: the board's bar in the reader's language, copy buttons, the
   language picker, coloured strings and the contents list. Without it every
   sample is still on the page. */
import '../js/bar.js?v=c88da66978';
import {wireContact} from '../js/contact.js?v=c88da66978';
import {assetUrl, getJSON} from '../js/dom.js?v=c88da66978';
import {buildDistrictNav, pickDistrict} from '../js/district.js?v=c88da66978';
import {T} from '../js/i18n.js?v=c88da66978';
import {buildLangNav, loadLang} from '../js/lang.js?v=c88da66978';
import {S} from '../js/state.js?v=c88da66978';

await loadLang('api');
buildLangNav();

const escape = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
// Strings in yellow. A quoted name before a colon is a JSON field, so it stays white.
const STRING = /"[^"\n]*":?|'[^'\n]*'|`[^`]*`/g;

for (const code of document.querySelectorAll('.panel pre code')) {
  code.innerHTML = escape(code.textContent).replace(STRING, s => s.endsWith(':') ? s : `<span class="str">${s}</span>`);
}

for (const head of document.querySelectorAll('.panel[data-copy] .panelhead')) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy';
  button.textContent = T('Copy');
  button.onclick = async () => {
    const shown = [...head.parentElement.querySelectorAll('pre')].find(pre => !pre.hidden);
    await navigator.clipboard.writeText(shown.textContent);
    button.textContent = T('Copied');
    setTimeout(() => { button.textContent = T('Copy'); }, 2000);
  };
  head.append(button);
}

const picker = document.getElementById('lang');
const showLanguage = () => {
  for (const pre of document.querySelectorAll('pre[data-lang]')) pre.hidden = pre.dataset.lang !== picker.value;
};
picker.hidden = false;
picker.onchange = showLanguage;
showLanguage();

const toc = document.getElementById('toc');
const button = document.getElementById('tocbtn');
const setOpen = open => {
  toc.classList.toggle('open', open);
  button.setAttribute('aria-expanded', String(open));
};
button.onclick = () => setOpen(!toc.classList.contains('open'));
toc.addEventListener('click', e => { if (e.target.closest('a')) setOpen(false); });
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && toc.classList.contains('open')) { setOpen(false); button.focus(); }
});

/* The translated text is longer or shorter than the English the browser scrolled by. */
if (location.hash) document.querySelector(location.hash)?.scrollIntoView();

/* The section being read is the last one whose top has passed under the bar. */
const sections = [...document.querySelectorAll('.guide section')];
const links = [...toc.querySelectorAll('a')];
const mark = () => {
  const atEnd = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
  const current = atEnd ? sections.at(-1) : sections.findLast(s => s.getBoundingClientRect().top < 160) ?? sections[0];
  for (const a of links) {
    if (a.hash === `#${current.id}`) a.setAttribute('aria-current', 'true');
    else a.removeAttribute('aria-current');
  }
  const active = toc.querySelector('[aria-current]');
  if (active.offsetTop < toc.scrollTop || active.offsetTop + active.offsetHeight > toc.scrollTop + toc.clientHeight) {
    toc.scrollTop = active.offsetTop - toc.clientHeight / 2;
  }
};
addEventListener('scroll', mark, { passive: true });
mark();

/* The bar names the reader's district, and Contact reads its address from that
   district's file, as on the board. */
const index = await getJSON(assetUrl('districts.json'));
const did = pickDistrict(index);
buildDistrictNav(index, did);
S.d = await getJSON(`../d/${did}/data.json?v=${index.districts[did].vd}`);
wireContact();
