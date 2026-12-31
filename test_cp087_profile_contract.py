#!/usr/bin/env python3
"""Static scenic cell identity/atomic state-contract tests only, not an actual
asset loader, renderer, virtual route or current terrain model."""
import json, math, copy
from pathlib import Path

def geom_bytes(v,t):
    return {"vertex":v*32,"index":t*12,"color":v*4,"total":v*36+t*12}

def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a):
    m=math.sqrt(dot(a,a)); return [x/m for x in a]
def basis(v):
    yaw,pitch=v["yaw"],v["pitch"]
    f=norm([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)])
    r=norm(cross(f,[0,1,0])); u=cross(r,f);return f,r,u

def expected_record(M,p):
    # Expected digest *records*, not newly checked file bytes.
    P=M["profiles"][p]
    return {"id":p,"mesh_hashes":P["mesh_hashes"],"template":P["template"],"wrapper":P["wrapper"],
            "source_inventory":M["common_immutable_source_blob_inventory"],"camera_report":P["camera_report"],
            "generated_context_verified":True,"baseline_native_parity_verified":True}

class ContractModel:
    """Abstract transaction state, NOT production network/GPU loading."""
    def __init__(self,M,active):
        self.M=M;self.active=active;self.generation=0;self.pending=None
    def stage(self,id):
        if id not in self.M["profiles"]:raise ValueError("unknown cell")
        self.generation+=1;self.pending=(self.generation,id);return self.pending
    def activate(self,token,record):
        if token!=self.pending:return False
        if record!=expected_record(self.M,token[1]):
            self.pending=None # active unchanged on failure
            return False
        self.active=token[1];self.pending=None;return True

def verify(M,A,B):
    for key in ("CP079","CP054"):
        P=M["profiles"][key]; assert geom_bytes(*P["geometry_counts"])==P["geometry_bytes"]
    assert sum(P["geometry_bytes"]["total"] for P in M["profiles"].values())==M["measured_historic_pose_discontinuity"]["double_buffer_geometry_bytes"]
    commons=M["common_immutable_source_blob_inventory"];assert len(commons)==M["common_immutable_source_blob_count"]
    assert sum(v["bytes"] for v in commons.values())==M["common_immutable_source_serialized_bytes"]
    assert M["profiles"]["CP079"]["template"]["sha"]!=M["profiles"]["CP054"]["template"]["sha"]
    for v in A+B:
        assert v["vfov"]==50 and v["roll"]==0
        f,r,u=basis(v)
        assert max(abs(dot(q,q)-1) for q in [f,r,u])<1e-12
        assert max(abs(dot(f,r)),abs(dot(f,u)),abs(dot(r,u)))<1e-12
    a,b=A[0],B[0];m=M["measured_historic_pose_discontinuity"]
    h=math.hypot(a["x"]-b["x"],a["z"]-b["z"]);dy=abs(a["eye"]-b["eye"])
    yd=abs(math.degrees(math.atan2(math.sin(a["yaw"]-b["yaw"]),math.cos(a["yaw"]-b["yaw"]))))
    fd=math.degrees(math.acos(max(-1.,min(1.,dot(basis(a)[0],basis(b)[0])))))
    for k,v in [("horizontal_m",h),("vertical_model_m",dy),("yaw_delta_deg",yd),("forward_vector_delta_deg",fd)]:
        assert abs(m[k]-v)<1e-8
    # All following digest-record/attestation scenarios are simulated checks
    # of the contract, not actual confirmations of future asset or render load.
    C=ContractModel(M,"CP079"); reject=0
    for err in ["id","mesh_hashes","template","wrapper","source_inventory","camera_report","generated_context_verified","baseline_native_parity_verified"]:
        T=C.stage("CP054");R=copy.deepcopy(expected_record(M,"CP054"))
        if err.endswith("_verified"):R[err]=False
        else:R.pop(err)
        assert not C.activate(T,R) and C.active=="CP079";reject+=1
    T=C.stage("CP054");R=copy.deepcopy(expected_record(M,"CP054"));R["template"]=M["profiles"]["CP079"]["template"]
    assert not C.activate(T,R) and C.active=="CP079";reject+=1
    T=C.stage("CP054");R=copy.deepcopy(expected_record(M,"CP054"));R["mesh_hashes"]=M["profiles"]["CP079"]["mesh_hashes"]
    assert not C.activate(T,R) and C.active=="CP079";reject+=1
    stale=C.stage("CP054");T=C.stage("CP054")
    assert not C.activate(stale,expected_record(M,"CP054")) and C.active=="CP079";reject+=1
    assert C.activate(T,expected_record(M,"CP054")) and C.active=="CP054"
    T=C.stage("CP079");assert C.activate(T,expected_record(M,"CP079")) and C.active=="CP079"
    return {"static_profile_count":2,"archived_pose_basis_checks":len(A+B),"static_cross_profile_mismatch_rejections":reject,
            "simulated_exact_descriptor_activation_and_return":True,
            "actual_bytes_loaded_or_rendered":False,"new_runtime_verified":False,
            "no_continuous_transition_claim":True,"model_pose_discontinuity":m}

if __name__=="__main__":
 p=Path(__file__).parent
 M=json.loads((p/"data/cp087-cell-profile-manifest.json").read_text())
 A=json.loads((p/"data/cp038-mixed-surface-report.json").read_text())["views"]
 B=json.loads((p/"data/cp054-eye-report.json").read_text())["views"]
 print(json.dumps(verify(M,A,B),indent=2))
