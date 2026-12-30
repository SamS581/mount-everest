#!/usr/bin/env python3
"""Actual matched and deterministic highest-model peak panoramas, exact CP038 materials."""
from pathlib import Path
import sys
p=Path(__file__).parent
s=(p/'render_cp038_mixed_candidate.py').read_text().replace('egl-cp038-candidate','egl-cp040-peak-native').replace('egl-cp038-siblings','egl-cp040-native-siblings').replace('egl-cp038-snow-siblings','egl-cp040-native-snow-siblings').replace('cp038-mixed-vb.bin','cp040-peak-native-vb.bin').replace('cp038-mixed-idx.bin','cp040-peak-native-idx.bin').replace('cp038-mixed-color.bin','cp040-peak-native-color.bin').replace('data/cp038-mixed-surface-report.json','data/cp040-peak-native-views.json')
if '--mixed-siblings' in sys.argv:
 s=s.replace('egl-cp040-peak-native','egl-cp040-native-mixed-siblings').replace('data/cp040-peak-native-views.json','data/cp038-mixed-surface-report.json')
if '--highest' in sys.argv:
 s=s.replace('egl-cp040-peak-native','egl-cp040-highest-native').replace("read_text())['views']","read_text())['highest_views']")
exec(compile(s,'<CP040 actual matched native peak study>', 'exec'),{'__file__':str(p/'render_cp038_mixed_candidate.py')})
