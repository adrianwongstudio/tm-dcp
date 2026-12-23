import {S} from './state.js?v=cbc1ea7d81';

/* The year on screen. LIVE stands for the year still running. This module
   imports no view, so any view can use it without importing another. */
export const LIVE = '__live';

let redraw=()=>{};
/* app.js registers what a change of year redraws. */
export const onYear=f=>{redraw=f;};

/* Every year-scoped section redraws together, from whichever control moved. */
export function setYear(y){
  S.yearPicked=true; S.year=y;
  redraw();
}
