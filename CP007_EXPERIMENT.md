# CP007: fixed-world source-photo appearance experiment (not selected)

**Decision:** retain the CP006 physical vista as the selected experience. This trial is a limited visual research artifact. The source photograph clarifies real cliff and glacier surface coloration, but it does not resolve coarse source geometry. Even after a bounded registration correction and perspective-correct source depth interpolation, the photograph and terrain do not agree sufficiently at the high ridge caps and lower glacier/valley. Transitions at +25m remain painterly. Do not describe this as photorealistic 3D reconstruction or promote the trial as the main experience.

## Verified source and implementation

The actual source is *Everest, Nuptse, Khumbu Glacier, Nepal, Himalayas.jpg* by **© Vyacheslav Argenberg**, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Everest,_Nuptse,_Khumbu_Glacier,_Nepal,_Himalayas.jpg), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Actual source thumbnail, identity and license: [VISTA_REFERENCE.md](VISTA_REFERENCE.md). The image is resized to 800×565, then the experimental source appearance is registered using bounded fixed source UV adjustments (max 28px horizontal, 23.62px vertical). Derivatives are clearly credited, and raw source remains unchanged. The photographer's exact pose is unknown; source lighting is baked into the image. No precise albedo or actual sub-DEM surface relief is recovered.

* Actual Mesa GLES3 source-pose depth pass on 880,160 existing geographic-scene triangles. Packed forward depth is 1m-quantized; source-space linear GL depth testing determines first visible surface. 1,127 reverse-source ray/terrain contact tests yielded 0.542m P95 discrepancy, consistent with quantization and finite raster grid.
* Source image sky, actual geometry sky, foreground, depth discontinuities, viewing incidence and coverage masks are source-pose masks. Source photo is sampled by projecting actual world coordinates into a **fixed** source camera transform; there is no camera-facing plane, billboard, panorama, source sky or source-projected geometry. Interpolate decoded reciprocal depth only on continuous source surfaces; at depth jumps use strict nearest-depth verification.
* Actual matched projected coverage: 300,654 nonzero pixels; zero actual geometric sky pixels modified. Source texture weight at most 0.90, retains physical illumination and reduced weight in geometric shadow, uses source-edge fade and fades from 12m to 45m observer offset. Physical material remains on all unsupported/hidden/foreground areas. Source projected image appearance is not physically calibrated albedo.
* 7 actual projection, 7 matched physical-off, 7 actual output source-weight, 1 unbounded diagnostic, 4 sibling and 1 source-depth frames passed, at 1.65m simulated eye height. 0/1/2/3m, 25m, 60m and +2m +0.16rad head-turn. All four older sibling views pixel-identical; at 60m appearance is exactly the physical scene, with zero source weight. 32,500 old geometry contact tests and terrain topology remain unchanged. Mock DOM controls/optional P toggle pass. Actual browser runtime remains unverified.

## Proof

* [Matched and larger translated comparisons](proof/CP007-matched-translation-comparison.jpg)
* [Short translations and actual per-pixel shader source weight](proof/CP007-short-walk-and-turn.jpg)
* [Bounded versus diagnostic unbounded source appearance](proof/CP007-fade-versus-unbounded.jpg)
* [Rejected and corrected registration examples](proof/CP007-registration-comparison.jpg)
* [Raw data support visualization](proof/CP007-projection-support.jpg), source depth and masks are not a rendered photo.
* [Actual source-weight and sibling regression report](cp007-projection-validation.json)

The earlier aggressive mask had obvious white gaps and thin projection lines, softened masks and continuous-depth interpolation reduce these. The bounded registration aligns some major ridges but is an approximate visual texture correction, not geometric camera calibration. A photo-detailed central crop is not proof of completed lifelike geometry. Further work should use independently corroborated source terrain/glacier shape and physical surface materials or true multi-view reconstruction instead of forcing a single reference image to cover unmatched surfaces.

No real-life climbing directions or location recommendations are supplied.

## Reproducing the optional trial

The 14.73 MB experimental portable is preserved losslessly as `everest-experimental.html.gz` because the uncompressed connector transfer exceeded its supported size. Run `gzip -dc everest-experimental.html.gz > everest-experimental.html`, or run `python build_portable.py` on the experimental branch. The extracted portable SHA256 must be `e3e031e0283a6744c7fcfb1a1bd60b6999fd3a5bd090d1f8ba81ef3510187029`. The branch's historical `everest.html` stays the original CP006 physical page until explicitly rebuilt; it is not an experimental output. In the extracted/rebuilt experiment, P toggles the trial only at viewpoint 4. Default remains physical.
