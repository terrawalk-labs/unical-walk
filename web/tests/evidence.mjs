import assert from "node:assert/strict";
import {predictBuildingSurfaces, readFrame, regionCorner} from "../src/projection3d.js";
import {archiveView, markMeasured, refreshRegions, refit, transferAreas} from "../src/viewEvidence.js";

const b = {id:"test",lat:39,lon:16,ground_asl_m:210,height_m:8,footprint_m:[[0,0],[20,0],[20,20],[0,20]]};
const truth = {tracks:{t0:{anchor:[0,0],xyz:[1.5,-1,9]}}};
function view(heading, width, height) {
  const pose = {actual:{lat:39,lon:16,alt_m:214,dist_m:90,heading_deg:heading,tilt_deg:60}};
  const regions = predictBuildingSurfaces(b,pose,width/height,truth);
  for (const r of regions) r.pts.forEach((_,j)=>{
    if (regionCorner(r,j,4)==="t0") markMeasured(r,j);
  });
  return {pose, regions, imageSize:[width,height], confirmed:true};
}
const record = {views:{N:view(0,1600,900),E:view(90,900,1200),S:view(180,1200,900)}};
const expected = record.views.S.regions[0].pts[0];
record.views.S.regions = [];
record.views.S.confirmed = false;
refit(b,record);
assert.equal(record.fit.observations,2);
assert.equal(record.fit.corners,1);
const [x,y] = record.views.S.regions[0].pts[0];
assert.ok(Math.hypot(x-expected[0],y-expected[1]) < .0005);
assert.equal(record.views.S.regions[0].confirmed,false);
const snapshot = JSON.stringify(record);
refit(b,record);
assert.equal(JSON.stringify(record),snapshot);
record.views.E.occluded = true;
refit(b,record);
assert.equal(record.fit.corners,0);
assert.equal(record.fit.views,1);
record.views.E = view(2,1200,900);
refit(b,record);
assert.equal(record.fit.corners,0);
record.views.E = view(90,900,1200);
record.views.W = view(270,1600,900);
record.views.W.regions = [record.views.W.regions[0]];
record.views.W.regions[0].pts[0]=[.03,.02];
refit(b,record);
assert.deepEqual(record.model3d.tracks.t0.views,["N","E"]);
const old = structuredClone(record.views.N.regions[0]);
refreshRegions(b,record.views.N,"N",record.model3d);
assert.deepEqual(record.views.N.regions[0],old);

const frame = {schema:"unical-frame-v1",building_id:"test",width:800,height:600,frame_id:"f1",pts_us:123456,
  center:[10,-50,214],right:[1,0,0],forward:[0,1,0],fx:700,fy:700,cx:400,cy:300};
assert.throws(()=>readFrame(frame,b,[600,800]));
assert.throws(()=>readFrame({...frame,right:[0,1,0]},b,[800,600]));
const pose = {frame:readFrame(frame,b,[800,600])};
const wall = predictBuildingSurfaces(b,pose,4/3)[0];
assert.equal(wall.id,"wall_0");
assert.deepEqual(wall.pts[0],[.325, .5+4*700/600/50]);
const source = {side:0,height:8,corners:[[0,1],[1,1],[1,0],[0,0]]};
const target = {...source,corners:[[.1,.9],[.9,.9],[.9,.1],[.1,.1]]};
const views = {
 N:{registration:source,confirmed:true,photo:"local:private",regions:[{id:"area",kind:"custom",confirmed:true,pts:[[.2,.2],[.4,.2],[.3,.4]]}]},
 NE:{registration:target}
};
const copies=transferAreas(views,"NE");
assert.equal(copies.length,1);
assert.ok(Math.abs(copies[0].pts[0][0]-.26)<1e-6);
assert.equal(copies[0].confirmed,false);
views.NE.regions=copies;
assert.equal(transferAreas(views,"NE").length,0);
const rec={views};
archiveView(rec,"N");
assert.equal(rec.revisions[0].view.photo,undefined);
views.N.regions.length=0;
assert.equal(rec.revisions[0].view.regions.length,1);
console.log("Held-out corner, aspect, occlusion, parallax, outlier, pinhole, transfer and history OK");

const draft = structuredClone(record.views.N);
draft.confirmed = false;
draft.regions = [draft.regions[0]];
const roof = draft.regions[0];
roof.pts[0] = [.4321,.5432];
roof.pts[1] = [0,0];
refreshRegions(b,draft,"N",record.model3d);
assert.deepEqual(roof.pts[0],[.4321,.5432]);
assert.notDeepEqual(roof.pts[1],[0,0]);
views.NE.regions=[];
source.generated=true;
assert.deepEqual(transferAreas(views,"NE"),[]);

const {nearestCorner}=await import("../src/imageCorners.js");
const gray=new Uint8Array(27*27);
for(let y=0;y<27;y++)for(let x=17;x<27;x++)gray[y*27+x]=255;
assert.equal(nearestCorner(gray,27,10),null);
gray.fill(0,0,10*27);
const [dx,dy]=nearestCorner(gray,27,10);
assert.ok(Math.hypot(dx-4,dy+3)<2);

const {matchVideoWalls}=await import("../src/viewEvidence.js");
const outline={id:"video_42",kind:"custom",pts:[...wall.pts].reverse(),predicted:true};
const frameView={orbis:{index:42},pose,imageSize:[800,600],regions:[structuredClone(wall),outline]};
const ambiguous=structuredClone(frameView);
ambiguous.regions.push({...wall,id:"wall_duplicate"});
matchVideoWalls(ambiguous);
assert.equal(ambiguous.regions.length,3);
matchVideoWalls(frameView);
assert.equal(frameView.regions.length,1);
assert.deepEqual(frameView.regions[0].pts,wall.pts);
assert.equal(frameView.regions[0].videoOutline,"video_42");
assert.equal(frameView.regions[0].confirmed,false);
const guess=view(45,1600,900);
guess.regions=[guess.regions[0]];
markMeasured(guess.regions[0],0,"estimate");
guess.regions[0].pts[0]=[.1,.2];
const estimatedRecord={views:{NE:guess}};
refit(b,estimatedRecord);
assert.equal(estimatedRecord.fit.observations,0);
assert.deepEqual(guess.regions[0].pts[0],[.1,.2]);
markMeasured(guess.regions[0],0);
refit(b,estimatedRecord);
assert.equal(estimatedRecord.fit.observations,1);
markMeasured(guess.regions[0],0,"auto");
refit(b,estimatedRecord);
assert.equal(estimatedRecord.fit.observations,0);

import {groundXYZ,recall,repeatPose,groundObservations} from "../src/traceMemory.js";
import {projectPoint3D} from "../src/projection3d.js";
import {campusGuide,nearestStreet} from "../src/campusGuide.js";

{
const plaza={...b,entity_type:"plaza"};
const source=view(0,1600,900);
source.pose.actual.fov_deg=35;
const shape={kind:"custom",id:"a",label:"aiuola",confirmed:true,pts:[[.3,.5],[.4,.4],[.5,.58]]};
source.regions=[shape];
source.lines=[{kind:"ramp",traceId:"r",p0:[.3,.4],p1:[.6,.5]}];
const dest={pose:view(45,1600,900).pose};
const plazaRec={views:{N:source,NE:dest}};
const h={matrix:[[1,0,.01],[0,1,0],[0,0,1]],inliers:100};
assert.equal(recall(plaza,plazaRec,"NE",{N:h}),2);
assert.equal(dest.regions[0].pts[0][0],.31);
assert.equal(dest.regions[1].feature.item.kind,"ramp");
assert.equal(dest.regions[0].confirmed,false);
assert.equal(groundObservations(plaza,plazaRec).length,1);
for(const pt of shape.pts) assert.deepEqual(projectPoint3D(groundXYZ(plaza,source,pt),plaza,source.pose),pt);
markMeasured(dest.regions[0],0);
dest.regions[0].pts[0][0]=.39;
dest.hiddenRegions=["copy_r"];
recall(plaza,plazaRec,"NE");
assert.equal(dest.regions.length,1);
assert.equal(dest.regions[0].pts[0][0],.39);
archiveView(plazaRec,"N");
const rev=plazaRec.revisions[0];
plazaRec.views.N={pose:source.pose,retake:{...h,revision:rev.archivedAt}};
assert.equal(recall(plaza,plazaRec,"N"),2);
assert.equal(plazaRec.views.N.regions[0].method,"retake");
assert.ok(repeatPose({dir:"N"},plazaRec).earth_url.endsWith("35y,0h,60t,0r"));
assert.equal(repeatPose({dir:"N",dist_m:33},plazaRec,{dist_m:33}).dist_m,33);
const corners=[[.1,.9],[.9,.9],[.9,.1],[.1,.1]];
const reg={side:1,corners,height:8};
const wallRec={views:{S:{...source,registration:reg,lines:[],regions:[],
  windows:[{traceId:"w",x0:.2,x1:.4,y0:.3,y1:.6}]},SW:{pose:dest.pose,registration:reg}}};
assert.equal(recall(b,wallRec,"SW"),1);
assert.equal(wallRec.views.SW.regions[0].feature.field,"windows");
wallRec.views.S.confirmed=false;
wallRec.views.S.doors=[{traceId:"door",x0:.55,x1:.7,y0:.55,y1:.9}];
assert.equal(recall(b,wallRec,"SW"),2);
assert.equal(recall(b,wallRec,"SW"),2);
assert.equal(wallRec.views.SW.regions.filter(r=>r.feature.field==="doors").length,1);
wallRec.views.SW.unposed=true;
wallRec.views.SW.registration={...reg,manual:true};
assert.equal(recall(b,wallRec,"SW"),2);
wallRec.views.SW.unposed=false;
wallRec.views.SW.registration={...reg,floor:3};
assert.equal(recall(b,wallRec,"SW"),0);
assert.equal(wallRec.views.SW.regions.length,0);
assert.equal(nearestStreet([{name:"Via",pts:[[2,1],[9,1]]}],5,2),"Via");
assert.equal(nearestStreet([{name:"Via",pts:[[2,1],[9,1]]}],5,27),"");
assert.equal(campusGuide({venues:[{kind:"lawyer"},{kind:"restaurant"}]}).venues.length,1);
console.log("Ground and wall transfer, manual overrides, archived poses and street names OK");
}

const partial={views:{N:view(0,1600,900),E:view(90,900,1200)}};
partial.views.N.confirmed=false;
refit(b,partial);
assert.equal(partial.fit.corners,1);
for(const r of partial.views.N.regions) delete r.measured;
refit(b,partial);
assert.equal(partial.fit.corners,0);

const tilted=view(0,1600,900);
tilted.pose.dir="N";
const synthetic=predictBuildingSurfaces(b,tilted.pose,16/9,{rotation:{N:[3,-2]}})[0];
markMeasured(synthetic,null);
tilted.regions=[synthetic];
tilted.confirmed=false;
const fitted=refit(b,{views:{N:tilted}});
assert.ok(fitted.params.rotation.N[0]>1 && fitted.params.rotation.N[0]<=4);
assert.ok(fitted.params.rotation.N[1]<0);
assert.equal(tilted.pose.actual.heading_deg,0);

// Three reliable corners recover a residual image translation. The remaining
// corner is predicted, and both wall endpoints stay attached to the roof.
{
const sample=view(0,1600,900);
const original=predictBuildingSurfaces(b,sample.pose)[0];
sample.regions=[{...original,pts:original.pts.map(([x,y])=>[x+.008,y-.004]),measured:[0,1,2],confirmed:true}];
refreshRegions(b,sample,"N");
const roof=sample.regions[0];
assert.ok(Math.abs(roof.pts[3][0]-original.pts[3][0]-.008)<.0002);
assert.deepEqual(roof.measured,[0,1,2]);
const front=sample.regions.find(r=>r.kind==="wall");
assert.deepEqual(front.pts[3],roof.pts[front.side]);
assert.deepEqual(front.pts[2],roof.pts[(front.side+1)%4]);
}
