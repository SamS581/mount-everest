#!/usr/bin/env python3
"""Selected normal daytime HDR source; preserve original west vista."""
from pathlib import Path
p=Path(__file__).parent;s=(p/'build_cp022_selected_template.py').read_text().replace('cp022-sky-selected.json','cp022-sky-hdr.json').replace('cp022-selected-template.html','cp022-day-template.html')
exec(compile(s,'<CP022 day template>', 'exec'),{'__file__':str(p/'build_cp022_selected_template.py')})
