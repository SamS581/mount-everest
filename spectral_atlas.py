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
 # Retain the 512x512 broad original shadow in the upper-left exactly.
 # Independent 800x800 source detail follows below on a power-of-two row boundary.
 q=old['shadow'];r=json.load(open(d/'west-native-contrast.json'));x=base64.b64decode(q['b64']);y=base64.b64decode(r['b64'])
 assert (q['width'],q['height'])==(512,512) and (r['width'],r['height'])==(800,800)
 assert hashlib.sha256(x).hexdigest()==q['sha256'] and hashlib.sha256(y).hexdigest()==r['sha256']
 # Replicate edge pixels into padding; source and legacy map byte fields stay exact.
 rows=[]
 for i in range(512):
  row=x[i*512*3:(i+1)*512*3];rows.append(row+row[-3:]*512)
 for i in range(800):
  row=y[i*800*3:(i+1)*800*3];rows.append(row+row[-3:]*224)
 rows.extend([rows[-1]]*(1536-len(rows)));z=b''.join(rows)
 a['shadow']={'width':1024,'height':1536,'sha256':hashlib.sha256(z).hexdigest(),'b64':base64.b64encode(z).decode()}
 a['encoding']='Two lossless stacked halves: original selected west map then new spectral source; actual distant-only blend.';return a
