# CP027 — rejected solar illumination proxy

No selected scene change; current CP022 normal day and CP019 modern,
CP016 historic and CP021/24 dated optional studies unchanged. This
diagnostic is about improving landscape visual shading, not geometry or
current snow/ice conditions. No practical access, route, ascent, field
operation, logistics or safety guidance.

Source: modified Copernicus Sentinel-2 data 2024 via Element84 Earth
Search, native green and NIR 10m, SCL 20m, same 800x800 georeferenced
regional common grid as CP017. All nine original CP017 windows restored
and exact SHA256 verified after cloud reset. Metadata and acquisition
provenance preserved; actual source windows are reproducible using
script and checksums. Science context and predeclared assumptions:
[CP027 preflight](https://github.com/SamS581/mount-everest/blob/0252c2e9dd998879ed59cd484e2a0416d364cc0a/CP027_PREFLIGHT.md).
The initial metadata-only seasonal catalog screen was lost on workspace
reset; the previously frozen four-date selection was restored exactly,
and actual per-tile solar metadata and direction matrices verified in
the second acquisition. No raw unpublished catalog result used for
image fitting.

**Autumn-only gate failed.** October 28 and November 7 train, entire
November 17 held. The train matrix has rank 2; even adding held sun
vector for diagnostic conditioning gives condition 774.68, singular
values 1.73055/0.07194/0.002234. 41,569 scene-class bare illuminated
training observations pass conservative two-date optical spectral
ratio support; 38,500 held eligible. The ideal-Lambertian prior
constrained vector fit (fixed lambda .01) regresses held green MAE
0.017694→0.019955 and NIR MAE 0.016798→0.018692 vs simply fitting
intensity to existing source DEM normal. The conditional normal changes
reach 46.94° and 42.79° p95 respectively. No 3D normal recovery.

**Bounded seasonal gate**: training November 7, February 11, February
16, April 26, same whole November 17 holdout. Condition 18.387 using
actual source solar metadata; full rank but borderline. Three extra
bounded SCL masks yield 58,469 all-date bare and positive coarse DEM
incidence cells, 50,756 one-cell-eroded interior. Passes the predeclared
mask-only threshold, hence six extra bounded green/NIR optical windows
were acquired and verified (source URLs and hashes in branch). 25,945
bright eligible training observations; 25,713 withheld. Held green
MAE 0.019291→0.021115 (9.46% worse); NIR 0.020635→0.019872 (3.70%
better). Median conditional normal changes 28.34°/25.04°; p95
61.14°/55.49°. Thus the two channels disagree, and visual normals are
not supported. These are same-sensor source intensity predictions, not
calibrated true reflectance, photo-render accuracy, observed surface
orientation or evidence of actual stability. Atmosphere, sun-synchronous
illumination geometry, snow/albedo, shadows and BRDF are limitations.

**Reject before rendering.** No shader or geometry was modified. An
actual new render was not necessary because both source candidates
failed. The branch preserves code, source metadata, masks and native
source comparisons. Selected archive reconstructions verified exactly:
CP019 HTML a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb;
CP016 HTML 7a3249ee3e6b419499cc24be6028a954e394fe2aeaed3a9867fabb12449e729e;
CP022 update d1685706a2212416e398d5b5573947c90092e1ae9b4d0bf48ba62a85faab8df4;
reconstructed CP022 selected HTML 8f45a56f897c0d605e0546dc32898c7fbad878b6c5669c1377200394c3e2624a.
No further seasonal source hunt proposed.
