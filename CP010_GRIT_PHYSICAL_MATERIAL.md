# CP010 — high-resolution physical moraine material

Selected fifth view, retaining the same virtual scene and authored CP009 debris object count. No real climbing access, route recommendation, current-condition representation, or navigation claim.

## Exact source data and measured-vs-modeled distinction

[Rock Ground](https://polyhaven.com/a/rock_ground), Rob Tuytel / Poly Haven [CC0](https://polyhaven.com/license). Public asset page says 1.5m width, API dimensions are 1500×1500mm; legacy API scale tag reports 2Mx2M and is not used. Five official **1K** JPEG diffuse, GL normal, displacement, roughness and AO maps have verified source MD5, SHA-256 and byte counts in `data/grit-material-report.json`. Raw actual diffuse image is `proof/CP010-rock-ground-source.jpg` with same source SHA. This is generic natural rock photoscan material, **not** Everest-specific imagery or an actual local pebble inventory. CP009's rights-verified glacier photo remains visual reference only; it is not embedded/projected in the scene.

Actual original 1024×1024 RGB color and 1024×1024 GL normal XY plus source roughness are stored in the scene, with 256×256 auxiliary ambient occlusion/displacement/roughness. The 1.5m physical width gives about 683 texels per meter in the full detail material, compared with the previous 256 samples at 2m width (128 texels/m). The two world-fixed UV fields share the same integer-hash spatial cross-fade between mesh and shader; repeated material is not a geographically mapped photo. Direct source diffuse color is linearized, normals perturb physical surface lighting, and source roughness and AO guide bounded dielectric response.

A 16.87 × 16.87m nested terrain patch at 0.06591m mesh spacing samples the generic CC0 displacement map at 1.5m width. Absolute **6.2cm** amplitude and placement are inferred; this is not a real sub-grid survey. The existing source-anchor center and old perimeter heights remain unchanged. Larger-scale CP009 moraines retain prior authored geometry, and the same 1,535 rocks and six ice slabs remain. Existing boulder faces receive physically scaled generic marble-cliff normal/luminance and mineral detail rather than gravel printed on them. Small modeled diffuse environment-light bounce and muted ice response are not measured BRDF/HDRI.

## Actual validation

`node test-lod.cjs`: 795,205 vertices and 1,244,273 triangles; 47,000 deterministic terrain contact samples, including 6,000 additional grit contacts (max contact residual 4.55e-13m). Grit mesh exact border within 0.0000153m floating-point quantization; maximum modeled displacement 0.062012m. All nine native moraine source anchors exact, zero unexpected boundary/nonmanifold edges, no reversed terrain faces; simulated movement 1.33m and five virtual 1.65m eye-height checks.

Nine actual native GLES3 software renders pass (shader compile/link and framebuffer results, not browser runtime or hardware FPS). **All six older actual sibling frames are pixel-identical** to CP009. New fixed, +2m translated and downward close physical eye-height comparisons to CP009 show finer actual source material and geometry; raw images preserved and hashed in `cp010-render-validation.json`. In a fixed downward crop, neighboring-pixel luminance differences increase from 6.04/6.46 to 14.83/15.68 (vertical/horizontal). This is a texture-contrast/detail diagnostic, **not** measured geographic/photo error or photorealism metric.

[Actual matched and translated comparison](proof/CP010-grit-fixed-translated.jpg). The close ground is markedly sharper than the old texture, but the full image is still visibly rendered with faceted modeled boulders, coarse distant terrain and incomplete real glacier morphology. No claim of lifelike realism.

## Exact selected portable

The 20,511,836-byte rebuilt standalone HTML is too large for straightforward connector transfer; the compressed exact selected `everest-cp010.html.gz` is 10,903,176 bytes. Tested losslessly extracting and byte-comparing against the exact runtime that passed Node and actual native render checks.

- Archive SHA-256: `12e3463118e42cbddad128d2e01c4433ff943c3c8fb6a6eb03515470d85f9f63`
- Unpacked HTML SHA-256: `9ab696f5d8aa95c4f841a0a62acc9ddf5c9b707c0864225f20d25ac1e9c31df4`

Extract the gzip with a standard archive tool, open the resulting `everest-cp010.html`, choose view 5. Or run `python3 build_portable.py` in this repository to generate the exact selected `everest.html`. The repo's historical direct `everest.html` remains CP009 as fallback until rebuilt; do not confuse it with CP010. The compressed CP010 is the selected physical scene. Actual browser runtime remains unverified.

Contains modified Copernicus Sentinel data 2024. Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
