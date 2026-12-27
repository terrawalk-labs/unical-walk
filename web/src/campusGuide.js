// Additional destinations refer to building centroids, not surveyed doorways.
// Room assignments: https://www.mat.unical.it/informatica/Aule
const stops = {
  "17A":"Centro Linguistico di Ateneo · CLA",
  "18D":"ITM · CNR",
  "16C":"Laboratorio informatico 16C2",
  "30B":"Aule MT6, MT7 (sala studio) e MT8",
  "31A":"Aule MT5, MT5bis e MT15",
  "31B":"Aule MT13 e MT14",
  "42D":"Laboratorio informatico DIMES",
};
const names = {
  "Biblioteca di Area tecnico-scientifica. BATS.":"BATS · Biblioteca di Area Tecnico-Scientifica",
  "Biblioteca interdipartimentale di scienze economiche e sociali Ezio Tarantelli.":"Biblioteca Ezio Tarantelli · Scienze economiche e sociali",
  "Biblioteca di Area umanistica Francesco Ernesto Fagiani. BAU.":"BAU · Biblioteca Francesco Ernesto Fagiani",
  "TAU Teatro Auditorium Unical":"TAU · Teatro Auditorium UniCal",
  "Unical Pensiline":"Terminal UniCal · Pensiline",
};
export function campusGuide(map) {
  if (!map) return map;
  const venues=(map.venues||[]).filter(v=>!["lawyer","hairdresser","jewelry","motorway_junction"].includes(v.kind)
    && !/^studio legale\b/i.test(v.name)).map(v=>({...v,name:names[v.name]||v.name}));
  for (const b of map.buildings||[]) {
    if (!stops[b.name]) continue;
    venues.push({id:"room_"+b.id,kind:"university",name:stops[b.name]+" · Cubo "+b.name,
      lat:b.lat,lon:b.lon,entity_type:"venue",traceable:false});
  }
  return {...map,venues};
}

export function nearestStreet(roads,x,z,radius=24) {
  let best=radius**2, label="";
  for(const road of roads) {
    if(!road.name || x<road.minX-radius || x>road.maxX+radius ||
      z<road.minZ-radius || z>road.maxZ+radius) continue;
    for(let i=1;i<road.pts.length;i++) {
      const [a,b]=road.pts[i-1],[c,d]=road.pts[i], dx=c-a,dz=d-b;
      const t=Math.max(0,Math.min(1,((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz||1)));
      const dist=(x-a-dx*t)**2+(z-b-dz*t)**2;
      if(dist<best) { best=dist; label=road.name; }
    }
  }
  return label;
}
