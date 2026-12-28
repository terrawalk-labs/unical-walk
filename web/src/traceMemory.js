// Proposals are linked to a source observation. They must never vote in a fit.
import {cameraBasis, projectPoint3D, viewAspect} from "./projection3d.js";
import {rectify, unrectify} from "./registration.js";

export const flatSite = b => ["plaza","parking"].includes(b?.entity_type);

export function groundXYZ(b, view, [x,y], p={oy:.008}) {
  if (!view?.pose || view.unposed) return null;
  const {C,right,forward,up,fovDeg,frame}=cameraBasis(b,view.pose,
    view.pose.actual ? 0 : p.viewDz?.[view.pose.dir] || 0,p.rotation?.[view.pose.dir]);
  const k=Math.tan(fovDeg*Math.PI/360)*(p.fovScale||1);
  const u=frame?(x-frame.cx)/frame.fx:2*(x-.5-(p.ox||0))*k*viewAspect(view);
  const v=frame?(frame.cy-y)/frame.fy:2*(.5+(p.oy||0)-y)*k;
  const ray=forward.map((n,i)=>n+u*right[i]+v*up[i]);
  if (ray[2]>=-.03 || C[2]<=0) return null;
  const distance=((p.dz||0)-C[2])/ray[2];
  if (!(distance>0 && distance<1000)) return null;
  return [C[0]+distance*ray[0]-(p.dx||0),C[1]+distance*ray[1]-(p.dy||0),0];
}

function warp(matrix,[x,y]) {
  const [u,v,w]=matrix.map(([a,b,c])=>a*x+b*y+c);
  return w>0 ? [u/w,v/w] : null;
}

function visible(points) {
  return points.every(pt=>pt && pt.every(Number.isFinite)) &&
    points.some(pt=>pt.every(v=>v>=0 && v<=1));
}

export function onGround(b,r) {
  if(r.plane) return r.plane==="ground";
  return flatSite(b) || /marciapied|prat[in]|aiuol|strada|asfalto|parchegg|paviment|scal|rampa|verde|giardin|siepe|passaggio|cortile|piazz|terreno|sentier|gradin/i.test(r.label);
}

function surfaces(b,view,p) {
  if (!view.pose || view.unposed || view.occluded) return [];
  return (view.regions||[]).filter(r=>r.kind==="custom" && r.confirmed &&
    !r.originId && !r.estimated?.length && (!r.measured || r.measured.length===r.pts.length) &&
    onGround(b,r))
    .map(r=>({...r,xyz:r.pts.map(pt=>groundXYZ(b,view,pt,p))}));
}

export function groundObservations(b,record) {
  return Object.entries(record.views||{}).flatMap(([dir,v])=>
    surfaces(b,v,record.model3d).filter(r=>r.xyz.every(Boolean)).map(r=>({
      dir,id:r.id,label:r.label,confirmed:!!v.confirmed,xyz:r.xyz,plane:"ground-estimate"
    })));
}

function quad(item) {
  return item.quad || [[item.x0,item.y1],[item.x1,item.y1],[item.x1,item.y0],[item.x0,item.y0]];
}

export function recall(b,record,dir,matches={}) {
  const target=record.views[dir], p=record.model3d||{oy:.008};
  if (!target || target.occluded) return 0;
  // A manually registered plane is enough for a wall homography.
  const wallOnly = !target.pose || target.unposed;
  if (wallOnly && (flatSite(b) || !target.registration?.manual)) return 0;
  // Regenerate untouched predictions and keep every human correction.
  const regions=target.regions=(target.regions||[]).filter(r=>
    !r.recalled || r.confirmed || r.estimated?.length || r.renamed || r.refined);
  const known=new Set([...regions.map(r=>r.originId||r.id),...(target.hiddenRegions||[])]);
  const before=regions.length;
  const sources=Object.entries(record.views).filter(([key])=>key!==dir);
  for(const old of [...(record.revisions||[])].reverse()){
    if(old.dir===dir && old.view?.pose?.actual) {
      sources.unshift([dir,old.view,old.archivedAt]);
      break;
    }
  }
  for(const [from,view,archived] of sources) {
    if(!view || view.occluded) continue;
    if((view.unposed || !view.pose) && (flatSite(b) || !view.registration?.manual)) continue;
    const draft = !view.confirmed && from!==dir;
    if (draft && (flatSite(b) || !(view.doors?.length || view.windows?.length))) continue;
    const match=archived && target.retake?.revision===archived ? target.retake : matches[from];
    function propose(r,pts,method,extra={}) {
      if(known.has(r.id)||known.has("copy_"+r.id)||!visible(pts)) return;
      known.add(r.id);
      regions.push({id:"copy_"+r.id,originId:r.id,label:r.label,kind:"custom",sourceDir:from,
        pts,method,plane:r.plane,...extra,recalled:true,predicted:true,confirmed:false,measured:[]});
    }
    if(archived && match?.matrix) {
      for(const r of view.regions||[]) {
        if(r.kind==="custom" && r.confirmed)
          propose({...r,id:r.originId||r.id},r.pts.map(pt=>warp(match.matrix,pt)),"retake",
            {matchErrorPx:match.median_px,support:match.inliers});
      }
      for(const field of ["doors","windows","lines"]) {
        for(const [i,item] of (view[field]||[]).entries()) {
          const id=item.originId||item.traceId||[from,field,i].join("_");
          const pts=(field==="lines"?[item.p0,item.p1]:quad(item)).map(pt=>warp(match.matrix,pt));
          if(target[field]?.some(t=>t.originId===id))continue;
          const label=field==="doors"?"Porta":field==="windows"?"Finestra":item.kind;
          propose({id,label},pts,"retake",{feature:{field,item,side:view.registration?.side}});
        }
      }
    }
    for(const r of draft || wallOnly ? [] : surfaces(b,view,p)){
      const pts=match?.matrix ? r.pts.map(pt=>warp(match.matrix,pt)) :
        r.xyz.map(x=>x && projectPoint3D(x,b,target.pose,viewAspect(target),p));
      propose(r,pts,match?.matrix?"ground-match":"ground-plane",
        {matchErrorPx:match?.median_px, support:match?.inliers});
    }
    const reg=view.registration;
    if (flatSite(b)) {
      for (const [i,item] of (view.lines||[]).entries()) {
        const id=item.traceId||[from,"lines",i].join("_");
        if(item.originId || target.lines?.some(t=>t.originId===id))continue;
        const pts=[item.p0,item.p1].map(pt=>{
          if(match?.matrix) return warp(match.matrix,pt);
          const xyz=groundXYZ(b,view,pt,p);
          return xyz && projectPoint3D(xyz,b,target.pose,viewAspect(target),p);
        });
        propose({id,label:item.label||item.kind},pts,match?.matrix?"ground-match":"ground-plane",
          {feature:{field:"lines",item}});
      }
      continue;
    }
    if(!reg) continue;
    const wall=regions.find(r=>r.kind==="wall" && r.side===reg.side);
    const dst=target.registration?.side===reg.side ? target.registration : null;
    if(dst && ((reg.floor||0)!==(dst.floor||0)||(reg.inset||0)!==(dst.inset||0)||
      Math.abs(reg.height-dst.height)>.01)) continue;
    if(!dst && (!wall || reg.floor || reg.inset || Math.abs(reg.height-b.height_m)>.1))continue;
    const uv=rectify(reg.corners), draw=unrectify(dst?.corners||wall?.pts);
    if(!uv||!draw) continue;
    for (const r of view.regions||[]) {
      if(draft || onGround(b,r) || r.kind!=="custom" || !r.confirmed || r.originId || r.estimated?.length ||
        (r.measured && r.measured.length!==r.pts.length))continue;
      const coords=r.pts.map(uv);
      if(coords.every(pt=>pt?.every(n=>n>=0&&n<=1))) propose(r,coords.map(draw),"wall");
    }
    for(const field of draft ? ["doors","windows"] : ["doors","windows","lines"]) {
      for(const [i,item] of (view[field]||[]).entries()) {
        const id=item.originId||item.traceId||[from,field,i].join("_");
        if(item.originId || target[field]?.some(t=>t.originId===id))continue;
        const coords=(field==="lines"?[item.p0,item.p1]:quad(item)).map(uv);
        if(!coords.every(Boolean))continue;
        const pts=coords.map(draw);
        if(!pts.every(pt=>pt?.every(n=>n>=0&&n<=1)))continue;
        if(target[field]?.some(t=>{
          const other=field==="lines"?[t.p0,t.p1]:quad(t);
          return pts.every(([x,y],j)=>Math.hypot(x-other[j][0],y-other[j][1])<.009);
        }))continue;
        const label=field==="doors"?"Porta":field==="windows"?"Finestra":item.kind;
        propose({id,label},pts,"wall",{feature:{field,item,side:reg.side}});
      }
    }
  }
  return regions.length-before;
}

// Reuse the effective camera, including target altitude and vertical field of view.
export function repeatPose(planned,record,options={}) {
  if(options.tilt_deg!=null || options.dist_m!=null) return planned;
  const dir=planned.dir;
  const previous=record?.views?.[dir]?.pose ||
    record?.revisions?.findLast(r=>r.dir===dir)?.view?.pose;
  const a=previous?.actual;
  if(!a || ![a.lat,a.lon,a.alt_m,a.dist_m,a.heading_deg,a.tilt_deg,a.fov_deg].every(Number.isFinite))return planned;
  return {dir,...a, earth_url:`https://earth.google.com/web/@${a.lat},${a.lon},${a.alt_m}a,${a.dist_m}d,${a.fov_deg}y,${a.heading_deg}h,${a.tilt_deg}t,${Number.isFinite(a.roll_deg)?a.roll_deg:0}r`};
}
