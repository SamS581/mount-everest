#!/usr/bin/env /usr/bin/python3
"""Fictional small modeled relief contact; no real access claim."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'prepare_cp045_eye_contact.py').read_text()
s=s.replace("'cp043-glacier-views.json'","'cp045-harmonic-eye-report.json'").replace("geometry('cp043-glacier')","geometry('cp045-harmonic')").replace("geometry('cp045-near')","geometry('cp046-skin')").replace("'cp045-eye-report.json'","'cp046-eye-report.json'").replace('<65','<14')
s=s.replace("Old absolute eye is elevated above changed terrain; corrected actual mesh eye 1.65m","Original CP045 eye and reanchored modeled relief eye differ by centimeters; corrected actual mesh eye 1.65m")
exec(compile(s,'<CP046 exact local model eye contact>', 'exec'),{'__file__':str(p/'prepare_cp045_eye_contact.py')})
