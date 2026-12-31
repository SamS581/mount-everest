#!/usr/bin/env python3
"""Separate material class from the microdetail LOD on exact CP070 shader."""
from pathlib import Path
import json,hashlib
p=Path(__file__).parent
q=json.load(open(p/'data/cp071-material-interface-audit.json'));assert all(x['edge_bare']==x['edge_pixels'] and x['edge4_bare_fraction']==1. for x in q['rows'])
src=p/'cp070-source-material-template.html'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='57e00322893c9ebc91ef7aedb0c8eba8ebe7b2723daa008d3ba6c622f67bb8a6'
s=src.read_text()
changes=[
 ('if(kind<.1&&footprint<.12&&d<100.&&all(greaterThanEqual(cp70,vec2(0.)))','if(kind<.1&&all(greaterThanEqual(cp70,vec2(0.)))'),
 ('float w=support*fade*(1.-smoothstep(.07,.12,footprint))*(1.-smoothstep(80.,100.,d));','float w=support*fade;\n      float micro=w*(1.-smoothstep(.07,.12,footprint))*(1.-smoothstep(80.,100.,d));'),
 ('N=normalize(mix(N,normalScan,w));','N=normalize(mix(N,normalScan,micro));'),
 ('gritAO=mix(gritAO,dot(vec3(ax,ay,az),W),w);','gritAO=mix(gritAO,dot(vec3(ax,ay,az),W),micro);')]
for a,b in changes:
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
out=p/'cp071-material-lod-template.html';out.write_text(s);print(hashlib.sha256(out.read_bytes()).hexdigest(),out.stat().st_size)
