# Source provenance and rights

**Redistributed terrain data**  
Mapzen Terrain Tiles, access December 29, 2026: https://registry.opendata.aws/terrain-tiles/  
Source formats and license obligations:  
https://github.com/tilezen/joerd/blob/master/docs/formats.md  
https://github.com/tilezen/joerd/blob/master/docs/data-sources.md  
https://github.com/tilezen/joerd/blob/master/docs/attribution.md

Global SRTM and GMTED2010 terrain data courtesy of the U.S. Geological Survey; global ETOPO1 terrain data: U.S. National Oceanic and Atmospheric Administration. Mapzen / Tilezen distribution source acknowledged. The exact source composition by pixel is not independently verified; no unsupported claim of a particular surveyed terrain product is made. The original four Terrarium PNGs are not stored in the repository. Their decoded elevation grid is modified by selection of every second pixel and integer-meter rounding. Attribution is reproduced in the offline viewer and report. See upstream source/license terms for any additional rights requirements.

The Terrarium decoder is `R×256 + G + B/256 − 32768`. We retain north-up source tile order. The local projection approximates distance near the center at one meter per metric unit and uses no vertical exaggeration. Coordinates identify source bounds and fictional render checks, not an itinerary.

**Visual references only (not copied/embedded)**  
- NASA Earth Observatory, *Close-Up of Mount Everest*: https://science.nasa.gov/earth/earth-observatory/close-up-of-mount-everest-149632/. Near-nadir astronaut photograph, Expedition 66, December 12, 2021. Used to understand dark exposed rock/debris adjacent to bright snow.
- NASA Earth Observatory, *An Astronaut's View of the Himalayas*: https://science.nasa.gov/earth/earth-observatory/an-astronauts-view-of-the-himalayas-144355/. ISS photo ISS053-E-357550, December 11, 2017. Used to understand broad snowed ridges and valley contrast.
- NASA Photojournal, *Space Radar Image of Mount Everest*: https://science.nasa.gov/photojournal/space-radar-image-of-mount-everest/. Used as regional visual context; does not define current seasonal snow conditions.

No photographic reference pixels or copyrighted music are embedded. The texture/shading code is authored inference rather than a photograph-backed texture. Actual proof images are generated render framebuffer outputs and inherit the terrain data attribution. No claim of NASA, NOAA, USGS, Mapzen or Tilezen project endorsement.

**Candidate next data source (not acquired or redistributed)**  
Copernicus DEM GLO-30 (2021): https://registry.opendata.aws/copernicus-dem/ and https://copernicus-dem-30m.s3.amazonaws.com/readme.html. Verify location availability and exact license/attribution before adding. For imagery-based appearance, register public Copernicus Sentinel-2 or USGS Landsat data only after reviewing terms and source accuracy.

## CP002 source additions (December 29, 2026)

The source mosaic expands from four to sixteen Mapzen Terrarium tiles using the same provider, zoom and vertical conversion. All source tile URLs and hashes are in `data/lod-report.json`. The four previous sources are verified unchanged. Central source samples are retained at the native approximately 33.75 m metric approximation, while the outer ring uses every fourth source pixel (approximately 135 m). Source heights remain unchanged except for nearest-integer-meter storage. Shared seam fan center heights also come from the exact source pixel. Native gradient normals are quantized and broad shadows estimated from a 6.5 km DEM ray horizon; neither is a ground-truth measurement.

**Actual CC0 photoscanned material assets (generic, not Everest photographs)**

- [Snow 02](https://polyhaven.com/a/snow_02), Rob Tuytel, 2 m material width, CC0.
- [Rocks Ground 01](https://polyhaven.com/a/rocks_ground_01), Rob Tuytel, 2 m material width, CC0.

License: [Poly Haven CC0](https://polyhaven.com/license). These are source material maps, not panoramas or photographs of the Everest scene. 1K source diffuse and GL normal files were retrieved from the authenticated asset's public file listing, with source sizes, MD5/SHA-256 and original URLs verified in `data/materials-report.json`. Stored material derivatives are downsampled to 256 × 256, diffuse converted to luminance, two normal channels retained, packed into RGB8, and projected onto the physical scene using triplanar blending at the stated 2 m scale. Non-measured placement is inferred from elevation and terrain slope, not a photograph-registered snow/debris map.

3D assets from Poly Haven (https://polyhaven.com), free and CC0 thanks to donations: https://polyhaven.com/support-us

The three small scenic patches are generated geometry: locally modeled drift relief, angular rock positions and shapes, and approximate projected/direct/contact shadow fields. They are not actual observations of rocks, crevasses, ice thickness, wind direction, hazards, or safe locations, and must not be used as an ascent route. The surrounding terrain elevation data and the added inferred local geometry are distinct. No source photographs of the real location were copied.

## CP003 source-guided material experiment

- [Copernicus Sentinel data rights](https://dataspace.copernicus.eu/terms-and-conditions) and [public Sentinel-2 L2A COG registry](https://registry.opendata.aws/sentinel-2-l2a-cogs/). Contains modified Copernicus Sentinel data 2024. Scene source: Sentinel-2 L2A COGs, Element 84 Earth Search. Source STAC items, source asset URLs, raster-band metadata and exact regional crop hashes are preserved in `data/satellite-acquisition.json`.
- Four Sentinel-2A tiles per date: November 7, 2024 training and November 17, 2024 held out. Crops align to the outer Mapzen tile-edge bounds in EPSG:3857 at 512 × 512 resolution using GDAL COG overviews and HTTPS range reads. The scene classification layer is sampled nearest-neighbor; spectral and true-color channels are bilinearly sampled. Full satellite scenes are not bundled. The public true-color proof crops are display images and may saturate bright snow. The holdout is a separate observation, not a representation of identical weather or surface conditions.
- Source-defined snow and nonsnow classes are used to infer a bounded snow probability with confidence; masked/shadow/cloud pixels fall back toward the procedural material. Source RGB bottom-of-atmosphere reflectance is scaled according to STAC band metadata, normalized by a simple source incidence estimate, expressed as relative tint no more than 0.55–1.45 and applied at broad scale. This is NOT calibrated surface reflectance, recovered BRDF, or a geometrically registered ground-level photo. Nearfield 2 m photoscan materials and 3D proxy rocks still use inferred placement.
- Solar azimuth/elevation from the November 7 source metadata selects the illustrative sun and broad terrain shadow direction; the height-varying optical depth and scattering tint are an artistic model, not a calibrated atmosphere or measured current visibility.
- Evaluation is the later satellite classifier's snow/no-snow agreement, not absolute ground truth or held-out ground image comparison. The analytic baseline has no shader FBM noise. Seasonal changes and classifier errors contribute to discrepancies.

## CP004 local visual interpretation and source detail

- Public Copernicus Sentinel-2A L2A crops from the same 2024 dates, now a 256 × 256 local crop at approximately 20 m ground spacing (EPSG:3857 grid). The classifier, green, SWIR16 and NIR bands are used with the recorded scale/offset; only valid classes and sufficiently positive reflectance participate in the spectral inference. The independent later scene is never used for training. Exact source asset locations, crop geotransforms, and crop hashes: `data/local-snow-acquisition.json`. Contains modified Copernicus Sentinel data 2024. Source: Sentinel-2 L2A COGs, Element 84 Earth Search.
- Both observations mark the immediate scenic center unknown/shadowed; this excludes a scientifically supported near-rock or glacier morphology inference. Local 67.5m-scale drifts, 8.44m nested centimeter roughness, rock placements, dirty-snow modulation and specular response are authored visual approximations. Their generic CC0 source materials remain Snow 02 and Rocks Ground 01, used at 2 m scale with rotation/blending, not a claim of snow thickness or precise physical albedo.
- The finer mesh preserves actual source DEM anchor heights and stitched borders. The camera's fine mesh contact is a virtual visual result and not an assessment of real-world location accessibility.

## CP005 alternate public source terrain and finer mountain appearance

- GLO-30 public COGs, Copernicus release 2021, exact two small native 1-arcsecond crop hashes and geotransforms in `data/mountain-dem-report.json`. Source licence and required attribution/legal notice [COPERNICUS_DEM_NOTICE.md](COPERNICUS_DEM_NOTICE.md). Data vertical reference EGM2008; older local source may differ. The local -5.00 m median bias is not a datum transformation. Source dates/material surfaces differ; native source is oversampled for rendering at 16.87m lattice; not measured at finer spacing. Fixed source subset withheld before interpolation. The patch is a visual reconstruction and not endorsed, for navigation or survey use.
- Four public Sentinel-2 COGs per source date, near 10m scale in a 512² crop. Measured reflectance relative to source class medians and bounded topographic illumination correction; scene classification gates unknown/shadow and invalid reflectance. The later date remains wholly withheld from fitting. Source satellite derivative is separate from model geometry and no actual glacier morphology is inferred. Contains modified Copernicus Sentinel data 2024, Element 84 Earth Search.
- Generic weathered cliff scan [Marble Cliff 06](https://polyhaven.com/a/marble_cliff_06), Amal Kumar, [Poly Haven CC0](https://polyhaven.com/license), actual 8.1 m scan width, verified 1k asset hashes and derivative hash in `data/cliff-material-report.json`. The imagery is not an identified local Everest cliff. Relative luminance and orientation-aware normal blend in rendered terrain remain illustrative. General landscape context reference: [NASA Earth Observatory Close-Up of Mount Everest](https://science.nasa.gov/earth/earth-observatory/close-up-of-mount-everest-149632/), visual context only, not embedded or used as a route.

## CP006 scenic composition, western native source and lighting

- © Vyacheslav Argenberg, *Everest, Nuptse, Khumbu Glacier, Nepal, Himalayas.jpg*, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Exact Commons source link, thumbnail checksum and attribution in [VISTA_REFERENCE.md](VISTA_REFERENCE.md). The resized reference comparison/overlay labels credit and transformation. The image informs the virtual scenic composition only; CP006 physical renderer does not include or project it. Its camera position is not precisely provided; pose and source contour agreement are approximate. The scene is not an access recommendation or actual route.
- Bounded western visual terrain patch is 4,617 actual previously available Mapzen raster samples, not extra finer DEM measurements. All source tile hashes confirmed; shared native and previously retained coarse samples agree exactly.
- Same November 2024 separate-date source Sentinel-2 visual material, regional western crop. Reference photograph date differs. Two actual October observations were audited for seasonal changes; no fabricated debris, no layer claimed as exact photo conditions. Contains modified Copernicus Sentinel data 2024, Element 84 Earth Search.
- Example afternoon illumination assumes the unverified 2009 EXIF clock is Nepal local time, supported only qualitatively by the reference description "late afternoon sun"; approximate astronomical Sun and DEM shadow estimate, not measured current local solar or weather conditions.

## CP016 optional historical 1984 study

Owen King (2023), *Digital Elevation Model (DEM) generated from 1984 aerial photographs over the Western Cwm of Mt Everest*, v2, DOI https://doi.org/10.5281/zenodo.7529395, CC BY 4.0. Exact publisher file 1984_AP_DEM.tif, MD5 a374ce38bc967b2b22d7533ce3515937. Modified by invalid-value masking, projected world registration, empirical offset (not datum conversion), resampling and blending to broad current source context. Separate historical optional scenic study, not real modern conditions or operational climb route. Source and measurements documented in CP016_HISTORICAL_TERRAIN_STUDY.md.

## CP017 near-native modern optical contrast

Contains modified Copernicus Sentinel data 2024. Sentinel-2 L2A Earth Search green/NIR 10m, SCL 20m, regional output 10.124m world scene spacing. Training October 28 and November 7 2024; November 17 wholly held out. Contrast/validity transformations in prepare_cp017_native_contrast.py and exact public-source asset metadata/hashes in data/cp017-native-acquisition.json. Approximate surface appearance, not measured intrinsic illumination-free albedo, photographs of current conditions, or geometry/navigation data.

## CP019 generic rock scan scenery

Poly Haven CC0 1.0: Rock 07 and Rock 09 (Jenelle van Heerden), Stone 01 (Dario Barresi, Rico Cilliers). Official exact small glTF mesh and 1k diffuse/ARM asset hashes in data/cp019-rock-scan-acquisition.json. Source shape LOD clustering, source vertex texture/AO sampling, muted grey-brown inferred visual adaptation and fictional scaled placement. Not site-specific measured Everest geometry, geology or reflectance; not a real navigable route. Source visual reference attribution CP009_REFERENCE.md, no photographic projection.
