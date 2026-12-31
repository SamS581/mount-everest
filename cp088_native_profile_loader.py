#!/usr/bin/env python3
"""Isolated exact native framebuffer profile activation proof.
Not an interactive viewer, real-time streaming, or real-world route.
No native work without explicit external resource authorization."""
import argparse, fcntl, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ALLOWED={"CP079":("render_cp079_scree.py",["candidate"]),
         "CP054":("render_cp054_pleiades_near.py",[])}

def file_digest(path, record):
    assert path.is_file() and not path.is_symlink()
    size=path.stat().st_size
    assert size==record["bytes"],f"wrong size: {path.name}"
    algo="sha256" if "sha256" in record else "sha1"
    h=hashlib.new(algo)
    if algo=="sha1":h.update(f"blob {size}".encode()+bytes([0]))
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1<<20),b""):h.update(block)
    assert h.hexdigest()==record.get("sha256",record.get("git_blob")),f"wrong digest: {path.name}"

def relative(root, name):
    p=Path(name)
    assert not p.is_absolute() and ".." not in p.parts and p.parts
    path=root/p
    assert not path.is_symlink() and path.resolve().is_relative_to(root.resolve())
    return path

def native_run(profile, config, stage):
    script,args=ALLOWED[profile]
    assert config["native_script"]==script and config["args"]==args
    env=dict(os.environ);env.update(LIBGL_ALWAYS_SOFTWARE="1",EGL_PLATFORM="surfaceless",LP_NUM_THREADS="2",
                                    OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1")
    with (stage/"native.log").open("wb") as log:
        result=subprocess.run([sys.executable,script,*args],cwd=stage,env=env,
                              stdout=log,stderr=subprocess.STDOUT,timeout=config["max_runtime_s"],check=False)
    assert result.returncode==0,f"native process exit {result.returncode}"

def inspect_actual(config, stage):
    out={}
    for name,expect in config["prior_reference_pngs"].items():
        p=relative(stage,name);assert p.is_file()
        with p.open("rb") as f:h=hashlib.file_digest(f,"sha256").hexdigest()
        assert h==expect,f"actual native reference mismatch: {name}"
        out[name]=h
    report=json.loads(relative(stage,config["report"]).read_text())
    actual=report["actualRenders"]
    assert report["triangles"]==config["triangles"] and len(actual)==len(out)
    assert report["shaderCompilation"]=="both programs compile and link"
    assert all(x["glError"]==0 and x["width"]==800 and x["height"]==450 for x in actual)
    return out

def activate(manifest, profile, root, output, runner=native_run):
    """Copy verified exact assets into isolated stage; stage outputs only.
    Existing active descriptor and prior native proof files untouched on failure.
    Runner injection is for tests only, never a CLI option."""
    assert profile in ALLOWED and profile in manifest["profiles"]
    root=root.resolve();output=output.resolve();assert output!=root
    output.mkdir(parents=True,exist_ok=True)
    config=manifest["profiles"][profile];script,args=ALLOWED[profile]
    assert config["native_script"]==script and config["args"]==args
    records=dict(manifest["common_verified_local_reconstructed_inputs"])
    assert not (records.keys()&config["inputs"].keys());records.update(config["inputs"])
    active=output/"active.json";assert not active.is_symlink()
    with (output/"activation.lock").open("a+b") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        previous=active.read_bytes() if active.exists() else None
        stage=Path(tempfile.mkdtemp(prefix=profile+"-",dir=output))
        try:
            # Copies, not mutable hardlinks: renderer cannot overwrite source/old stage.
            for name,rec in records.items():
                source=relative(root,name);file_digest(source,rec)
                dest=relative(stage,name);dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source,dest);file_digest(dest,rec)
            assert not any(relative(stage,n).exists() for n in config["prior_reference_pngs"])
            assert not relative(stage,config["report"]).exists()
            runner(profile,config,stage)
            hashes=inspect_actual(config,stage)
            descriptor={"profile":profile,"stage":stage.name,"actual_reference_png_sha256":hashes,
                        "scope":"Native reference parity activation only, not interactive runtime."}
            tmp=stage/"new-active.json"
            with tmp.open("w") as f:
                json.dump(descriptor,f,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
            os.replace(tmp,active)
            # Lock held for whole transition; no other worker can publish midway.
            return {"success":True,"profile":profile,"stage":stage.name,"verified_frames":len(hashes)}
        except Exception as e:
            now=active.read_bytes() if active.exists() else None
            assert now==previous,"failed preparation modified prior active descriptor"
            (stage/"failure.txt").write_text(type(e).__name__+": "+str(e)+"\n")
            return {"success":False,"profile":profile,"stage":stage.name,
                    "prior_active_descriptor_exact":True,"error":str(e)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--profile",choices=sorted(ALLOWED),required=True)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--output-root",type=Path,required=True)
    p.add_argument("--execute-native",action="store_true")
    a=p.parse_args();manifest=json.loads((Path(__file__).parent/"data/cp088-native-loader-manifest.json").read_text())
    if not a.execute_native:
        print("Preparation only; no assets copied, no state changed and no native render.")
        return
    r=activate(manifest,a.profile,a.root,a.output_root);print(json.dumps(r,indent=2))
    if not r["success"]:raise SystemExit(1)
if __name__=="__main__":main()
