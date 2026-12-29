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
 // Nested ground in the illustrative ice study replaces the underlying
 // 4.218m source triangles with a seamless 0.132m visual detail mesh. Source
 // native geographic anchor heights are preserved; fine relief is authored.
 const ip=glacier,isl=(498-D.glacier.R0)*ip.sub-4,isc=(299-D.glacier.C0)*ip.sub-4,isz=8,irf=32,iN=isz*irf+1,iStep=s/ip.sub/irf;
 const ifine={r0:isl,r1:isl+isz,c0:isc,c1:isc+isz,N:iN,step:iStep,ids:new Int32Array(iN*iN),height:new Float32Array(iN*iN),x0:(D.glacier.C0+isc/ip.sub-origin)*s,z0:(D.glacier.R0+isl/ip.sub-origin)*s};
 const ic=ip.sample,oldW=ip.width;
 function iRelief(x,z){let edge=sm(0,.8,Math.min(x-ifine.x0,z-ifine.z0,ifine.x0+(iN-1)*iStep-x,ifine.z0+(iN-1)*iStep-z));
   let anchor=sm(0,.42,Math.hypot(x-(299-origin)*s,z-(498-origin)*s));let u=x/1.5,v=z/1.5;
   let hg=mix(tiledHeight(u,v),tiledHeight(u*.8+v*.6+.37,-u*.6+v*.8+.23),sm(.25,.75,noise(x*.237+4,z*.211-6)));
   let crease=Math.pow(1-Math.abs(2*noise(x*.75+z*.19,z*.47)-1),4);
   return edge*anchor*(.26*crease+.09*noise(x*2.9,z*3.1)+.05*hg);
 }
 function iH(x,z){return ic(x,z)+iRelief(x,z)}
 for(let r=0;r<iN;r++)for(let c=0;c<iN;c++){
  let j=r*iN+c,x=ifine.x0+c*iStep,z=ifine.z0+r*iStep,h=iH(x,z),gx=(iH(x+iStep*.5,z)-iH(x-iStep*.5,z))/iStep,gz=(iH(x,z+iStep*.5)-iH(x,z-iStep*.5))/iStep,nn=nrm(-gx,1,-gz);
  if(r%irf===0&&c%irf===0){let k=(isl+r/irf)*oldW+isc+c/irf,id=ip.ids[k];ifine.ids[j]=id;
    if(r!==0&&r!==iN-1&&c!==0&&c!==iN-1){vertices[id*8+1]=h;vertices[id*8+3]=nn[0];vertices[id*8+4]=nn[1];vertices[id*8+5]=nn[2]}
    ifine.height[j]=vertices[id*8+1];
  }else{ifine.ids[j]=vadd(x,h,z,nn,shAt(x,z));ifine.height[j]=h}
 }
 ifine.at=(r,c)=>ifine.ids[Math.round((r-isl)*irf)*iN+Math.round((c-isc)*irf)];
 ifine.contains=(x,z)=>x>=ifine.x0&&z>=ifine.z0&&x<=ifine.x0+(iN-1)*iStep&&z<=ifine.z0+(iN-1)*iStep;
 ifine.sample=(x,z)=>{let u=clamp((x-ifine.x0)/iStep,0,iN-1),v=clamp((z-ifine.z0)/iStep,0,iN-1),i=Math.min(Math.floor(u),iN-2),j=Math.min(Math.floor(v),iN-2),f=u-i,g=v-j,k=j*iN+i;let a=ifine.height[k],b=ifine.height[k+1],c=ifine.height[k+iN],d=ifine.height[k+iN+1];return f+g<=1?a+(b-a)*f+(c-a)*g:d+(c-d)*(1-f)+(b-d)*(1-g)};
 ip.fine=ifine;ip.coarseSample=ic;ip.sample=(x,z)=>ifine.contains(x,z)?ifine.sample(x,z):ic(x,z);
 for(const mp of sourcePatches){let mw=mp.width,mh=mp.heightCount;for(let r=0;r<mh-1;r++)for(let c=0;c<mw-1;c++){
   let i=r*mw+c;
   if(mp!==ip){tr(mp.ids[i],mp.ids[i+mw],mp.ids[i+1]);tr(mp.ids[i+1],mp.ids[i+mw],mp.ids[i+mw+1]);continue}
   if(r>=isl&&r<isl+isz&&c>=isc&&c<isc+isz)continue;
   let po=[[r,c],[r+1,c],[r+1,c+1],[r,c+1]],poly=[],split=false;
   const inside=([a,b])=>a>=isl&&a<=isl+isz&&b>=isc&&b<=isc+isz;
   for(let j=0;j<4;j++){let a=po[j],b=po[(j+1)%4];poly.push(ip.ids[a[0]*mw+a[1]]);if(inside(a)&&inside(b)){split=true;for(let k=1;k<irf;k++)poly.push(ifine.at(a[0]+(b[0]-a[0])*k/irf,a[1]+(b[1]-a[1])*k/irf))}}
   if(split){let x=(D.glacier.C0+(c+.5)/ip.sub-origin)*s,z=(D.glacier.R0+(r+.5)/ip.sub-origin)*s,h=ic(x,z),gx=(ic(x+iStep,z)-ic(x-iStep,z))/(2*iStep),gz=(ic(x,z+iStep)-ic(x,z-iStep))/(2*iStep),o=vadd(x,h,z,nrm(-gx,1,-gz),shAt(x,z));for(let j=0;j<poly.length;j++)tr(o,poly[j],poly[(j+1)%poly.length])}
   else{tr(poly[0],poly[1],poly[3]);tr(poly[3],poly[1],poly[2]);}
 }}
 for(let r=0;r<iN-1;r++)for(let c=0;c<iN-1;c++){let i=r*iN+c;tr(ifine.ids[i],ifine.ids[i+iN],ifine.ids[i+1]);tr(ifine.ids[i+1],ifine.ids[i+iN],ifine.ids[i+iN+1]);}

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
 let rockCount=0;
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
 // CP013: source-informed, fictional fractured ice ridge ensemble, not surveyed.
 // Geographic underlying surface and historical extent unchanged. Separate
 // terrain-conforming 3D volumes, no panorama projection or real-route claim.
 const iceStudy={cx:(299-origin)*s,cz:(498-origin)*s,rocks:[],volumes:[],radius:58};
 const iceStart=triangles.length/3;
 function iceRidge(i,x,z,length,width,height,angle){
   const ca=Math.cos(angle),sa=Math.sin(angle),n=Math.max(7,Math.ceil(length/.18)),bands=14,rows=[];
   const seed=i+46211,baseWidth=width,th=(u)=>Math.pow(Math.max(0,Math.sin(Math.PI*u)),.55);
   for(let j=0;j<=n;j++){
     let u=j/n,along=(u-.5)*length,curve=(noise(seed*.11+u*5,22.8)-.5)*width*.75,peak=height*th(u)*(.28+.50*noise(seed*.14+u*13,7.1)+.36*noise(seed*.2+u*37,12.3));
     let sideW=baseWidth*(.53+.47*th(u))*(.70+.55*noise(seed+u*13,4.2));let row=[];
     for(let k=0;k<=bands;k++){
       let v=k/bands*2-1,sg=Math.sign(v),dd=Math.abs(v),profile=(1-Math.pow(dd,4.0))*(.85+.15*noise(seed+u*24,sg+9.1));
       // Narrow, nearly upright fractured shoulders; irregular leaning top.
       let roll=(noise(seed+u*10,15.7)-.5)*.64*sideW*profile;
       let lateral=curve+v*sideW+roll;
       let xx=x+along*ca-lateral*sa,zz=z+along*sa+lateral*ca;
       let relief=Math.max(0,profile*peak+(noise(seed+u*53,k*.7+4)-.5)*Math.min(.15,height*.16)*profile);
       let yy=sample(xx,zz)+relief-.055;
       if(j===0||j===n||k===0||k===bands)yy=sample(xx,zz)-.07;
       row.push([xx,yy,zz]);
     }rows.push(row)
   }
   for(let j=0;j<n;j++)for(let k=0;k<bands;k++){
      let a=rows[j][k],b=rows[j+1][k],c=rows[j][k+1],q=rows[j+1][k+1];
      rockFace(a,c,b,shAt(x,z),null,0,3);rockFace(c,q,b,shAt(x,z),null,0,3);
   }
   iceStudy.volumes.push({x,z,length,width,height,angle});
   // Cast and contact shade proxies: several overlapping ellipsoidal sections
   // along each sculpted volume, not measured illumination or hazard mapping.
   for(let j=0;j<Math.ceil(length/Math.max(1,width));j++){
      let a=(j+.5)/Math.ceil(length/Math.max(1,width)),u=(a-.5)*length;iceStudy.rocks.push({x:x+u*ca,z:z+u*sa,radius:width*.78,height:height*th(a)*.77});
   }
 }
 // Dense heterogeneous bands are informed by the Savage CC BY reference;
 // positions and profiles are authored, not source measurements. The small
 // display area near the camera is reserved only for virtual observation.
 for(let i=0;i<520;i++){
   let ang=hash(i+320,16)*Math.PI*2,rad=7+Math.pow(hash(i+111,92),1.15)*48;
   let x=iceStudy.cx+rad*Math.cos(ang),z=iceStudy.cz+rad*Math.sin(ang);
   let length=1.1+Math.pow(hash(i+14,8),2.1)*9.2,width=.35+hash(i+85,16)*2.15;
   let height=Math.min(width*2.2,.30+Math.pow(hash(i+29,18),2.3)*3.8),axis=-.42+1.20*(hash(i+21,91)-.5);
   if(rad-length*.5-width<7)continue;
   if(iceStudy.volumes.some(q=>Math.hypot(q.x-x,q.z-z)<.25*(q.length+length)))continue;
   iceRidge(i,x,z,length,width,height,axis);
 }
 // A few prominent discontinuous blue ice banks, no mapped crevasses.
 [[14,-16,15,3.6,4.1,-.43],[22,-4,19,3.1,4.7,-.65],[-10,-16,11,2.8,3.8,-.1],[7,19,12,2.6,3.9,.20]].forEach((v,i)=>iceRidge(180+i,iceStudy.cx+v[0],iceStudy.cz+v[1],v[2],v[3],v[4],v[5]));
 iceStudy.triangleCount=triangles.length/3-iceStart;

 // Inferred projected nearfield rock shadows and contact shading. The
 // footprint is a tapered projected capsule of the modeled rock, not a
 // measured shadow or operational illumination model. 512-square per patch.
 const shadowN=512,shadowPixels=new Uint8Array(shadowN*shadowN*(patches.length+1)*2).fill(255),shadowStep=2*s/shadowN;
 for(let k=0;k<patches.length+1;k++){
  const p=k===patches.length?iceStudy:patches[k],pRadius=k===patches.length?iceStudy.radius:s,localStep=2*pRadius/shadowN,x0=p.cx-pRadius,z0=p.cz-pRadius;
  for(const rock of p.rocks){
   let light=D.sun_east_up_south||[.76,.69,-.42],dx=-light[0]/light[1]*rock.height,dz=-light[2]/light[1]*rock.height,dd=dx*dx+dz*dz,rad=rock.radius;
   let minx=Math.max(0,Math.floor((Math.min(rock.x,rock.x+dx)-rad-.25-x0)/localStep)),maxx=Math.min(shadowN-1,Math.ceil((Math.max(rock.x,rock.x+dx)+rad+.25-x0)/localStep));
   let minz=Math.max(0,Math.floor((Math.min(rock.z,rock.z+dz)-rad-.25-z0)/localStep)),maxz=Math.min(shadowN-1,Math.ceil((Math.max(rock.z,rock.z+dz)+rad+.25-z0)/localStep));
   for(let j=minz;j<=maxz;j++)for(let i=minx;i<=maxx;i++){
    let xx=x0+(i+.5)*localStep-rock.x,zz=z0+(j+.5)*localStep-rock.z,t=clamp((xx*dx+zz*dz)/Math.max(dd,1e-6),0,1),d=Math.hypot(xx-t*dx,zz-t*dz),rr=rad*(.87-.30*t);
    let cast=1-.87*(1-sm(rr*.60,rr+.16,d)),contact=1-.49*(1-sm(rad*.55,rad+.19,Math.hypot(xx,zz))),id=((k*shadowN+j)*shadowN+i)*2;
    shadowPixels[id]=Math.min(shadowPixels[id],Math.round(cast*255));shadowPixels[id+1]=Math.min(shadowPixels[id+1],Math.round(contact*255));
   }
  }
 }
 const vb=Float32Array.from(vertices),idx=Uint32Array.from(triangles);
 const movementSample=(x,z)=>fine.contains(x,z)?coarseSample(x,z):gf.contains(x,z)?gc(x,z):ifine.contains(x,z)?ic(x,z):sample(x,z);
 return {...base,vb,idx,western,mountain:mt,nuptse,glacier,referenceTargetY:base.sample(...base.oldWorld([137,130])),movementSample,iceStudy,shadowN,shadowPixels,vertexCount:vb.length/8,triangleCount:idx.length/3,terrainVertexCount,terrainTriangleCount,patches,adapters,rockCount,sample,microStep:ds}
}
if(typeof module!=='undefined')module.exports={buildTerrainLOD,buildBaseTerrainLOD};
