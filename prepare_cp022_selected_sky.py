#!/usr/bin/env python3
"""Bounded display-only chromaticity preserving refinement. No reference fit."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'prepare_cp022_sky.py').read_text()
old="rgb=np.power(energy/(energy+(.26 if 'kloofendal' in name else .19)),.87)"
new="Y=energy@np.array([.2126,.7152,.0722]);rgb=np.power(np.maximum(0,energy/(Y[...,None]+(.26 if 'kloofendal' in name else .19))),.87)"
assert old in s;s=s.replace(old,new).replace('cp022-sky-hdr.json','cp022-sky-selected.json').replace('cp022-sky-acquisition.json','cp022-sky-selected-report.json').replace('CP022-pure-sky-atlas.png','CP022-selected-sky-atlas.png')
exec(compile(s,'<CP022 chroma-preserving source>', 'exec'),{'__file__':str(p/'prepare_cp022_sky.py')})
