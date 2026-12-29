# Everest — regional terrain experience

**Checkpoint 001: source-derived visual pilot, not the finished experience.**

The goal is an immersive, near-lifelike virtual Everest journey with minimal UI, free visual exploration, and carefully reconstructed physical scenery. This first checkpoint is a compact, real-elevation regional landscape with three fictional scenic views. It is **not** a real climbing route, real-world navigation service, safety guide, or recreation of current snow or ice conditions.

## Open the preview

Download `everest.html` (about 190 kB) and open it in a WebGL 2-capable browser. It embeds the terrain data and shaders, with no runtime network dependency. Drag to look around, use WASD to move locally, and select three separate scenic views with 1–3. Arrow keys also support look/forward movement. The displayed views are illustrative, not field-surveyed accessible locations. Real browser delivery is **not yet independently verified**: on the current cloud workstation Chromium's wrapper was present but its actual binary was absent, and the official browser download endpoint returned HTTP 403.

![Actual regional terrain render at scenic view 1](proof/egl-view-1.jpg)

Actual 800×450 OpenGL ES 3.2 offscreen framebuffer from Mesa llvmpipe; exact browser shaders and reconstructed camera/mesh, **not** a browser screenshot or a photograph.

![Actual terrain render at scenic view 2](proof/egl-view-2.jpg)

![Actual terrain render at scenic view 3](proof/egl-view-3.jpg)

## Source and physical interpretation

- 4 public Mapzen/Terrain Tiles (Terrarium PNG), about 247 kB. Their source hashes, bounds and decode details are in `data/terrain-report.json`.
- The source mosaic contains 262,144 terrain elevation samples. The compact mesh retains 65,536 observed samples rounded to the nearest metre, spanning **17.21 km × 17.21 km** at approximately **67.49 m** horizontal sampling. Physical scale is 1:1 in meters using a local approximation of Web Mercator at the scene center, without vertical exaggeration. It is not survey-grade geodesy.
- 130,050 triangles; heights 4,993–8,748 m in the compact mesh (source raster 4,987–8,753 m). These are dataset values, not an authoritative Everest summit elevation. Grids cannot resolve the exact summit point; do not change the height to force a match.
- Bilinearly reconstructing the input raster from the compact grid gives mean absolute difference 2.13 m and 95th-percentile 8.0 m relative to the *same source raster*. This checks downsampling fidelity, not ground-truth elevation accuracy.
- Sky, rock/snow material, ice appearance, procedural grain, sunlight and shadows are inferred for visualization. NASA imagery was consulted for broad contrast/appearance only; no NASA or other photographs are reproduced here. Three 1.65 m eye-height camera positions are virtual QA positions. Broad terrain geometry is measured-input-derived; close details are absent, not measured.
- Source code and authored material are separate from the elevation data. See [SOURCE_PROVENANCE.md](SOURCE_PROVENANCE.md).

## Verification

1. `python prepare_terrain.py` retrieves the exact public input tiles and reports hashes, range and sampling metrics.
2. `python build_portable.py` rebuilds the single-file preview.
3. `node test-geometry.cjs` executes actual preview entry JavaScript with a mock DOM/GL API, verifies data integrity and topology, checks all three heights, simulated movement and drag. The [test report](geometry-test-report.json) records scope accurately. It is not a browser test.
4. `python render_egl.py` compiles and links the actual browser GLSL using native GLES3, renders all three views and verifies no GL errors. See [render report](egl-report.json) and images. On the cloud server, software renderer llvmpipe was used; native hardware, browser and mobile performance remain unverified.
5. `node test-preview.cjs` is the planned real Chromium test of the portable entry point with offline, movement, view switching, graphics and phone-width checks. It requires Playwright and a suitable Chromium executable. It has **not passed yet**, because the browser binary was unavailable. It must be run before treating the viewer as a verified browser deliverable.

## Next quality milestones

1. Add native-resolution central terrain plus multiresolution distant terrain/horizon. Preserve all source heights and test seam/scale accuracy. Current region boundaries and broad sampled peaks are visible limitations.
2. Recover image-supported regional snow/debris appearance from rights-verified, properly registered satellite imagery; hold out independent photos for scene-wide silhouette, color and lighting comparisons.
3. Build high-resolution rocky/glacial surface proxies with physically plausible close-range geometry, snow grains, irregular exposed rock and crevasse appearance. Use specific visual evidence, no real-world traversal guidance; label inferred geometry.
4. Implement source-checked atmosphere, distant terrain/sky transitions, plausible shadow softness, and consistent normal-eye views. Realistic foreground is higher priority than additional controls.
5. Establish a minimal virtual guided narrative and immersive continuity between independently validated scenic segments; preserve free look/local exploration. Optimize streaming and verify actual browser/device performance. Do not claim lifelike quality until independent images and actual translated views support it.

**Known limitations in the current images:** visible coarse DEM contours and low-resolution foreground, smooth snow surfaces, schematic rock/snow boundaries, approximate lighting and atmosphere, missing real glacier microgeometry and material texture. No humans, tent scenery, route, weather variation or audio in this checkpoint. This is a geographically grounded rendering foundation, not a finished photoreal scene.
