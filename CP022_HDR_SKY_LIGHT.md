# CP022 — selected normal-day generic HDR sky and environment lighting

The preceding modern landscape used interpolated analytic blue sky colors.
Two actual generic pure-sky HDRIs from Poly Haven (Greg Zaal original/
photography, Jarod Guest sky edits/processing, CC0 1.0) were acquired from
official public download endpoints. Exact raw files (2048×1024 RGBE), SHA-256,
size and source pages are included. API metadata was inaccessible, so the
checksums are local acquisition hashes rather than publisher-provided ones.
These are **generic skies**, not local Everest or measurements of its weather.
Only the upper hemisphere is used; no land, mountain photograph, or
geographic backdrop is projected. The source sun azimuth/elevation is
reoriented to the existing illustrative scene sun while preserving the
horizon. Existing physical geometry, material maps and direct-shadow
visibility remain unchanged.

The source solar radiance and integrated diffuse irradiance are separated.
Normalizing to the preceding flat illuminated scene exposure gives a
fixed source scalar, not a fit to the held reference photographs. A 9-term
low-order irradiance fit evaluated over 64 independent direction samples gives
mean absolute normalized radiance errors of 0.00221 (normal day) and 0.00231
(alternate western sun), vs six-direction interpolation 0.02926 / 0.03178.
This is an irradiance approximation check against numerical integration of the
same source HDRs, not outdoor physical measurement. Direct shadows and AO are
retained; the source-derived sky/horizon color also informs approximate aerial
perspective. Raw source, the transformed display atlas, source code and
scientific limitations are in data/cp022-sky-acquisition.json.

The first full HDR trial makes the ordinary scenery sky and sunlight more
credible, but its generic late-afternoon source washed out the western vista.
Independent scenic reference clear-blue patches have median B−R differences
0.455 and 0.337, while the trial sky values are 0.220–0.251 for ordinary
views and 0.184 for west. The prior sky on those ordinary views was
0.341–0.357 and west 0.255; different exposure, viewing direction and cloud
conditions mean these are **not exact photo-render errors**. The independent
photos were not used to calibrate source colors. One source-chromaticity
preserving tone-map trial intensified blue to the point of appearing
unrealistically saturated in brighter source sky directions. It is archived
but rejected, and the western source replacement is likewise rejected.

**Selected:** first normal-day source sky/radiometric lighting only. Nine
fixed/translated ordinary and moraine views match the first trial **exactly**.
Two western fixed/translated views match CP019 **pixel-for-pixel**. Ordinary
land-only mean RGB change is modest (2.1–2.94 units/255), and clouds and
environment lighting are the principal visible gain; coarse mountain slopes
and the simulated terrain still plainly fall short of lifelike realism.
All eleven selected native EGL shader/framebuffer checks pass with zero GL
errors. Actual browser/device performance remains **unverified**. The
mocked DOM/GL input, actual portable JS and >53k geometry/contact checks
passed; mesh bytes, indices, scan-color bytes and shadow raster exact.
CP019 prior portable, optional CP016 historic and CP021 dated lake native
study remain exact and separately reproducible; no real access, route or
climbing advice is intended.

## Exact compact update

Download everest-cp022-update.zip (approx 632 KiB). Extract beside the
CP019 portable or another folder; run Python 3 with the CP019 file path:
`python apply_cp022_update.py /path/to/everest.html`. It verifies the input
hash and writes a separate everest-cp022.html with the specified output hash.
The extracted ZIP applied successfully to the exact old portable and yielded
byte-identical output to the independent complete source build.

- CP019 input SHA-256: a48e13428cf55b46776655e452b90413c965c607e9a5acbdc3b708447f2012fb
- CP022 output SHA-256: 8f45a56f897c0d605e0546dc32898c7fbad878b6c5669c1377200394c3e2624a
- Update ZIP SHA-256: d1685706a2212416e398d5b5573947c90092e1ae9b4d0bf48ba62a85faab8df4

To build from the repo instead, run `/usr/bin/python3 build_cp022_day_template.py`
and `/usr/bin/python3 build_cp022_portable.py`; source data are local.
`node --max-old-space-size=2300 test_cp022_day.cjs` checks the actual
selected packaged entry via a mock browser and writes exact geometry buffers;
`LP_NUM_THREADS=2 /usr/bin/python3 render_cp022_day_egl.py` plus
`--vista` and `--moraine` generate actual native proof. The first and
second trial frames are preserved separately in proof/ and the experiment
history. See data/cp022-day-validation.json, data/cp022-day-node-report.json
and data/cp022-visual-validation.json. Do not interpret the experience as
an actual climbable or currently surveyed route.
