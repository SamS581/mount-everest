#!/usr/bin/env python3
"""Same candidate, fatal GL error checks without changing shader/math."""
from pathlib import Path
import sys
p=Path(__file__).parent;sys.argv=[sys.argv[0],'candidate']+sys.argv[1:]
s=(p/'render_cp076_snow_material.py').read_text().replace('egl-cp076-','egl-cp077-')
pairs=[
 ("source76=[","qaerr=g('GetError',U,[]); err=qaerr(); print('CP077 preupload GL error',hex(err),flush=True); assert err==0; source76=["),
 ("if unit!=17:mipmap(0x0DE1)","if unit!=17:mipmap(0x0DE1)\n err=qaerr(); print('CP077 map',unit,hex(err),flush=True); assert err==0"),
 ("drawEl(4,idx.size,0x1405,None)","err=getError(); print('CP077 before draw',hex(err),flush=True); assert err==0; drawEl(4,idx.size,0x1405,None); err=getError(); print('CP077 after draw',hex(err),flush=True); assert err==0"),
 ("assert getError()==0","err=getError(); print('CP077 after read',hex(err),flush=True); assert err==0")
]
code=''.join(f'\nassert {a!r} in s; s=s.replace({a!r},{b!r})\n' for a,b in pairs)
mark="s=s[:i]+ins+s[i:]";assert mark in s
s=s.replace(mark,'ins += '+repr(code)+'\n'+mark)
exec(compile(s,'<CP077 diagnostic exact frozen candidate>', 'exec'),{'__file__':str(p/'render_cp076_snow_material.py')})
