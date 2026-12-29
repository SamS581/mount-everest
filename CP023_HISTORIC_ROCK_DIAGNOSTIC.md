# CP023 — historical fine rock stability diagnostic (not selected)

A genuinely 2 m native 1984 photographic DEM (Owen King, CC BY 4.0,
DOI https://doi.org/10.5281/zenodo.7529395, checksum-verified original as in
CP016) remains a far more detailed **dated** surface. The question was whether
a narrowly qualified non-glacier part could support a modern scene visual
detail experiment. To protect the selected modern terrain from silently
replacing contemporary ice with dated geometry, the predeclared eligibility
gate required two independently observed bare spectral classifications,
historical glacier exclusion with 45 m buffer, valid native historic
elevation, and appreciable independent modern source support.

New official bounded sources acquired and checksum preserved: three autumn
and three earlier-season Sentinel-2 SCL/true-color crops (16.87 m local common
grid, actual SCL native 20 m), seven RGI7 historical glacier polygons
(RGI Consortium, CC BY 4.0; https://doi.org/10.5067/F6JMOVY5NAVZ), and two
independent nominal 15 m GEM-15 v1.1 DSM tiles (CC BY 4.0; source catalog
and exact hashes in data/cp023-gem-acquisition.json). **Contains modified
Copernicus Sentinel data 2024. This dataset is produced by Google.**

The expanded GEM crop produced 44,247 finite measurements in the southern
tile and zero in the northern tile, with 43,806 qualifying after plausibility
and source agreement masks, and 36,019 valid geographically overlapping
the 1984 DEM. But **none** of those source data overlaps the conservative
two-date autumn bare non-glacier historic subset. The initial 2024 Oct28/
Nov7 pair had 39 common bare cells across the 69,440-cell crop; only 18
remained outside the historical glacier buffer and supported by the older DEM.
The largest connected region contains 16 cells; only 2 cells have interior
distance >30 m. The entire later Nov17 optical acquisition agrees on all 18
cells; too little spatial and geometric support, and zero independent
GEM points, to justify a modern shape interpretation. Earlier-season training
dates Sep18/Oct13, chosen by independent catalog cloud metadata (Oct8
whole reserved), had **zero** common bare cells. No further date hunt.

Thus the candidate fails before any geometry fitting or rendering. No
historic elevation, glacier detail, or source artifact was transferred into
the modern scene. There is no new visual-quality claim; the archived
source comparison is not an actual render. Previous independently verified
CP022 normal modern experience, CP019 fallback, CP016 dated optional study
and CP021 dated lake native proof are unchanged. This evidence is a negative
result, not a geological bedrock or modern weather/snow/ice survey,
and contains no real access/route or climbing guidance.

See CP023_ROCK_PREFLIGHT.md and data/cp023-rock-stability-report.json.
Exact source crops and metadata accompany validate_cp023_rock.py.
