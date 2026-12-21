/* The page's shared state: the loaded documents and every view's settings.
   Every field is named here, so this is the one place to see what is shared. */
export const S={
  // the district and its documents
  did:null, index:null, d:null, l:null, geo:null, geoNone:false,
  coaches:{}, standing:null, distyears:null, forecast:null,
  // lookups built from l on first use
  roster:null, livebyno:null,
  // what the reader picked
  year:null, yearPicked:false, mv:null, dgYear:null, askedClub:null,
  lvSort:{k:'met',dir:-1}, eyebrow:null,
  // the map
  map:null, mapLayer:null, mapMarkers:null, mapDiv:'', mapQ:'', mapRestrict:'', mapOnline:false,
};
