# Everest — source terrain and physical visual pilot

**Checkpoint 005: source-constrained distant mountain geometry, finer spectral atlas and real cliff-scan material detail. Not a finished lifelike experience.**

The goal is a near-lifelike, immersive virtual Everest journey with minimal UI and free visual exploration. The current preview is a source-elevation landscape with three fictional scenic viewpoints. It is not a real climbing route, navigation service or safety guide, and it does not reproduce current snow/ice conditions.

## CP005 mountain view improvement (actual native proof)

![CP004 vs CP005 actual native matched views](proof/CP005-selected-comparison.jpg)

[Same-geometry material ablation](proof/CP005-material-ablation.jpg) · [Close-ground regression comparison](proof/CP005-close-regression.jpg) · [Source DEM-only hillshade](proof/CP005-dem-comparison.jpg) · [Direct source and held-out satellite crops](proof/CP005-satellite-source.jpg)

Four normal-view actual Mesa GLES3 render pairs compare the same pinned camera positions and directions, including the 2 m translated pose. Four additional same-geometry appearance ablation views and two close-ground views also passed. The unchanged close scenery's mean absolute RGB difference is only 0.012 and 0.034 on a 0–255 scale at the two tested positions. The new slopes and rock surfaces have more source-supported mountain detail, but are clearly still synthetic, not photoreal. An excessively corrugated authored rock relief test was rejected.

### Actual alternative source topography

The bounded 4.45 × 4.18 km mountain region incorporates two public **Copernicus GLO-30 DSM** native 1-arcsecond (approximately 27 × 31 m) source windows: 96.6 KB of regional native crops. The 16.87 m mesh grid is oversampling, not a finer measured survey. Paired native windows are geographically stitched before interpolation; the 8-cell blend at the patch perimeter retains exactly the prior surface position. The median -5.00 m offset is a local bias calibration, **not** vertical datum conversion. Interior source altitude changes reach 70.625 m and are not forced to any advertised summit height.

On 3,166 predeclared withheld native samples from the alternate dataset, mean absolute elevation difference decreases 9.92 m → 3.47 m; for 2,411 interior points, 9.72 m → 2.51 m. These are comparisons against reserved Copernicus DSM observations, not independent absolute truth, or terrain measurements sufficient for navigation. Date, surface-season and vertical reference differences remain. See [source report](data/mountain-dem-report.json).

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30. See [redistribution obligations and notice](COPERNICUS_DEM_NOTICE.md), including source licence.

### Fine source spectral appearance and physical-scale cliff material

The 512 × 512 regional RGB and classifier maps consume actual 2024 Sentinel source color at approximately 10 m ground scale. A bounded local incidence correction based on modified DSM normals provides relative brightness/color to the existing source material field. The independent November 17 observation was not used to fit it. Across 148,245 same-class, sufficiently illuminated, positive-reflectance comparison pixels, mean normalized reflectance-ratio error decreases **0.3352 → 0.1930** (42.4%). This is a relative source-data comparison, not calibrated physical albedo or a held-out ground photo render benchmark. Unknown/shadowed areas remain explicitly unsupported.

Actual **Marble Cliff 06** generic CC0 scan (Amal Kumar, Poly Haven, 8.1 m physical width, luminance/normal channels) adds natural weathered cliff-scale surface detail; smaller-than-source rock/ice bump relief is artistic, not measured glacier morphology. The cliff scan is not Everest-specific rock or a geological identification. [Color report](data/mountain-material-report.json) · [Cliff material provenance](data/cliff-material-report.json). Contains modified Copernicus Sentinel data 2024; source: Sentinel-2 L2A COGs, Element 84 Earth Search.

## Actual close and translated comparisons

![Actual CP003 and CP004 matched close terrain](proof/CP004-close-comparison.jpg)

![Actual CP003 and CP004 matched eye-height and translated views](proof/CP004-walking-comparison.jpg)

These are actual offscreen 800 × 450 Mesa GLES3 framebuffers using the exact browser shaders, packed material data and exported mesh; not browser screenshots or edited/reference imagery. Both compare the same scenic pose and a horizontal 2 m translation, at 1.65 m normal eye height. Close views look 0.38 radians down (the original normal viewing direction is unchanged in the second comparison). The new geometry shows more irregular snow relief and less angular stones. It is visibly synthetic; mountain slopes remain smeared, stone shapes simple and local ice/debris unknown.

Raw selected frames: [normal view 1](proof/egl-cp004-view-1.png), [view 2](proof/egl-cp004-view-2.png), [view 3](proof/egl-cp004-view-3.png), [translated view](proof/egl-cp004-view-4.png), [close view](proof/egl-cp004-close-view-1.png), [translated close view](proof/egl-cp004-close-view-2.png). Views 2 and 3 are byte-identical to CP003.

## CP004: finer visual evidence and local material interpretation

The first 67.5 m wide scenic patch has a varied surface model with authored wind-shaped soft drifts (0–0.677 m relative to source terrain), partially buried irregular three-ring stones and CC0 source photoscan detail with rotated, blended normal/diffuse sampling at the same 2 m physical scale. A nested 8.44 × 8.44 m surface at 6.59 cm spacing adds an actual centimeter-scale three-dimensional layer (0–7.42 cm extra modeled relief). The adjoining coarser cell edges use shared vertex IDs; source anchor heights remain fixed. The virtual camera is grounded on the exact drawn fine mesh, while virtual movement uses the coarser modeled ground normal to avoid small modeled bumps blocking the viewer. This is not a model of real climbing safety.

Two 256 × 256 regional 20 m-equivalent Sentinel-2 observations around this patch (November 7/17, 2024) provide finer visual classification and green/SWIR/NIR spectral context. The immediate scenic center's central 4 × 4 cells are **all unknown/shadowed in both dates**. No actual nearby debris, snow thickness, ice detail or rock location is claimed. Only classified source areas contribute to finer regional material blending. Classifier agreement on 45,470 eligible independent-date pixels is 94.35% for prior coarse source mask vs 94.83% after fine source blend; no individual glacier or hazard is reconstructed from it.

[Actual source crop](proof/local-2024-11-07-visual.png) · [independently observed crop](proof/local-2024-11-17-visual.png) · [source classification report](data/local-snow-report.json)

## Open the preview

Download `everest.html` (about 7.93 MB) and open in a WebGL 2-capable desktop browser. It embeds all elevation/texture/shader data with no external runtime request. Drag to look, WASD to move locally, and use 1–3 to switch between independent fictional scenic views. Arrow-key look/forward movement is also supported. The background terrain is explicitly not a real-world navigational model.

**Browser runtime is still unverified:** the current cloud workstation has Chromium and Playwright wrappers but no actual executable. The official Playwright headless download returned HTTP 403. The exact JavaScript geometry and input handlers pass in Node with mocked DOM/GL; the exact exported JS mesh, packed texture data and browser shaders render successfully in actual native EGL. A true Chromium entry-point test remains outstanding.

## CP003 source-backed material distribution

The original measured terrain and physically modeled foreground remain in place. Four November 7, 2024 Sentinel-2A L2A source tiles provide a regional (512 × 512) snow/material class map and bounded relative reflectance tint. Four independently observed November 17 tiles are reserved for evaluation. Across 227,442 known-class holdout pixels, the analytic baseline (without procedural noise) agrees with 72.66% of satellite labels, versus 82.34% for the source-guided material. Snow IoU rises from 0.626 to 0.769. These are satellite classifier agreement metrics; changing snow and classification error prevent interpreting them as ground truth, real-world geometry accuracy or photo realism. Source-time Sun orientation is 161.76° azimuth and 43.67° elevation. Nearfield CC0 detail is still physically scaled; no satellite pixels are used as close-up photographic material.

[Source TCI training crop](proof/sentinel-2024-11-07-tci.png) · [Source classifier crop](proof/sentinel-2024-11-07-scl.png) · [Independent TCI crop](proof/sentinel-2024-11-17-tci.png) · [Independent classifier crop](proof/sentinel-2024-11-17-scl.png)

Contains modified Copernicus Sentinel data 2024. Source: Sentinel-2 L2A COGs, Element 84 Earth Search. Full rights and source limitations are accounted for in SOURCE_PROVENANCE.md.

## What changed in CP002 (retained)

### Terrain geometry (measured input)

16 public Mapzen Terrarium tiles contain 1,048,576 source elevation samples. The scene extends **34.42 × 34.42 km**, with a **17.28 × 17.28 km** native center at approximately **33.75 m** horizontal spacing and a coarser outer ring at ~135 m. The scene uses local meter approximation, no vertical exaggeration.

- All 65,536 retained CP001 source sample values are exactly preserved. The previous compact grid's bilinear reconstruction differs from its original source by 2.13 m mean absolute error; the new central integer source samples have 0 m rounding error against that same source. This is **not** absolute elevation accuracy.
- Native central grid: 263,169 source vertices; 48,895 exclusive outer vertices and 512 measured seam fan centers. The LOD mesh joins the fine and coarse patches with shared boundary vertex IDs, not overlapping meshes.
- Underlying elevation range 3,428–8,753 m in source; not a survey-grade or authoritative summit elevation. Source grids cannot resolve exact peaks; no height is artificially forced to an advertised summit value.

### Bounded scene interpretation (not measured)

Three 67.5 m wide local scenic snow-relief patches tessellate to 0.527 m spacing. Modeled relief ranges 0–0.409 m over the original terrain, zero along patch edges; native anchor nodes retain their source elevations. Each patch uses actual 3D replacement geometry with seam fan adapters, no floating snow shell. There are 417 terrain-grounded but **fictional** angular proxy rocks placed beyond the narrow camera verification area. These are not real rock positions, actual local snow thickness, surveyed terrain safety or ice hazards.

Generic CC0 photoscanned Snow 02 and Rocks Ground 01 by Rob Tuytel at [Poly Haven](https://polyhaven.com) provide diffuse luminance and normal-map detail at a 2 m material scale. Their placement, shadow, snow/drift shape and overall color remain inferred. The source materials are not Everest-specific and no location photograph has been reprojected. Small rock contact and projected shadow tiles are illustrative models rather than measured shadows.

## Verified engineering checks

- Full scene: **474,018 vertices / 871,624 triangles**, including 463 modeled rocks.
- Terrain only: **428,784 vertices / 856,546 triangles**. Every internal terrain edge is paired (1,284,309); only the 1,020 exterior edge segments are open. Zero unexpected boundary or nonmanifold edges. Every terrain vertex has a unique horizontal source-grid or subdivision position.
- 10,000 native triangle contact samples and 10,500 mid-resolution, 3,000 nested geometry and 5,000 mountain source triangle contact samples compare independent barycentric interpolation with the camera terrain-height function. Maximum test discrepancy 4.55×10⁻¹³ m numerically; this is internal geometry consistency, not real-world accuracy. Mid-resolution edge height matches the base triangle exactly; nested edge max mismatch is 0.061 mm due to float storage.
- All three base scenic stations and 2 m translation preserve 1.65 m eye height. Actual source shaders compile and link in GLES3 with ten selected and ablation rendered frames, zero GL errors. Simulated movement and look execute the real portable JS in a mock harness.
- Native software performance, actual Chromium runtime and physical mobile GPU performance remain unverified.

Reports: [source terrain](data/lod-report.json), [material provenance](data/materials-report.json), [geometry checks](lod-test-report.json), [actual render results](egl-cp005-report.json), [material ablation](egl-cp005-geometry-only-report.json), [close render](egl-cp005-close-report.json), [matched-lighting ablation](egl-cp003-ablation-report.json), [independent satellite classifier report](data/satellite-appearance-report.json).

## Rebuild and test

0. `/usr/bin/python3 acquire_satellite.py` and `/usr/bin/python3 prepare_satellite_appearance.py` — optional regeneration of source atlas; requires GDAL, NumPy, Pillow, SciPy and public COG access. The existing atlas is embedded in the portable build.
1. `python prepare_terrain.py` — initial source terrain cache/report; existing `data/terrain.json` is the preserved CP001 dataset.
2. `python prepare_lod.py` — sixteen tile mosaic, source-native central/coarse ring channels, source normals and broad shadow estimate.
3a. `/usr/bin/python3 acquire_local_snow.py` and `/usr/bin/python3 prepare_local_snow.py` — optional fine source atlas regeneration.
3b. `/usr/bin/python3 prepare_mountain_dem.py`, `/usr/bin/python3 acquire_mountain_spectral.py`, and `/usr/bin/python3 prepare_mountain_material.py` — optional public-source mountain mesh and visual atlas regeneration.
3c. `python prepare_cliff_material.py` — optional actual CC0 cliff texture regeneration.
3d. `python prepare_materials.py` — exact CC0 asset retrieval with source hashes and compact texture derivatives.
4. `python build_portable.py` — portable HTML.
5. `node test-lod.cjs` — source integrity, geometry, edge and contact checks; temporary exact JS mesh exported for native EGL.
6. `python render_egl.py`, `python render_egl.py --mountain-ablation` and `python render_egl.py --close` — ten actual raw framebuffer views; needs NumPy, Pillow, EGL/GLES3 and Mesa/compatible libraries.
7. `CHROMIUM_PATH=/path/to/chromium node test-preview.cjs` — true browser test when an executable is available. Not yet passed.

Terrain and material provenance/limits: [SOURCE_PROVENANCE.md](SOURCE_PROVENANCE.md).

## Next quality gate

Establish more compelling real mountain landmark vistas from appropriately licensed source references and improve actual glacier/debris geometry and broad distant horizon layers. Refrain from inventing specific unseen glacial morphology. Scale the selected close geometry only after substantially improving its small-shape variety, material/sky realism and distant mountain silhouette fidelity. Retain raw matched plus translated render evidence and prioritize scene-wide visual realism ahead of gameplay or interface. Actual browser/device performance and the complete guided virtual experience remain future work.
