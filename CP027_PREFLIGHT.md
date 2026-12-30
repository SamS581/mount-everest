# CP027: illumination observability diagnostic, not a new terrain survey

Freeze existing 2024 October 28 / November 7 training, November 17
whole-date holdout, and a bounded seasonal test from catalog metadata:
November 7, February 11, February 16, April 26 training, same November 17
holdout. These dates were selected on all-four-tile cloud cover and solar
matrix condition only, before candidate seasonal masks/pixels. Prior
workspace reset interrupted archival; reproduce original reported autumn
test from exact committed acquisition metadata. Existing CP026/CP022
scene untouched.

Woodham's photometric stereo method requires varying illumination and
consistent reflectance/geometric correspondence:
https://www.cs.ubc.ca/~woodham/papers/Woodham80c.pdf .
ESA Sentinel-2 handbook specifies sun-synchronous mean descending node
10:30 local solar time:
https://sentinels.copernicus.eu/documents/247904/685211/Sentinel-2_User_Handbook.pdf .
Atmosphere, snow, cast shadows, slope, BRDF and multi-date change violate
simple inverse assumptions. Require 3-unknown solar condition <=30 as
necessary not sufficient, predeclare stable bright bare class support,
interior source mask and two-channel held date accuracy. No new source
normal/albedo truth, measured geometry, current conditions, route,
access, logistics or climbing safety guidance. Reject before shader if
held test worsens; no new full-scene renderer claims.
