# raylib as renderer for the factory twin, compared with three.js

Checked 2026-12-18. Web research only; nothing was built or run. Line numbers refer to tag `6.2`
unless stated. The glTF loader is the same in 6.2 and master apart from allocation calls (diffed).

## Versions

| What | Value | Source |
|---|---|---|
| Current release | raylib 6.2, 2026-10-15 | https://github.com/raysan5/raylib/releases/tag/6.2 |
| Previous | 6.0, 2026-04-23; 5.5, 2024-11-18; 5.0, 2023-11-18 | https://github.com/raysan5/raylib/releases |
| master | `2b48faf`, 2026-12-17, `RAYLIB_VERSION "6.5-dev"`; `rmodels.c` last touched 2026-12-14 | https://github.com/raysan5/raylib/commits/master |
| three.js | r187, 2026-10-30 | https://github.com/mrdoob/three.js/releases |

## Bottom line

raylib is not a drop-in renderer for this model. All six claims hold in substance (one is partly
wrong in raylib's favour, see 4). Two findings are worse than the claims:

- **16-bit indices only.** `Mesh.indices` is `unsigned short *` (raylib.h L357) and the glTF loader
  casts u32 indices down: `"Indices data converted from u32 to u16, possible loss of data"`
  (rmodels.c L6178); drawing uses `GL_UNSIGNED_SHORT` (rlgl.h L4085). Any primitive with more than
  65,535 vertices is corrupted unless it is split or de-indexed first. Maintainer, 2025-05-19:
  "It is intentional, the proposed PR has already been rejected in the past. I recommend avoid
  using indices" (https://github.com/raysan5/raylib/issues/4949).
- **glTF materials load into slots but render unlit, and factors are lost.** Every material gets
  `LoadMaterialDefault()` (L5606). Metallic and roughness factors are read only inside the
  `if (...metallic_roughness_texture.texture)` block (L5666), the emissive factor only when an
  emissive texture exists (L5706): texture-less CAD materials lose them. `alphaMode`, `doubleSided`
  and `extensionsRequired` are never read (no match in rmodels.c).

To use raylib you would write: a glTF scene layer on cgltf, PBR + IBL + shadow + transmission
shaders, mesh splitting for the index limit, Draco/meshopt decoding, frustum culling and transparent
sorting (`DrawModelEx` is a plain loop of one `DrawMesh` per mesh, L3986). three.js ships all of
these for the web; raylib would contribute a window, a GL context and shader helpers.

## Claims

### 1. LoadModel flattens the node hierarchy - CONFIRMED (6.2 and master)

- Loader header, rmodels.c L5491-L5504: "Transforms, including parent-child relations, are applied
  on the mesh data, but the hierarchy is not kept (as it can't be represented)"; "Mesh instances in
  the glTF file (a.e. same mesh linked from multiple nodes) are turned into separate raylib Meshes";
  "Scenes defined in the glTF file are ignored. All nodes in the file are used".
  https://github.com/raysan5/raylib/blob/6.2/src/rmodels.c#L5491-L5504
- Baking: `cgltf_node_transform_world(node, worldTransform)` (L5737), then every vertex goes through
  `Vector3Transform(..., worldMatrix)`; normals and tangents likewise.
- `Model` (raylib.h L418-L433) holds `transform`, `meshes`, `materials`, `meshMaterial`, `skeleton`,
  `currentPose`, `boneMatrices`. No node array, no mesh names. The only names kept are
  `BoneInfo.name` (`char name[32]`, L406), filled from `skin.joints[i]` nodes only (L5445).
  https://github.com/raysan5/raylib/blob/6.2/src/raylib.h#L346-L442
- Baking arrived with PR #4037 (merged 2024-06-22, in 5.5); before that node transforms were
  ignored. https://github.com/raysan5/raylib/pull/4037

### 2. glTF animation is skeletal only - CONFIRMED (6.2 and master)

- `LoadModelAnimationsGLTF` (L6596) does all its work inside `if (data->skins_count > 0)` (L6623).
  A file without a skin yields no animation.
- Channels on non-joint nodes are dropped: `if (boneIndex == -1) continue; // Animation channel for
  a node not in the skeleton` (L6708).
- Limits stated in source (L6210): one armature per file, linear interpolation, T/R/S only.
- No node animation or scene graph in 6.0, 6.2 or master. The 6.0 "Redesigned Skeletal Animation
  System" is about blending and `ModelSkeleton`. Maintainer on a scene system proposal, 2024-12-19:
  "this is a high-level system that I don't think raylib needs"
  (https://github.com/raysan5/raylib/discussions/4495, read through a page fetch).
- The animation loader does not matter here (transforms come from live data); the missing nodes
  (claim 1) are the blocker.

### 3. No built-in PBR pipeline - CONFIRMED (6.2 and master)

- Default shader is texture x tint x vertex colour: `finalColor = texelColor*colDiffuse*fragColor;`
  (rlgl.h L5063). https://github.com/raysan5/raylib/blob/6.2/src/rlgl.h#L5063
- Official examples (https://github.com/raysan5/raylib/tree/master/examples/shaders):
  - `shaders_basic_pbr`: user shader, `MAX_LIGHTS 4`, constant ambient colour, MRA and emissive maps.
    No IBL, no shadows (no irradiance/prefilter/cubemap in `pbr.fs`). Last updated for 5.5.
  - `shaders_shadowmap_rendering`: one directional light, one 1024 px depth map, orthographic.
  - Also `shaders_basic_lighting`, `shaders_deferred_rendering`, `shaders_lightmap_rendering`,
    `models_skybox_rendering`. No SSAO, IBL or transmission example. All of it is example code to
    copy, not library API.

### 4. Loader extension support - MOSTLY CONFIRMED, one part wrong

| Extension | Verdict | Evidence (rmodels.c, 6.2) |
|---|---|---|
| KHR_draco_mesh_compression | not supported, fails cleanly | L5570-L5573: `"Failed to load mesh data, Draco compression not supported"`, returns empty model (added in 6.0, #5567) |
| EXT_/KHR_meshopt_compression | not supported, not detected | no `meshopt` in rmodels.c; attributes are read straight from `buffer_view->buffer->data`. cgltf only sets `has_meshopt_compression` (cgltf.h L324). Expect garbage or a crash, not an error (inferred, not run) |
| KHR_mesh_quantization | **claim partly wrong**: partial de facto support | positions f32, u16, i16 (L5788, added in 6.0, #5388); normals f32, i16, u8, i8; UVs f32, u8, u16 always divided by 255/65535 regardless of `normalized` (L6000). No 8-bit positions, tangents float only. Data is expanded to float, so no memory gain |
| KHR_texture_transform | not supported | cgltf parses `has_transform` (cgltf.h L437); rmodels.c never reads it. Quantized UVs that rely on it come out wrong |
| KHR_materials_transmission | not supported | L5715: "Other possible materials not supported by raylib pipeline: has_clearcoat, has_transmission, has_volume, has_ior, has specular, has_sheen" |

Loaded from glTF (L5611-L5712): base colour texture and factor, metallic/roughness texture split
in two, normal, occlusion, emissive. three.js `GLTFLoader` lists all five extensions as supported
(Draco via `DRACOLoader`, meshopt via `setMeshoptDecoder`; transmission maps to
`MeshPhysicalMaterial.transmission`): https://threejs.org/docs/pages/GLTFLoader.html

### 5. Web: GL through JS glue, no WebGPU - CONFIRMED; the speed statement is inference

- rlgl backends today: "An abstraction layer for multiple OpenGL versions (1.1, 2.1, 3.3 Core,
  4.3 Core, ES 2.0, ES 3.0)" plus `GRAPHICS_API_OPENGL_SOFTWARE` (rlgl.h L3-L30). No WebGPU, Vulkan
  or Metal. Web platforms use WebGL 1 by default (`GRAPHICS ?= GRAPHICS_API_OPENGL_ES2` in
  src/Makefile), WebGL 2 optional.
  https://github.com/raysan5/raylib/wiki/raylib-platforms-and-graphics
- WebGPU: maintainer, 2026-04-24, on the 7.0 wishlist: "I'm afraid this is out of scope for now but
  you can check raygpu as an alternative." https://github.com/raysan5/raylib/discussions/5710
  FAQ: "Raylib is built on top of OpenGL, and there are current no plans to support any other
  graphics APIs." https://github.com/raysan5/raylib/wiki/Frequently-Asked-Questions
  A 2024 proposal to port to wgpu went nowhere: https://github.com/raysan5/raylib/discussions/4505
- emscripten: "each GL command has a roughly direct mapping to WebGL"
  (https://emscripten.org/docs/porting/multimedia_and_graphics/OpenGL-support.html). "the CPU side
  overhead of running WebGL applications is known to be higher in comparison to native OpenGL
  applications"; "each WebGL call generates an FFI transition ... which has a slightly higher
  overhead than a regular function call inside asm.js/WebAssembly"
  (https://emscripten.org/docs/optimizing/Optimizing-WebGL.html). The glue is `src/lib/libwebgl.js`.
- three.js: "By default, the renderer tries to use a WebGPU backend if the browser supports WebGPU.
  If not, WebGPURenderer falls backs to a WebGL 2 backend."
  https://threejs.org/docs/pages/WebGPURenderer.html
- Inference, not measured: both end in the same browser WebGL implementation, so GPU cost for the
  same draw calls is the same; raylib-web pays the WASM-to-JS hop per GL call, three.js calls WebGL
  from JS directly. raylib also does no culling or sorting. No source shows raylib-web ahead.

### 6. Published raylib-web vs three.js measurements - NOTHING CREDIBLE FOUND

- No benchmark, issue or post measuring raylib-web against three.js (or any WebGL engine) on large
  static meshes. Searched the web and the raylib issues and discussions.
- The only raylib thread on the topic has no numbers and no answer:
  https://github.com/raysan5/raylib/discussions/4997
- Adjacent, without raylib: https://github.com/mvaligursky/webgpu-webgl-benchmarks (three.js r186,
  PlayCanvas, Babylon.js; one Sponza fly-through, the rest many-object tests; Apple M1 Pro).
  The only way to know is to measure the real GLB in both.

## What improved in raylib in the last two years (relevant items only)

- 5.5 (2024-11): GPU skinning; SDL3 and RGFW platform backends; glTF node transforms applied (#4037).
- 6.0 (2026-04): software renderer `rlsw` (OpenGL 1.1 level, CPU only); platform backends Memory
  (headless), Win32 and Emscripten without `libglfw.js` (these two experimental); skeletal animation
  redesign with blending; glTF fixes: 16-bit vec3 (#5388), metallic/roughness channel split (#4739),
  tangent offset (#5015), world transform on animated models (#5206), Draco warning (#5567).
- 6.2 (2026-10): GPU skinning on by default for GL 3.3+ (#5921); glTF skinning fixes (#5832, #5876,
  #6007, #6048); security audit fixes. master since 6.2: skinning and memory fixes only.
- Nothing on scene hierarchy, node animation, 32-bit indices, PBR in core, or new GPU backends.
  https://github.com/raysan5/raylib/blob/master/CHANGELOG

## How people get node hierarchies with raylib

1. **Parse with cgltf yourself.** raylib bundles it (`src/external/cgltf.h`); `cgltf_node` has
   `name`, `parent`, `children`, and `cgltf_node_transform_local/world`. Build one `Mesh` per
   primitive without baking, keep your own node table, draw with `DrawMesh(mesh, material, world)`.
   This is the real route; it replaces `LoadModel`. https://github.com/jkuhlmann/cgltf
2. **One Model per moving part**, set `model.transform` each frame. Each part is baked to its world
   pose at load, so pivots and axes must come from a side file.
3. **Abuse the skeleton**: export the moving nodes as joints of one skin. Bone names (32 chars) and
   parents are kept, and unskinned meshes parented to a joint are bound to it automatically (L6380).
   Limits: one skin per file, 256 bones. Needs an exporter change; not tested here.
4. **Third party**:
   - r3d, https://github.com/Bigfoot71/r3d (557 stars, active): PBR, IBL, shadows, SSAO, frustum
     culling, Assimp loading. Needs OpenGL 3.3+ with `GL_ARB_texture_cube_map_array`; README names
     no web target. API unstable ("use the pre-release tags"). Node hierarchy support not verified.
   - raygpu, https://github.com/manuel5975p/raygpu (187 stars, active): raylib-like API on WebGPU
     (Dawn, emdawnwebgpu). Separate library, not a raylib backend.
   - Negligible: SuperUserNameMan/rscenegraph.h (1 star, 2024), royqh1979/rgltf and
     dylanetaft/raylib_GLTF (2 stars each, stale since 2022).

## Limits of this check

- No build or runtime test. The meshopt failure mode and the speed statement in 5 are inferences.
- GitHub Discussions (#4495, #5710, #4505, #4997) were read through a page-summarising fetch, not
  the raw API; the two maintainer quotes were requested twice and matched. r3d and raygpu: README
  and repository metadata only.
