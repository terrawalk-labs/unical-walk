import {unrectify} from "./registration.js";

// Resample the wall in metric coordinates so aspect and size limits don't
// depend on the angle from which the photo was taken.
export function facadeHints(building, wall, img) {
  const project=unrectify(wall.pts);
  const fp=building.footprint_m, side=wall.side;
  if(!project || !fp?.[side]) return [];
  const [x,y]=fp[side], [u,v]=fp[(side+1)%fp.length];
  const width=Math.hypot(u-x,v-y), height=building.height_m;
  if(width<4 || !height || height<2) return [];
  const w=Math.min(480,Math.round(12*width)), h=Math.min(480,Math.round(12*height));
  const canvas=document.createElement("canvas");
  const iw=canvas.width=img.naturalWidth, ih=canvas.height=img.naturalHeight;
  const ctx=canvas.getContext("2d");
  ctx.drawImage(img,0,0);
  const pixels=ctx.getImageData(0,0,iw,ih).data;
  canvas.width=canvas.height=1;
  const gray=new Uint8Array(w*h), hist=new Uint32Array(256);
  for(let j=0;j<h;j++) for(let i=0;i<w;i++){
    const [a,b]=project([(i+.5)/w,(j+.5)/h]);
    const k=4*(Math.floor(a*iw)+iw*Math.floor(b*ih));
    const g=gray[j*w+i]=(pixels[k]+2*pixels[k+1]+pixels[k+2])/4;
    hist[g]++;
  }
  let median=0, sum=0;
  while(sum+hist[median]<w*h*.5) sum+=hist[median++];
  const hints=[];
  function suggest(key,label,points){
    const pts=points.map(project);
    if(pts.every(p=>p?.every(n=>n>=0 && n<=1)))
      hints.push({id:"hint_"+side+"_"+key,kind:"custom",label,pts,measured:[],predicted:true,confirmed:false});
  }
  if(building.name==="28B" && side===6 && v-y>18){
    // Approximate silhouette of the known flight. It protrudes from the wall.
    suggest("stairs","Scala lato 29 · stima",[[2.6,.1],[7.46,3.06],[9.1,3.06],[9.1,4.1],[7.46,4.1],[2.6,1.1]]
      .map(([a,b])=>[1-a/width,b/height]));
  }
  // Reject edge-touching shadows, fragmented details and non-rectangular blobs.
  const limit=median-Math.max(17,median*.23);
  const stack=[];
  for(let n=0;n<gray.length && hints.length<32;n++){
    if(gray[n]>=limit) continue;
    let left=w,right=0,bottom=h,top=0,count=0;
    stack.push(n);
    gray[n]=255;
    while(stack.length){
      const k=stack.pop(), i=k%w, j=Math.floor(k/w);
      count++;
      left=Math.min(left,i); right=Math.max(right,i);
      bottom=Math.min(bottom,j); top=Math.max(top,j);
      for(const q of [k-w,k+w,i?k-1:-1,i<w-1?k+1:-1]){
        if(gray[q]<limit){gray[q]=255;stack.push(q);}
      }
    }
    const a=right+1-left,b=top+1-bottom, dx=a*width/w,dy=b*height/h;
    if(!left || !bottom || right===w-1 || top===h-1 || count<a*b*.68 ||
       dx<.48 || dx>6 || dy<.55 || dy>3.6 || dx/dy<.28 || dx/dy>3.2) continue;
    suggest(n,"Apertura? · contrasto",[[left,bottom],[right+1,bottom],[right+1,top+1],[left,top+1]]
      .map(([a,b])=>[a/w,b/h]));
  }
  return hints;
}
