# CP077 mechanical native graphics compatibility correction

Exact first stage-labeled actual diagnostic stopped before rendering: preupload 0x0, source mask unit 17 0x0, diffuse unit 18 0x0502 (INVALID_OPERATION). Khronos OpenGL ES 3.2 specification table 8.10 and mipmap-generation requirements describe that a sized internal format must be both color-renderable and texture-filterable for GenerateMipmap, and table 8.23 defines the sRGB formats' common RGB-to-linear conversion. https://registry.khronos.org/OpenGL/specs/es/3.2/es_spec_3.2.pdf

Only texture unit18 changes from GL_SRGB8 RGB8 to color-renderable GL_SRGB8_ALPHA8, adding constant opaque alpha (external RGBA rather than RGB). Exact same JPEG-decoded RGB bytes; original shader samples only .rgb. Hardware sRGB conversion and mip filtering, UVs, physical color/roughness/normal/AO, geometry, lighting, source masks, camera, and all gate criteria unchanged. Fatal diagnostics retained before/after upload/draw/read. No successful candidate rendered yet, no selection.

RGB decode parity independently tested: SHA256 387cb57c5202b8dafb3d90c52f207a8c3d1a6fa7bda99eda59f892e05c7bdcb7; all added alpha values 255. The three mechanical replacement target strings occur exactly once in the intended renderer texture code. Static expanded corrected Python syntax pass.
