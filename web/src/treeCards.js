import * as THREE from "three";

// Draw a cutout once per species. Only the distant level faces the viewer.
export function treeCards(kind) {
  const canvas=document.createElement("canvas");
  canvas.width=canvas.height=192;
  const ctx=canvas.getContext("2d");
  let seed=kind+42;
  function rand(){ seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296; }
  ctx.fillStyle="#594836";
  ctx.fillRect(92,50,8,142);
  for(let i=0;i<1300;i++){
    const a=rand()*Math.PI*2,r=Math.sqrt(rand());
    const x=Math.cos(a)*r,y=Math.sin(a)*r;
    const px=96+81*x*(kind===2 ? .8+.22*y:1);
    const py=[67,43,87][kind]+[54,31,76][kind]*y;
    ctx.fillStyle=`hsl(${[88,103,116][kind]+rand()*12} 34% ${27-y*8+rand()*12}%)`;
    ctx.beginPath();
    ctx.arc(px,py,2+rand()*8,0,Math.PI*2);
    ctx.fill();
  }
  const map=new THREE.CanvasTexture(canvas);
  map.colorSpace=THREE.SRGBColorSpace;
  const mat=new THREE.MeshBasicMaterial({map,alphaTest:.42,side:THREE.DoubleSide});
  mat.onBeforeCompile=shader=>{
    shader.vertexShader=shader.vertexShader.replace("#include <begin_vertex>",`
      vec3 center = (modelMatrix * instanceMatrix)[3].xyz;
      vec2 dir = normalize(cameraPosition.xz - center.xz + vec2(0.00001));
      vec3 transformed = vec3(dir.y * position.x, position.y, -dir.x * position.x);
    `);
  };
  const h=[8.5,11,12.5][kind];
  const geo=new THREE.PlaneGeometry([8,10,3.3][kind],h).translate(0,h/2,0);
  return {geo,mat};
}
