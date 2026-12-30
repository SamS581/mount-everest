# CP042 — actual native sampling QA and optional four-pass preview

Prior CP041 broad dated virtual panorama and all previous selected/default source geometry, material and atmosphere files remain exact. This is a presentation QA pass only, no new geography, elevation, current conditions, real-world route/access or safety claim. No browser runtime or hardware performance validation.

## Predeclared causal QA (rejected material filter)

Four frozen native CP041 highest-model views from two opposite compass sectors and their ±2m translated companions. Original 800×450 actual frames in CP041. Render four independent same-pose 1600×900 native images of the exact original shader and four actual binary depth-respecting masks identifying terrain distance 800–16,000m. Erode mask 2 pixels to avoid silhouette boundaries, leaving ~79k–97k pixels per view. Actual reference: downsample 2× original tonemapped native framebuffer in presumed display-sRGB linear light; not real photographic data or pre-tone-map radiance. Original low-res residual 1.6817–2.4633/255 mean absolute channel.

Test analytic footprint-aware approximate filtering of inferred albedo procedural noise versus inferred finite-difference normal relief, then combined. World footprint max norm dFdx/dFdy evaluated outside branch; frequency attenuation smooth over 0.35–1.1 lattice units, spatial mean of folded noise estimated independently from 400,000 simulated cubic-interpolated uniform lattice values, no fit to rendered colors. Genuine source geometry/maps/textures/lights unmodified. Albedo/normal diagnostics demonstrate both procedural families affect grain, but their simple footprint filters also change broad material signal. Combined filtered MAE vs fixed original 2× reference 1.7943–2.9257/255, worse than original. Candidate's own 2× reference differs from frozen original reference 1.056–1.490/255 average. Even though it reduces its own sampling residual, **reject these signal-altering procedural filters**; not selected. All exact actual frames and metrics archived separately.

[Actual causal material crop](proof/CP042-causal-material-crop.jpg) and [matched diagnostic filtering views](proof/CP042-matched-sampling-qa.jpg).

## Selected optional four-pass native preview

No material filtering. Four actual 800×450 per-camera projection samples at quarter-pixel offsets (-.25,-.25), (+.25,-.25), (-.25,+.25), (+.25,+.25), shifted terrain clip coordinates and matching sky ray offset. Same geometry, material source texture, original derivative behavior, light and atmosphere. Average the actual tonemapped framebuffer pixels in presumed display-sRGB linear light after render; **not averaging true scene radiance before tonemapping**. Pose and geometry unchanged, no ghosting or temporal accumulation from previous frames.

All 16 actual native per-sample frames passed zero GL errors. Optional average compared to earlier independent actual original 2× render/downsample reference in the identical eroded distant-interior mask, 4 poses:

- Original residual 1.6817/255 to four-sample 0.1922/255 (88.57% reduced sampling discrepancy)
- 1.7056 to 0.1936 (88.65%)
- 2.2925 to 0.6376 (72.19%)
- 2.4633 to 0.6550 (73.41%)

Translated pair residual differences (subtract each pose's independently rendered supersampled reference; compare residuals, not raw pixel motion) 1.1816 to 0.1929/255 (83.67% reduced) and 1.9611 to 0.4785 (75.60%). These are within-render sampling discrepancy and translated residual stability proxies, **not photo error, actual geographic accuracy, perceptual survey, or hardware/native FPS claims**. Actual images show grain reduced while retaining original material response much better than overly flattened procedural filter. Scene still obviously digitally modeled; no lifelike claim.

[Actual matched four-pass view proof](proof/CP042-jitter-matched-comparison.jpg) · [1:1 detail comparison](proof/CP042-jitter-detail-crop.jpg). All 16 unaveraged raw per-sample PNG frames retained and four exact averaged PNGs, actual sample SHA256 hashes in data/cp042-jitter-validation.json. Four unmodified native prior general scenery camera rerenders are pixel/raw-byte identical to CP041; exact CP041 geometry hash, CP040/CP037/CP038 geometry, modern CP019 geometry/CP022 portable HTML hashes verified. Previous packages unaltered.

The optional native preview CLI render_cp042_quality_preview.py runs four real passes and combines them for the four independently validated poses. --all-high permits other predeclared virtual panorama poses (presently not independently tested in four-pass mode). --reuse verifies matching report/count/resolution and reproduces four actual selected averages byte-for-byte from existing checked sample PNGs. This is explicitly a more expensive offline/native **preview** sampling option, not an interactive renderer performance promise.
