# CP082 — source-supported broad landform audit (unselected)

The goal was a coherent previously untouched 8 m stereo-source region occupying at least 36,000 (10% of an 800 × 450 frame) actual source-qualified pixels in a fixed and a translated virtual view. The prior source-quality and same-location relative consistency gates were held: adjusted source class 1, source expected error ≤10 m, absolute registered difference ≤140 m, local common-bandwidth correlation >.97, absolute median <40 m, p90 <140 m, ≥90% raw discrepancies ≤140 m, ≥80% unprotected qualified cells and the existing prior rectangles protected. These are product consistency / fitting-source tests, not absolute survey accuracy. Dated stereo source 2002–16, CC BY 4.0, https://doi.org/10.5281/zenodo.24483836; no current condition or access implication.

## Findings

- The archived CP051 pre-selection actual mask aggregate counts (north/east/south/west, then translated north/south) were 101119/115570/59031/35622/99186/58848 uncovered mid/far pixels. These were previous geometry actual diagnostics, **not** updated final CP051 source masks. They cannot establish a single contiguous source-qualified region or subtract later geometry updates accurately.
- The three selected 2400 m source regions had respective fixed prior qualified ray counts 11934/17071/11361. No individual old selected region satisfies the new 36k criterion. New coverage cannot be asserted by merely summing overlapping candidates or subtracting these counts from the prior aggregate.
- The exact CP051 candidate archive inventory contains three **fixed** cardinal world-coordinate sets only, no updated translated world-coordinate equivalents. Their three archives total approximately 3.45 MB; prior six-coordinate-set archives total approximately 5.33 MB. They are insufficient alone because the corresponding original full source DEM/AUX member pairs are not present in the retained working directory; previous bounded crop footprints are protected. A new source crop or newly rendered diagnostics was outside this checkpoint's approved scope. No ZIP bytes downloaded for this insufficient test.
- CP054 already selected native 4 m source geometry for the surveyed lower model area. Its qualified native interior fit was .00898 m against the fitting source, not absolute accuracy. Earlier CP067 actual bare-source mask qualified only .23–.26% of frame; no snow-qualified close pixels. Neither establishes actual missing geometry or locally observed micro-landforms.

Decision: **no CP082 candidate**, no source retrieval expansion, no mesh/renderer/model/default change. Previous CP079 optional generic relief and all earlier modern/dedicated dated studies unchanged. This is a data availability/qualification limit, not source absence or a quality claim. A future authorized source-only bounded crop would need actual CP051 fixed+translated depth source validation and full source consistency before geometry. Not an actual climbing, access or navigation model.

## Immutable evidence

- [CP051 pre-selection actual audit](data/cp051-multisector-visible-audit.json)
- [CP051 selected-source report](data/cp051-multisector-source-report.json), blob 0744d4153840b08e1605b3a86f6363b555b62d03
- [Prior coordinate manifest](data/cp051-coordinate-raw-archives.json), blob 843ff4e11f6bd6474e5fb75b34a3b3d62576d6fd
- [Candidate actual archive inventory](data/cp051-visual-validation.json), blob d7283f43f7b0d2656fbe949ee7944ea2d5a8128e
- [Original source qualification recipe](prepare_cp051_multisector_sources.py), blob 2d92066c14ded05548bb784735b1a1e4ba961b29
- [CP054 source report](CP054_NATIVE_2017_MORAINE_GEOMETRY.md), [CP067 source screen](CP067-BARE-SOURCE-SCREEN.md)
