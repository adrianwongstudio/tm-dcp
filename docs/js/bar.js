import {$} from './dom.js?v=c88da66978';
import {T} from './i18n.js?v=c88da66978';

/* The bar's own controls, on the board and on the API guide alike. */

/* ---------- menu ---------- */
(function(){
  const mast=document.querySelector('.mast'),btn=$('menubtn');
  const set=open=>{mast.classList.toggle('menu-open',open);btn.setAttribute('aria-expanded',String(open));};
  btn.onclick=()=>set(btn.getAttribute('aria-expanded')!=='true');
  $('mastnav').addEventListener('click',e=>{if(e.target.closest('a')) set(false);});
  // Contact folds into the open menu on a phone, and takes focus back when its dialog shuts.
  document.addEventListener('click',e=>{if(!e.target.closest('.menu,.contactbtn')) set(false);});
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&btn.getAttribute('aria-expanded')==='true'){set(false);btn.focus();}
  });
})();

/* ---------- theme ---------- */
let themed=()=>{};
/* Registers what a page redraws by hand when the theme turns over. */
export const onTheme=f=>{themed=f;};
(function(){
  const root=document.documentElement,btn=$('themetoggle');
  const isDark=()=>root.getAttribute('data-theme')==='dark'||
    (!root.hasAttribute('data-theme')&&matchMedia('(prefers-color-scheme: dark)').matches);
  const label=()=>btn.setAttribute('aria-label',isDark()?T('Switch to light theme'):T('Switch to dark theme'));
  btn.onclick=()=>{
    const next=isDark()?'light':'dark';
    root.setAttribute('data-theme',next);
    try{localStorage.setItem('tm-theme',next);}catch(e){}
    label();
    themed();
  };
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>{
    label();
    themed();
  });
  label();
})();
