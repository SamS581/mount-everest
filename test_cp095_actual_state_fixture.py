#!/usr/bin/env python3
"""Separate malformed/missing-input filesystem fixture using a copied active
descriptor. Never mutates actual active root or enters native renderer."""
from pathlib import Path
import sys,json,hashlib,tempfile
from cp088_native_profile_loader import activate
def run(control,active_root,fixture_root):
 active=active_root/"active.json";old=active.read_bytes();h=hashlib.sha256(old).hexdigest()
 assert h=="17a2772bdb2e9de1551bac906dc5ad111d09240b82068310ac4486cb7f449fff"
 a=json.loads(old);assert a["profile"]=="CP054";stage=active_root/a["stage"]
 def current_exact():return active.read_bytes()==old and all(hashlib.sha256((stage/n).read_bytes()).hexdigest()==v for n,v in a["actual_reference_png_sha256"].items())
 assert current_exact()
 M=json.load(open(control/"data/cp088-native-loader-manifest.json"));fixture_root.mkdir(exist_ok=False)
 i=fixture_root/"bad-input";i.mkdir();o=fixture_root/"fixture-active";o.mkdir();(o/"active.json").write_bytes(old)
 calls=[]
 def forbidden(*args):
  calls.append(True);raise AssertionError("native runner forbidden in fixture")
 missing=activate(M,"CP079",i,o,runner=forbidden)
 assert not missing["success"] and (o/"active.json").read_bytes()==old and not calls and current_exact()
 # First expected file of this manifest: same byte count, wrong content.
 n,r=next(iter(M["common_verified_local_reconstructed_inputs"].items()))
 f=i/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b"\0"*r["bytes"])
 bad=activate(M,"CP079",i,o,runner=forbidden)
 assert not bad["success"] and (o/"active.json").read_bytes()==old and not calls and current_exact()
 result={"scope":"Actual filesystem malformed/missing input checks in separate staging fixture with copied descriptor, no real active mutation/render","missing_input_rejected":True,"same_size_wrong_digest_rejected":True,"forbidden_runner_called":False,"actual_cp054_descriptor_sha256":h,"actual_active_descriptor_unchanged":True,"actual_cp054_prior_six_raws_exact":True,"copied_fixture_descriptor_unchanged":True,"fixture_messages":[missing["error"],bad["error"]],"native_executed":False}
 (fixture_root/"fixture-result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":
 run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve())
