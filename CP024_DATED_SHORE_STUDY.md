# CP024 — optional dated glacial lake shore visual refinement

This is an optional **native-render scenery study** on the separate CP021
late-2024 source-associated optical lake footprint, not an interactive
modern default. The same actual water vertices/triangles and estimated
plane, inferred basin, outer geographic terrain, reflective scene geometry
and prior source footprint remain unchanged. Original vertices and all retained
terrain indices are byte-exact. The selected scene's upper 40% of pixels is
identical in all three matched comparisons, showing that the skyline and sky
have not been beautified or relocated to improve the foreground.

A bounded 84.37 × 50.62 m dry-bank-model refinement replaces 480 coarse
inferred local triangles with 121,920 fine triangles, physically scaled
0.264 m mesh spacing and maximum 0.19 m sub-source relief. It uses actual
generic CC0 Poly Haven Rock Ground 1.5 m height/normal/color material and
330 generic real scan rock instances (Rock07/Rock09/Stone01; provenance
as CP019) totaling 175,627 triangles. All scan placements have some embedded
lower vertices; maximum remaining lower-vertex gap 7.8 cm. Exact 64 original
perimeter edges, consistent triangle orientation and projected area 4270.623
vs 4270.649 m² (difference 0.026 m²). No modification to the original
9,966 water triangles/vertices or inferred plane (estimated 5309.8 m in
the coarse geographic scene, not measured lake elevation/depth).

Source context is **mixed**, not a surveyed bare bank. The bounded nearfield
contains 40 optical scene cells (10.12 m resampled grid, SCL native 20 m);
35 lie outside the frozen two-date water intersection. On Oct28, 21 are
class 5 bare/nonvegetated, 8 water and 6 snow; Nov7 classifies all 35 as
snow; whole reserved Nov17 marks 25 bare and 10 water. This supports a
qualified partially bare late-October *interpretation*, not a claim that
every modeled dry point is actual dry rock or that this is the current bank.
The wetness/dry material transition, rock placements and all small relief
are generic visual inferences informed by real glacier/pond reference images,
not a physical survey or geological classification. CP021 footprint and
source dates remain the only water outline evidence. Contains modified
Copernicus Sentinel data 2024. Regional Argenberg CC BY4 source proof
(reference-argen-khumbu-glacier.jpg) and scientific descriptive context in
CP024_SHORE_PREFLIGHT.md guide general irregular rock/debris/pond morphology;
neither photograph nor publication content is projected onto terrain.

Actual scanned triangle projected-height field supplies local directional
sun visibility and approximate ambient contact. Of 175,627 scan triangles,
7,747 hit a 512² height-raster center; 3,823 local raster pixels are in
shadow, 4,517 have AO <0.85. Against 258 independent ray/triangle tests
(21 actual shadow hits, class imbalance important), binary agreement 98.84%,
mean proxy visibility error 0.02527. This is a local geometry approximation,
not independent measured real-world irradiance. Existing CP022 generic
sky, direct/diffuse source light, and actual mirrored 3D scene reflection
are used for both baseline and candidate. Wet-bank darkness/rough sheen
is modeled from terrain height above the estimated plane, not inferred
water table or real depth.

The first predeclared further-west fictional pose was occluded by its
modeled foreground ridge and showed essentially no water; those actual
baseline/candidate/reflection frames are preserved, not selected as the
lake showcase. A subsequent **pre-render geometric screen** selects the
farthest-west virtual composition where >10% of sampled projected rays
show visible water and >15% intersect foreground within 15m. The selected
screen estimates 11.8% visible water, 33.7% near foreground; no candidate
geometry or lighting changed to reveal it. Camera positions are fictional
scenic compositions, not actual access points. Fixed and ±2m translated
baseline/candidate poses are identical within each pair, actual original
ray eye clearances 1.65001 m and refined ground clearances 1.634, 1.661,
1.687 m; no physical-access or safe-footing claim.

All 24 actual raw baseline/candidate/reflection frames (initial and
screened compositions) are archived. The three selected visual comparisons
show real terrain reflection, more believable brown/grey foreground rocks
and grit than the earlier flat pale model. Lower-third mean paired RGB
difference 60.5–68.1/255 (not a reference photo accuracy metric); upper 40%
exact. Broad far mountains are still visibly smooth/blurry; the small
bright bank-transition lines and simulated shallow shore remain imperfect.
No photoreal or measured depth claim. CP022 modern, CP019 fallback,
CP016 1984 optional and CP021 prior dated lake are untouched. Browser and
interactive scene not tested or claimed here.

## Reproduction

Recreate original CP019 geometry buffers with `python3 build_portable.py`
and `node --max-old-space-size=2300 test-lod.cjs`; preserve original runtime.
Run `/usr/bin/python3 build_cp021_lake_mesh.py` from source footprint, then
`/usr/bin/python3 build_cp024_shore.py` and
`OPENBLAS_NUM_THREADS=1 /usr/bin/python3 prepare_cp024_contact.py`.
`/usr/bin/python3 choose_cp024_scene_camera.py` independently checks the
geometric camera screen. Source CP022 sky and selected template already
included (rebuild via build_cp022_day_template.py if needed). Then
`LP_NUM_THREADS=2 /usr/bin/python3 render_cp024_shore.py --baseline --screened-view`
and `LP_NUM_THREADS=2 /usr/bin/python3 render_cp024_shore.py --screened-view`.
No real navigation, safe climb access, or survey guidance implied.
