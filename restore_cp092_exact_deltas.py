#!/usr/bin/env python3
"""Exact lossless CP047 and CP054 buffer recovery, no model construction.
Run only in a separately authorized bounded CPU restore slot."""
from pathlib import Path
import argparse, hashlib, json, zipfile, numpy as np, time, resource, gc, os
ARCHIVES=[("CP047-delta.zip","afd894911c2cbc48b9f1c810d19369d0f1237c5acea91807317c4fbad9a4cee6","cp045-harmonic","cp047-turned"),("CP054-delta.zip","5c53ccc63927c30d90f988890a8067f015cfb8abfe98450dc7ab28ce9413e339","cp047-turned","cp054-pleiades-near")]
def dig(path):
 with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def restore(p, archive, archive_hash, base, target):
 q=p/archive;assert dig(q)==archive_hash;t=time.monotonic()
 with zipfile.ZipFile(q) as z:
  M=json.loads(z.read("manifest.json"))
  for k,h in M["base_sha256"].items():assert dig(p/f"{base}-{k}.bin")==h
  parts={n:z.read(n) for n in M["members"]};assert all(len(parts[n])==v["bytes"] and hashlib.sha256(parts[n]).hexdigest()==v["sha256"] for n,v in M["members"].items())
  assert set(parts)=={"vertex-ids.u32","vertex-replacement.u32","vertex-appended.u32","face-keep.packbits","face-appended.u32","color-appended.u8"}
  ids=np.frombuffer(parts["vertex-ids.u32"],dtype="<u4")
  repl=np.frombuffer(parts["vertex-replacement.u32"],dtype="<u4").reshape(-1,8)
  assert len(ids)==len(repl)==M["changed_original_vertices"] and (np.diff(ids.astype("i8"))>0).all()
  assert len(ids)==0 or int(ids[-1])<M["base_vertices"]
  partial={k:p/f"{target}-{k}.partial" for k in ["vb","idx","color"]}
  for k,f in partial.items():assert not f.exists() and not (p/f"{target}-{k}.bin").exists()
  V=np.memmap(p/f"{base}-vb.bin",dtype="<u4",mode="r").reshape(-1,8);assert len(V)==M["base_vertices"]
  with partial["vb"].open("xb") as stream:
   for i in range(0,len(V),100000):
    a,b=np.searchsorted(ids,[i,min(i+100000,len(V))]);chunk=np.array(V[i:i+100000],copy=True);chunk[ids[a:b]-i]=repl[a:b];stream.write(chunk.tobytes())
   stream.write(parts["vertex-appended.u32"])
  del V;gc.collect()
  F=np.memmap(p/f"{base}-idx.bin",dtype="<u4",mode="r").reshape(-1,3);assert len(F)==M["base_triangles"]
  keep=np.unpackbits(np.frombuffer(parts["face-keep.packbits"],dtype="u1"),bitorder="little")[:len(F)].astype(bool)
  assert int(keep.sum())==M["retained_original_triangles"]
  with partial["idx"].open("xb") as stream:
   for i in range(0,len(F),100000):stream.write(F[i:i+100000][keep[i:i+100000]].tobytes())
   stream.write(parts["face-appended.u32"])
  del F,keep;gc.collect()
  with partial["color"].open("xb") as stream,(p/f"{base}-color.bin").open("rb") as src:
   for b in iter(lambda:src.read(1<<20),b""):stream.write(b)
   stream.write(parts["color-appended.u8"])
  # Verify all three complete files before any target publication.
  for k,v in M["target"].items():assert partial[k].stat().st_size==v["bytes"] and dig(partial[k])==v["sha256"]
  for k in partial:os.replace(partial[k],p/f"{target}-{k}.bin")
  report={"target":target,"target_exact_original_sha256":M["target"],"elapsed_s":time.monotonic()-t,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"model_build_executed":False}
  (p/f"{target}-delta-restore-report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report),flush=True);return report
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--execute-exact-restore",action="store_true");a=ap.parse_args()
 if not a.execute_exact_restore:print("Preparation only; no buffers restored");return
 p=a.root.resolve();assert (p/"cp064-restart-manifest.json").is_file()
 for entry in ARCHIVES:restore(p,*entry)
if __name__=="__main__":main()
