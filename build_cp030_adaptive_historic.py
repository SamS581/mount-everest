#!/usr/bin/env python3
"""Adaptive mesh on dated historic source, virtual scenic only."""
import base64,hashlib,json,math,gzip
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates,distance_transform_edt
from osgeo import gdal,osr
p=Path(__file__).parent;d=p/'data';gdal.UseExceptions()
def read(n):return json.loads((d/(n+'.json')).read_text())
lod=read('lod-report');step=lod['step_m'];origin=lod['origin_px']
a=read('historic-terrain-study');R0,R1,C0,C1=[a[x] for x in ('R0','R1','C0','C1')];H,W=a['height'],a['width'];sub=8
raw=base64.b64decode(a['b64']);assert hashlib.sha256(raw).hexdigest()==a['sha256'];oldY=np.frombuffer(raw,'<i2').reshape(H,W).astype(np.float32)*a['height_scale_m']+a['height_offset_m']
v=np.fromfile(p/'cp016-fine-vb.bin','<f4').reshape(-1,8);f=np.fromfile(p/'cp016-fine-idx.bin','<u4').reshape(-1,3);oldn=H*W;nface=(H-1)*(W-1)*2
assert np.array_equal(v[:oldn,1].reshape(H,W)+5000,oldY)
report=read('historic-terrain-study-report');offset=report['alignment_offset_m'];rawpath=p/'cp016-historical-dem-v2.tif';assert hashlib.sha256(rawpath.read_bytes()).hexdigest()==report['source_sha256']
src=gdal.Open(str(rawpath));z=src.ReadAsArray();valid=np.isfinite(z)&(z>5000)&(z<9000);mask=z.copy();mask[~valid]=-999
mem=gdal.GetDriverByName('MEM').Create('',src.RasterXSize,src.RasterYSize,1,gdal.GDT_Float32);mem.SetProjection(src.GetProjection());mem.SetGeoTransform(src.GetGeoTransform());mem.GetRasterBand(1).SetNoDataValue(-999);mem.GetRasterBand(1).WriteArray(mask)
bounds=read('satellite-acquisition')['grid']['bounds'];merc=(bounds[2]-bounds[0])/1024;ssub=16;half=.5/ssub
box=(bounds[0]+(C0+.5-half)*merc,bounds[3]-(R1+.5+half)*merc,bounds[0]+(C1+.5+half)*merc,bounds[3]-(R0+.5-half)*merc)
warp=gdal.Warp('',mem,format='MEM',dstSRS='EPSG:3857',outputBounds=box,width=2*W-1,height=2*H-1,resampleAlg='bilinear',srcNodata=-999,dstNodata=-999)
hist=warp.ReadAsArray().astype(np.float32);known=np.isfinite(hist)&(hist>5000)&(hist<9000);fade=distance_transform_edt(known)*(step/ssub);full=fade>=200
# exact old triangular 4.218m surface at half-grid points
def double(grid):
 q=np.empty((2*grid.shape[0]-1,2*grid.shape[1]-1),np.float32);q[::2,::2]=grid;q[::2,1::2]=(grid[:,:-1]+grid[:,1:])*.5;q[1::2,::2]=(grid[:-1]+grid[1:])*.5;q[1::2,1::2]=(grid[:-1,1:]+grid[1:,:-1])*.5;return q
base=double(oldY);adj=np.where(known,hist-offset,base);fine=np.round(adj*8)/8
res=fine-base;res[::2,::2]=0
# Exclude stereo artifacts via predeclared broad high-residual screen
# and retain full interior source support only. Fixed tiled budget.
cr,ccam=a['camera_grid'];tiles=[];tile=16
for j in range(0,H-1,tile):
 for i in range(0,W-1,tile):
  je=min(H-1,j+tile);ie=min(W-1,i+tile)
  if je-j<tile or ie-i<tile:continue
  sl=np.s_[2*j:2*je+1,2*i:2*ie+1]
  if not full[sl].all():continue
  # Keep one entire tile ring around old virtual camera unrefined:
  # exact same geometric eye support and no posed shape hunting.
  rr=R0+(j+je)/2/sub;cc=C0+(i+ie)/2/sub
  if abs(rr-cr)<3.0 and abs(cc-ccam)<3.0:continue
  v0=np.abs(res[sl]);omit=np.ones(v0.shape,bool);omit[::2,::2]=False;v0=v0[omit]
  if np.mean(v0>8.)>.025:continue
  dist=step*math.hypot(rr-cr,cc-ccam)
  score=float(np.quantile(v0,.80))*(1.+1200/(600+dist))
  tiles.append((score,j,i,je,ie,float(np.quantile(v0,.80)),dist))
tiles.sort(reverse=True);refine=np.zeros((H-1,W-1),bool);budget=int(.20*refine.size);chosen=[]
for score,j,i,je,ie,r80,dist in tiles:
 if (len(chosen)+1)*tile*tile>budget:break
 refine[j:je,i:ie]=True;chosen.append((j,i,je,ie,r80,dist,score))
assert chosen
# Every midpoint on a refined edge is shared by its adjacent original cell.
hm=np.zeros((H,W-1),bool);hm[:-1]|=refine;hm[1:]|=refine
vm=np.zeros((H-1,W),bool);vm[:,:-1]|=refine;vm[:,1:]|=refine
transition=(~refine)&(hm[:-1]|hm[1:]|vm[:,:-1]|vm[:,1:])
center=refine|transition;mark=np.zeros(base.shape,bool);mark[::2,1::2]=hm;mark[1::2,::2]=vm;mark[1::2,1::2]=center
sourceMark=mark.copy();sourceMark[1::2,1::2]=refine
assert full[sourceMark].all()
reject=sourceMark&(abs(res)>8.);accepted=sourceMark&~reject
Y=base.copy();Y[accepted]=fine[accepted]
# Retain old existing source vertices exactly; at coarse transition centers
# use the prior triangular interpolation. Clipped invalid source values
# never contribute to fine vertices.
assert np.array_equal(Y[::2,::2],oldY)
id=np.full(base.shape,-1,np.int32);id[::2,::2]=np.arange(oldn,dtype=np.int32).reshape(H,W)
jj,ii=np.where(mark);id[jj,ii]=np.arange(len(v),len(v)+len(jj),dtype=np.int32)
dy,dx=np.gradient(Y,step/16);L=np.sqrt(1+dx*dx+dy*dy);N=np.stack([-dx/L,1/L,-dy/L],-1)
# Original direct broad shade source untouched except interpolated values;
# source geometry normals only updated near actual refined locations.
shade=double(v[:oldn,6].reshape(H,W));newv=np.stack([(C0+ii/16-origin)*step,Y[jj,ii]-5000,(R0+jj/16-origin)*step,N[jj,ii,0],N[jj,ii,1],N[jj,ii,2],shade[jj,ii],np.zeros(len(jj))],-1).astype('<f4')
v2=v.copy();affected=np.zeros((H,W),bool);affected[:-1,:-1]|=refine;affected[1:,:-1]|=refine;affected[:-1,1:]|=refine;affected[1:,1:]|=refine
baseidx=np.flatnonzero(affected.ravel());v2[baseidx,3:6]=N[::2,::2].reshape(-1,3)[baseidx]
assert np.array_equal(v2[:,:3],v[:,:3]) and np.array_equal(v2[:,6:],v[:,6:])
keep=~(refine|transition).ravel();kept=np.repeat(keep,2)
# Refined cells: exactly four subcells and eight upward triangles.
j,i=np.where(refine);newf=[]
for dr in (0,1):
 for dc in (0,1):
  a0=id[2*j+dr,2*i+dc];b=id[2*j+dr,2*i+dc+1];c=id[2*j+dr+1,2*i+dc];e=id[2*j+dr+1,2*i+dc+1];newf.append(np.stack([a0,c,b,b,c,e],-1).reshape(-1,3))
tr=[];j,i=np.where(transition)
for y,x in zip(j,i):
 y*=2;x*=2
 poly=[int(id[y,x])]
 for yy,xx in [(y+1,x),(y+2,x),(y+2,x+1),(y+2,x+2),(y+1,x+2),(y,x+2),(y,x+1)]:
  k=int(id[yy,xx])
  if k>=0:poly.append(k)
 cen=int(id[y+1,x+1]);assert cen>=0
 tr.extend((cen,poly[k],poly[(k+1)%len(poly)]) for k in range(len(poly)))
if tr:newf.append(np.asarray(tr,dtype=np.int32))
nf=np.concatenate(newf).astype('<u4');assert nf.min()>=0
allv=np.vstack([v2,newv]);allf=np.vstack([f[:nface][kept],nf,f[nface:]]).astype('<u4')
assert allf.max()<len(allv) and np.array_equal(allf[-len(f[nface:]):],f[nface:])
# All boundary edges of removed faces vs replacement must match exactly.
# Internal edges paired twice, outer historic seam faces byte-identical.
def boundary(F):
 ed=np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1);u,c=np.unique(ed,axis=0,return_counts=True);assert c.max()<=2;return u[c==1]
oldbound=boundary(f[:nface][~kept]);newbound=boundary(nf);assert np.array_equal(oldbound,newbound)
t=allv[nf,:3];area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1]/2
oldarea=(~keep).sum()*(step/sub)**2;assert area.min()>0 and abs(area.astype(float).sum()-oldarea)/oldarea<1e-5
# Frozen random actual source locations, same-source reconstruction only.
# Evaluate actual triangle interpolation (no bilinear), interior refined
# and truly unmodified coarse cells (omit transition fans).
rng=np.random.default_rng(30030);n=80000;u=rng.uniform(0,src.RasterXSize-1,n);vv=rng.uniform(0,src.RasterYSize-1,n)
ss=osr.SpatialReference();ss.ImportFromWkt(src.GetProjection());tt=osr.SpatialReference();tt.ImportFromEPSG(3857);ss.SetAxisMappingStrategy(0);tt.SetAxisMappingStrategy(0);trans=osr.CoordinateTransformation(ss,tt);gt=src.GetGeoTransform();P=np.array(trans.TransformPoints(list(zip(gt[0]+gt[1]*(u+.5),gt[3]+gt[5]*(vv+.5)))))[:,:2]
cols=(P[:,0]-bounds[0])/merc-.5;rows=(bounds[3]-P[:,1])/merc-.5;gx=(cols-C0)*sub;gy=(rows-R0)*sub;ii=np.floor(gx).astype(int);jj=np.floor(gy).astype(int);inside=(ii>=0)&(ii<W-1)&(jj>=0)&(jj<H-1)
ii=np.clip(ii,0,W-2);jj=np.clip(jj,0,H-2);ui=np.floor(u+.5).astype(int);vi=np.floor(vv+.5).astype(int);truth=z[vi,ui]-offset
sel=inside&valid[vi,ui]&(map_coordinates(full.astype(np.float32),[gy*2,gx*2],order=1,mode='nearest')>.999)&~transition[jj,ii]
def tri_interp(A,x,y):
 i=np.clip(np.floor(x).astype(int),0,A.shape[1]-2);j=np.clip(np.floor(y).astype(int),0,A.shape[0]-2);f=x-i;g=y-j
 return np.where(f+g<=1,A[j,i]+(A[j,i+1]-A[j,i])*f+(A[j+1,i]-A[j,i])*g,A[j+1,i+1]+(A[j+1,i]-A[j+1,i+1])*(1-f)+(A[j,i+1]-A[j+1,i+1])*(1-g))
oldpred=tri_interp(oldY,gx,gy);newpred=np.where(refine[jj,ii],tri_interp(Y,gx*2,gy*2),oldpred)
def metric(m):
 return {'count':int(m.sum()),'old_MAE_m':float(abs(oldpred[m]-truth[m]).mean()),'adaptive_MAE_m':float(abs(newpred[m]-truth[m]).mean()),'old_p95_m':float(np.quantile(abs(oldpred[m]-truth[m]),.95)),'adaptive_p95_m':float(np.quantile(abs(newpred[m]-truth[m]),.95))}
cam=json.loads((p/'cp016-fine-camera.json').read_text())
for view in cam['historic']:
 x=view['x']/step+origin;y=view['z']/step+origin;j=int((y-R0)*sub);i=int((x-C0)*sub);assert keep.reshape(H-1,W-1)[j,i]
 assert abs(float(tri_interp(oldY,np.array((x-C0)*sub),np.array((y-R0)*sub)))-5000+1.65-view['eye'])<.01
allv.tofile(p/'cp030-adaptive-vb.bin');allf.tofile(p/'cp030-adaptive-idx.bin');(p/'cp030-adaptive-camera.json').write_text(json.dumps(cam))
# Compact selected tile/source support mask plus checksum, no large raw
# source duplicate in repo, reproducible from exact previous TIFF.
np.savez_compressed(p/'cp030-refine-selection.npz',refine=refine,transition=transition)
rep={'source_sha256':report['source_sha256'],'source_date':1984,'source_native_spacing_m':report['source_spacing_m'],'adaptive_mesh_step_m':step/16,'tile_cells':tile,'tile_candidates':len(tiles),'selected_tiles':len(chosen),'selected_cells':int(refine.sum()),'selected_cell_fraction':float(refine.mean()),'transition_cells':int(transition.sum()),'old_vertices':len(v),'adaptive_vertices':len(allv),'old_triangles':len(f),'adaptive_triangles':len(allf),'replaced_region_exact_boundary_edges':len(newbound),'outer_faces_exact':True,'old_anchor_positions_exact':True,'camera_views_exact':True,'positive_projected_area_m2':float(area.astype(float).sum()),'source_error_refined':metric(sel&refine[jj,ii]),'source_error_all_comparable':metric(sel),'excluded_source_outlier_vertices':int(reject.sum()),'accepted_fine_source_vertices':int(accepted.sum()),'outlier_reject_rule_m':8.,'max_refined_source_delta_m':float(abs(res[accepted]).max()),'max_excluded_source_delta_m':float(abs(res[reject]).max()) if reject.any() else 0.,'selection_tiles':[list(x) for x in chosen],'geometry_sha256':hashlib.sha256(allv.tobytes()+allf.tobytes()).hexdigest(),'qualification':'Same historic source sampling consistency, not independent absolute survey, true contemporary surface, or safe access. 1984 photogrammetry contains stereo artifacts. Exact old empirical offset/fade retained.'}
(d/'cp030-adaptive-report.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='selection_tiles'},indent=2))
