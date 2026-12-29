"""Combine old and source candidate west maps losslessly into one atlas pair.
Both parts retain exact bytes; no change to texture-unit budget.
"""
import json,base64,hashlib
from pathlib import Path

def make_atlas(root):
 d=Path(root)/'data';old=json.load(open(d/'west-vista-material.json'));new=json.load(open(d/'west-spectral-material.json'));a={**old}
 for key in ('mask','tint'):
  q,r=old[key],new[key];assert (q['width'],q['height'])==(r['width'],r['height'])==(512,512)
  x,y=base64.b64decode(q['b64']),base64.b64decode(r['b64']);assert hashlib.sha256(x).hexdigest()==q['sha256'] and hashlib.sha256(y).hexdigest()==r['sha256'];z=x+y
  a[key]={'width':512,'height':1024,'sha256':hashlib.sha256(z).hexdigest(),'b64':base64.b64encode(z).decode()}
 # Pack the original broad shadow plus new geographically registered terrain lighting.
 q=old['shadow'];r=json.load(open(d/'west-terrain-light.json'));assert (q['width'],q['height'])==(r['width'],r['height'])==(512,512)
 x,y=base64.b64decode(q['b64']),base64.b64decode(r['b64']);assert hashlib.sha256(x).hexdigest()==q['sha256'] and hashlib.sha256(y).hexdigest()==r['sha256'];z=x+y
 a['shadow']={'width':512,'height':1024,'sha256':hashlib.sha256(z).hexdigest(),'b64':base64.b64encode(z).decode()}
 a['encoding']='Two lossless stacked halves: original selected west map then new spectral source; actual distant-only blend.';return a
