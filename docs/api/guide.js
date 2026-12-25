/* The API guide: copy buttons, the language picker, coloured strings and the
   contents list. Without it every sample is still on the page. */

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
  button.textContent = 'Copy';
  button.onclick = async () => {
    const shown = [...head.parentElement.querySelectorAll('pre')].find(pre => !pre.hidden);
    await navigator.clipboard.writeText(shown.textContent);
    button.textContent = 'Copied';
    setTimeout(() => { button.textContent = 'Copy'; }, 2000);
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
