# CP030 — optional adaptive 1984 native terrain study

A genuine **dated historical geometric detail improvement**, selected
as an optional native-render study only. Current CP022/CP019 modern
and CP016 original historical portable remain byte-identical, as do
CP021/CP024 dated visual studies. No browser/interactive claim for
CP030. No current terrain or conditions, actual access/route, ascent,
expedition logistics or safety guidance.

The exact public Owen King (2023), CC BY4.0 *Digital Elevation Model
(DEM) generated from 1984 aerial photographs over the Western Cwm of
Mt Everest*, v2 DOI https://doi.org/10.5281/zenodo.7529395 was restored:
15,776,261 bytes, publisher MD5 a374ce38bc967b2b22d7533ce3515937
and SHA256 1ec33d274ec9d06e7d7522c5f402a61c908cfbcdb3bab5eb25359aaed22e1952.
Source original approx 1.999m spacing, 1984 photograph-derived surface
with stereo artifacts and uncertain vertical datum. The prior CP016
4.218m mesh is reconstructed exact (geometry hash
d1d740d41077a37bbf4f5f6097f3faf36b42c5cdac67b3df443b8788432bff6a).
The earlier empirical offset, source valid mask, dated context and
outer fade retained; this is NOT proof of modern stability or datum
conversion.

## Actual adaptive source fidelity
Full interior support, source omitted-relief and world distance
criterion select 765 coherent 16×16-cell tiles, 195,840 cells (19.984%
of earlier historic central cells). Refine to **2.109m warped regional
mesh**, not claim exact raw native sampling. 15,654 adjacent transition
cells stitch at actual shared midpoints. Every original 4.218m anchor
XYZ preserved exactly, all old outer faces unchanged, 16,056 exact
replacement-region boundary edges. All new projected areas positive;
same original camera region preserved. 594,793 accepted new source
vertices, 711 isolated >8m residuals omitted to retain old surface;
maximum excluded difference 39.25m illustrates source stereo noise.
Final mesh 1,657,751 vertices / 3,314,480 triangles; exact geometry
SHA256 cece23cd59072fd1afdc1e652fef98f8f9c7a2c27a0c994727cf655c5bd4597b.

At 17,913 predeclared random source-native locations in refined cells,
actual triangle interpolation error versus the same historic source
decreases 1.1449→0.9395m MAE (17.94%), p95 3.476→2.938m. Across
62,011 supported nontransition locations old 0.7002→0.6408m MAE.
This is same-source interpolation fidelity, **not independent survey
accuracy**, current terrain, historical material accuracy or evidence
of physical access. Actual old source height and broad shade estimates
retained on camera views; geometric normals updated in refined region.

## Four actual selected geometric proofs
Original CP016 baseline reconstructed all four images pixel-exact.
Adaptive geometry-only same shader and same 1.65m fixed/+2m
translated views yields finer face relief and edge detail (2.82–2.98
mean RGB /255 change, 10.38–10.90% pixels with >5 change; not
photographic error). Visible source stereo striping remains and generic
materials/near scene are not photoreal. The improvement is modest
but genuinely source-supported historical geometry.

Separate material-only experiment on exact adaptive geometry used
prior licensed generic Poly Haven CC0 Snow 02 (Rob Tuytel, 2m),
Rock Ground (Rob Tuytel, 1.5m) and Marble Cliff 06 (Amal Kumar,
8.1m), physically triplanar source scales, source slope/concavity
from dated terrain rather than current optical maps. Inferred
snow coverage remains explicitly unmeasured. The 4 actual material
renders show washed-white mountain walls and visible artificial
streaks; **material alternative rejected**. The optional selected
study retains CP016's earlier generic physical appearance and
does not claim actual 1984 colors.

All 12 actual native EGL images (4 original, 4 adaptive, 4
material candidate) compile/link, render zero GL errors. Verified
11/11 prior modern sibling renders byte/pixel-identical. All prior
portable hashes exact: CP019 a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb,
CP022 8f45a56f897c0d605e0546dc32898c7fbad878b6c5669c1377200394c3e2624a,
CP016 7a3249ee3e6b419499cc24be6028a954e394fe2aeaed3a9867fabb12449e729e,
CP022 update d1685706a2212416e398d5b5573947c90092e1ae9b4d0bf48ba62a85faab8df4.

## Reproduce optional native proof
Retrieve the exact CC BY4 author TIFF (no other source), from the
publisher file link
https://zenodo.org/api/records/7529395/files/1984_AP_DEM.tif/content
as cp016-historical-dem-v2.tif in repo, verify SHA256 above.
Reconstruct existing source and separate native proof:
```sh
python3 build_portable.py
node test-lod.cjs
/usr/bin/python3 build_cp016_historic_mesh.py fine
OPENBLAS_NUM_THREADS=1 /usr/bin/python3 build_cp030_adaptive_historic.py
LP_NUM_THREADS=2 /usr/bin/python3 render_cp030_geometry.py fine --compact
```
This writes the separate native camera/geometry files and four
actual 800×450 PNGs; no change to historical portable or current
scene. Use previous CP016 visual-viewer instructions for the older
optional portable; CP030 is separate native proof only. Python NumPy,
SciPy, GDAL, native Mesa EGL/GLES3 and Node dependencies per existing
repo. Rejected alternative and full evidence are on the experimental
branch. No near-lifelike or hardware/browser speed claim.
