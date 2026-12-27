import {onGround,groundObservations} from "../web/src/traceMemory.js";
// Run from any directory. stdout contains only structured geometry.
import {readFileSync} from "node:fs";
import {hasEstimatedWall,facadeGroups,rectify,projectView} from "../web/src/registration.js";
const load=path=>JSON.parse(readFileSync(new URL("../"+path,import.meta.url)));
const map=load("web/public/survey/campus_map.json");
const records=load("data/ground_truth/annotations.json");
const buildings=[];
for (const b of [...map.buildings,...map.areas,...map.venues]) {
  const record=records.buildings[b.id];
  if (!record) continue;
  const walls=facadeGroups(b,record).map(({view,p})=>({
    side:p.side,floor:view.registration.floor??0,inset:view.registration.inset??0,
    features:p.features.map(({kind,start,end,item,sources})=>{
      const {label,room,type,access,panic,finish,width,depth,steps}=item;
      return {kind,start,end,sources,label,room,type,access,panic,finish,width,depth,steps};
    })
  }));
  const areas=[],views=[];
  for(const [dir,view] of Object.entries(record.views||{})) {
    const reg=view.registration;
    const projected=projectView(b,view);
    const trace=({originId,traceId,sourceDir,kind,p0,p1,x0,x1,y0,y1,quad,label,room,type,access,panic,finish,width,depth,steps})=>
      ({originId,traceId,sourceDir,kind,p0,p1,x0,x1,y0,y1,quad,label,room,type,access,panic,finish,width,depth,steps});
    const pose=view.pose;
    views.push({dir,retake:view.retake,imageSize:view.imageSize,pose:pose && {lat:pose.lat,lon:pose.lon,alt_m:pose.alt_m,dist_m:pose.dist_m,
      tilt_deg:pose.tilt_deg,heading_deg:pose.heading_deg,actual:pose.actual,frame:pose.frame},registration:reg && {side:reg.side,corners:reg.corners,height:reg.height,floor:reg.floor,inset:reg.inset},
      doors:view.doors?.map(trace),windows:view.windows?.map(trace),lines:view.lines?.map(trace),
      confirmed:!!view.confirmed,occluded:!!view.occluded,
      status:reg?.status,rejected:projected?.rejected,regions:(view.regions||[]).map(r=>({
        id:r.id,originId:r.originId,sourceDir:r.sourceDir,plane:r.plane,method:r.method,matchErrorPx:r.matchErrorPx,support:r.support,label:r.label,kind:r.kind,points:r.pts,estimated:r.estimated||[],
        measured:r.measured??(r.confirmed?r.pts.map((_,i)=>i):[])
      }))});
    if (view.occluded || hasEstimatedWall(view) || !view.confirmed || reg?.status!=="checked" || !projected) continue;
    for (const r of view.regions||[]) {
      if(onGround(b,r)||r.kind!=="custom" || !r.confirmed || r.estimated?.length ||
        (r.measured && r.measured.length!==r.pts.length)) continue;
      const uv=r.pts.map(rectify(reg.corners));
      if (uv.every(Boolean)) areas.push({id:r.originId||r.id,dir,label:r.label,side:reg.side,
        floor:reg.floor??0,inset:reg.inset??0,points:uv.map(([u,v])=>[u*projected.side.width,v*reg.height])});
    }
  }
  buildings.push({id:b.id,name:b.name,footprint_m:b.footprint_m,ground_m:b.ground_m,
    entity:b.entity_type,ground_asl_m:b.lidar?.dtm_m??b.ground_asl_m,lidar:b.lidar,ground_estimates:groundObservations(b,record),height_m:b.height_m,model3d:record.model3d,fit:record.fit,walls,areas,views});
}
console.log(JSON.stringify({schema:"unical-geometry-v1",origin:map.origin,
  units:"Campus XY east/north metres. Ground estimates are local XY at Z=0 relative to entity ground, unverified. Wall coordinates along side and up from floor in metres. View points normalized from top left.",
  surfaces:records.surfaces||[],buildings},null,2));
