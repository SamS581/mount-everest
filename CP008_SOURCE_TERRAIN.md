# CP008: additional Nuptse/Khumbu source terrain and two-date snow distribution

The selected scenic runtime remains fully world-fixed 3D terrain, **no source-photo projection**. The CP007 optional experimental projection is not present. This is a scenic visualization, not a current-condition map, climbing simulator, route, real access claim or navigation product.

## Source terrain

The public 1 arcsecond Copernicus GLO30 digital surface model covers a bounded additional western region 4.79 × 5.74 km. Only two native COG windows (133,796 bytes total) were fetched. Provenance, SHA-256, exact source geographic transform and licence are recorded in `data/nuptse-dem-report.json`. This uses the same Copernicus attribution and rights statement as `COPERNICUS_DEM_NOTICE.md`. Native samples are ~27–31 m apart; the scene's 16.87 m mesh interval is oversampling, **not** an 8m survey or real subsource-resolution reconstruction. NASA NSIDC [HMA 8m DEM mosaics](https://nsidc.org/data/hma_dem8m_mos/versions/1) would be useful, but Earthdata access requires signing in; this checkpoint does not use it. A bounded 150m maximum residual and 8-cell edge blend prevent boundary jumps. The locally fitted bias of −10.03m is a relative offset, not a vertical datum conversion.

With a fixed 1/7 native sample holdout excluded from fitting, MAE against 4,676 reserved Copernicus source pixels reduces **12.125 → 3.891m** (67.9% reduction); interior 3,744 samples reduce 12.340 → 3.120m. These compare against withheld samples of the same DSM, not independent actual elevation truth. The source DSM may include changed snow and glacier surfaces. The actual raw fixed-view reserved ridge marks improve only slightly: 12.515 → 12.247 px RMS, with exact pose unchanged. These are marks within the same reference photo, not independent cameras.

## Material and lighting

Snow probability uses equal weighting of valid 2024-10-28 and 2024-11-07 Sentinel-2 SCL class observations, with date-disagreement reducing the color confidence. November 17 stays excluded from fitting. On 213,258 known three-date pixels, independent November 17 class-probability MAE is .2053 → .1549. This is a seasonal appearance proxy, not measured snow depth or current conditions. November 7 conditional RGB ratios continue to guide broad appearance, not calibrated albedo. The new terrain also contributes to source-normal incidence and the broad physical afternoon terrain-shadow estimate. Slope-aligned material fluting is purely **inferred physical shading**, not actual crevasse, glacier morphology or geological inventory. The shader preserves geographic terrain and no photos are projected in the runtime.

## Actual validation

`node test-lod.cjs`: 551,642 vertices, 1,026,872 triangles, 506,408 terrain vertices and 1,011,794 terrain triangles. 37,500 barycentric contact checks across source, modeled micro relief, old mountain, new Nuptse and western patches. New patch 5,000 contacts and exact source border; no duplicate coordinates, unexpected boundary/nonmanifold edges, or reversed triangles. Four virtual views maintain 1.65m eye height; mocked movement and drag work. This is **not real browser validation**.

Native EGL GLES3 uses the same JS-generated exact mesh, shader, physical camera and packed material textures, with software Mesa; all eight actual renders pass (four sibling views, matched+2m translation, wide+2m translation). Three of four prior sibling frames are pixel-identical; third naturally sees updated terrain (mean absolute RGB difference 2.43/255). See `cp008-render-validation.json` for source/candidate frame metrics/hashes and `proof/CP008-fixed-and-translated.jpg` for actual renders; matching raw PNGs are preserved separately. No hardware FPS claim.

The visible difference is **modest**, not a breakthrough in photorealism. Glacial valleys, sharp seracs/ridges, authentic close debris and material transitions remain insufficiently reconstructed. The actual geographic height improvement justifies retaining this as foundation; future work needs genuinely higher-resolution or multiview geometric source data and detailed source-informed physical close scenery rather than repeated photo projection.

Contains modified Copernicus Sentinel data 2024. Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
