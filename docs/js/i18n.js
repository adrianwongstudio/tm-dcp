export let DICT={};
/* An imported binding cannot be reassigned from another module. */
export const setDict=d=>{DICT=d;};
/* T('English source', {vars}) — the English is the key and the fallback. */
export function T(src,vars){
  let out=DICT[src]||src;
  if(vars) out=out.replace(/\{(\w+)\}/g,(m,k)=>k in vars?vars[k]:m);
  return out;
}
