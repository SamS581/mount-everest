#!/usr/bin/env /usr/bin/python3
from pathlib import Path
p=Path(__file__).parent;s=(p/'prepare_cp045_eye_contact.py').read_text().replace("geometry('cp045-near')","geometry('cp045-harmonic')").replace("'cp045-eye-report.json'","'cp045-harmonic-eye-report.json'")
exec(compile(s,'<CP045 inferred gap exact eye contact>', 'exec'),{'__file__':str(p/'prepare_cp045_eye_contact.py')})
