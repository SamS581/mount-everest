const fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto'),vm=require('node:vm');
const {buildTerrainLOD,buildBaseTerrainLOD}=require('./mesh-lod.js'),html=fs.readFileSync('everest.html','utf8'),tag=id=>JSON.parse(html.match(new RegExp('<script id="'+id+'" type="application/json">([\\s\\S]*?)<\\/script>'))[1]);
const d=tag('terrain-data'),m=tag('material-data'),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
for(let p of [d.inner,d.coarse,d.seam,d.mountain,d.nuptse,d.glacier,d.west,d.gritHeight])assert.equal(hash(Buffer.from(p.b64,'base64')),p.sha256);
for(let p of [m.snow_02,m.rocks_ground_01,m.satellite.mask,m.satellite.tint,m.localSnow,m.mountainMaterial.mask,m.mountainMaterial.tint,m.cliff,m.westVista.mask,m.westVista.tint,m.westVista.shadow,m.grit.color,m.grit.normal,m.grit.aux,m.glacierContext])assert.equal(hash(Buffer.from(p.b64,'base64')),p.sha256);
assert.ok(d.sun_east_up_south.every((v,i)=>Math.abs(v-m.satellite.sun_east_up_south[i])<1e-12));
const mesh=buildTerrainLOD(d),{vb,idx,vertexCount,triangleCount}=mesh;assert.ok(mesh.terrainVertexCount>362496&&mesh.terrainVertexCount<830000);assert.ok(mesh.terrainTriangleCount>723970&&mesh.terrainTriangleCount<1650000);assert.ok(mesh.rockCount>100);const terrainV=mesh.terrainVertexCount,terrainT=mesh.terrainTriangleCount,stride=8;
const origin=d.origin_px,s=d.step_m;
const positions=new Set();for(let i=0;i<terrainV;i++){let r=Math.round((vb[i*stride+2]/s+origin)*512),c=Math.round((vb[i*stride]/s+origin)*512),key=r*1048576+c;assert.ok(!positions.has(key),'duplicate vertex');positions.add(key)}
const keys=new Float64Array(terrainT*3),V=terrainV;
for(let i=0;i<terrainT*3;i+=3){
 let a=idx[i],b=idx[i+1],c=idx[i+2];assert.ok(a<V&&b<V&&c<V&&a!==b&&b!==c&&a!==c);
 let x=(vb[b*stride]-vb[a*stride]),z=(vb[b*stride+2]-vb[a*stride+2]),X=(vb[c*stride]-vb[a*stride]),Z=(vb[c*stride+2]-vb[a*stride+2]);
 assert.ok(z*X-x*Z>0,'nonpositive horizontal wound area');
 keys[i]=Math.min(a,b)*V+Math.max(a,b);keys[i+1]=Math.min(b,c)*V+Math.max(b,c);keys[i+2]=Math.min(c,a)*V+Math.max(c,a);
}
keys.sort();let outerBoundary=0,interior=0,nonmanifold=0,unexpectedEdge=0;
for(let i=0;i<keys.length;){let j=i+1;while(j<keys.length&&keys[j]===keys[i])j++;const n=j-i;if(n===1){outerBoundary++;let a=Math.floor(keys[i]/V),b=keys[i]%V;
 let ar=Math.round(vb[a*stride+2]/s+origin),ac=Math.round(vb[a*stride]/s+origin),br=Math.round(vb[b*stride+2]/s+origin),bc=Math.round(vb[b*stride]/s+origin),E=d.outer_end_px;
 if(!((ar===0&&br===0)||(ar===E&&br===E)||(ac===0&&bc===0)||(ac===E&&bc===E)))unexpectedEdge++;
 }else if(n===2)interior++;else nonmanifold++;i=j}
assert.equal(outerBoundary,4*(d.outer_N-1));assert.equal(nonmanifold,0);assert.equal(unexpectedEdge,0);
// Independent barycentric samples verify exact camera contact interpolation
// inside central mesh including random positions near the seam.
let maxContactDelta=0,seed=91473;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/2**32;
for(let i=0;i<10000;i++){
 let r=Math.floor(rnd()*(d.inner_N-1)),c=Math.floor(rnd()*(d.inner_N-1)),u=rnd(),v=rnd();if([...mesh.patches,mesh.mountain,mesh.nuptse,mesh.glacier].some(p=>r+d.inner_start_px>=p.r0&&r+d.inner_start_px<p.r1&&c+d.inner_start_px>=p.c0&&c+d.inner_start_px<p.c1)){i--;continue}
 let j=r*d.inner_N+c, a=vb[j*stride+1],b=vb[(j+1)*stride+1],q=vb[(j+d.inner_N)*stride+1],z=vb[(j+d.inner_N+1)*stride+1];
 let exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;
 let x=(c+u+d.inner_start_px-origin)*s,Z=(r+v+d.inner_start_px-origin)*s;
 maxContactDelta=Math.max(maxContactDelta,Math.abs(mesh.sample(x,Z)-exact));
}
assert.ok(maxContactDelta<1e-6);
let maxMicroDelta=0,maxRelief=0,minRelief=0,maxBoundaryDelta=0;const base=buildBaseTerrainLOD(d);
for(let p of mesh.patches){
 const L=129,ds=mesh.microStep,x0=(p.c0-origin)*s,z0=(p.r0-origin)*s;
 for(let r=0;r<L;r++)for(let c=0;c<L;c++){let delta=p.height[r*L+c]-base.sample(x0+c*ds,z0+r*ds);maxRelief=Math.max(maxRelief,delta);minRelief=Math.min(minRelief,delta);if(r===0||c===0||r===L-1||c===L-1)maxBoundaryDelta=Math.max(maxBoundaryDelta,Math.abs(delta))}
 for(let i=0;i<3500;i++){let r=Math.floor(rnd()*(L-1)),c=Math.floor(rnd()*(L-1)),u=rnd(),v=rnd(),j=r*L+c,a=vb[p.ids[j]*stride+1],b=vb[p.ids[j+1]*stride+1],q=vb[p.ids[j+L]*stride+1],z=vb[p.ids[j+L+1]*stride+1];let exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;let x=x0+(c+u)*ds,Z=z0+(r+v)*ds;if(p.fine?.contains(x,Z)){i--;continue}maxMicroDelta=Math.max(maxMicroDelta,Math.abs(mesh.sample(x,Z)-exact))}
}
assert.ok(maxMicroDelta<1e-5&&maxBoundaryDelta<.0002&&minRelief>-.0002&&maxRelief>.1);
// Independently verify 3000 exact nested-cell contacts, and all fine
// border points against the original coarse triangle interpolation.
const fine=mesh.patches[0].fine,ff=mesh.patches[0];let maxFineDelta=0,maxFineBorder=0,maxFineRelief=0;
for(let r=0;r<fine.N;r++)for(let c=0;c<fine.N;c++){
 let x=fine.x0+c*fine.step,z=fine.z0+r*fine.step,dif=fine.height[r*fine.N+c]-ff.coarseSample(x,z);
 maxFineRelief=Math.max(maxFineRelief,dif);if(r===0||c===0||r===fine.N-1||c===fine.N-1)maxFineBorder=Math.max(maxFineBorder,Math.abs(dif))
}
for(let i=0;i<3000;i++){
 let r=Math.floor(rnd()*(fine.N-1)),c=Math.floor(rnd()*(fine.N-1)),u=rnd(),v=rnd(),j=r*fine.N+c;
 let a=vb[fine.ids[j]*stride+1],b=vb[fine.ids[j+1]*stride+1],q=vb[fine.ids[j+fine.N]*stride+1],z=vb[fine.ids[j+fine.N+1]*stride+1],exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;
 maxFineDelta=Math.max(maxFineDelta,Math.abs(mesh.sample(fine.x0+(c+u)*fine.step,fine.z0+(r+v)*fine.step)-exact));
}
assert.ok(maxFineDelta<1e-5&&maxFineBorder<.0002&&maxFineRelief>.02&&maxFineRelief<.1);
// New mountain source geometry: every interior contact is separately
// barycentrically verified and perimeter height matches the prior source.
const mt=mesh.mountain,md=d.mountain,mw=md.width,mh=md.height;let maxMountainDelta=0,maxMountainBorderDelta=0,maxMountainSourceDelta=0;
for(let r=0;r<mh;r++)for(let c=0;c<mw;c++){
 let x=(md.C0+c/md.sub-origin)*s,z=(md.R0+r/md.sub-origin)*s,delta=Math.abs(mt.height[r*mw+c]-base.sample(x,z));maxMountainSourceDelta=Math.max(maxMountainSourceDelta,delta);
 if(r===0||c===0||r===mh-1||c===mw-1)maxMountainBorderDelta=Math.max(maxMountainBorderDelta,delta);
}
for(let i=0;i<5000;i++){
 let r=Math.floor(rnd()*(mh-1)),c=Math.floor(rnd()*(mw-1)),u=rnd(),v=rnd(),j=r*mw+c,a=vb[mt.ids[j]*stride+1],b=vb[mt.ids[j+1]*stride+1],q=vb[mt.ids[j+mw]*stride+1],z=vb[mt.ids[j+mw+1]*stride+1],exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;
 maxMountainDelta=Math.max(maxMountainDelta,Math.abs(mesh.sample((md.C0+(c+u)/md.sub-origin)*s,(md.R0+(r+v)/md.sub-origin)*s)-exact));
}
assert.ok(maxMountainDelta<1e-5&&maxMountainBorderDelta<.001&&maxMountainSourceDelta>20);
const nt=mesh.nuptse,nd=d.nuptse,nw=nd.width,nh=nd.height;let maxNuptseDelta=0,maxNuptseBorder=0,maxNuptseChange=0;
for(let r=0;r<nh;r++)for(let c=0;c<nw;c++){
 let x=(nd.C0+c/nd.sub-origin)*s,z=(nd.R0+r/nd.sub-origin)*s,delta=Math.abs(nt.height[r*nw+c]-base.sample(x,z));maxNuptseChange=Math.max(maxNuptseChange,delta);
 if(r===0||c===0||r===nh-1||c===nw-1)maxNuptseBorder=Math.max(maxNuptseBorder,delta);
}
for(let i=0;i<5000;i++){
 let r=Math.floor(rnd()*(nh-1)),c=Math.floor(rnd()*(nw-1)),u=rnd(),v=rnd(),j=r*nw+c,a=vb[nt.ids[j]*stride+1],b=vb[nt.ids[j+1]*stride+1],q=vb[nt.ids[j+nw]*stride+1],z=vb[nt.ids[j+nw+1]*stride+1],exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;
 maxNuptseDelta=Math.max(maxNuptseDelta,Math.abs(mesh.sample((nd.C0+(c+u)/nd.sub-origin)*s,(nd.R0+(r+v)/nd.sub-origin)*s)-exact));
}
assert.ok(maxNuptseDelta<1e-5&&maxNuptseBorder<.001&&maxNuptseChange>20);
const moraine=mesh.patches[3],native=d.moraine.source_anchors_m;let moraineAnchor=0,moraineMax=0,moraineMin=1e9;
for(let r=0;r<3;r++)for(let c=0;c<3;c++)moraineAnchor=Math.max(moraineAnchor,Math.abs(moraine.height[(r*64)*129+c*64]+5000-native[r][c]));
for(let r=0;r<129;r++)for(let c=0;c<129;c++){
 let x=moraine.cx+(c-64)*mesh.microStep,z=moraine.cz+(r-64)*mesh.microStep,delta=moraine.height[r*129+c]-base.sample(x,z);moraineMax=Math.max(moraineMax,delta);moraineMin=Math.min(moraineMin,delta);
}
assert.equal(moraineAnchor,0);assert.ok(moraineMax>.5&&moraineMax<3&&moraineMin>-.001);
const gt=mesh.patches[3].fine,gp=mesh.patches[3];let gritContact=0,gritBorder=0,gritHeight=0;
for(let r=0;r<gt.N;r++)for(let c=0;c<gt.N;c++){
 let x=gt.x0+c*gt.step,z=gt.z0+r*gt.step,delta=gt.height[r*gt.N+c]-gp.coarseSample(x,z);gritHeight=Math.max(gritHeight,delta);
 if(r===0||c===0||r===gt.N-1||c===gt.N-1)gritBorder=Math.max(gritBorder,Math.abs(delta));
}
for(let i=0;i<6000;i++){
 let r=Math.floor(rnd()*(gt.N-1)),c=Math.floor(rnd()*(gt.N-1)),u=rnd(),v=rnd(),j=r*gt.N+c;
 let a=vb[gt.ids[j]*stride+1],b=vb[gt.ids[j+1]*stride+1],q=vb[gt.ids[j+gt.N]*stride+1],z=vb[gt.ids[j+gt.N+1]*stride+1],exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;
 gritContact=Math.max(gritContact,Math.abs(mesh.sample(gt.x0+(c+u)*gt.step,gt.z0+(r+v)*gt.step)-exact));
}
assert.ok(gritContact<1e-5&&gritBorder<.0002&&gritHeight>.02&&gritHeight<d.gritHeight.amplitude_m+.001);
const gl=mesh.glacier,gd=d.glacier,gw=gd.width,gh=gd.height;let glacierContact=0,glacierBorder=0;
for(let r=0;r<gh;r++)for(let c=0;c<gw;c++){
 let x=(gd.C0+c/gd.sub-origin)*s,z=(gd.R0+r/gd.sub-origin)*s,delta=Math.abs(gl.height[r*gw+c]-base.sample(x,z));
 if(r===0||c===0||r===gh-1||c===gw-1)glacierBorder=Math.max(glacierBorder,delta);
}
for(let i=0;i<6000;i++){
 let r=Math.floor(rnd()*(gh-1)),c=Math.floor(rnd()*(gw-1)),u=rnd(),v=rnd(),j=r*gw+c;
 let X=(gd.C0+(c+u)/gd.sub-origin)*s,Z=(gd.R0+(r+v)/gd.sub-origin)*s;if(gl.fine.contains(X,Z)){i--;continue}let a=vb[gl.ids[j]*stride+1],b=vb[gl.ids[j+1]*stride+1],q=vb[gl.ids[j+gw]*stride+1],z=vb[gl.ids[j+gw+1]*stride+1],exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;
 glacierContact=Math.max(glacierContact,Math.abs(mesh.sample((gd.C0+(c+u)/gd.sub-origin)*s,(gd.R0+(r+v)/gd.sub-origin)*s)-exact));
}
assert.ok(glacierContact<1e-5&&glacierBorder<.001);const it=gl.fine;let iceContact=0,iceBorder=0,iceRelief=0;for(let r=0;r<it.N;r++)for(let c=0;c<it.N;c++){let x=it.x0+c*it.step,z=it.z0+r*it.step,delta=it.height[r*it.N+c]-gl.coarseSample(x,z);iceRelief=Math.max(iceRelief,delta);if(r===0||c===0||r===it.N-1||c===it.N-1)iceBorder=Math.max(iceBorder,Math.abs(delta))}
for(let i=0;i<6000;i++){let r=Math.floor(rnd()*(it.N-1)),c=Math.floor(rnd()*(it.N-1)),u=rnd(),v=rnd(),j=r*it.N+c;let a=vb[it.ids[j]*stride+1],b=vb[it.ids[j+1]*stride+1],q=vb[it.ids[j+it.N]*stride+1],z=vb[it.ids[j+it.N+1]*stride+1];let exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;iceContact=Math.max(iceContact,Math.abs(mesh.sample(it.x0+(c+u)*it.step,it.z0+(r+v)*it.step)-exact))}assert.ok(iceContact<1e-5&&iceBorder<.001&&iceRelief>.05&&iceRelief<.5);
const wt=mesh.western,ws=d.west;let maxWestDelta=0;
for(let i=0;i<4000;i++){
 let r=Math.floor(rnd()*(ws.height-1)),c=Math.floor(rnd()*(ws.width-1)),u=rnd(),v=rnd(),j=r*ws.width+c;
 let a=vb[wt.ids[j]*stride+1],b=vb[wt.ids[j+1]*stride+1],q=vb[wt.ids[j+ws.width]*stride+1],z=vb[wt.ids[j+ws.width+1]*stride+1],exact=u+v<=1?(1-u-v)*a+u*b+v*q:(u+v-1)*z+(1-u)*q+(1-v)*b;
 maxWestDelta=Math.max(maxWestDelta,Math.abs(mesh.sample((ws.C0+c+u-origin)*s,(ws.R0+r+v-origin)*s)-exact));
}
assert.ok(maxWestDelta<1e-5);
// All proxy rock geometry is finite and outside the tiny 3m camera test zone.
let minRockRadius=Infinity;for(let i=terrainV;i<vertexCount;i++){let x=vb[i*stride],z=vb[i*stride+2];assert.ok(Number.isFinite(vb[i*stride+1]));minRockRadius=Math.min(minRockRadius,...mesh.patches.map(p=>Math.hypot(x-p.cx,z-p.cz)))}
assert.ok(minRockRadius>3);let iceMin=Infinity;for(let i=terrainV;i<vertexCount;i++)if(vb[i*stride+7]>2.5)iceMin=Math.min(iceMin,Math.hypot(vb[i*stride]-mesh.iceStudy.cx,vb[i*stride+2]-mesh.iceStudy.cz));assert.ok(iceMin>5.2);

// Execute the actual portable entry JavaScript using a mock DOM/GL API.
let drawCalls=0,uploads=[],globalEvents={},raf;
const G=new Proxy({}, {get:(o,k)=>k==='getShaderParameter'||k==='getProgramParameter'?()=>true:k==='getError'?()=>0:k==='drawElements'?(_,count)=>{drawCalls++;assert.equal(count,idx.length)}:k==='bufferData'?(_,a)=>uploads.push(a.length):k==='getUniformLocation'?(_,a)=>a:k.startsWith('create')?()=>({}):k===k.toUpperCase()?1:()=>{}});
const el=()=>({style:{},hidden:false,textContent:'',events:{},addEventListener(k,f){this.events[k]=f},setPointerCapture(){}});
const canvas=Object.assign(el(),{clientWidth:800,clientHeight:450,width:800,height:450,getContext:()=>G});
const nodes={view:canvas,'terrain-data':Object.assign(el(),{textContent:JSON.stringify(d)}),'material-data':Object.assign(el(),{textContent:JSON.stringify(m)}),error:el(),hint:el(),subtitle:el()},buttons=[0,1,2,3,4,5].map(i=>Object.assign(el(),{dataset:{v:String(i)}}));
const context={document:{getElementById:id=>nodes[id],querySelectorAll:()=>buttons},window:{},atob:s=>Buffer.from(s,'base64').toString('latin1'),devicePixelRatio:1,performance:{now:()=>0},addEventListener:(n,f)=>{globalEvents[n]=f},setTimeout:()=>{},requestAnimationFrame:f=>{raf=f},console};
vm.createContext(context);vm.runInContext(html.match(/<script>\n([\s\S]*?)<\/script>/)[1],context);assert.ok(context.window.everestQA);
const get=()=>JSON.parse(JSON.stringify(context.window.everestQA.state()));assert.equal(get().vertices,vertexCount);assert.deepEqual(uploads,[vertexCount*stride,triangleCount*3]);
const views=[];const ev={preventDefault(){}};for(let i=1;i<=6;i++){globalEvents.keydown({...ev,key:String(i)});let q=get();assert.equal(q.viewIndex,i-1);assert.ok(Math.abs(q.cameraHeight_m-1.65)<1e-8);views.push({view:i,eyeHeight_m:q.cameraHeight_m})}
globalEvents.keydown({...ev,key:'1'});let before=get();globalEvents.keydown({...ev,key:'w'});for(let i=1;i<20;i++)raf(i*50);globalEvents.keyup({...ev,key:'w'});let after=get();let travel=Math.hypot(after.position[0]-before.position[0],after.position[1]-before.position[1]);assert.ok(travel>0&&travel<2);
canvas.events.pointerdown({clientX:200,clientY:150,pointerId:1});canvas.events.pointermove({clientX:240,clientY:125});canvas.events.pointerup({});let dragged=get();assert.ok(Math.abs(dragged.yaw-after.yaw)>.1);
globalEvents.keydown({...ev,key:'4'});let vBefore=get();globalEvents.keydown({...ev,key:'w'});for(let i=20;i<39;i++)raf(i*50);globalEvents.keyup({...ev,key:'w'});let vAfter=get();let vistaTravel=Math.hypot(vAfter.position[0]-vBefore.position[0],vAfter.position[1]-vBefore.position[1]);assert.ok(vistaTravel>.1&&vistaTravel<2&&Math.abs(vAfter.cameraHeight_m-1.65)<1e-8);
globalEvents.keydown({...ev,key:'5'});let gBefore=get();globalEvents.keydown({...ev,key:'w'});for(let i=39;i<58;i++)raf(i*50);globalEvents.keyup({...ev,key:'w'});let gAfter=get();let glacierTravel=Math.hypot(gAfter.position[0]-gBefore.position[0],gAfter.position[1]-gBefore.position[1]);assert.ok(glacierTravel>.1&&glacierTravel<2&&Math.abs(gAfter.cameraHeight_m-1.65)<1e-8);
let report={iceNestedSamples:6000,iceNestedContactDelta_m:iceContact,iceNestedBorderDelta_m:iceBorder,iceNestedRelief_m:iceRelief,iceNestedStep_m:it.step,glacierContactSamples:6000,maxGlacierContactDelta_m:glacierContact,maxGlacierBorderDelta_m:glacierBorder,gritContactSamples:6000,maxGritContactDelta_m:gritContact,maxGritBorderDelta_m:gritBorder,maxGritRelief_m:gritHeight,gritStep_m:gt.step,gritPatchWidth_m:(gt.N-1)*gt.step,moraineAnchorDelta_m:moraineAnchor,moraineReliefRange_m:[moraineMin,moraineMax],moraineRocks:moraine.rocks.length,modeledIceBlocks:moraine.rocks.filter(r=>r.isIce).length,moraineTravel_m:glacierTravel,status:'passed',vertices:vertexCount,triangles:triangleCount,centralNativeVertices:mesh.innerCount,outerExclusiveVertices:mesh.outerCount,seamFanCenters:mesh.seamCount,outerBoundaryEdges:outerBoundary,interiorPairedEdges:interior,unexpectedBoundaryEdges:unexpectedEdge,nonmanifoldEdges:nonmanifold,contactSamples:10000,maxContactDelta_m:maxContactDelta,microContactSamples:14000,maxMicroContactDelta_m:maxMicroDelta,microStep_m:mesh.microStep,nestedContactSamples:3000,maxNestedContactDelta_m:maxFineDelta,maxNestedBorderDelta_m:maxFineBorder,maxNestedRelief_m:maxFineRelief,nestedStep_m:fine.step,modeledMicroReliefRange_m:[minRelief,maxRelief],maxMicroBorderDelta_m:maxBoundaryDelta,mountainContactSamples:5000,maxMountainContactDelta_m:maxMountainDelta,maxMountainBorderDelta_m:maxMountainBorderDelta,maxMountainSourceChange_m:maxMountainSourceDelta,nuptseContactSamples:5000,maxNuptseContactDelta_m:maxNuptseDelta,maxNuptseBorderDelta_m:maxNuptseBorder,maxNuptseSourceChange_m:maxNuptseChange,westContactSamples:4000,maxWestContactDelta_m:maxWestDelta,terrainVertices:terrainV,terrainTriangles:terrainT,rockCount:mesh.rockCount,minRockDistanceFromViewCenter_m:minRockRadius,views,simulatedKeyboardTravel_m:travel,simulatedVistaTravel_m:vistaTravel,simulatedDragYawDelta:dragged.yaw-after.yaw,iceDisplayRadius_m:5,iceVertexMinimumRadius_m:iceMin,modeledIceRidges:mesh.iceStudy.volumes.length,modeledIceTriangles:mesh.iceStudy.triangleCount,modeledShadowTiles:mesh.patches.length+1,modeledShadowResolution:mesh.shadowN,shadowRasterBytes:mesh.shadowPixels.length,scope:'Node code/data and mocked browser entry/input validation, no real browser test. Exact same mesh and GLSL used by native EGL rendering.'};
fs.writeFileSync('lod-test-report.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
// Temporary exact JS geometry for native GLES proof; not committed.
fs.writeFileSync('mesh-vb.bin',Buffer.from(vb.buffer));fs.writeFileSync('mesh-idx.bin',Buffer.from(idx.buffer));fs.writeFileSync('shadow-raster.bin',Buffer.from(mesh.shadowPixels.buffer));
let debug={points:[[178,174],[44,134],[100,56]].map(mesh.oldWorld),target:mesh.oldWorld([137,130])};debug.shadowN=mesh.shadowN;debug.patchCount=mesh.patches.length+1;debug.patchRadius=s;debug.views=debug.points.map(([x,z])=>({x,z,eye:mesh.sample(x,z)+1.65,targetY:mesh.referenceTargetY}));let [x,z]=debug.points[0];debug.views.push({x:x+2,z,eye:mesh.sample(x+2,z)+1.65,targetY:mesh.referenceTargetY,translated_m:2});let q=d.scenicVista;debug.vista=[{x:q.x_m,z:q.z_m,eye:mesh.sample(q.x_m,q.z_m)+1.65,yaw:q.yaw_rad,pitch:q.pitch_rad,vfov:q.photo_vfov_deg,roll:q.photo_roll_rad},{x:q.x_m+2,z:q.z_m,eye:mesh.sample(q.x_m+2,q.z_m)+1.65,yaw:q.yaw_rad,pitch:q.pitch_rad,vfov:q.photo_vfov_deg,roll:q.photo_roll_rad,translated_m:2}];const M=mesh.patches[3];debug.points.push([M.cx,M.cz]);let mx=M.cx,mz=M.cz;debug.moraine=[{x:mx,z:mz,eye:mesh.sample(mx,mz)+1.65,yaw:.94,pitch:.12,vfov:50,roll:0},{x:mx+2,z:mz,eye:mesh.sample(mx+2,mz)+1.65,yaw:.94,pitch:.12,vfov:50,roll:0,translated_m:2},{x:mx,z:mz,eye:mesh.sample(mx,mz)+1.65,yaw:.94,pitch:-.50,vfov:50,roll:0}];
debug.moraineBaseline=debug.moraine.map(v=>({...v,eye:base.sample(v.x,v.z)+1.65}));
// Additional freely turned views along the source-constrained valley.
debug.moraine.push({...debug.moraine[0],yaw:.30,pitch:.08},{...debug.moraine[1],yaw:.30,pitch:.08});
const ice=mesh.iceStudy;debug.iceCenter=[ice.cx,ice.cz];debug.ice=[0,2].map(a=>({x:ice.cx+a,z:ice.cz,eye:mesh.sample(ice.cx+a,ice.cz)+1.65,yaw:.75,pitch:.10,vfov:50,roll:0,translated_m:a}));debug.ice.push({...debug.ice[0],yaw:-1.3,pitch:.05});
fs.writeFileSync('egl-camera.json',JSON.stringify(debug));
