# CP029 — clear physical atmosphere and colorimetry trials, not selected

The current modern CP022 normal cloudy HDR / CP019 western default,
CP016 historic, and CP021/24 dated optional studies remain unchanged.
No true local weather, present conditions, surveyed new geometry,
actual access, route, safety or expedition claim. Geometry exact;
no camera-facing projected photo, no hardware/browser verification.

## Physical experiment
See [frozen preflight](https://github.com/SamS581/mount-everest/blob/dcc9b7c50437a015011eadeb92eac9c4ef66b363/CP029_PREFLIGHT.md).
Spherical atmosphere, generic standard clear-day Rayleigh/Mie
coefficients, 48-step single scattering sky LUT at 4 altitudes
(4/5.5/7/9 km), two existing inferred solar directions, same
wavelength-sensitive direct sky/solar and finite terrain-path attenuation
and inscatter, prior source approximate regional lower-hemisphere
reflectance for bounded Lambertian ground bounce. Neutral gray-card
exposure at generic 5500m/45° sun and .65 linear highlight shoulder
fixed before visual test, never tuned to held pictures. Actual 1.65m
scenic camera poses and 2m translations unchanged. Model is a generic
single-scattering approximation, not local sky/weather or true multiple
scattering/terrain reflection. Existing non-spectral terrain materials.

First RGB representative-wavelength calculation: 48 vs 96
sky quadrature relative L1 .037–.044%, 120 held normal integrated sky
irradiance SH fit relative L1 1.28–1.63%; independent 300 finite
4-vs64 path scatter .0387% relative L1. Numerical agreement is internal
model accuracy only, not scene accuracy.

One bounded physical correction uses exact official CIE 1931 observer
dataset DOI https://doi.org/10.25039/CIE.DS.xvudnb9b, CC BY-SA4.0,
both MD5/SHA256 checked. The raw CIE data and separately marked
modified spectral weights/sky coefficients/LUT are under CC BY-SA4.0
(see [notice](https://github.com/SamS581/mount-everest/blob/9f65f799c9c33a5c1419220edfb2713be0ac6c70/CP029_CIE_DATA_NOTICE.md)).
5778K Planck approximation and Bradford white point adaptation to D65,
16 grouped spectrum bands. Same gray-card rule, geometry, camera,
highlight shoulder and material. Held 96 full-1nm sky checks per
altitude/sun group, relative L1 .36–.51%; 300 held spectral ray
transmittance .090% and scatter .452% relative L1 against full 1nm/
64-step reference. Real terrain reflectance spectra unavailable,
neutral spectral transmission on RGB surface energy approximate.

## Actual visual gate failed
22 actual new native GLES3 frames (all eleven original views for each
of two candidates), including 2m translations; all shaders compile/link
and GL errors are zero. Western lower 35% terrain luma p90–p10
difference increases 0.463→0.542 (contrast diagnostic, not source
accuracy). Clear sky top 50 rows B−R median decreases .243→.169→.157
vs independent broad held photographic appearance .337–.455
(different exposures/regions, not calibrated camera comparison).
The physically linked atmosphere has more contrast, but snow stays
too warm, sky is dark/gray and the cloudless whole scene is less
convincing than prior source-backed daytime illumination. Spectral
correction hardly changes actual western frame (~0.63/255 mean RGB
versus first RGB trial). Neither selected; no further atmospheric
tuning to individual held photos. All raw frames on experimental
branch, actual comparisons on main.

Selected package hashes rechecked exactly: CP019 a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb;
CP022 8f45a56f897c0d605e0546dc32898c7fbad878b6c5669c1377200394c3e2624a;
CP016 7a3249ee3e6b419499cc24be6028a954e394fe2aeaed3a9867fabb12449e729e;
CP022 update d1685706a2212416e398d5b5573947c90092e1ae9b4d0bf48ba62a85faab8df4.

## Bounded full-scene source audit
No suitable high-resolution full-scene source confirmed as legally and
practically accessible. Existing CP012 Dryad institutional Khumbu
airborne lidar DOI 10.5061/dryad.73n5tb2vx is 23GB and login required;
no download. DLR MACS-Himalaya 2014
https://www.dlr.de/de/wr/forschung-transfer/projekte/erdbeobachtung/abgeschlossene-projekte/macs-himalaya
reports high-resolution photogrammetry; public previews have restricted
CC BY-NC-ND rights, associated RealityMaps commercial; no confirmed
reusable raw visual scene. No attempt to extract app or preview data.
Official public Sketchfab model metadata for Jerome (dijix009)
https://api.sketchfab.com/v3/models/80d588d076a24019b7708d43e670a631
reports claimed photogrammetry/8K texture, 87,602 faces, CC BY4.0,
downloadable, but source photographs/provenance not specified, account
download authorization not available. Second model Nate Loper
https://api.sketchfab.com/v3/models/d7ff695074b847b9b71744ebf20b82ea
8,192 faces CC BY4.0, not a documented high-res surveyed mesh. Neither
downloaded or embedded, no unverified rights chain. Zenodo
4421857 (CC BY4.0) regional Landsat 2015 fractional source metadata
does not expose high-resolution scene geometry, binary maps explicitly
preliminary/unvalidated, other archive 3.66GB. No additional bulk
downloads or source hunt. High-quality complete experience still
requires genuinely accessible multi-view imagery/geometry at much
higher source resolution than the present coarse modern DSM.
