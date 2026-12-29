# CP022 source sky & environment lighting experiment — preflight

Target is physically coherent environment illumination, not a geographic
photo backdrop. Two official CC0 sky-only HDRIs from Poly Haven (Greg Zaal,
Jarod Guest): Kloofendal 48d Partly Cloudy (normal daytime), Qwantani Late
Afternoon (western vista). Raw 2048×1024 Radiance RGBE assets acquired from
publisher's public download endpoints; the publisher API metadata returned
403, so record local exact SHA-256 and size, not a claimed publisher checksum.
The existing selected source geometry, sun vectors and shadow visibility maps
remain fixed. Sources are not Everest weather, no particular date or
illuminance is claimed. Upper hemisphere only; no embedded land/object/horizon
photograph. Source solar azimuth is rotated, and elevation piecewise resampled
with zero horizon shift to the chosen existing illustrative sun direction.
Solar disk/direct radiance separated from diffuse sky. Source numerical
integrals and held normal direction comparison will constrain the diffuse
irradiance approximation. Exposure preserves CP019 flat illuminated material
luminance scale, no fitting to held geographic photographs.

Evaluation predeclared before actual candidate render:
- Existing eleven CP019 native EGL cameras including fixed and 2m translated
  walking eye views; all same geometry, eye centers, headings, resolution.
- Two separately held Everest scenic photos (source credits and original
  license in CP014): Sovernigo 2019 and McKay Savage 2007. Compare clear-blue
  sky ROI medians (top-left quarter of Sovernigo; x 520–690, y 15–100 of
  Savage, excluding sun/glare), blue channel minus red, broadly lit vs
  shaded snow/rock contrast. Independent scenes/exposures, not calibrated
  color error or training textures.
- Report sky-only/source diffuse light numerical accuracy and fixed
  scene-wide RGB changes; photos have unknown exposure and different
  camera/view/sun, so scene comparison is appearance plausibility only.
- Select only clear broad sky/scene realism gain, no conspicuous artificial
  hills, stretched sky boundaries, dark opaque snow or flattened contrast.
  Keep CP019 selected if the sky and illumination are not visually better.
- CP016 historical, CP021 dated lake native proof remain untouched.
