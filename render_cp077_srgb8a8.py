#!/usr/bin/env python3
"""Correct only unsupported sRGB RGB-format mipmap path, preserve all math."""
from pathlib import Path
import hashlib
p=Path(__file__).parent
assert hashlib.sha256((p/'cp076-snow-material-template.html').read_bytes()).hexdigest()=='f6a228edd6b3c79f1f37252697c15e18854d20682b0236078307c1b5d4111c48'
s=(p/'render_cp077_gl_diagnostic.py').read_text()
mark="pairs=["
assert mark in s
s=s.replace(mark,"""# Only map18 adds opaque alpha, same decoded RGB source and sRGB conversion.
# Khronos GLES3.2 table 8.10 and section 8.14.3: mipmap requires
# color-renderable and texture-filterable sized format.
s=s.replace("0x8C41,0x2703","0x8C43,0x2703")
s=s.replace("Image.open(root/path).convert('RGB')","Image.open(root/path).convert('RGBA' if unit==18 else 'RGB')")
s=s.replace("0,0x1907,0x1401,P(a.ctypes.data))","0,0x1908 if unit==18 else 0x1907,0x1401,P(a.ctypes.data))")
pairs=[""")
exec(compile(s,'<CP077 RGBA sRGB mechanically compatible diagnostic>', 'exec'),{'__file__':str(p/'render_cp077_gl_diagnostic.py')})
