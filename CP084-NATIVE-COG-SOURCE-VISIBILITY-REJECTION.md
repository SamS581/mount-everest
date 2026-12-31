# CP084 — qualified native source, insufficient visible area (rejected)

Native 8 m author-adjusted 2002–16 stereo source retrieval passed. Official [CC BY 4.0 Zenodo NepalDTM v2.1](https://doi.org/10.5281/zenodo.24483836) stored COG source range requests were exact HTTP206, no login or mirror. Twelve compressed tiles and all required TIFF metadata consumed 2,992,239 bytes (DEM 1,719,898; auxiliary 1,272,341), under 3.1 MB. Full original member checksum was verified at previous CP032, not reverified for this partial extraction. Exact raw tile bytes and original TIFF tag ranges were archived; the temporary sparse TIFF is a derived decode container with absent tile entries and overview pointer zeroed, not an original source member. The 750 × 600 native 8 m window was decoded, written losslessly and reread exactly via GDAL. Same EPSG32645 horizontal projection, author EGM2008 elevation; existing fixed +7.658203125 m local scene alignment, not a geoid conversion or independent survey accuracy.

- Source class 1 and uncertainty ≤10 m qualification: 433,330 / 450,000 native cells.
- After all previous protected source rectangles: 311,492 / 320,000 = 97.34125% unprotected cells qualified.
- Largest four-connected source-qualified region: 310,923 cells. This is native geographic support, not rendered visibility or a new terrain model.
- Exact 45-member restart archive (4,304,691 B, SHA256 3d5f09a218564675e9d57d9f9593691ce07b822d1bbc830b50143c9e859bcb87) readback verified. Personal backup is not publicly linked.
- Native cropped DEM file SHA256 f28f0240ad24365eeccc5519d9fcc0b5215639fa4ec26066e91a89f854ad23d2; AUX SHA256 59f2a8768d4b4737cc13777205e1083429d9200fe970d26704f699d6cd198642.

The prior CP051 pre-selection actual coordinate archives 01–04 were restored exactly (5,325,436 B aggregate, all ZIP and six selected coordinate PNG SHA256 match original manifest). The largest source-connected region projects into prior fixed north1/translated north5 as follows:

| Actual prior model view | Source-qualified pixels all | Largest connected region pixels | Fully supported interior pixels | Reprojection p95 |
|---|---:|---:|---:|---:|
| Fixed 1 | 19,726 | 19,695 | 14,615 | 0.00460 px |
| Translated 5 | 19,538 | 19,508 | 14,578 | 0.00458 px |

The frozen required threshold was **36,000 pixels (10%) in each 360,000-pixel actual view**, not met. The approximately 5.47% / 5.42% largest connected support is insufficient. Relative height discrepancies and projection coordinates are from older actual model intersections, not final CP051 updated translated views or true survey data. No whole-crop actual mesh correlation check, source geometry builder, EGL render, or new candidate. No widening or re-ranking on this failure. All prior selected/default scene packages unchanged. This is a bounded historic visual research diagnostic, not current terrain/access/real climb directions.

Evidence: [actual source screen report](data/cp084-visibility-report.json), [fixed qualified mask](proof/CP084-prior-1-qualified.png), [translated qualified mask](proof/CP084-prior-5-qualified.png), [DEM range hashes](data/cp084-dem-report.json), [auxiliary range hashes](data/cp084-aux-report.json), [visibility input](data/cp084-visibility-input.json), [reproduction recipes](research/cp084/).
