# Source provenance and rights

**Redistributed terrain data**  
Mapzen Terrain Tiles, access December 29, 2026: https://registry.opendata.aws/terrain-tiles/  
Source formats and license obligations:  
https://github.com/tilezen/joerd/blob/master/docs/formats.md  
https://github.com/tilezen/joerd/blob/master/docs/data-sources.md  
https://github.com/tilezen/joerd/blob/master/docs/attribution.md

Global SRTM and GMTED2010 terrain data courtesy of the U.S. Geological Survey; global ETOPO1 terrain data: U.S. National Oceanic and Atmospheric Administration. Mapzen / Tilezen distribution source acknowledged. The exact source composition by pixel is not independently verified; no unsupported claim of a particular surveyed terrain product is made. The original four Terrarium PNGs are not stored in the repository. Their decoded elevation grid is modified by selection of every second pixel and integer-meter rounding. Attribution is reproduced in the offline viewer and report. See upstream source/license terms for any additional rights requirements.

The Terrarium decoder is `R×256 + G + B/256 − 32768`. We retain north-up source tile order. The local projection approximates distance near the center at one meter per metric unit and uses no vertical exaggeration. Coordinates identify source bounds and fictional render checks, not an itinerary.

**Visual references only (not copied/embedded)**  
- NASA Earth Observatory, *Close-Up of Mount Everest*: https://science.nasa.gov/earth/earth-observatory/close-up-of-mount-everest-149632/. Near-nadir astronaut photograph, Expedition 66, December 12, 2021. Used to understand dark exposed rock/debris adjacent to bright snow.
- NASA Earth Observatory, *An Astronaut's View of the Himalayas*: https://science.nasa.gov/earth/earth-observatory/an-astronauts-view-of-the-himalayas-144355/. ISS photo ISS053-E-357550, December 11, 2017. Used to understand broad snowed ridges and valley contrast.
- NASA Photojournal, *Space Radar Image of Mount Everest*: https://science.nasa.gov/photojournal/space-radar-image-of-mount-everest/. Used as regional visual context; does not define current seasonal snow conditions.

No photographic reference pixels or copyrighted music are embedded. The texture/shading code is authored inference rather than a photograph-backed texture. Actual proof images are generated render framebuffer outputs and inherit the terrain data attribution. No claim of NASA, NOAA, USGS, Mapzen or Tilezen project endorsement.

**Candidate next data source (not acquired or redistributed)**  
Copernicus DEM GLO-30 (2021): https://registry.opendata.aws/copernicus-dem/ and https://copernicus-dem-30m.s3.amazonaws.com/readme.html. Verify location availability and exact license/attribution before adding. For imagery-based appearance, register public Copernicus Sentinel-2 or USGS Landsat data only after reviewing terms and source accuracy.
