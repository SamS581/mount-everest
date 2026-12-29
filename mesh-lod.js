/* Real sampled terrain mesh with a seam-stitched native central patch.
 * All vertices except normals/shading preserve sampled source elevations.
 * No route, real-world accessible viewpoint or hazard claim. */
function buildBaseTerrainLOD(D){
 const A=D.inner_start_px,B=D.inner_end_px,N=D.inner_N,M=D.outer_N,S=D.outer_stride,E=D.outer_end_px,step=D.step_m,origin=D.origin_px;
 if(B-A+1!==N||E/S+1!==M||S!==4)throw Error('Invalid LOD schema');
 const decode=(p,count)=>{const bytes=Uint8Array.from(atob(p.b64),c=>c.charCodeAt(0));if(bytes.length!==count*5)throw Error('Invalid packed sample count');return new DataView(bytes.buffer)};
 const cen=decode(D.inner,N*N),coarse=decode(D.coarse,M*M),seams=decode(D.seam,D.seam_count);
 const innerCount=N*N,outerCount=M*M-((B-A)/S+1)**2,seamCount=D.seam_count,vertexCount=innerCount+outerCount+seamCount;
 const innerFaces=2*(N-1)**2,outerCells=(M-1)**2-((B-A)/S)**2,triangleCount=innerFaces+2*(outerCells-seamCount)+(4+S-1)*seamCount;
 const vb=new Float32Array(vertexCount*7),idx=new Uint32Array(triangleCount*3),outerIdx=new Int32Array(M*M).fill(-1);
 const inside=(r,c)=>r>=A&&r<=B&&c>=A&&c<=B,innerId=(r,c)=>(r-A)*N+c-A;
 const readY=(d,i)=>d.getInt16(i*5,true)-5000;
 let k=0,v=0,peak=0,lo=Infinity,hi=-Infinity;
 const set=(r,c,d,i)=>{let y=readY(d,i),nx=d.getInt8(i*5+2)/127,nz=d.getInt8(i*5+3)/127,ny=Math.sqrt(Math.max(0,1-nx*nx-nz*nz)),ll=Math.hypot(nx,ny,nz)||1,sh=d.getUint8(i*5+4)/255;
   const i0=v++;vb.set([(c-origin)*step,y,(r-origin)*step,nx/ll,ny/ll,nz/ll,sh],i0*7);if(y>hi){hi=y;peak=i0}lo=Math.min(lo,y);return i0};
 for(let r=A;r<=B;r++)for(let c=A;c<=B;c++)set(r,c,cen,innerId(r,c));
 const tri=(a,b,c)=>{idx[k++]=a;idx[k++]=b;idx[k++]=c};
 for(let r=A;r<B;r++)for(let c=A;c<B;c++){let i=innerId(r,c);tri(i,i+N,i+1);tri(i+1,i+N,i+N+1)}
 for(let r=0;r<=E;r+=S)for(let c=0;c<=E;c+=S){
   const id=(r/S)*M+c/S;
   outerIdx[id]=inside(r,c)?innerId(r,c):set(r,c,coarse,id);
 }
 const outerId=(r,c)=>outerIdx[(r/S)*M+c/S];
 let sc=0;
 for(let r=0;r<E;r+=S)for(let c=0;c<E;c+=S){
   if(r>=A&&r<B&&c>=A&&c<B)continue;
   let po=[[r,c],[r+S,c],[r+S,c+S],[r,c+S]],poly=[],split=false;
   for(let j=0;j<4;j++){
     let a=po[j],b=po[(j+1)%4];poly.push(outerId(...a));
     // Exactly the native shared edge: insert every fine boundary sample;
     // the adjacent central patch already uses these IDs.
     if(inside(...a)&&inside(...b)){
       split=true;
       for(let q=1;q<S;q++)poly.push(innerId(a[0]+(b[0]-a[0])*q/S,a[1]+(b[1]-a[1])*q/S));
     }
   }
   if(split){const center=set(r+S/2,c+S/2,seams,sc++);for(let j=0;j<poly.length;j++)tri(center,poly[j],poly[(j+1)%poly.length]);}
   else{tri(poly[0],poly[1],poly[3]);tri(poly[3],poly[1],poly[2]);}
 }
 if(sc!==seamCount||k!==idx.length||v!==vertexCount)throw Error('LOD topology count mismatch');
 // Exact terrain triangle interpolation: no bilinear height above/below the
 // drawn surface. Virtual walking viewpoints remain inside the central patch.
 const sample=(x,z)=>{
  let u=Math.max(0,Math.min(N-1,x/step+origin-A)),w=Math.max(0,Math.min(N-1,z/step+origin-A));
  let c=Math.min(Math.floor(u),N-2),r=Math.min(Math.floor(w),N-2),f=u-c,g=w-r,i=r*N+c;
  const a=readY(cen,i),b=readY(cen,i+1),c0=readY(cen,i+N),d=readY(cen,i+N+1);
  return f+g<=1?a+(b-a)*f+(c0-a)*g:d+(c0-d)*(1-f)+(b-d)*(1-g)
 };
 const oldWorld=([r,c])=>[(A+2*c-origin)*step,(A+2*r-origin)*step];
 return {vb,idx,sample,lo,hi,peak,vertexCount,triangleCount,innerCount,outerCount,seamCount,step,extent:E*step,oldWorld}
}


/* Three deliberately bounded, fictional scenic patches. Geometry is modeled,
 * not surveyed snow/rock at these coordinates. Replace the source-plane cells
 * instead of drawing over them; stitch the adjacent untouched DEM triangles. */
/* Local geometric lighting for the fictional moraine. The source rock
 * meshes and modeled terrain actually cast the illustrated sun shadows.
 * Fixed-world orthographic depth maps and actual triangle footprints;
 * no present illumination or accessible/safe foothold claim. */
function moraineGeometryLighting(V,I,terrainTriCount,p,N,s,sample,sun0,legacy){
 const norm=(a)=>{let l=Math.hypot(...a)||1;return a.map(x=>x/l)},dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const S=norm(sun0),U=norm(cross([0,1,0],S)),W=cross(S,U),cy=sample(p.cx,p.cz),center=[p.cx,cy,p.cz];
 const Vn=V.length/8,xyz=new Float32Array(Vn*3),pr=new Float32Array(Vn*3);
 for(let k=0;k<Vn;k++){let x=V[k*8]-center[0],y=V[k*8+1]-center[1],z=V[k*8+2]-center[2];xyz.set([x,y,z],k*3);pr[k*3]=x*U[0]+y*U[1]+z*U[2];pr[k*3+1]=x*W[0]+y*W[1]+z*W[2];pr[k*3+2]=x*S[0]+y*S[1]+z*S[2]}
 const nearRadius=6,makeMap=(n,half)=>({n,half,step:2*half/n,data:new Float32Array(n*n).fill(-1e20)}),broad=makeMap(1024,58),near=makeMap(1024,11),footBroad=makeMap(N,s),footNear=makeMap(N,nearRadius);
 const BU=64,bins=Array.from({length:BU*BU},()=>[]),binStep=2*broad.half/BU;
 let localTri=0,localRockTri=0,terrainCaster=0;
 function raster(map,A,B,C,coord,topdown=false){
  let u0=coord[A*3],v0=coord[A*3+1],d0=coord[A*3+2],u1=coord[B*3],v1=coord[B*3+1],d1=coord[B*3+2],u2=coord[C*3],v2=coord[C*3+1],d2=coord[C*3+2];
  if(topdown){v0=coord[A*3+2];d0=coord[A*3+1];v1=coord[B*3+2];d1=coord[B*3+1];v2=coord[C*3+2];d2=coord[C*3+1]}
  const k=1/map.step,n=map.n,half=map.half,x0=(u0+half)*k-.5,y0=(v0+half)*k-.5,x1=(u1+half)*k-.5,y1=(v1+half)*k-.5,x2=(u2+half)*k-.5,y2=(v2+half)*k-.5;
  let minx=Math.max(0,Math.ceil(Math.min(x0,x1,x2))),maxx=Math.min(n-1,Math.floor(Math.max(x0,x1,x2))),miny=Math.max(0,Math.ceil(Math.min(y0,y1,y2))),maxy=Math.min(n-1,Math.floor(Math.max(y0,y1,y2)));
  if(minx>maxx||miny>maxy)return;
  let bx=x1-x0,by=y1-y0,cx=x2-x0,cy2=y2-y0,det=bx*cy2-by*cx;if(Math.abs(det)<1e-8)return;let inv=1/det;
  for(let y=miny;y<=maxy;y++)for(let x=minx;x<=maxx;x++){let ax=x-x0,ay=y-y0,b=(ax*cy2-ay*cx)*inv,c=(bx*ay-by*ax)*inv;if(b>=-1e-5&&c>=-1e-5&&b+c<=1.00001){let dep=d0+(d1-d0)*b+(d2-d0)*c,id=y*n+x;if(dep>map.data[id])map.data[id]=dep}}
 }
 function addBins(t,A,B,C){
  let a=Math.max(0,Math.min(BU-1,Math.floor((Math.min(pr[A*3],pr[B*3],pr[C*3])+broad.half)/binStep))),b=Math.max(0,Math.min(BU-1,Math.floor((Math.max(pr[A*3],pr[B*3],pr[C*3])+broad.half)/binStep)));
  let c=Math.max(0,Math.min(BU-1,Math.floor((Math.min(pr[A*3+1],pr[B*3+1],pr[C*3+1])+broad.half)/binStep))),d=Math.max(0,Math.min(BU-1,Math.floor((Math.max(pr[A*3+1],pr[B*3+1],pr[C*3+1])+broad.half)/binStep)));
  for(let j=c;j<=d;j++)for(let i=a;i<=b;i++)bins[j*BU+i].push(t)
 }
 const margin=s+6;
 for(let t=0;t<I.length;t+=3){
  let A=I[t],B=I[t+1],C=I[t+2],x0=xyz[A*3],x1=xyz[B*3],x2=xyz[C*3],z0=xyz[A*3+2],z1=xyz[B*3+2],z2=xyz[C*3+2];
  if(Math.max(x0,x1,x2)<-margin||Math.min(x0,x1,x2)>margin||Math.max(z0,z1,z2)<-margin||Math.min(z0,z1,z2)>margin)continue;
  localTri++;raster(broad,A,B,C,pr);raster(near,A,B,C,pr);addBins(t,A,B,C);
  if(t>=terrainTriCount*3){localRockTri++;raster(footBroad,A,B,C,xyz,true);raster(footNear,A,B,C,xyz,true)}else terrainCaster++;
 }
 function project(x,y,z){const a=[x-center[0],y-center[1],z-center[2]];return [dot(a,U),dot(a,W),dot(a,S)]}
 function mapFor(x,z){return Math.max(Math.abs(x-p.cx),Math.abs(z-p.cz))<=nearRadius+1?near:broad}
 function visibility(map,x,y,z,biasFactor=1){
  let v=project(x,y,z),u=(v[0]+map.half)/map.step-.5,w=(v[1]+map.half)/map.step-.5;
  if(u<0||w<0||u>=map.n-1||w>=map.n-1)return 1;
  let i=Math.floor(u),j=Math.floor(w),f=u-i,g=w-j;let sum=0;
  // Ground and same-triangle depth slope bias bounded by source raster resolution.
  let bias=map.step*1.05*biasFactor+.005;
  for(let k=0;k<4;k++){let ii=i+(k&1),jj=j+(k>>1),weight=(k&1?f:1-f)*(k>>1?g:1-g);sum+=weight*(map.data[jj*map.n+ii] <=v[2]+bias?1:0)}
  return sum
 }
 function exactRay(x,y,z,map){
  const q=[x-center[0],y-center[1],z-center[2]],v=project(x,y,z),u=Math.max(0,Math.min(BU-1,Math.floor((v[0]+broad.half)/binStep))),w=Math.max(0,Math.min(BU-1,Math.floor((v[1]+broad.half)/binStep))),list=bins[w*BU+u],eps=map.step*1.05+.005;
  // Independent Moller-Trumbore ray/actual triangle intersection; no reuse
  // of the shadow raster interpolation at the tested points.
  for(let t of list){
   const A=I[t]*3,B=I[t+1]*3,C=I[t+2]*3;
   let a=[xyz[A],xyz[A+1],xyz[A+2]],e1=[xyz[B]-a[0],xyz[B+1]-a[1],xyz[B+2]-a[2]],e2=[xyz[C]-a[0],xyz[C+1]-a[1],xyz[C+2]-a[2]],h=cross(S,e2),det=dot(e1,h);
   if(Math.abs(det)<1e-10)continue;let inv=1/det,f=[q[0]-a[0],q[1]-a[1],q[2]-a[2]],u=inv*dot(f,h);if(u<0||u>1)continue;let k=cross(f,e1),v=inv*dot(S,k);if(v<0||u+v>1)continue;let ray=inv*dot(e2,k);if(ray>eps)return 0;
  }return 1
 }
 function makeTile(half,map,foot){
  const tile=new Uint8Array(N*N*2).fill(255),step=2*half/N,ground=new Float32Array(N*N),height=new Float32Array(N*N);
  let blocked=0,occupied=0;
  for(let j=0;j<N;j++)for(let i=0;i<N;i++){let x=p.cx-half+(i+.5)*step,z=p.cz-half+(j+.5)*step,y=sample(x,z),q=j*N+i,v=visibility(map,x,y,z);tile[q*2]=Math.round(v*255);if(v<.5)blocked++;
   ground[q]=y-center[1];height[q]=Math.max(ground[q],foot.data[q]);if(height[q]>ground[q]+Math.max(.006,step*.06))occupied++;
  }
  // Top-down actual terrain+rock height field gives a bounded local
  // projected hemisphere horizon. Normalize against bare local terrain
  // horizon to avoid double-counting slope shading. Not a measured HDRI.
  const maxStep=half===nearRadius?32:8,radial=half===nearRadius?[1,2,4,8,12,20,32]:[1,2,3,4,6,8];
  function offsets(n,steps){return Array.from({length:n},(_,j)=>{let a=j*2*Math.PI/n;
    return steps.map(k=>{let dx=Math.round(Math.cos(a)*k),dz=Math.round(Math.sin(a)*k);return [dx,dz,1/Math.max(step,Math.hypot(dx,dz)*step)]})})}
  const dirs=offsets(8,radial),dense=offsets(16,Array.from({length:maxStep},(_,i)=>i+1));
  function ambient(i,j,seq){let q=j*N+i,y=ground[q],total=0,bare=0;
   for(const d of seq){let mh=0,mg=0;for(const [dx,dz,idist] of d){let xx=i+dx,zz=j+dz;if(xx<0||zz<0||xx>=N||zz>=N)continue;let k=zz*N+xx;mh=Math.max(mh,(height[k]-y-.004)*idist);mg=Math.max(mg,(ground[k]-y-.004)*idist)}
    total+=1/(1+mh*mh);bare+=1/(1+mg*mg)}
   total/=seq.length;bare/=seq.length;
   return Math.max(.38,Math.min(1,(.10+.90*total/Math.max(.15,bare))*(.85+.15*bare)))
  }
  let avg=0,minAO=1,lowAO=0;
  for(let j=0;j<N;j++)for(let i=0;i<N;i++){let q=j*N+i,v=ambient(i,j,dirs);avg+=v;minAO=Math.min(minAO,v);if(v<.65)lowAO++;tile[q*2+1]=Math.round(v*255)}
  // Independent dense-direction and dense-distance integration of exact
  // projected geometry height support, not independent measured irradiance.
  let sum=0,prior=0,count=0;const margin=maxStep+1;
  for(let k=0;k<240;k++){let x=(Math.imul(k+137,0x9e3779b1)>>>0)%(N-2*margin)+margin,z=(Math.imul(k+413,0x7f4a7c15)>>>0)%(N-2*margin)+margin;
   let exact=ambient(x,z,dense),candidate=tile[(z*N+x)*2+1]/255;
   let wx=p.cx-half+(x+.5)*step,wz=p.cz-half+(z+.5)*step,bx=Math.max(0,Math.min(N-1,Math.floor((wx-p.cx+s)/(2*s/N)))),bz=Math.max(0,Math.min(N-1,Math.floor((wz-p.cz+s)/(2*s/N)))),old=legacy[((3*N+bz)*N+bx)*2+1]/255;
   sum+=Math.abs(candidate-exact);prior+=Math.abs(old-exact);count++;
  }
  return {tile,blocked,occupied,ambient:{checkCount:count,MAE_to_dense:sum/count,oldProxyMAE_to_dense:prior/count,meanAO:avg/(N*N),minAO,below065Pixels:lowAO,directions:8,denseDirections:16,maxDistance_m:maxStep*step}};
 }
 const broadTile=makeTile(s,broad,footBroad),nearTile=makeTile(nearRadius,near,footNear);
 // Update rock vertices' source illumination using actual local geometry.
 // The original terrain shadow and source AO still contribute independently.
 let litRockVerts=0,shadowedRockVerts=0;
 const rockSet=new Uint8Array(Vn);
 for(let t=terrainTriCount*3;t<I.length;t+=3){for(let q=0;q<3;q++){let i=I[t+q];if(Math.abs(xyz[i*3])<=s+1&&Math.abs(xyz[i*3+2])<=s+1)rockSet[i]=1}}
 for(let i=0;i<Vn;i++)if(rockSet[i]){let x=V[i*8],y=V[i*8+1],z=V[i*8+2],m=mapFor(x,z),vis=visibility(m,x,y,z,1.2);V[i*8+6]*=vis;litRockVerts++;if(vis<.5)shadowedRockVerts++}
 // Fixed independent validation positions, stratified near random and about
 // actual rock silhouettes. Compare old proxy and geometric raster to actual rays.
 function rr(k){let x=Math.imul(k^0x6a09e667,0x45d9f3b);x=Math.imul(x^(x>>>16),0x45d9f3b);return ((x^(x>>>16))>>>0)/4294967295}
 const stats={count:0,exactShadowed:0,proxyMAE:0,geometryMAE:0,proxyAgreement:0,geometryAgreement:0,nearCount:0,nearGeometryMAE:0};
 for(let k=0;k<480;k++){
  let x,z;if(k<160){x=p.cx+(rr(k*3+1)-.5)*2*nearRadius;z=p.cz+(rr(k*3+2)-.5)*2*nearRadius}
  else if(k<320){const a=p.rocks[Math.min(p.rocks.length-1,Math.floor(rr(k*3+3)*p.rocks.length))];x=a.x+(rr(k*3+1)-.5)*4*a.radius-S[0]/S[1]*a.height*.55;z=a.z+(rr(k*3+2)-.5)*4*a.radius-S[2]/S[1]*a.height*.55}
  else{x=p.cx+(rr(k*3+1)-.5)*2*s;z=p.cz+(rr(k*3+2)-.5)*2*s}
  if(Math.abs(x-p.cx)>=s||Math.abs(z-p.cz)>=s)continue;
  const y=sample(x,z),m=mapFor(x,z),truth=exactRay(x,y,z,m),cand=visibility(m,x,y,z),i=Math.max(0,Math.min(N-1,Math.floor((x-p.cx+s)/ (2*s/N)))),j=Math.max(0,Math.min(N-1,Math.floor((z-p.cz+s)/(2*s/N)))),prev=legacy[((3*N+j)*N+i)*2]/255;
  stats.count++;stats.exactShadowed+=truth===0;stats.proxyMAE+=Math.abs(prev-truth);stats.geometryMAE+=Math.abs(cand-truth);stats.proxyAgreement+=(prev>.5)===(truth>.5);stats.geometryAgreement+=(cand>.5)===(truth>.5);
  if(m===near){stats.nearCount++;stats.nearGeometryMAE+=Math.abs(cand-truth)}
 }
 for(const k of ['proxyMAE','geometryMAE','proxyAgreement','geometryAgreement'])stats[k]/=stats.count;stats.nearGeometryMAE/=Math.max(1,stats.nearCount);
 return {broadTile:broadTile.tile,nearTile:nearTile.tile,stats:{...stats,localTriangles:localTri,terrainCasterTriangles:terrainCaster,rockCasterTriangles:localRockTri,broadDepthResolution:broad.n,nearDepthResolution:near.n,broadDepthSpacing_m:broad.step,nearDepthSpacing_m:near.step,groundBroadTileSpacing_m:2*s/N,groundNearTileSpacing_m:2*nearRadius/N,broadShadowPixels:broadTile.blocked,nearShadowPixels:nearTile.blocked,broadActualFootprintPixels:broadTile.occupied,nearActualFootprintPixels:nearTile.occupied,broadAmbient:broadTile.ambient,nearAmbient:nearTile.ambient,rockVerticesTested:litRockVerts,rockVerticesShadowed:shadowedRockVerts,scope:'Illustrative frozen sun, actual rendered geometry; independent local ray agreement only, not measured real-world illumination. Ambient contact approximate eight-direction local horizon visibility over actual terrain and projected rock height, normalized against bare terrain. Not measured real irradiance.'}};
}

function buildTerrainLOD(D){
 const base=buildBaseTerrainLOD(D),A=D.inner_start_px,N=D.inner_N,origin=D.origin_px,s=D.step_m,sub=64,L=sub*2+1,ds=s/sub;
 const oldWorld=base.oldWorld,oldId=(r,c)=>(r-A)*N+c-A,terrainPoints=[[178,174],[44,134],[100,56],[(D.moraine.virtual_grid_row-A)/2,(D.moraine.virtual_grid_col-A)/2]],patches=[];
 const vertices=[],triangles=[];
 for(let i=0;i<base.vertexCount;i++){const j=i*7;vertices.push(...base.vb.subarray(j,j+7),0);}
 const vadd=(x,y,z,n,shade,material=0)=>{const i=vertices.length/8;vertices.push(x,y,z,...n,shade,material);return i};
 const tr=(a,b,c)=>triangles.push(a,b,c),nrm=(x,y,z)=>{let l=Math.hypot(x,y,z)||1;return[x/l,y/l,z/l]},clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 const sm=(a,b,v)=>{v=clamp((v-a)/(b-a),0,1);return v*v*(3-2*v)};
 const mix=(a,b,t)=>a*(1-t)+b*t;
 function hash(i,j){let x=Math.imul(i|0,0x1f123bb5)^Math.imul(j|0,0x5f356495);x=Math.imul(x^(x>>>15),0x2c1b3c6d);return ((x^(x>>>12))>>>0)/4294967295}
 function noise(x,z){let X=Math.floor(x),Z=Math.floor(z),u=x-X,v=z-Z;u=u*u*(3-2*u);v=v*v*(3-2*v);return mix(mix(hash(X,Z),hash(X+1,Z),u),mix(hash(X,Z+1),hash(X+1,Z+1),u),v)}
 const shAt=(x,z)=>{let c=clamp(Math.round(x/s+origin),A,A+N-1),r=clamp(Math.round(z/s+origin),A,A+N-1);return base.vb[oldId(r,c)*7+6]};
 // Alternate public Copernicus DSM in a bounded mountain patch (visual
 // reconstruction only). Actual 1 arcsecond source is oversampled, not
 // a claim of finer source measurements or survey-grade elevation.
 function addSourcePatch(M){
 const msub=M.sub,mw=M.width,mh=M.height;
 const bytes=Uint8Array.from(atob(M.b64),c=>c.charCodeAt(0));
 if(bytes.length!==mw*mh*5||mw!==(M.C1-M.C0)*msub+1||mh!==(M.R1-M.R0)*msub+1)throw Error('Mountain dataset shape');
 const dat=new DataView(bytes.buffer),mt={r0:M.R0,r1:M.R1,c0:M.C0,c1:M.C1,sub:msub,ids:new Int32Array(mw*mh),height:new Float32Array(mw*mh)};
 mt.contains=(x,z)=>x>=(M.C0-origin)*s&&x<=(M.C1-origin)*s&&z>=(M.R0-origin)*s&&z<=(M.R1-origin)*s;
 function oldChannels(r,c){
  let i=Math.floor(c),j=Math.floor(r),f=c-i,g=r-j,ids=[oldId(j,i),oldId(j,i+1),oldId(j+1,i),oldId(j+1,i+1)],w=f+g<=1?[1-f-g,f,g,0]:[0,1-g,1-f,f+g-1];
  let v=[0,0,0,0];for(let k=0;k<4;k++)for(let a=0;a<4;a++)v[a]+=w[k]*base.vb[ids[k]*7+3+a];return v
 }
 for(let r=0;r<mh;r++)for(let c=0;c<mw;c++){
   let idx=r*mw+c,R=M.R0+r/msub,C=M.C0+c/msub,x=(C-origin)*s,z=(R-origin)*s;
   let h=dat.getUint16(idx*5,true)*M.height_scale+M.height_offset-5000,nx=dat.getInt8(idx*5+2)/127,nz=dat.getInt8(idx*5+3)/127,ny=Math.sqrt(Math.max(0,1-nx*nx-nz*nz)),shade=dat.getUint8(idx*5+4)/255;
   let fade=sm(0,M.fade_cells??8,Math.min(R-M.R0,M.R1-R,C-M.C0,M.C1-C)),old=oldChannels(R,C);
   let nn=nrm(mix(old[0],nx,fade),mix(old[1],ny,fade),mix(old[2],nz,fade));shade=mix(old[3],shade,fade);
   let isBorder=r===0||c===0||r===mh-1||c===mw-1;
   if(isBorder)h=base.sample(x,z); // exact shared source boundary
   if(r%msub===0&&c%msub===0){
    let id=oldId(R,C);mt.ids[idx]=id;
    if(!isBorder){vertices[id*8+1]=h;vertices[id*8+3]=nn[0];vertices[id*8+4]=nn[1];vertices[id*8+5]=nn[2];vertices[id*8+6]=shade;}
    mt.height[idx]=vertices[id*8+1];
   }else{mt.ids[idx]=vadd(x,h,z,nn,shade);mt.height[idx]=h;}
 }
 mt.id=(r,c)=>mt.ids[Math.round((r-M.R0)*msub)*mw+Math.round((c-M.C0)*msub)];
 mt.sample=(x,z)=>{let u=clamp((x/s+origin-M.C0)*msub,0,mw-1),v=clamp((z/s+origin-M.R0)*msub,0,mh-1),i=Math.min(Math.floor(u),mw-2),j=Math.min(Math.floor(v),mh-2),f=u-i,g=v-j,k=j*mw+i,a=mt.height[k],b=mt.height[k+1],c=mt.height[k+mw],q=mt.height[k+mw+1];return f+g<=1?a+(b-a)*f+(c-a)*g:q+(c-q)*(1-f)+(b-q)*(1-g)};
 mt.width=mw;mt.heightCount=mh;return mt;
 }
 const mt=addSourcePatch(D.mountain),nuptse=addSourcePatch(D.nuptse),glacier=addSourcePatch(D.glacier),sourcePatches=[mt,nuptse,glacier];
 const patchByCell=(r,c)=>[...patches,...sourcePatches].find(p=>r>=p.r0&&r<p.r1&&c>=p.c0&&c<p.c1);
 const boundaryPatch=(a,b)=>[...patches,...sourcePatches].find(p=>a[0]>=p.r0&&a[0]<=p.r1&&a[1]>=p.c0&&a[1]<=p.c1&&b[0]>=p.r0&&b[0]<=p.r1&&b[1]>=p.c0&&b[1]<=p.c1);
 for(const [rr,cc] of terrainPoints){
  const R=A+2*rr,C=A+2*cc,r0=R-1,r1=R+1,c0=C-1,c1=C+1,cx=(C-origin)*s,cz=(R-origin)*s;
  const p={r0,r1,c0,c1,cx,cz,enhanced:patches.length===0,moraine:patches.length===3,ids:new Int32Array(L*L),height:new Float32Array(L*L),rocks:[]};
  // Smooth coherent drift shapes, wind-oriented small corrugations and
  // shallow snow depressions; no exact local snow thickness inferred.
  function relief(x,z){
   let u=x-cx,v=z-cz,edge=sm(0,4,Math.min(s-Math.abs(u),s-Math.abs(v)));
   let nearNative=Math.hypot(x-(Math.round(x/s+origin)-origin)*s,z-(Math.round(z/s+origin)-origin)*s);
   let taper=sm(0,1.2,nearNative);
   let broad=noise(u*.15,v*.21),ridge=noise(u*.7+v*.16,v*.25-u*.09),micro=noise(u*1.9+v*.27,v*.65);
   if(p.moraine){
    // Inferred debris hummocks and discontinuous exposed ice margins. Keep
    // all real native anchors and boundaries exact; no mapped hazard geometry.
    const hump=Math.pow(noise(u*.12+17.,v*.13-4.),2.7);
    const ridge=Math.pow(1-Math.abs(2*noise(u*.24+v*.07,v*.14-u*.04)-1),3);
    const fine=noise(u*1.4,v*1.2);
    const start=sm(0,3.3,Math.hypot(u,v));
    return edge*taper*start*(.10+.64*hump+.69*ridge+.10*fine);
   }
   if(p.enhanced){
    // Coherent wind-shaped, asymmetric shallow drifts: long undulations,
    // broken crest lines, rough fronts, troughs and higher-freq variations.
    // All inferred, and fade to exact source anchors and patch boundary.
    let warp=(noise(u*.09,v*.11)-.5)*2.4;
    let ridgeLine=u*.55+v*.27+(noise(u*.15,v*.18)-.5)*1.5;
    let folded=Math.pow(1-Math.abs(2*noise(ridgeLine+warp,v*.11-u*.05)-1),2.4);
    let broadBed=noise(u*.13+4,v*.13+19);
    let broken=noise(u*1.08-v*.33,v*.83+u*.23);
    let hardPack=sm(.32,.68,noise(u*.35+3,v*.42-7));
    return edge*taper*(.035+.38*broadBed+.23*folded*(.35+.65*hardPack)+.085*broken);
   }
   return Math.max(0,edge*taper*(.08+.22*broad+.105*ridge+.032*micro));
  }
  function H(x,z){return base.sample(x,z)+relief(x,z)}
  for(let row=0;row<L;row++)for(let col=0;col<L;col++){
   const id=row*L+col,x=(c0-origin)*s+col*ds,z=(r0-origin)*s+row*ds;
   const y=H(x,z);
   p.height[id]=y;
   if(row%sub===0&&col%sub===0){p.ids[id]=oldId(r0+row/sub,c0+col/sub);p.height[id]=base.vb[p.ids[id]*7+1]}
   else{
    let gx=(H(x+ds/2,z)-H(x-ds/2,z))/ds,gz=(H(x,z+ds/2)-H(x,z-ds/2))/ds;
    let material=0;
    if(p.enhanced){
     let u=x-p.cx,v=z-p.cz,edge=sm(0,5,Math.min(s-Math.abs(u),s-Math.abs(v)));
     // Very sparse embedded generic debris stains, not a location inventory.
     let field=noise(u*.46+15,v*.53-12)*.55+noise(u*1.53-9,v*1.42+6)*.45;
     material=edge*.18*sm(.66,.91,field);
    }
    if(p.moraine){
      const u=x-p.cx,v=z-p.cz,edge=sm(0,5,Math.min(s-Math.abs(u),s-Math.abs(v)));
      // Actual source coarse scene is mostly bare/nonvegetated; a sparse
      // eastern fringe has mixed snow/ice observation. Subcell form inferred.
      let ice=sm(.36,.84,(u/s)*.63+.25+noise(u*.2,v*.21)*.33);
      material=edge*mix(.92,.16,ice);
    }
    p.ids[id]=vadd(x,y,z,nrm(-gx,1,-gz),shAt(x,z),material);
   }
  }
  p.id=(r,c)=>p.ids[Math.round((r-r0)*sub)*L+Math.round((c-c0)*sub)];
  p.sample=(x,z)=>{let u=clamp((x-(c0-origin)*s)/ds,0,L-1),v=clamp((z-(r0-origin)*s)/ds,0,L-1),i=Math.min(Math.floor(u),L-2),j=Math.min(Math.floor(v),L-2),f=u-i,g=v-j;let a=p.height[j*L+i],b=p.height[j*L+i+1],c=p.height[(j+1)*L+i],d=p.height[(j+1)*L+i+1];return f+g<=1?a+(b-a)*f+(c-a)*g:d+(c-d)*(1-f)+(b-d)*(1-g)};
  patches.push(p);
 }
 // Central source plane: only replace patch cells and stitch-edge fan cells.
 // Adjacent fan center is on the original triangle diagonal; the pieces
 // preserve that source interpolation. Every micro perimeter edge shares IDs.
 let adapters=0;
 for(let r=A;r<A+N-1;r++)for(let c=A;c<A+N-1;c++){
  if(patchByCell(r,c))continue;
  let po=[[r,c],[r+1,c],[r+1,c+1],[r,c+1]],poly=[],split=false;
  for(let j=0;j<4;j++){
    let a=po[j],b=po[(j+1)%4];poly.push(oldId(...a));let p=boundaryPatch(a,b);
    if(p){split=true;let subdivisions=p.sub??sub;for(let q=1;q<subdivisions;q++)poly.push(p.id(a[0]+(b[0]-a[0])*q/subdivisions,a[1]+(b[1]-a[1])*q/subdivisions))}
  }
  if(split){const x=(c+.5-origin)*s,z=(r+.5-origin)*s,y=base.sample(x,z);const dx=(base.sample(x+ds,z)-base.sample(x-ds,z))/(2*ds),dz=(base.sample(x,z+ds)-base.sample(x,z-ds))/(2*ds);let o=vadd(x,y,z,nrm(-dx,1,-dz),shAt(x,z));for(let j=0;j<poly.length;j++)tr(o,poly[j],poly[(j+1)%poly.length]);adapters++}
  else {tr(poly[0],poly[1],poly[3]);tr(poly[3],poly[1],poly[2]);}
 }
 // One nested high-resolution nearfield tile. Existing terrain cell boundaries,
 // anchors and camera heights are preserved; only centimeter-scale authored
 // relief is added inside the bounded tile. No site-specific snow measurement.
 const micro=patches[0],loFine=56,hiFine=72,refine=8,fineN=(hiFine-loFine)*refine+1,fineStep=ds/refine;
 const fine={r0:loFine,r1:hiFine,c0:loFine,c1:hiFine,N:fineN,step:fineStep,ids:new Int32Array(fineN*fineN),height:new Float32Array(fineN*fineN),
 x0:micro.cx+(loFine-sub)*ds,z0:micro.cz+(loFine-sub)*ds};
 const coarseSample=micro.sample;
 const fadeEdge=(x,z)=>sm(0,.55,Math.min(x-fine.x0,z-fine.z0,fine.x0+(fineN-1)*fineStep-x,fine.z0+(fineN-1)*fineStep-z));
 function fineRelief(x,z){
   let u=x-fine.x0,v=z-fine.z0;
   let anchor=sm(0,.3,Math.hypot(x-micro.cx,z-micro.cz)),edge=fadeEdge(x,z);
   let warp=(noise(u*1.2,v*.8)-.5)*.58,coat=noise((u+v*.24)*4.3+warp,(v-u*.15)*6.4);
   let ridge=Math.pow(1-Math.abs(2*noise(u*6.1+warp,v*2.8-u*.85)-1),2.1);
   return edge*anchor*(.008+.037*coat+.025*ridge+.008*noise(u*13.9+5,v*12.9-7))
 }
 const fineH=(x,z)=>coarseSample(x,z)+fineRelief(x,z);
 for(let r=0;r<fineN;r++)for(let c=0;c<fineN;c++){
   let j=r*fineN+c,x=fine.x0+c*fineStep,z=fine.z0+r*fineStep;
   if(r%refine===0&&c%refine===0){
     let id=micro.ids[(loFine+r/refine)*L+loFine+c/refine];fine.ids[j]=id;
     // Existing interior modeled (non-DEM) vertices may be refined, unlike
     // the measured center and shared boundary. This avoids periodic pits.
     let border=r===0||c===0||r===fineN-1||c===fineN-1,sourceCenter=r===64&&c===64;
     if(!border&&!sourceCenter){let h=fineH(x,z),gx=(fineH(x+fineStep*.5,z)-fineH(x-fineStep*.5,z))/fineStep,gz=(fineH(x,z+fineStep*.5)-fineH(x,z-fineStep*.5))/fineStep;
       vertices[id*8+1]=h;let nn=nrm(-gx,1,-gz);vertices[id*8+3]=nn[0];vertices[id*8+4]=nn[1];vertices[id*8+5]=nn[2]}
     fine.height[j]=vertices[id*8+1];
   }
   else {let h=fineH(x,z),gx=(fineH(x+fineStep*.5,z)-fineH(x-fineStep*.5,z))/fineStep,gz=(fineH(x,z+fineStep*.5)-fineH(x,z-fineStep*.5))/fineStep;
     fine.height[j]=h;let m=fadeEdge(x,z)*.12*sm(.65,.88,noise((x-fine.x0)*4.6,(z-fine.z0)*6.2));fine.ids[j]=vadd(x,h,z,nrm(-gx,1,-gz),shAt(x,z),m)}
 }
 fine.at=(r,c)=>fine.ids[Math.round((r-loFine)*refine)*fineN+Math.round((c-loFine)*refine)];
 fine.sample=(x,z)=>{
   let u=clamp((x-fine.x0)/fineStep,0,fineN-1),v=clamp((z-fine.z0)/fineStep,0,fineN-1),i=Math.min(Math.floor(u),fineN-2),j=Math.min(Math.floor(v),fineN-2),f=u-i,g=v-j,k=j*fineN+i;
   let a=fine.height[k],b=fine.height[k+1],c=fine.height[k+fineN],d=fine.height[k+fineN+1];
   return f+g<=1?a+(b-a)*f+(c-a)*g:d+(c-d)*(1-f)+(b-d)*(1-g);
 };
 fine.contains=(x,z)=>x>=fine.x0&&z>=fine.z0&&x<=fine.x0+(fineN-1)*fineStep&&z<=fine.z0+(fineN-1)*fineStep;
 micro.coarseSample=coarseSample;micro.sample=(x,z)=>fine.contains(x,z)?fine.sample(x,z):coarseSample(x,z);
 micro.fine=fine;
 // Second nested nearfield patch uses a real generic CC0 displacement scan,
 // at the documented 1.5m map width. Absolute relief scale is inferred.
 const gm=patches[3],glo=48,ghi=80,gref=8,gN=(ghi-glo)*gref+1,gStep=ds/gref;
 const gh=D.gritHeight,raw=Uint8Array.from(atob(gh.b64),c=>c.charCodeAt(0));
 if(raw.length!==gh.width*gh.height||gh.width!==256||gh.height!==256)throw Error('Grit displacement asset shape');
 const gf={r0:glo,r1:ghi,c0:glo,c1:ghi,N:gN,step:gStep,refine:gref,ids:new Int32Array(gN*gN),height:new Float32Array(gN*gN),x0:gm.cx+(glo-sub)*ds,z0:gm.cz+(glo-sub)*ds};
 const gc=gm.sample;
 function tiledHeight(u,v){
    const W=gh.width,fu=(u-Math.floor(u))*W-.5,fv=(v-Math.floor(v))*W-.5,i=Math.floor(fu),j=Math.floor(fv),a=fu-i,b=fv-j;
    const at=(x,y)=>raw[((y%W+W)%W)*W+((x%W+W)%W)]/255;
    return mix(mix(at(i,j),at(i+1,j),a),mix(at(i,j+1),at(i+1,j+1),a),b);
 }
 function gFade(x,z){return sm(0,.85,Math.min(x-gf.x0,z-gf.z0,gf.x0+(gN-1)*gStep-x,gf.z0+(gN-1)*gStep-z))}
 function gritRelief(x,z){
    let u=x/1.5,v=z/1.5,baseHeight=tiledHeight(u,v),rot=tiledHeight(u*.8+v*.6+.37,-u*.6+v*.8+.23);
    // Nonperiodic cross-fade in world meters; keep exact source center.
    let blend=sm(.25,.75,noise(x*.237+4,z*.211-6)),anchor=sm(0,.36,Math.hypot(x-gm.cx,z-gm.cz));
    return gFade(x,z)*anchor*gh.amplitude_m*mix(baseHeight,rot,blend);
 }
 function gH(x,z){return gc(x,z)+gritRelief(x,z)}
 function gKind(x,z){
   let u=clamp((x-(gm.c0-origin)*s)/ds,0,L-1),v=clamp((z-(gm.r0-origin)*s)/ds,0,L-1),i=Math.min(Math.floor(u),L-2),j=Math.min(Math.floor(v),L-2),f=u-i,g=v-j,k=j*L+i;
   const a=vertices[gm.ids[k]*8+7],b=vertices[gm.ids[k+1]*8+7],c=vertices[gm.ids[k+L]*8+7],d=vertices[gm.ids[k+L+1]*8+7];
   return f+g<=1?a+(b-a)*f+(c-a)*g:d+(c-d)*(1-f)+(b-d)*(1-g)
 }
 for(let r=0;r<gN;r++)for(let c=0;c<gN;c++){
   let j=r*gN+c,x=gf.x0+c*gStep,z=gf.z0+r*gStep,h=gH(x,z),gx=(gH(x+gStep*.5,z)-gH(x-gStep*.5,z))/gStep,gz=(gH(x,z+gStep*.5)-gH(x,z-gStep*.5))/gStep,nn=nrm(-gx,1,-gz);
   if(r%gref===0&&c%gref===0){
     let id=gm.ids[(glo+r/gref)*L+glo+c/gref];gf.ids[j]=id;
     let border=r===0||c===0||r===gN-1||c===gN-1,center=r===128&&c===128;
     if(!border&&!center){vertices[id*8+1]=h;vertices[id*8+3]=nn[0];vertices[id*8+4]=nn[1];vertices[id*8+5]=nn[2]}
     gf.height[j]=vertices[id*8+1];
   }else{gf.height[j]=h;gf.ids[j]=vadd(x,h,z,nn,shAt(x,z),gKind(x,z))}
 }
 gf.at=(r,c)=>gf.ids[Math.round((r-glo)*gref)*gN+Math.round((c-glo)*gref)];
 gf.contains=(x,z)=>x>=gf.x0&&z>=gf.z0&&x<=gf.x0+(gN-1)*gStep&&z<=gf.z0+(gN-1)*gStep;
 gf.sample=(x,z)=>{
    let u=clamp((x-gf.x0)/gStep,0,gN-1),v=clamp((z-gf.z0)/gStep,0,gN-1),i=Math.min(Math.floor(u),gN-2),j=Math.min(Math.floor(v),gN-2),f=u-i,g=v-j,k=j*gN+i;
    let a=gf.height[k],b=gf.height[k+1],c=gf.height[k+gN],d=gf.height[k+gN+1];
    return f+g<=1?a+(b-a)*f+(c-a)*g:d+(c-d)*(1-f)+(b-d)*(1-g);
 };
 gm.coarseSample=gc;gm.sample=(x,z)=>gf.contains(x,z)?gf.sample(x,z):gc(x,z);gm.fine=gf;
 for(let p of patches)for(let r=0;r<L-1;r++)for(let c=0;c<L-1;c++){
   let i=r*L+c;
   if(p!==micro&&p!==gm){tr(p.ids[i],p.ids[i+L],p.ids[i+1]);tr(p.ids[i+1],p.ids[i+L],p.ids[i+L+1]);continue}
   let tile=p===gm?gf:fine,lo=p===gm?glo:loFine,hi=p===gm?ghi:hiFine,rf=p===gm?gref:refine,cs=p===gm?gc:coarseSample,delta=p===gm?gStep:fineStep;
   if(r>=lo&&r<hi&&c>=lo&&c<hi)continue;
   let pts=[[r,c],[r+1,c],[r+1,c+1],[r,c+1]],poly=[],split=false;
   for(let j=0;j<4;j++){
     let a=pts[j],b=pts[(j+1)%4];poly.push(p.ids[a[0]*L+a[1]]);
     if(a.every(q=>q>=lo&&q<=hi)&&b.every(q=>q>=lo&&q<=hi)){
       split=true;for(let k=1;k<rf;k++)poly.push(tile.at(a[0]+(b[0]-a[0])*k/rf,a[1]+(b[1]-a[1])*k/rf));
     }
   }
   if(split){let x=p.cx+(c+.5-sub)*ds,z=p.cz+(r+.5-sub)*ds,y=cs(x,z),gx=(cs(x+delta,z)-cs(x-delta,z))/(2*delta),gz=(cs(x,z+delta)-cs(x,z-delta))/(2*delta);let o=vadd(x,y,z,nrm(-gx,1,-gz),shAt(x,z),p===gm?gKind(x,z):0);for(let j=0;j<poly.length;j++)tr(o,poly[j],poly[(j+1)%poly.length])}
   else {tr(poly[0],poly[1],poly[3]);tr(poly[3],poly[1],poly[2])}
 }
 for(let r=0;r<fineN-1;r++)for(let c=0;c<fineN-1;c++){let i=r*fineN+c;tr(fine.ids[i],fine.ids[i+fineN],fine.ids[i+1]);tr(fine.ids[i+1],fine.ids[i+fineN],fine.ids[i+fineN+1])}
 for(let r=0;r<gN-1;r++)for(let c=0;c<gN-1;c++){let i=r*gN+c;tr(gf.ids[i],gf.ids[i+gN],gf.ids[i+1]);tr(gf.ids[i+1],gf.ids[i+gN],gf.ids[i+gN+1])}
 for(const mp of sourcePatches){let mw=mp.width,mh=mp.heightCount;for(let r=0;r<mh-1;r++)for(let c=0;c<mw-1;c++){let i=r*mw+c;tr(mp.ids[i],mp.ids[i+mw],mp.ids[i+1]);tr(mp.ids[i+1],mp.ids[i+mw],mp.ids[i+mw+1])}}
 // Extend the original native source into a small western sector. It
 // shares the old native east edge exactly and reuses all retained coarse
 // and old adapter vertices. Rebuild only the relevant outer-ring cells.
 const WS=D.west,ww=WS.width,wh=WS.height,western={r0:WS.R0,r1:WS.R1,c0:WS.C0,c1:WS.C1,ids:new Int32Array(ww*wh),height:new Float32Array(ww*wh)};
 const packedWest=Uint8Array.from(atob(WS.b64),c=>c.charCodeAt(0));
 if(packedWest.length!==ww*wh*5)throw Error('West source shape');
 const wd=new DataView(packedWest.buffer);
 const coordMap=new Map(),coordKey=(r,c)=>r*1024+c;
 for(let i=base.innerCount;i<base.vertexCount;i++){
  let r=Math.round(base.vb[i*7+2]/s+origin),c=Math.round(base.vb[i*7]/s+origin);coordMap.set(coordKey(r,c),i)
 }
 const insideCentral=(r,c)=>r>=A&&r<=A+N-1&&c>=A&&c<=A+N-1,insideWest=(r,c)=>r>=WS.R0&&r<=WS.R1&&c>=WS.C0&&c<=WS.C1;
 const getCoord=(r,c)=>insideCentral(r,c)?oldId(r,c):coordMap.get(coordKey(r,c));
 for(let r=0;r<wh;r++)for(let c=0;c<ww;c++){
  let j=r*ww+c,R=WS.R0+r,C=WS.C0+c,y=wd.getInt16(j*5,true)-5000,nx=wd.getInt8(j*5+2)/127,nz=wd.getInt8(j*5+3)/127,ny=Math.sqrt(Math.max(0,1-nx*nx-nz*nz)),sh=wd.getUint8(j*5+4)/255;
  let id=getCoord(R,C);
  if(id!==undefined){if(Math.abs(vertices[id*8+1]-y)>.001)throw Error('West shared anchor mismatch');}
  else {id=vadd((C-origin)*s,y,(R-origin)*s,nrm(nx,ny,nz),sh);coordMap.set(coordKey(R,C),id)}
  western.ids[j]=id;western.height[j]=vertices[id*8+1];
 }
 western.contains=(x,z)=>insideWest(z/s+origin,x/s+origin);
 western.sample=(x,z)=>{
  let u=clamp(x/s+origin-WS.C0,0,ww-1),v=clamp(z/s+origin-WS.R0,0,wh-1),i=Math.min(ww-2,Math.floor(u)),j=Math.min(wh-2,Math.floor(v)),f=u-i,g=v-j,k=j*ww+i,a=western.height[k],b=western.height[k+1],c=western.height[k+ww],q=western.height[k+ww+1];
  return f+g<=1?a+(b-a)*f+(c-a)*g:q+(c-q)*(1-f)+(b-q)*(1-g)
 };
 const E=D.outer_end_px,S=D.outer_stride,B=A+N-1;
 for(let r=0;r<wh-1;r++)for(let c=0;c<ww-1;c++){let j=r*ww+c;tr(western.ids[j],western.ids[j+ww],western.ids[j+1]);tr(western.ids[j+1],western.ids[j+ww],western.ids[j+ww+1]);}
 for(let r=0;r<E;r+=S)for(let c=0;c<E;c+=S){
  if(r>=A&&r<B&&c>=A&&c<B)continue;
  if(r>=WS.R0&&r<WS.R1&&c>=WS.C0&&c<WS.C1)continue;
  let po=[[r,c],[r+S,c],[r+S,c+S],[r,c+S]],poly=[],split=false;
  for(let j=0;j<4;j++){
   let a=po[j],b=po[(j+1)%4],id=getCoord(...a);if(id===undefined)throw Error('Outer retained corner absent');poly.push(id);
   if((insideCentral(...a)&&insideCentral(...b))||(insideWest(...a)&&insideWest(...b))){
    split=true;
    for(let k=1;k<S;k++){let id=getCoord(a[0]+(b[0]-a[0])*k/S,a[1]+(b[1]-a[1])*k/S);if(id===undefined)throw Error('Outer shared source edge absent');poly.push(id)}
   }
  }
  if(split){
   let id=getCoord(r+S/2,c+S/2);
   if(id===undefined){
    // For new boundary fan centers, retain the original coarse diagonal.
    let a=getCoord(r+S,c),b=getCoord(r,c+S),y=(vertices[a*8+1]+vertices[b*8+1])/2;
    let n=nrm(vertices[a*8+3]+vertices[b*8+3],vertices[a*8+4]+vertices[b*8+4],vertices[a*8+5]+vertices[b*8+5]),sh=(vertices[a*8+6]+vertices[b*8+6])*.5;
    id=vadd((c+S/2-origin)*s,y,(r+S/2-origin)*s,n,sh);coordMap.set(coordKey(r+S/2,c+S/2),id)
   }
   for(let j=0;j<poly.length;j++)tr(id,poly[j],poly[(j+1)%poly.length]);
  }else{tr(poly[0],poly[1],poly[3]);tr(poly[3],poly[1],poly[2]);}
 }
 const terrainVertexCount=vertices.length/8,terrainTriangleCount=triangles.length/3;
 function sample(x,z){if(western.contains(x,z))return western.sample(x,z);for(const mp of sourcePatches)if(mp.contains(x,z))return mp.sample(x,z);const p=patches.find(p=>Math.abs(x-p.cx)<=s&&Math.abs(z-p.cz)<=s);return p?p.sample(x,z):base.sample(x,z)}
 // Sparse terrain-conforming angular proxy rocks. The assets' scanned
 // maps inform texture/normal detail; actual rock locations and shapes
 // are illustrative. The 4m near camera zone is clear.
 let rockCount=0,scanCount=0,scanTriangles=0;const scanWrites=[],scanStats=[];
 const scanModels=D.rockScans?['rock_07','rock_09','stone_01'].map(name=>{
   const a=D.rockScans[name],lods={};
   for(const k of ['fine','medium','coarse']){
     const v=a.lods[k],decode=(p,C)=>new C(Uint8Array.from(atob(p.b64),c=>c.charCodeAt(0)).buffer);
     lods[k]={position:decode(v.position,Float32Array),normal:decode(v.normal,Float32Array),color:decode(v.color_ao,Uint8Array),indices:decode(v.indices,Uint16Array),height:v.height,vertices:v.vertices,triangles:v.triangles};
     if(lods[k].position.length!==v.vertices*3||lods[k].normal.length!==v.vertices*3||lods[k].color.length!==v.vertices*4||lods[k].indices.length!==v.triangles*3)throw Error('Rock scan payload mismatch');
   }return {name,lods}
 }):[];
 // Preserve the actual generic scanned shape with a local rigid slope-aligned
 // basis, modest nonuniform scaling and inferred buried placement.
 function addScanRock(p,i,k,x,z,radius,phase,shade,ground){
   const m=scanModels[Math.floor(hash(i+419,k+51)*scanModels.length)],distance=Math.hypot(x-p.cx,z-p.cz);
   // Fixed angular budget at the fictional scene anchor; no camera-dependent
   // tessellation switching/popping while exploring. Near large screen-size
   // objects retain scan detail; distant small objects use a lower LOD.
   const angular=radius/Math.hypot(distance,1.65),lod=angular>.055?'fine':angular>.020?'medium':'coarse',a=m.lods[lod];
   const sx=radius,sz=radius*(.88+.16*hash(i+171,k+43)),targetH=radius*Math.max(.33,Math.min(1.13,a.height*(.90+.18*hash(i+217,k+9)))),sy=targetH/a.height;
   const eps=Math.max(.10,.70*radius),gx=(sample(x+eps,z)-sample(x-eps,z))/(2*eps),gz=(sample(x,z+eps)-sample(x,z-eps))/(2*eps);
   const ca=Math.cos(phase),sa=Math.sin(phase),Y=nrm(-gx,1,-gz),X=nrm(ca,gx*ca+gz*sa,sa),Z=nrm(X[1]*Y[2]-X[2]*Y[1],X[2]*Y[0]-X[0]*Y[2],X[0]*Y[1]-X[1]*Y[0]);
   const xyz=[],bottom=[];let base=-Infinity;
   for(let j=0;j<a.vertices;j++){
     const u=a.position[j*3]*sx,v=a.position[j*3+1]*sy,w=a.position[j*3+2]*sz;
     let q=[x+X[0]*u+Y[0]*v+Z[0]*w,X[1]*u+Y[1]*v+Z[1]*w,z+X[2]*u+Y[2]*v+Z[2]*w];xyz.push(q);
     if(a.position[j*3+1]<=a.height*.22){let h=sample(q[0],q[2])-q[1];bottom.push({j,h});base=Math.max(base,h)}
   }
   if(!bottom.length||!Number.isFinite(base))throw Error('No rock contact points');
   // A small inferred embed prevents floating. Model slope and actual rock
   // shape are not instructions about safe real-world footholds.
   base-=radius*.18;let minGap=Infinity,maxGap=-Infinity,maxHeight=0,embedded=0;
   for(const b of bottom){let gap=base-b.h;minGap=Math.min(minGap,gap);maxGap=Math.max(maxGap,gap);if(gap<=0)embedded++}
   if(!embedded||minGap>0)throw Error('Unembedded generic scan');
   const start=vertices.length/8;
   for(let j=0;j<a.vertices;j++){
     let q=xyz[j],V=a.normal[j*3]/sx,W=a.normal[j*3+1]/sy,U=a.normal[j*3+2]/sz;
     let nn=nrm(X[0]*V+Y[0]*W+Z[0]*U,X[1]*V+Y[1]*W+Z[1]*U,X[2]*V+Y[2]*W+Z[2]*U),yy=q[1]+base;
     let id=vadd(q[0],yy,q[2],nn,shade,1);let contact=.65+.35*sm(0,radius*.28,Math.max(0,yy-sample(q[0],q[2])));scanWrites.push([id,a.color[j*4],a.color[j*4+1],a.color[j*4+2],Math.max(1,Math.round(a.color[j*4+3]*contact))]);
     maxHeight=Math.max(maxHeight,yy-ground);
   }
   for(let j=0;j<a.indices.length;j+=3)tr(start+a.indices[j],start+a.indices[j+1],start+a.indices[j+2]);
   scanStats.push({name:m.name,lod,radius,triangles:a.triangles,minGap,maxGap,embedded,bottom:bottom.length,height:maxHeight});scanCount++;scanTriangles+=a.triangles;
   return {x,z,radius,height:Math.max(.04,maxHeight),isIce:false,scan:m.name,lod};
 }

 function rockFace(a,b,c,shade,center=null,blend=0,material=1){
   let A=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],B=[c[0]-a[0],c[1]-a[1],c[2]-a[2]];
   let nn=nrm(A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0]);
   function normalAt(q){
    if(!center)return nn;
    const ss=nrm((q[0]-center[0])*1.25,(q[1]-center[1])*1.5,(q[2]-center[2])*1.25);
    return nrm(nn[0]*(1-blend)+ss[0]*blend,nn[1]*(1-blend)+ss[1]*blend,nn[2]*(1-blend)+ss[2]*blend)
   }
   let z=vadd(...a,normalAt(a),shade,material),q=vadd(...b,normalAt(b),shade,material),r=vadd(...c,normalAt(c),shade,material);tr(z,q,r)
 }
 for(let k=0;k<patches.length;k++){
  const p=patches[k];
  for(let i=0;i<(p.moraine?2200:p.enhanced?480:210);i++){
   let angle=hash(i+91,k+9)*Math.PI*2,rad=(p.moraine?3.1:4)+Math.pow(hash(i+17,k+21),p.moraine?1.05:.73)*(s-9),x=p.cx+rad*Math.cos(angle),z=p.cz+rad*Math.sin(angle);
   // Broad irregular clustering; exposed rock patches not a measured inventory.
   if(noise((x-p.cx)*.19,(z-p.cz)*.23)<(p.moraine?.27:p.enhanced?.51:.43)&&i>24)continue;
   if(p.enhanced&&noise((x-p.cx)*.7+8,(z-p.cz)*.7-4)<.34&&i>50)continue;
   let isIce=p.moraine&&(x-p.cx)>s*.45&&i%17===0;
   let radius=p.moraine?(isIce?.45+hash(i+37,k+1)*1.12:.028+Math.pow(hash(i+37,k+1),4.3)*.78):p.enhanced?.045+Math.pow(hash(i+37,k+1),3.25)*.83:.12+Math.pow(hash(i+37,k+1),3.7)*.58;
   let height=radius*(p.moraine?(isIce?.24+.35*hash(i+21,k+3):.28+.59*hash(i+21,k+3)):p.enhanced?.23+.67*hash(i+21,k+3):.38+.62*hash(i+21,k+3)),phase=hash(i+99,k)*Math.PI*2;
   // Natural scatter should not visibly intersect other stones.
   if((p.enhanced||p.moraine)&&p.rocks.some(q=>Math.hypot(q.x-x,q.z-z)<.85*(q.radius+radius)))continue;
   if(p.moraine&&Math.hypot(x-p.cx,z-p.cz)<3.1+radius)continue;
   let ground=sample(x,z),shade=shAt(x,z),lower=[],upper=[],sides=6;
   if(p.moraine&&!isIce&&radius>.16&&scanModels.length){const scan=addScanRock(p,i,k,x,z,radius,phase,shade,ground);p.rocks.push(scan);rockCount++;continue}

   if(p.enhanced||p.moraine){
    // Elliptical, off-axis, partly buried rocks with three irregular rings,
    // chipped top ridges and variable blend between smooth/flat shading.
    sides=p.moraine?6+Math.floor(hash(i+23,k+29)*3):9+Math.floor(hash(i+23,k+29)*5);
    let rings=[[],[],[]],stretch=(isIce?.24:.51)+(isIce?.30:.49)*hash(i+41,k+71),tilt=(hash(i+88,k+31)-.5)*.42,blend=isIce?.09+.12*hash(i+130,k):.23+.45*hash(i+130,k);
    let ax=hash(i+67,k+32)*Math.PI*2,ca=Math.cos(ax),sa=Math.sin(ax);
    for(let ring=0;ring<3;ring++)for(let j=0;j<sides;j++){
     let th=phase+(j+.2*(hash(i*19+j,k+31)-.5))*Math.PI*2/sides;
     let rr=radius*(.73+.47*hash(i*17+j,k+121))*[1,.86,.48][ring]*(.96+.08*hash(i*19+j,ring+71));
     let X=Math.cos(th)*rr,Z=Math.sin(th)*rr*stretch;
     let xx=x+X*ca-Z*sa+ring*radius*tilt*(isIce?.65:.25),zz=z+X*sa+Z*ca;
     let yy=ring===0?sample(xx,zz)-.023:Math.max(sample(xx,zz)+.012,ground+height*([0,.52,.83][ring]+.20*(hash(i*31+j,ring+43)-.5)));
     rings[ring].push([xx,yy,zz]);
    }
    let top=[x+radius*tilt,ground+height*.96,z+radius*(hash(i+12,k+59)-.5)*.25],center=[x,ground+height*.38,z];
    for(let j=0;j<sides;j++){let q=(j+1)%sides;for(let ring=0;ring<2;ring++){
      rockFace(rings[ring][j],rings[ring+1][j],rings[ring][q],shade,center,blend,isIce?2:1);
      rockFace(rings[ring][q],rings[ring+1][j],rings[ring+1][q],shade,center,blend,isIce?2:1)
     }rockFace(rings[2][j],top,rings[2][q],shade,center,blend,isIce?2:1)}
    p.rocks.push({x,z,radius,height,isIce});rockCount++;continue;
   }
   for(let j=0;j<sides;j++){
    let theta=phase+j*2*Math.PI/sides,rr=radius*(.78+.44*hash(i*7+j,k+121)),ux=x+Math.cos(theta)*rr*.72,uz=z+Math.sin(theta)*rr*.72,lx=x+Math.cos(theta)*rr,lz=z+Math.sin(theta)*rr;
    lower.push([lx,sample(lx,lz)-.035,lz]);upper.push([ux,Math.max(sample(ux,uz)+.05,ground+height*(.37+.68*hash(i*8+j,k+51))),uz])
   }
   let top=[x+radius*(hash(i,k+15)-.5)*.35,ground+height*1.05,z+radius*(hash(i+11,k+16)-.5)*.35];
   // Orientation is outward and upward; side facets are flat shaded.
   for(let j=0;j<sides;j++){let q=(j+1)%sides;rockFace(lower[j],upper[j],lower[q],shade);rockFace(lower[q],upper[j],upper[q],shade);rockFace(upper[j],top,upper[q],shade)}
   p.rocks.push({x,z,radius,height});rockCount++;
  }
 }
 // A bounded fictional rubble apron around the visual camera, informed
 // by the documented moraine close-rock visual reference. All objects are
 // scaled generic scan shapes, not surveyed positions or safe footholds.
 if(scanModels.length){
  const p=patches.find(q=>q.moraine),k=3;
  for(let j=0;j<540;j++){
   const i=19000+j,phase=hash(i+37,k+101)*Math.PI*2,angle=hash(i+5,k+19)*Math.PI*2;
   const rad=.85+4.25*Math.sqrt(hash(i+53,k+61)),x=p.cx+rad*Math.cos(angle),z=p.cz+rad*Math.sin(angle);
   const radius=.033+.145*Math.pow(hash(i+111,k+23),2.15);
   if(noise((x-p.cx)*1.05+7,(z-p.cz)*1.05-3)<.34||p.rocks.some(q=>Math.hypot(q.x-x,q.z-z)<.84*(q.radius+radius)))continue;
   const ground=sample(x,z),scan=addScanRock(p,i,k,x,z,radius,phase,shAt(x,z),ground);scan.rubble=true;p.rocks.push(scan);rockCount++;
  }
 }
 // Inferred projected nearfield rock shadows and contact shading. The
 // footprint is a tapered projected capsule of the modeled rock, not a
 // measured shadow or operational illumination model. 512-square per patch.
 const shadowN=512,legacyShadow=new Uint8Array(shadowN*shadowN*patches.length*2).fill(255),shadowStep=2*s/shadowN;
 for(let k=0;k<patches.length;k++){
  const p=patches[k],x0=p.cx-s,z0=p.cz-s;
  for(const rock of p.rocks){
   let light=D.sun_east_up_south||[.76,.69,-.42],dx=-light[0]/light[1]*rock.height,dz=-light[2]/light[1]*rock.height,dd=dx*dx+dz*dz,rad=rock.radius;
   let minx=Math.max(0,Math.floor((Math.min(rock.x,rock.x+dx)-rad-.25-x0)/shadowStep)),maxx=Math.min(shadowN-1,Math.ceil((Math.max(rock.x,rock.x+dx)+rad+.25-x0)/shadowStep));
   let minz=Math.max(0,Math.floor((Math.min(rock.z,rock.z+dz)-rad-.25-z0)/shadowStep)),maxz=Math.min(shadowN-1,Math.ceil((Math.max(rock.z,rock.z+dz)+rad+.25-z0)/shadowStep));
   for(let j=minz;j<=maxz;j++)for(let i=minx;i<=maxx;i++){
    let xx=x0+(i+.5)*shadowStep-rock.x,zz=z0+(j+.5)*shadowStep-rock.z,t=clamp((xx*dx+zz*dz)/Math.max(dd,1e-6),0,1),d=Math.hypot(xx-t*dx,zz-t*dz),rr=rad*(.87-.30*t);
    let cast=1-.87*(1-sm(rr*.60,rr+.16,d)),contact=1-.49*(1-sm(rad*.55,rad+.19,Math.hypot(xx,zz))),id=((k*shadowN+j)*shadowN+i)*2;
    legacyShadow[id]=Math.min(legacyShadow[id],Math.round(cast*255));legacyShadow[id+1]=Math.min(legacyShadow[id+1],Math.round(contact*255));
   }
  }
 }
 const local=moraineGeometryLighting(vertices,triangles,terrainTriangleCount,patches.find(q=>q.moraine),shadowN,s,sample,D.sun_east_up_south,legacyShadow),shadowTiles=5,shadowPixels=new Uint8Array(shadowN*shadowN*shadowTiles*2);
 shadowPixels.set(legacyShadow);shadowPixels.set(local.broadTile,shadowN*shadowN*3*2);shadowPixels.set(local.nearTile,shadowN*shadowN*4*2);
 const vb=Float32Array.from(vertices),idx=Uint32Array.from(triangles),scanColors=new Uint8Array(vb.length/8*4);for(const [id,r,g,b,a] of scanWrites)scanColors.set([r,g,b,a],id*4);
 const movementSample=(x,z)=>fine.contains(x,z)?coarseSample(x,z):gf.contains(x,z)?gc(x,z):sample(x,z);
 return {...base,vb,idx,western,mountain:mt,nuptse,glacier,referenceTargetY:base.sample(...base.oldWorld([137,130])),movementSample,shadowN,shadowTiles,shadowPixels,geometryShadowStats:local.stats,vertexCount:vb.length/8,triangleCount:idx.length/3,terrainVertexCount,terrainTriangleCount,patches,adapters,rockCount,scanColors,scanCount,scanTriangles,scanStats,sample,microStep:ds}
}
if(typeof module!=='undefined')module.exports={buildTerrainLOD,buildBaseTerrainLOD};
