import {rectify, unrectify} from "./registration.js";
import {predictBuildingSurfaces, refineModelFromConfirmed, viewAspect} from "./projection3d.js";

// Manual estimates survive refits, but can never vote for geometry.
export function markMeasured(region, index, mode="certain") {
  const old = region.measured ?? (region.confirmed ? region.pts.map((_,i)=>i) : []);
  const edited = index == null ? region.pts.map((_,i)=>i) : [index];
  const update = (indices, add) => [
    ...indices.filter(i=>!edited.includes(i)), ...(add ? edited : [])
  ].sort((a,b)=>a-b);
  region.measured = update(old, mode==="certain");
  region.estimated = update(region.estimated || [], mode==="estimate");
  region.confirmed = region.measured.length>0;
  region.predicted = !region.confirmed;
}

export function refreshRegions(building, view, dir, params) {
  if (!view.pose || view.occluded) return;
  const kept = (view.regions || []).filter(r => r.confirmed || r.estimated?.length || r.kind === "custom" || r.renamed || r.videoOutline);
  const ids = new Set([...kept.map(r=>r.id), ...(view.hiddenRegions || [])]);
  const roof = kept.find(r=>r.id==="roof" && r.confirmed && !r.videoOutline &&
    r.pts.length===building.footprint_m?.length);
  const pins = new Map();
  roof?.pts.forEach((pt,i)=>{
    if ((!roof.measured || roof.measured.includes(i)) && !roof.estimated?.includes(i)) pins.set(i,pt);
  });
  const suggestions = view.unposed ? [] : predictBuildingSurfaces(building, {...view.pose,dir}, viewAspect(view), params,pins);
  const byId = new Map(suggestions.map(r=>[r.id,r]));
  for (const r of kept) {
    const next = byId.get(r.id);
    if (r.videoOutline || !next || next.pts.length !== r.pts.length || (r.confirmed && !r.measured)) continue;
    r.pts = r.pts.map((pt,i)=>r.measured?.includes(i) || r.estimated?.includes(i) ? pt : next.pts[i]);
  }
  view.regions = [...kept,...suggestions.filter(r=>!ids.has(r.id))];
  if (view.registration?.generated && view.registration.status !== "checked" &&
      !(view.lines?.length || view.doors?.length || view.windows?.length)) {
    const wall = view.regions.find(r=>r.kind==="wall" && r.side===view.registration.side);
    if (wall) view.registration.corners = wall.pts.map(p=>[...p]);
    else delete view.registration;
  }
}

// Recompute from observations, not the last optimizer state. Removal is reversible.
export function refit(building, record) {
  const fit = refineModelFromConfirmed(building,record.views);
  record.model3d = fit.params;
  record.fit = {views:fit.viewCount, observations:fit.observations || 0, rmse:fit.rmse,
    corners:Object.keys(fit.params.tracks || {}).length};
  for (const [dir,v] of Object.entries(record.views)) {
    if (v?.regions) refreshRegions(building, v, dir, record.model3d);
  }
  return fit;
}

// Keep prior geometry linked to its own frame when the same compass slot is reused.
export function archiveView(record,dir) {
  const view = record.views?.[dir];
  if (!view || !(view.confirmed || view.regions?.some(r=>r.confirmed || r.estimated?.length) ||
      view.lines?.length || view.doors?.length || view.windows?.length || view.registration?.status==="checked")) return;
  const {photo, ...geometry} = view;
  (record.revisions ??= []).push({dir, archivedAt:new Date().toISOString(), view:structuredClone(geometry)});
}

// Transfer only coplanar polygons. The user must align the same wall in each
// image; this also works for a video still without camera extrinsics.
export function transferAreas(views, targetDir) {
  const target = views[targetDir];
  const wall = target?.registration;
  const project = unrectify(wall?.corners);
  if (!project || target.occluded || (wall.generated && wall.status!=="checked")) return [];
  const existing = new Set((target.regions || []).map(r=>r.originId || r.id));
  const result = [];
  for (const [dir,view] of Object.entries(views)) {
    const source = view?.registration;
    if (dir===targetDir || !view?.confirmed || view.occluded || !source ||
        (source.generated && source.status!=="checked") || source.side!==wall.side ||
        (source.floor??0)!==(wall.floor??0) || (source.inset??0)!==(wall.inset??0) ||
        Math.abs(source.height-wall.height)>.01) continue;
    const uv = rectify(source.corners);
    if (!uv) continue;
    for (const r of view.regions || []) {
      if (r.kind!=="custom" || !r.confirmed || r.estimated?.length || (r.measured && r.measured.length!==r.pts.length) || r.originId || existing.has(r.id) || !r.pts?.length) continue;
      const coords = r.pts.map(uv);
      if (coords.some(p=>!p)) continue;
      const pts = coords.map(project);
      if (pts.some(p=>!p || !p.every(v=>v>=0 && v<=1))) continue;
      existing.add(r.id);
      result.push({id:"copy_"+r.id, kind:"custom", label:r.label, pts,
        sourceDir:dir, originId:r.id, predicted:true, confirmed:false});
    }
  }
  return result;
}

// Match an unreviewed video contour to one projected wall. Try all start
// vertices and both windings. Never assign a measured polygon automatically.
export function matchVideoWalls(view) {
  if (!view.orbis || !view.pose?.frame || view.unposed || view.occluded) return;
  const aspect = viewAspect(view);
  const distance = (a,b)=>Math.hypot((a[0]-b[0])*aspect,a[1]-b[1]);
  const walls = view.regions.filter(r=>r.kind==="wall" && r.predicted && !r.confirmed && !r.videoOutline);
  const proposals = [];
  for (const outline of view.regions) {
    if (outline.kind!=="custom" || !outline.id.startsWith("video_") ||
        outline.confirmed || outline.pts.length!==4 || !outline.predicted) continue;
    const matches = [];
    for (const wall of walls) {
      const shortest = Math.min(...wall.pts.map((p,i)=>distance(p,wall.pts[(i+1)%4])));
      for (let start=0; start<4; start++) for (const step of [1,-1]) {
        const pts = wall.pts.map((_,i)=>outline.pts[(start+i*step+4)%4]);
        const error = Math.max(...pts.map((p,i)=>distance(p,wall.pts[i])));
        if (error < Math.min(.035, shortest*.2)) matches.push({wall,outline,pts});
      }
    }
    if (matches.length===1) proposals.push(matches[0]);
  }
  for (const {wall,outline,pts} of proposals) {
    if (proposals.filter(p=>p.wall===wall).length!==1) continue;
    Object.assign(wall,{pts,videoOutline:outline.id,originId:outline.originId,sourceDir:outline.sourceDir});
    view.regions.splice(view.regions.indexOf(outline),1);
    if (view.registration?.generated && view.registration.side===wall.side &&
        view.registration.status!=="checked" && !view.lines?.length && !view.windows?.length && !view.doors?.length) {
      view.registration.corners=pts.map(p=>[...p]);
    }
  }
}
