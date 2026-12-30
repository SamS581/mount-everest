# CP029 coherent clear high-altitude visual atmosphere

A separately evaluated fictional clear daylight scenario: no local
weather/date measurement, present conditions, elevation survey change,
real access, ascent route, expedition/logistics/safety advice. Existing
CP022 normal cloudy HDR/western views and all dated studies remain
available and exact. No projected photo or unknown-provenance mesh.

Physical reference: Bruneton and Neyret 2008, *Precomputed Atmospheric
Scattering*, doi:10.1111/j.1467-8659.2008.01245.x; NASA Dark Target ATBD
https://darktarget.gsfc.nasa.gov/atbd-land-algorithm ; standard
Earth density scale heights 8km molecular /1.2km aerosol, generic
visible-Rayleigh coefficients representative of 680/550/440nm
(5.802,13.558,33.1 ×10^-6 /m); clear generic aerosol scattering
2.8×10^-6 /m with 3.2×10^-6 extinction at sea level, Henyey-Greenstein
g=.78. Spherical Earth radius 6371km and top atmosphere 100km.
These are physical generic clear-day assumptions, not measured Everest
weather. RGB approximation, single scattering only, no measured ozone,
clouds, snow bounce or calibrated HDR radiometry.

Use the existing two inferred source scene solar directions, not
fitted photo colors. Numerical sky integration at 4, 5.5, 7, 9km;
256? bounded 128×64 angular grid, 48 ray steps; verify independent
96-step directions and integrated irradiance on held normals. Physical
sky radiance feeds hemisphere normal irradiance fit. Same coefficients
for finite terrain path attenuation and in-scatter, direct
solar transmittance, existing source terrain/occlusion and materials.
No terrain or geometry change. Linear neutral exposure fixed by
physical horizontal 18% grey under modeled 45° solar elevation at
5500m; same exposure for sky, ground and all actual views. Soft
highlight shoulder begins at .65 linear, no fitting to held photos.
Independent licensed Sovernigo 2019 and Savage 2007 references were
already reserved, compare broad scene contrast/depth and sky appearance
qualitatively and diagnostic histograms (not pose-aligned error).
Actual 11 fixed/translated EGL views, strict reject if unnatural,
washed out, excessively dark, inconsistent or merely marginal.
