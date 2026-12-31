#!/usr/bin/env python3
"""Restore exact previous CP079 selected buffer bytes from verified CP038
base and its original compact delta. No model generation, no renderer."""
from pathlib import Path
import argparse,json,hashlib,time,resource,numpy as np,gc,os
def dig(f):
 with f.open("rb") as s:return hashlib.file_digest(s,"sha256").hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--execute-exact-restore",action="store_true");a=ap.parse_args()
 if not a.execute_exact_restore:print("Preparation only; no buffers restored");return
 p=a.root.resolve();t=time.monotonic()
 M=json.load(open(p/"cp079-geometry-delta-manifest.json"))
 for n,q in M["entries"].items():
  f=p/n;assert f.stat().st_size==q["bytes"] and dig(f)==q["sha256"]
 for k,h in M["base"].items():assert dig(p/f"cp038-mixed-{k}.bin")==h
 V=p/"cp038-mixed-vb.bin";F=p/"cp038-mixed-idx.bin";C=p/"cp038-mixed-color.bin"
 out={k:p/f"cp079-scree-{k}.bin" for k in ["vb","idx","color"]};tmp={k:p/f"cp079-scree-{k}.partial" for k in out}
 assert all(not f.exists() for f in list(out.values())+list(tmp.values()))
 iv=np.fromfile(p/"changed-original-vertex-ids.u32",dtype="<u4");rv=np.fromfile(p/"changed-original-vertices.f32",dtype="<u4").reshape(-1,8)
 assert len(iv)==len(rv)==M["changed_old_vertices"] and len(iv)>0 and (np.diff(iv.astype("i8"))>0).all()
 assert int(iv[-1])<M["old_vertices"]
 B=np.memmap(V,dtype="<u4",mode="r").reshape(-1,8);assert len(B)==M["old_vertices"]
 with tmp["vb"].open("xb") as stream:
  for i in range(0,len(B),100000):
   b,c=np.searchsorted(iv,[i,min(i+100000,len(B))]);data=np.array(B[i:i+100000],copy=True);data[iv[b:c]-i]=rv[b:c];stream.write(data.tobytes())
  stream.write((p/"appended-vertices.f32").read_bytes())
 del B;gc.collect()
 I=np.memmap(F,dtype="<u4",mode="r").reshape(-1,3)
 rm=np.load(p/"cp079-old-affected-faces.npy",allow_pickle=False);assert np.issubdtype(rm.dtype,np.integer) and (np.diff(rm)>0).all() and int(rm[0])>=0 and int(rm[-1])<len(I)
 keep=np.ones(len(I),bool);keep[rm]=False;assert len(I)==M["old_triangles"]
 with tmp["idx"].open("xb") as stream:
  for i in range(0,len(I),100000):stream.write(I[i:i+100000][keep[i:i+100000]].tobytes())
  stream.write((p/"appended-local-triangles.u32").read_bytes())
 del I,keep;gc.collect()
 with tmp["color"].open("xb") as stream,C.open("rb") as src:
  for b in iter(lambda:src.read(1<<20),b""):stream.write(b)
  stream.write(bytes(M["append_color_zero_rows"]*4))
 sizes={"vb":M["new_vertices"]*32,"idx":M["new_triangles"]*12,"color":M["new_vertices"]*4}
 for k,h in M["candidate"].items():assert tmp[k].stat().st_size==sizes[k] and dig(tmp[k])==h
 for k,f in tmp.items():os.replace(f,out[k])
 report={"exact_cp079_sha256":M["candidate"],"payload_sizes":sizes,"elapsed_s":time.monotonic()-t,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"model_build_executed":False,"native_executed":False}
 (p/"cp095-cp079-return-restore-report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report))
if __name__=="__main__":main()
