#!/usr/bin/env python3
"""Tiny isolated fixture tests only. No actual assets or renderer invoked."""
import json, tempfile, hashlib
from pathlib import Path
from cp088_native_profile_loader import activate

def sha(b):return hashlib.sha256(b).hexdigest()
def rec(b):return {"bytes":len(b),"sha256":sha(b)}

def main():
 with tempfile.TemporaryDirectory(prefix="everest-cp088-contract-fixture-") as t:
  T=Path(t);root=T/"source";root.mkdir();out=T/"output"
  common=b"fixture common immutable bytes";(root/"common.bin").write_bytes(common)
  M={"common_verified_local_reconstructed_inputs":{"common.bin":rec(common)},"profiles":{}}
  ref={}
  for p,s,a in [("CP079","render_cp079_scree.py",["candidate"]),("CP054","render_cp054_pleiades_near.py",[])]:
   data=(p+" fixture geometry").encode();(root/f"{p}.bin").write_bytes(data)
   ref[p]=(p+" synthetic reference bytes, NOT an image").encode()
   M["profiles"][p]={"inputs":{f"{p}.bin":rec(data)},"triangles":1,
       "native_script":s,"args":a,"max_runtime_s":1,"report":f"{p}-report.json",
       "prior_reference_pngs":{f"{p}-fixture.png":sha(ref[p])}}
  calls=[]
  def fake(mode="ok"):
   def run(p,C,stage):
    calls.append(p)
    assert (stage/"common.bin").read_bytes()==common
    name=next(iter(C["prior_reference_pngs"]))
    if mode=="error":raise RuntimeError("simulated renderer failure")
    (stage/name).write_bytes(ref[p] if mode!="wrong" else b"simulated mismatch")
    if mode!="missing-report":
     (stage/C["report"]).write_text(json.dumps({"triangles":1,"shaderCompilation":"both programs compile and link",
                   "actualRenders":[{"glError":1 if mode=="gl-error" else 0,"width":800,"height":450}]}))
   return run
  r=activate(M,"CP079",root,out,fake());assert r["success"]
  active=out/"active.json";old=active.read_bytes();initial_stage=out/r["stage"]
  initial_hashes={p.name:sha(p.read_bytes()) for p in initial_stage.iterdir() if p.is_file()}
  rejected=0
  source=root/"CP054.bin";original=source.read_bytes();source.write_bytes(b"corrupt fixture")
  n=len(calls);r=activate(M,"CP054",root,out,fake());assert not r["success"] and len(calls)==n and active.read_bytes()==old;rejected+=1
  source.write_bytes(original)
  for failure in ["wrong","missing-report","gl-error","error"]:
   r=activate(M,"CP054",root,out,fake(failure));assert not r["success"] and active.read_bytes()==old;rejected+=1
  r=activate(M,"CP054",root,out,fake());assert r["success"] and json.loads(active.read_text())["profile"]=="CP054"
  r=activate(M,"CP079",root,out,fake());assert r["success"] and json.loads(active.read_text())["profile"]=="CP079"
  assert {p.name:sha(p.read_bytes()) for p in initial_stage.iterdir() if p.is_file()}==initial_hashes
  assert (root/"common.bin").read_bytes()==common and source.read_bytes()==original
  print(json.dumps({"scope":"Toy filesystem fixture only, simulated outputs, no native process","fixture_rejections_keeping_previous_active_exact":rejected,"fixture_initial_activate_switch_return":True,"fixture_prior_stage_files_exact":True,"fixture_source_unchanged":True,"native_render_executed":False}))
if __name__=="__main__":main()
