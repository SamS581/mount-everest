#!/usr/bin/env python3
"""Exact CP054 reconstruction shortcut: substitute only archived final valid
mask evaluation, compare all original geometry bytes; no approximation.
This requires separate authorized CPU slot and isolated staging root."""
import argparse, hashlib, json
from pathlib import Path
PUBLISHED_BUILDER_BLOB="b564917e1ac4b0d2af043467209701d3b55edc8b"
PUBLISHED_BASE_BLOB="7024524791284f71ca2d235925b2b57990b77d9a"
EXPECTED_MASK_SHA="fa24e16b96a51de001b383a7282a5e33bb9afbaea776fd19837ce1000e1f6142"
EXPECTED_SOURCE_SHA="6e43da908e06fcd158809c9651f81958a6fdbde98d91981d437b635bc3817beb"
EXPECTED_REPORT_BLOB="5f1180877d4e9a86b189740041f256cc5aafc2c0"
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(f"blob {len(data)}".encode()+bytes([0])+data).hexdigest()

def transform(original):
    assert blob(original.encode())==PUBLISHED_BUILDER_BLOB
    beg="H=np.load(d/'cp054-expanded-preflight-8m.npz');"
    end="height=np.where(valid,src,0.);dist=distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]*4"
    a=original.index(beg);b=original.index(end,a)
    assert original.count(beg)==1 and original[a:b].endswith("valid=valid0&(hmask>.99999)&(residual<18.)&inScene\n")
    repl="""valid0=np.isfinite(src)&(src>4000)&(src<9000)
Xoff,Yoff=q['fitted_horizontal_source_sampling_shift_m']
E,N=np.meshgrid(gt[0]+(np.arange(src.shape[1])+.5)*4,gt[3]-(np.arange(src.shape[0])+.5)*4)
scene=json.load(open(d/'cp054-visible-crop-audit.json'))['selected']['bounds'];Ee=E-Xoff;Nn=N-Yoff
inScene=(Ee>scene[0])&(Ee<scene[2])&(Nn>scene[1])&(Nn<scene[3])
# Replay only the original computed mask, no new support/height inference.
from PIL import Image
maskfile=d/'cp054-qualified-native-mask.png'
assert sha(maskfile)=='fa24e16b96a51de001b383a7282a5e33bb9afbaea776fd19837ce1000e1f6142'
valid=np.asarray(Image.open(maskfile)).astype(bool)
assert valid.shape==src.shape==(701,751) and int(valid.sum())==230392
assert not (valid&~valid0).any() and not (valid&~inScene).any()
"""
    result=original[:a]+repl+original[b:]
    # Outer script syntax check only; nested original builder remains exact.
    compile(result,"<CP054 exact mask replay wrapper>","exec")
    return result, original[a:b]

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True)
    ap.add_argument("--execute-cpu",action="store_true")
    args=ap.parse_args();p=args.root.resolve();d=p/"data"
    original=p/"build_cp054_pleiades_near.py";base=p/"build_cp032_native_terrain.py"
    b=original.read_bytes();assert blob(b)==PUBLISHED_BUILDER_BLOB
    assert blob(base.read_bytes())==PUBLISHED_BASE_BLOB
    source=d/"cp054-pleiades-2017-control-crop.tif";mask=d/"cp054-qualified-native-mask.png"
    assert sha(source.read_bytes())==EXPECTED_SOURCE_SHA and sha(mask.read_bytes())==EXPECTED_MASK_SHA
    rep=d/"cp054-mesh-report.json";expected_raw=rep.read_bytes();assert blob(expected_raw)==EXPECTED_REPORT_BLOB
    expected=json.loads(expected_raw)
    code,removed=transform(b.decode())
    print(json.dumps({"transformation_only_original_mask_calculation":True,"removed_source_segment_sha256":sha(removed.encode()),"frozen_original_mask_sha256":EXPECTED_MASK_SHA,"transformed_outer_source_sha256":sha(code.encode()),"execute_cpu":args.execute_cpu}))
    if not args.execute_cpu:return
    # Enforce separate isolated known project stage; no overwrite of old geometry.
    assert (p/".cp088-isolated-build-stage").is_file()
    for k in ["vb","idx","color"]:
        assert not (p/f"cp054-pleiades-near-{k}.bin").exists()
    exec(compile(code,"<CP054 exact original-mask replay>","exec"),{"__file__":str(original)})
    actual=json.loads(rep.read_text())
    for k,h in expected["mesh_hashes"].items():
        f=p/f"cp054-pleiades-near-{k}.bin"
        with f.open("rb") as stream:actual_sha=hashlib.file_digest(stream,"sha256").hexdigest()
        assert actual_sha==h==actual["mesh_hashes"][k],(k,actual_sha,h)
    assert actual["vertices"]==expected["vertices"] and actual["triangles"]==expected["triangles"]
    print("CP054 FINAL TRIPLE EXACT; no render executed")
if __name__=="__main__":main()
