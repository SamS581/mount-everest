# CP021 — dated lake visual study (optional, not the interactive default)

The preceding landscape treated a recognizable turquoise lake as dry greenish
terrain. Two late-2024 Copernicus Sentinel-2 acquisitions independently support
its footprint: 824 cells each; 808 common cells, 96.19% training agreement IoU.
The entire later 17 November acquisition was reserved for evaluation, giving
97.52% recall of common cells and 90.37% IoU. These are optical classification
comparisons, not photographic-render errors. The source grid is about 10.12 m
locally; SCL is native 20 m. Thresholds use raw DN (including offset-corrected
negative NIR), a conservative class and visual color condition; not bathymetry.
Source and license/hash ledger: data/cp017-native-acquisition.json and
data/cp021-pond-footprint.json. **Contains modified Copernicus Sentinel data 2024.**

The coarse native terrain is inconsistent with a flat water surface by many
meters. An explicitly modeled limited visual basin uses the median estimated
coarse shoreline height (5309.8 m, shoreline range 5296.3–5321.1 m on this
particular DEM). These are coarse source associations, not surveyed lake
elevation or water depth. The modeled bed is limited, not scientific or current.
The replacement preserves the exact original 84 perimeter edges, native
elevations on the boundary, and all geometry outside the rectangle. Maximum
modeled height change is 16.7 m. The 54,708 replacement terrain triangles have
consistent orientation and cover the same projected rectangle (within 0.11
m² over 491,979 m²). The 9,966 water triangles are clipped against the
new terrain; plan-view raster matches 807 of 808 training intersection cells
(99.88% IoU); water area 81,487 m² vs 82,816 m² optical cells. There is no
claim about the measured bed, exact bank line, chemistry or reflectance.
The water shader renders the actual 3D environment from a mirrored camera
below the estimated water plane, clips reflected terrain below the plane,
uses a bounded rough dielectric Fresnel response and modest world-fixed
ripples. Turbid turquoise body color is an approximate visual inference.

First and second actual fixed and ±2m translated views were rendered at
1.65 m above the modeled scenic terrain. The first composition shows
the near foreground/shore but far shoreline artifacts and broad smooth
foreground; the second shows an across-water reflection of the actual
distant mountain geometry, with less prominent depth conflicts. All native
EGL shader passes return zero GL errors. The surrounding scenery remains
visibly coarse, most notably the broad western slope and simplistic sky;
neither composition is lifelike. The second camera was chosen by a bounded
near-lake visual view criterion, not by real-world access. No real access,
climbing instruction, route, footing, or current conditions are implied.

This is a reproducible optional **dated native-render visual study**, not a
promoted interactive browser experience. CP019 selected modern runtime and
CP016 separate 1984 historical runtime are unchanged byte-for-byte.

## Reproduce (optional study; not browser)

1. Run `/usr/bin/python3 acquire_cp017_native.py` if the public source cache
   is absent; verify actual source hashes.
2. `/usr/bin/python3 prepare_cp021_pond.py` recreates footprint from the
   two dates and evaluates the held date. No private data are used.
3. Generate the unchanged selected geometry and packed materials:
   `python3 build_portable.py`, `node --max-old-space-size=2300 test-lod.cjs`.
4. `/usr/bin/python3 build_cp021_lake_mesh.py` produces auxiliary binaries.
   `LP_NUM_THREADS=2 /usr/bin/python3 render_cp021_lake.py --baseline`,
   then `LP_NUM_THREADS=2 /usr/bin/python3 render_cp021_lake.py`.
   Actual outputs are in proof/; initial version is preserved in prior branch
   commits. The auxiliary candidate binaries are intentionally not packed
   into the modern portable runtime. No real browser/runtime or hardware
   frame-rate measurement is asserted for this study.
