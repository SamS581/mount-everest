# CP087 — separate scenic cell activation contract (static only)

Following CP086's actual material-support incompatibility, **do not merge CP079 and CP054 as one continuous shared-shader terrain**. They may be treated as distinct fictional visual cells; each cell retains its own exact selected geometry, complete far context, material/shader, lighting configuration and verified virtual eye anchors. This is a source/code/static feasibility design for eventual delivery, not a new integrated viewer, GPU loader, real-time transition or physical route.

## Shared coordinate frame, discontinuous visual composition

Both original native renderers use the same approximate local metric frame (x/z horizontal, y up), generic original light, 800×450 proof images, 50° vertical FOV, zero nominal camera roll and 1.65 m virtual supported eye height. Ten archived camera basis checks (four CP038/079, six CP054 reanchored) form orthonormal forward/right/up bases under the original renderer convention. Measured historic-model discontinuity between their representative fictional eyes is **1,836.86 m horizontal**, **97.40 m model elevation**, and **107.25° yaw** (107.10° actual 3D forward-vector angle). Separate local source registrations and acquisition dates are not geodetic datum equivalence. No full-body avatar geometry or real traversal was validated. The modeled viewpoints are far apart and not matched image views. A direct interpolation, blended geometry or body movement would falsely imply a validated continuous path.

## Exact resource identity

The immutable source asset inventory was checked at the actual CP079 experiment/render commit `c748ba5405680205d869675dff1aa16d6111158f` and CP054 selected commit `10c2eab74a2676451131321b58224815abe4998e`: 14 common source-input files share byte-count and Git blob SHA at both snapshots (26,034,766 serialized bytes), seven additional common generation inputs/recipes identical. This allows **content-addressed immutable byte caching only**, not shared mutable material state or assumption of identical GPU texture uploads. Existing generated camera/contact-shadow inputs must pass independent exact restoration/actual baseline parity. The current CP079 restart has exact local generated raster/camera hashes; CP054 must independently verify its historical generated context before actual activation. CP079 exact source wrapper lives at its immutable experiment ref. CP054 retains the exact different CP044 template. No newly loaded CP054 mesh or new frame is claimed.

| Profile | Exact selected context | Vertex + index + color bytes |
|---|---|---:|
| CP079 | Original CP038 + exact local 90 m inferred scan-derived relief (actual affected area smaller); prior near/far context, original 42 km clip | 122,537,364 B |
| CP054 | Exact lower native 4 m dated source and prior CP041 wider 300 km modeled far context (260 km camera clip, log depth and separate far haze); CP044 dated debris material branch | 166,153,320 B |

Both resident raw geometry lower bound 288,690,684 B (275.32 MiB), **before** decoded textures, renderer/driver overhead, geometry replication, temporary buffers, code, CPU/GPU dual copies or allocations. These are exact logical byte sums, neither working-set nor hardware/FPS measurements. No claim of mobile/browser capability. Far geometry cannot be dropped or shared between cells unless actual independent matching proves appearance unchanged; preserve full original context first. Later actual memory profiling can choose whether to stage both profiles concurrently at sufficient resource capacity or leave current active scene intact while externally preparing candidate, not force an unverified streaming LOD.

## Proposed cell switch

Use independent explicit scene selection (no promised continuous geographic transition). Prepare complete target descriptor/assets off the active renderer; verify exact buffer SHA triple, immutable original shader/wrapper and source entries, frozen camera descriptor, generated context and independent actual native reference parity. Only then atomically activate the whole target context at its existing supported eye state; prior profile remains unchanged if verification/load fails or asynchronous request becomes stale. Do not combine geometry, use the other material, crossfade the two physically different worlds, or fake continuity. No new gameplay/interface implemented. Minimal eventual destination selection can keep the immersive focus, but user-facing form and real-world activity controls are not part of this proof.

The [static contract verifier](test_cp087_profile_contract.py) independently checks byte-count arithmetic, ten actual archived camera orthonormal bases and discontinuity, and **11 simulated digest-record / missing-attestation / stale-request rejection cases** plus simulated exact descriptor activation/return. These are deliberate state-contract fixtures, not new data loads or native output parity. Actual renderer/device tests are still required; no stage selected as a new default. Previous CP022, CP016 and all optional profile assets are unchanged.

Next actual proof would require separately authorized exact CP054 restart restoration, full descriptor/generated-source hashes, two independent old native frame reproductions and a tested loader that keeps each exact drawable context intact, followed by actual model-level activation and return comparisons; any image mismatch rejects rather than modifies either native scene. No real-world access, climb instructions or current conditions.

- [Exact manifest with snapshot/blob identities](data/cp087-cell-profile-manifest.json)
- [Exact static test result](data/cp087-contract-test-report.json)
- [Archived snapshot file metadata](data/cp087-snapshot-metadata.json)
- [CP086 material incompatibility](CP086-GEOMETRY-MATERIAL-COMPATIBILITY.md)
