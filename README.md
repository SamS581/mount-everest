> **Verified scene profile guide (CP085):** [compare the actual existing portable and independent native studies](VERIFIED_SCENIC_PROFILES.md). These are separate visual studies, not an integrated climb experience. The selected modern portable remains CP022; later native studies are separate and browser runtime remains unverified.

> **Current selected CP022:** source-derived generic CC0 HDR daylight, natural clouds and coherent diffuse illumination across ordinary day/moraine views; the previously selected western vista is pixel-identical. [Actual matched views](proof/CP022-day-hdr-comparison.jpg) · [Sources and tests](CP022_HDR_SKY_LIGHT.md) · [Compact exact offline update ZIP](everest-cp022-update.zip). Extract the CP019 baseline as below, then extract the ZIP and run its Python update script with the extracted CP019 HTML path. It verifies the old hash and creates a separate `everest-cp022.html`, leaving the old file untouched. Or build from repository assets with `python3 build_cp022_day_template.py` then `python3 build_cp022_portable.py`. Actual browser runtime is unverified; native EGL and mock input tests passed. Generic sky, no exact Everest weather/real access or photoreal claim. The optional [dated 2024 lake native-render study](CP021_DATED_LAKE_STUDY.md) and [1984 historic study](CP016_HISTORICAL_TERRAIN_STUDY.md) remain separate and unchanged.

> **Previous selected CP019 fallback:** real generic CC0 scanned rock shapes and source texture samples improve the modern moraine nearfield. Rebuild exact modern HTML offline with `python3 build_portable.py` or download [part-00](everest-cp019.html.gz.part-00), [part-01](everest-cp019.html.gz.part-01), [part-02](everest-cp019.html.gz.part-02) and concatenate then extract (`cat everest-cp019.html.gz.part-00 everest-cp019.html.gz.part-01 everest-cp019.html.gz.part-02 | gzip -dc > everest-current.html`). [Actual walk comparison](proof/CP019-walk-scan-rock-comparison.jpg) · [Actual close comparison](proof/CP019-close-scan-rock-comparison.jpg) · [Source and tests](CP019_SCAN_MORAINE.md). Source shapes generic, local placement inferred; this is a fictional visual study, not a real route or exact Everest rock survey. Still not lifelike. Previous modern packages and optional CP016 1984 scene retained.

> **Previous selected CP017 fallback:** near-native 10m Sentinel optical contrast adds source-supported detail to distant western mountain surfaces; the nearfield and original geometry remain unchanged. To retain the exact previous modern HTML concatenate [part-00](everest-cp017.html.gz.part-00), [part-01](everest-cp017.html.gz.part-01), [part-02](everest-cp017.html.gz.part-02) in that order and extract (`cat everest-cp017.html.gz.part-00 everest-cp017.html.gz.part-01 everest-cp017.html.gz.part-02 | gzip -dc > everest-current.html`). Then open the HTML. [Actual fixed/translated comparison](proof/CP017-vista-native-detail-comparison.jpg) · [Source and tests](CP017_NATIVE_SOURCE_DETAIL.md). Current appearance remains visibly rendered; source illumination is not measured albedo. The separate optional CP016 historical viewer is unchanged.

> **Previous selected CP014 fallback:** source-supported distant autumn snow/rock material. To retain the exact earlier HTML, download both [part-00](everest-cp014.html.gz.part-00) and [part-01](everest-cp014.html.gz.part-01); combine in that order and extract (`cat everest-cp014.html.gz.part-00 everest-cp014.html.gz.part-01 | gzip -dc > everest-current.html`), then open the resulting HTML. Previous [CP011 archive](everest-cp011.html.gz) retained as fallback. The directly tracked `everest.html` is historical CP009, not current. [Actual western comparison](proof/CP014-vista-fixed-translated-comparison.jpg) · [Actual moraine comparison](proof/CP014-moraine-fixed-translated-comparison.jpg) · [Source and validation](CP014_SPECTRAL_MATERIAL.md). The current experience is still not lifelike.

# Everest — source terrain and physical visual pilot

**Checkpoint 006: recognizable source-guided Everest/Nuptse vista, native western terrain and independently tested source appearance. Not a finished lifelike experience.**

The goal is a near-lifelike, immersive virtual Everest journey with minimal UI and free visual exploration. The current preview is a source-elevation landscape with four fictional scenic viewpoints. It is not a real climbing route, navigation service or safety guide, and it does not reproduce current snow/ice conditions.



**Checkpoint 007 diagnostic only:** the world-fixed single-photo appearance trial improved some distant color detail but introduced visibly inconsistent ridge/valley transitions. It was **not selected**. The playable CP006 physical experience and its runtime assets are unchanged. [Diagnostic report](CP007_DIAGNOSTIC.md) · [Full experimental code and raw render evidence](https://github.com/SamS581/mount-everest/tree/ec7fe0b0336973f7bbbd2e44c5d41a29dc5ff946) · [Matched and translated proof](proof/CP007-matched-translation-comparison.jpg).

## CP006: new default western Everest/Nuptse vista

![Actual reference versus selected physical 3D view](proof/CP006-reference-vs-physical.jpg)

The left is an actual **CC BY 4.0 photograph** by © Vyacheslav Argenberg via Wikimedia Commons, October 19, 2009. The right is the actual native EGL render from an approximate visual composition on the real source terrain, not the photo, sky plate or a projected image. This is the new default scenic viewpoint, with the three previous views retained. [Full source attribution and terms](VISTA_REFERENCE.md).

[Actual selected and translated view](proof/CP006-translated-view.jpg) · [Wide 16:9 level eye-height view](proof/CP006-wide-view.jpg) · [Actual prior-versus-afternoon appearance ablation](proof/CP006-physical-lighting-ablation.jpg) · [Reference silhouette fit overlay](proof/CP006-silhouette-fitting-overlay.jpg) (the latter is an annotated source photo, not a render).

The photo identifies Everest, West Shoulder, Nuptse and Khumbu Glacier from the west; the photographer's exact position is not verified. A virtual source-grounded camera composition uses two source peak anchors and selected ridge points from the actual photo. At 800 × 565, peak RMS mismatch is 8.66 px and 12.09 px across the 11 ridge marks reserved from selection. These are imperfect relative marks in one reference image, not an independent photogrammetric calibration. The initially fitted viewpoint blocked the glacier with close terrain, so the visually obstructed candidate was rejected; the selected nearby **fictional** camera sees the actual source mountain/valley forms. No real-world access or ascent guidance is provided.

The western native patch exposes 4,617 actual 33.75m Mapzen terrain samples around the scene, reusing 315 retained coarse and 81 shared native edge heights exactly. Separate new 4,000 terrain contact tests pass. Four older sibling render images are pixel-identical to CP005. The new viewpoint retains 1.65 m normal eye height and actual 2 m translated tests, and the mock-DOM movement test moves 1.33m there.

### New source-informed western scenery and illustrative afternoon light

The 512² western crop of Sentinel-2 RGB and class evidence improves same-class, valid illuminated independent-date relative-reflectance-ratio error from 0.364 to 0.282 across 137,307 pixels. Unknown/shadowed source areas remain unknown; terrain morphology/actual ice cracks are not measured. Source dates November 7/17, 2024 are documented; October 8/28, 2024 were audited but not selected. Seasonal/source classifier differences are evident, so no debris positions are fabricated as source guarantees. [Autumn source audit](proof/CP006-autumn-source-comparison.jpg) · [West source material report](data/west-vista-material-report.json).

The author describes the source photo as late afternoon. Assuming Nepal local time for its unverified EXIF clock gives an illustrative approximate Sun azimuth 243.59° and elevation 23.87°, used with a 262,144-sample terrain shadow estimate and distinct high-altitude sky. This is a plausible physical lighting hypothesis, not a measured photograph exposure or real-time condition.

**Visual quality is still well short of lifelike.** The major shapes of two recognizable peaks now appear in a compelling composition, but the mountain walls, glaciers and moraine are smooth and synthetic relative to the real photograph. A constrained source-photo-on-geometry appearance experiment is planned separately, not part of this selected build.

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

For the historical early checkpoint only, `everest.html` (about 11.11 MB) was the WebGL 2 portable. **For the current selected portable, follow CP019 + CP022 extraction/update instructions at the top instead.** It embeds all elevation/texture/shader data with no external runtime request. Drag to look, WASD to move locally, and use 1–4 to switch between independent fictional scenic views. Arrow-key look/forward movement is also supported. The background terrain is explicitly not a real-world navigational model.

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

- Full scene: **478,286 vertices / 880,160 triangles**, including 463 modeled rocks.
- Terrain only: **433,052 vertices / 865,082 triangles**. Every internal terrain edge is paired (1,297,113); only the 1,020 exterior edge segments are open. Zero unexpected boundary or nonmanifold edges. Every terrain vertex has a unique horizontal source-grid or subdivision position.
- 10,000 native triangle contact samples and 10,500 mid-resolution, 3,000 nested geometry and 5,000 mountain source and 4,000 west native geometry triangle contact samples compare independent barycentric interpolation with the camera terrain-height function. Maximum test discrepancy 4.55×10⁻¹³ m numerically; this is internal geometry consistency, not real-world accuracy. Mid-resolution edge height matches the base triangle exactly; nested edge max mismatch is 0.061 mm due to float storage.
- All three base scenic stations and 2 m translation preserve 1.65 m eye height. Actual source shaders compile and link in GLES3 with ten selected, wide, sibling and ablation rendered frames, zero GL errors. Simulated movement and look execute the real portable JS in a mock harness.
- Native software performance, actual Chromium runtime and physical mobile GPU performance remain unverified.

Reports: [source terrain](data/lod-report.json), [material provenance](data/materials-report.json), [geometry checks](lod-test-report.json), [actual sibling render results](egl-cp006-report.json), [vista render](egl-cp006-vista-report.json), [vista ablation](egl-cp006-vista-ablation-report.json), [wide render](egl-cp006-vista-wide-report.json), [matched-lighting ablation](egl-cp003-ablation-report.json), [independent satellite classifier report](data/satellite-appearance-report.json).

## Rebuild and test

0. `/usr/bin/python3 acquire_satellite.py` and `/usr/bin/python3 prepare_satellite_appearance.py` — optional regeneration of source atlas; requires GDAL, NumPy, Pillow, SciPy and public COG access. The existing atlas is embedded in the portable build.
1. `python prepare_terrain.py` — initial source terrain cache/report; existing `data/terrain.json` is the preserved CP001 dataset.
2. `python prepare_lod.py` — sixteen tile mosaic, source-native central/coarse ring channels, source normals and broad shadow estimate.
3a. `/usr/bin/python3 acquire_local_snow.py` and `/usr/bin/python3 prepare_local_snow.py` — optional fine source atlas regeneration.
3b. `/usr/bin/python3 prepare_mountain_dem.py`, `/usr/bin/python3 acquire_mountain_spectral.py`, and `/usr/bin/python3 prepare_mountain_material.py` — optional public-source mountain mesh and visual atlas regeneration.
3c. `python prepare_cliff_material.py` — optional actual CC0 cliff texture regeneration.
3d. `python fit_scenic_vista.py`, `python prepare_west_vista.py`, `/usr/bin/python3 acquire_west_material.py`, `/usr/bin/python3 prepare_west_material.py` — optional CP006 source fit and west material regeneration.
3e. `python prepare_materials.py` — exact CC0 asset retrieval with source hashes and compact texture derivatives.
4. `python build_portable.py` — portable HTML.
5. `node test-lod.cjs` — source integrity, geometry, edge and contact checks; temporary exact JS mesh exported for native EGL.
6. `python render_egl.py`, `python render_egl.py --vista`, `python render_egl.py --vista --west-ablation`, `python render_egl.py --vista-wide` — ten actual raw framebuffer views; needs NumPy, Pillow, EGL/GLES3 and Mesa/compatible libraries.
7. `CHROMIUM_PATH=/path/to/chromium node test-preview.cjs` — true browser test when an executable is available. Not yet passed.

Terrain and material provenance/limits: [SOURCE_PROVENANCE.md](SOURCE_PROVENANCE.md).

## Next quality gate

Improve actual glacier/debris geometry and geographically justified distant material detail; test a fixed, depth-gated single-source photo color layer only experimentally, with translated views and honest pose uncertainty. Refrain from inventing specific unseen glacial morphology. Scale the selected close geometry only after substantially improving its small-shape variety, material/sky realism and distant mountain silhouette fidelity. Retain raw matched plus translated render evidence and prioritize scene-wide visual realism ahead of gameplay or interface. Actual browser/device performance and the complete guided virtual experience remain future work.

## CP008 — selected source terrain update

The current physical scene includes an additional 4.79 × 5.74 km public Copernicus GLO30 source patch in the Nuptse/Khumbu region, plus equal-weight two-date western snow distribution and updated physical shadows. See [CP008 source terrain evidence](CP008_SOURCE_TERRAIN.md) and [raw actual fixed/translated comparison](proof/CP008-fixed-and-translated.jpg). The source-geometry improvement is substantial quantitatively but the visible realism improvement is modest. The selected runtime does not enable the CP007 photograph projection. `everest.html` remains a self-contained physical-scene file; `python3 build_portable.py` regenerates it. No real climbing or navigation guidance.

## CP009 — selected fictional moraine scenic view

Choose view **5** to inspect a source-informed physical rocky/glacial area. It preserves nine native terrain anchors, adds an inferred 67m-wide relief patch with 1,535 modeled stones and six low ice slabs, and uses historical satellite class observations to motivate the mostly rocky appearance. The other views remain visually unchanged. [Actual raw-comparison evidence](proof/CP009-moraine-fixed-translated.jpg) · [Source and scope](CP009_MORAINE_SCENE.md). This is a substantial improvement over the previous blank local surface, **not a photoreal claim or a real climb route**.

### Optional 1984 historic source study (CP016)

The modern scene remains separate from this unchanged optional historical package. A separate optional scene is available from the historic 2m aerial-photography-derived DEM, rendered at 4.218m mesh interval with broad modern geographic context and inferred snow/rock/light. It has markedly finer measurable source geometry but still falls short of photorealism. Not a present-day glacier or real-life route. See [CP016_HISTORICAL_TERRAIN_STUDY.md](CP016_HISTORICAL_TERRAIN_STUDY.md) for the exact four-part extraction command, source attribution, actual native rendered proof, tests and limitations. Browser itself was not verified.
