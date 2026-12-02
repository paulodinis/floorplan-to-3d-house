# Changelog

## 1.13.0 (2026-12-02)
**Fidelity to the drawing (layout schema v3).** In faithful mode (`project.json` `"mode": "faithful"`) the 2D plan and the 3D follow five rules, each one checked by `validate_layout.py` as an error:
- **Room sizes from the cotas, areas as written.** Room polygons follow the inside wall faces; their area is always computed from the polygon (a typed `area` that differs is an error). `rooms[].area_ref` (area written on the drawing) and `dims_ref` (cotas) are compared to the polygon (±0.05 m² or 0.5 %, ±1 cm), and every room edge must lie on a wall face (`open_edges` for open plan). The plan prints the computed area and the inside dimensions under each name, in red with "≠ drawing" on a mismatch.
- **Door swing as drawn.** `ops[].hinge` (jamb with the hinges) and `ops[].side` (side the leaf opens into), sheet letters n/s/e/w; `leaves: 2` for double doors. Plan (PNG and DXF): leaf and arc on the real hinge and side, hinge dot. 3D: the leaf hangs on that jamb, flush with that face, handle at the free edge; `door_open_deg` shows the doors open. Blender video: each door turns on its real hinge towards its real side; double doors open both leaves.
- **Sliders into the wall.** `ops[].pocket` (n/s/e/w or `both`) on `slide`, `window`, `door_glass`, and the new opaque `pocket` door kind. QA: the cavity needs `w` of solid wall (no other opening, inside the wall) and ≥ 0.10 m of thickness. Plan: dashed cavity inside the wall and the leaf half out of it; DXF layer `A-DOOR-POCKET`. 3D: pocket doors stand open in the wall; walk, drone and video paths go through them.
- **Paths, porches and outdoor stairs.** New `paths` (passeios / lajetas), `porches` (alpendres, with `area_ref`) and `ext_stairs` (any direction, `up` n/s/e/w, riser/going QA). Drawn on the plan (paving, labels with areas, treads with an arrow; DXF layers `L-PATH`, `L-PORCH`, `L-STAIR`) and turned into stone slabs for the 3D page, the GLB and Blender. `meta.ref_areas` compares the model's totals with the drawing's legend (Habitação, Alpendres, Passeios …, ±1 %).
- **Wall thickness as measured.** `meta.wall_t` lists the thicknesses measured on the drawing; every wall must use one. L corners (two walls ending on one point) are now closed to the full thickness in the plan, the DXF and the 3D (they used to leave the corner square empty).
- **`measure_pdf.py`** (new): reads a vector plan PDF and lists the cotas with positions, the room names with the areas written under them, the legend totals and the wall-poché thickness peaks (snapped to a repeating cota such as 0.35).
- `scripts/cloud/fidelity.py`: shared geometry for the above. `examples/fidelity/`: a faithful-mode wing using every new field (0 errors, 0 warnings).
- Plan resolution: at least 60 px per metre (`PLAN_PX_PER_M`), so swings and pockets read on large plots.
- Redesign mode keeps working as before: the new checks are warnings or silent; doors without hinge/side are drawn as before and reported in one line.

## 1.12.2 (2026-11-21)
- **Jump in Walk mode**: `Space` jumps 1.5 m (about 1.1 s in the air), only from the ground, so the walker clears low walls, fences, planters and parapets; house walls stay in the way. Indoors the jump stops under the ceiling (the roof's eave or the slab of the storey above). Shown in the Walk help bar.
- **Only the warning is red in the panel**: the badge now reads *Indicative proposal — check with your architect* (*Proposta indicativa — confirme com o seu arquiteto*) and is the only red in the controls panel; the active navigation button, the checkboxes, the focus outlines and the Record button use the ink colour. The plot limit, the north arrow and the REC pill keep their red.

## 1.12.1 (2026-11-21)
- **Sun dial** replaces the time slider in the 3D page: solar time on an arc from 4:00 (left) to 23:00 (right) over the top, like the sun's path. The stretch between sunrise and sunset is drawn in a warm gradient and the night in blue; sunrise and sunset are marked on the arc (notch + half-sun icon with an arrow) and their times shown below, computed for the chosen date (21 Jun / 21 Mar / 21 Dec) and the site latitude (sun centre 0.833° below the horizon). Drag the sun (a moon at night) along the arc, or use the keyboard (arrows 15 min, Page Up/Down 1 h, Home/End); the centre shows the time and the sun's height. Works with touch; `role="slider"` with a spoken value. English and Portuguese (Portugal). `project.json` `"sun_hour"` is now clamped to 4–23.

## 1.12.0 (2026-11-21)
- **Record the video path in the 3D page**: **● Record path** in the navigation section (or the `R` key) records the camera while the user flies (Drone) or walks (Walk). During the recording the view uses the video framing: a 16:9 frame and the field of view of a **16 mm** lens, so what the user sees is what the video shows; a red REC pill shows the time and a Stop button. **▶ Play** replays the path as the video will move (smoothed, pauses cut) and the panel shows *recorded → video length*. **Download** saves `camera_recording_<date>.json`, **Copy** puts it on the clipboard. The last recording is kept in the browser. English and Portuguese (Portugal).
  - In a claude.ai artifact a page cannot download by itself: **Download** asks the viewer through the artifact `downloads` capability, which the publish step now declares (`references/exports.md`). Outside claude.ai it is a plain download.
- **Drone flies through everything but walls**: in Drone mode only the solid parts of walls stop the camera; it goes through doors, sliding doors, windows (between sill and head), the garage door, furniture, columns, railings, fences and roofs. Walk mode is unchanged.
- **`camera_script.py` `track` step**: turns a recording into Blender camera keys. Before the render it always **cuts pauses** (camera still for more than 1.5 s → 0.4 s; still time at the start and end → 0.2 s) and **smooths** the movement (Gaussian on the position, 0.35 s, and on the look direction, 0.5 s; ease in and out). The same processing runs in the page's Play. Options `smooth`, `smooth_look`, `still_max`, `still_keep`, `cut_stills`, `speed`, `trim`, `lens`. It can be mixed with scripted steps (`orbit`, `aerial`, `hold` …). Doors crossed at walking height open by themselves; walls crossed and eyes too close to a wall are listed in `checks` with the time. `camera.json` gets `lens_mm` (16) and `track_cuts`. The preview is titled *Recorded path*.
- **Blender**: the DroneCam takes its focal length from `lens_mm` in params.json (default 22 mm as before).
- **Fix:** the "eye too close to a wall" check no longer fires for scripted aerial shots high above the house.
- **`drone-video` skill**: new path choice *Record it myself in the 3D page*, with how to get the file (Downloads or pasted JSON), the automatic smoothing and pause cuts, and the options for a shaky or fast flight.

## 1.11.0 (2026-11-20)
- **Wardrobe items** (procedural): shoes, stiletto heels, ankle boots, tall boots, bathrobes, shirts, jackets, coats, trousers on clip hangers, and a jewellery tray (rings on cones, watch, necklace stand, pearl earrings).
  - Closets now hang real shirts, jackets and coats on wire hangers instead of boxes, with trousers on the lower rail, a bathrobe, and boots and heels on the shoe shelf.
  - The shoe rack holds pairs of shoes, heels and ankle boots; the dressing table gets the jewellery tray.
  - Each item can also be placed on its own by name (see `references/layout-schema.md`).
  - Every closet, rack and group of items is merged into one mesh per material, so a full closet costs a handful of draw calls.

## 1.10.1 (2026-11-20)
- Lighter wicker basket model (22k → 4.9k triangles, 256 px texture): about 0.6 MB less in the plugin and on every published page.

## 1.10.0 (2026-11-20)
- **Room dimensions with the areas**: when *Room names and areas* is on, each room also shows its inside dimensions as plan-style lines from wall to wall (width and depth), with end ticks and the length in metres (project decimal separator). The lines run near one side of the room, 2.3 m above its floor, so they read from above like the room labels. Each label slides along its line to a free spot and hides when it would cover a room label or sits behind a wall. Rooms of any shape are measured on their polygon; stairs and spans under 0.6 m are skipped. Not exported to the GLB.

## 1.9.0 (2026-11-20)
More realistic 3D page, same functions (orbit, walk, drone, views, layers, sun, night, storeys, labels).
- **WebGPU renderer (three.js r187)** with an automatic WebGL 2 fallback. New **Image quality** control:
  - **High**: screen-space global illumination + ambient occlusion (SSGI) with temporal anti-aliasing (TRAA);
  - **Medium**: GTAO ambient occlusion + TRAA;
  - **Light**: plain forward rendering + MSAA (the 1.8 look).
  - **Auto** (default) picks High on computers with WebGPU, Medium on phones, Light on phones without WebGPU, and drops one level when a loaded scene stays under 24 fps (stalls such as a hidden tab or shader compilation don't count). The choice is remembered per viewer.
  - A notice tells the viewer to wait while a level compiles its shaders.
- **Ground shader in TSL** (node material), same masks and look. Sky drawn by the renderer (day and night gradients); the environment dims gradually at dusk instead of switching off.
- **Default time 15:30** (`project.json` `"sun_hour"` to change it): low sun on the façades, long shadows.
- **Hide the whole menu**: `‹` slides the panel off to the left, a `☰` button brings it back (remembered per viewer).
- **Start-up diagnostics**: an error during start-up shows on the loading screen, and renderer errors show in a small box, instead of a silent hang.
- **Soft upholstery**: sofas, beds (mattress, duvet, pillows, folded throw) built from rounded boxes.
- **Olive trees**: twisted twin trunk with bark texture, branches and a silver-green crown of instanced leaf cards over an inner foliage mass (procedural, CC0 by construction). Exported to the GLB with every leaf card in place.
- **Cars**: generic modern hatchback (no brand): rounded profile, tapering glasshouse, headlamps and light bars, black wheel arches and sills, alloy wheels.
- **CC0 furniture models** (Poly Haven, `scripts/web/models/`, ~2.6 MB): globe pendants over the island and the dining table, coffee tables, plants, jug, wicker basket, cushions on beds. Publish `site3d/models/` with the page. Classic Poly Haven sofas and chairs are deliberately not used.
- **More furniture** (procedural, chosen by name, pt/en): walk-in closets with hanging clothes, folded stacks and drawers; shoe rack; dressing table; double office desk with monitors and laptop; ergonomic office chair; laundry unit with washer, dryer and baskets; stocked pantry shelves; main bathroom and powder room (tiles, basins, backlit mirrors); slatted hall entry and slat divider; pouf; round mirror; masonry barbecue and outdoor-kitchen barbecue; wave lounger; recessed downlights. See the furniture row in `references/layout-schema.md`.
- **`layout.garage_access`** (optional): concrete access ramp with kerbs from the road to the garage floor, and steps inside the garage from a door at a higher level. See `references/layout-schema.md`.
- **Fix:** textures cloned before their photo had loaded crashed the WebGPU renderer; materials now load their own copy.
- **Bundled three.js r187** in `scripts/web/three/` (`build/` + `jsm/`, every file under 1 MiB) replaces r160; `export.js`, `navtest.js` and `shot2.js` serve it, the textures and the models through the new `scripts/cloud/local_assets.js`. Renders and the GLB use the Light level in the headless browser.

## 1.8.4 (2026-11-12)
- **Fix: renders on the GPU.** A background Blender reads the user's preferences; with the compute device at "None", Cycles fell back to the CPU without a warning. `pipeline.py` now switches on OptiX (else CUDA / HIP / Metal / oneAPI) in the render and test processes, without saving the preferences: about 4–5× faster on an RTX 4060. New `"start_frame"` resumes a stopped render.
- **Fix: sun position in the video.** The sky texture's sun was mirrored against the Sun lamp (`sun_rotation` is measured from +Y toward +X), so the sky glow and the sun disc did not match the shadows.
- **Fix: outdoor furniture kept.** `outdoor_zones` defaulted to two rects from the reference project that deleted porch tables, sofas and loungers; the default is now none.
- **New `daycycle.py`** (optional Blender pass): animates the time of day between two frames (sun, sky, exposure, moonlight), e.g. morning to night during the final aerial orbit.
- **`camera_script.py --linear`:** constant speed inside each step, for an even walking pace.

## 1.8.3 (2026-11-11)
Plugin directory checks, second round.
- **`three.module.js` under 1 MiB:** the directory can't read files over 1 MiB. The bundled copy is reprinted without comments (esbuild, tab indentation), and its 161 GLSL string constants move verbatim to `scripts/web/three/three.shaderchunks.js` (985 KB + 143 KB). Same 416 exports and values as the npm build; `export.js`, `navtest.js` and `shot2.js` serve both files. Checked with the GLB export and the 5 renders of the bundled example.
- Plugin icon re-encoded again (480×480, 256 colours, 40 KB): the previous file's compressed bytes still matched a shell pattern.
- CHANGELOG wording that the checker read as a credential.

## 1.8.2 (2026-11-11)
Packaging for the plugin directory: nothing is downloaded and run at setup.
- **three.js r160 bundled:** `three.module.js`, `OrbitControls.js`, `GLTFExporter.js` and `TextureUtils.js` ship unmodified in `scripts/web/three/` (MIT, licence alongside). `export.js`, `navtest.js` and `shot2.js` serve them from there; the work dir no longer needs `three/`. `RGBELoader` is no longer used.
- **`setup_workspace.sh` downloads nothing:** it copies the textures and reports missing dependencies. ezdxf: `python3 -m pip install ezdxf==1.4.5`, or `EZDXF_SRC` pointing at a source tree where PyPI is blocked (`references/inputs.md`).
- Plugin icon re-encoded at 512×512 (379 KB instead of 1.36 MB).

## 1.8.1 (2026-11-11)
- **Fix (#2): fonts on macOS and Windows.** `plan2d_simple.py`, `elevations.py` and `camera_script.py --preview` aborted with `OSError: cannot open resource` where `/usr/share/fonts/truetype/dejavu/` doesn't exist; `plan2d.py`, `sun_report.py` and `camera_path.py` ran but lost their labels or fell back to a bitmap font. All six now take their fonts from the new `scripts/cloud/fonts.py`: DejaVu (Linux), Arial Unicode / Arial (macOS) or Segoe UI (Windows), preferring a font that has every glyph the sheets draw (the `▽` level mark is missing from Arial and Segoe UI), then Pillow's bundled font. `FLOORPLAN_FONT` / `FLOORPLAN_FONT_BOLD` pick a font explicitly.

## 1.8.0 (2026-11-11)
- **Furniture models instead of boxes** (3D page and GLB): each layout item keeps its footprint and gets a simple model picked by its name (pt/en): beds with frame, mattress, duvet and pillows; sofas with seat and back cushions and arms on free ends; chairs and stools; tables and desk; kitchen units with plinth, doors, handles, worktop, sink and hob; tall units with oven; wardrobes; vanities with basins; toilet, bath, shower screen; bookshelves with books; TV on the wall; bedside tables with lamps; loungers. New: wood-fired oven (`forno a lenha`) and cars (`carro`, with `front` and `color`). The back of a piece goes to the nearest wall, or set `back` / `head`.
- **Garage door open:** an opening of kind `garage` with `"open": true` is drawn rolled up.
- **`LED_Strip` material** (always lit) for display shelves.
- **Blender, optional passes** (`"extra_passes"` in params.json):
  - `soften.py`: rounded edges on furniture and cars, puffier cushions and duvets, fabric weave and wrinkles;
  - `lens.py`: animated focal length (`"lens_keys"`), e.g. 16 mm indoors and 22 mm outside.
- **`camera_script.py --eye`**: walking eye height (default 1.6 m; 1.5 m for a 1.60 m person).
- **Fix:** `camera_script.py` no longer makes the eye jump to the height of a later step (e.g. 45 m after an `aerial`) on outdoor `move` legs, and a `strafe` turns its heading toward the look point instead of sweeping the target past the camera (a frame looking straight at the ground).
- **Fix:** `pipeline.py` builds with `render: false`. With `"render": true` in params.json a second, hidden render ran during the build and doubled the time per frame.

## 1.7.0 (2026-11-09)
- **Clock up to midnight with a night look:** the sun slider runs from 06:00 to 24:00.
  - After dusk: moonlight, dark sky and fog, no sky reflections.
  - Room lights, garden bollards (now real lights) and new wall lights outside front doors, garage doors and sliding doors switch on.

## 1.6.1 (2026-11-09)
- **Room names and areas on the 3D model:** new layer "Room names and areas" / "Nomes e áreas das divisões" (off by default; `window.__areas(true)`).
  - One label per room, near the wall tops, showing the top storey shown.
  - Labels behind an opaque wall are hidden; glass doesn't hide them.
  - When labels collide, the bigger room keeps its label.
  - Switching the layer on takes the roof off; switching it off puts the roof back.
- `shot2.js`: clicks through the DOM. `page.click` timed out while the software renderer was busy.
- `pack_work.py` also keeps `site3d/tex/plan_v2.jpg`.

## 1.6.0 (2026-11-08)
Less context per project, same flow and the same approval stops.
- **Leaner skills.** `floorplan-to-3d-house/SKILL.md` goes from ~3 400 to ~1 100 words: the flow and its stops stay; the commands move to new references (`inputs.md`, `plan-and-grid.md`, `exports.md`). The video (old Step 8, duplicated) lives only in `drone-video`. All three skills total ~2 200 words, down from ~4 800.
- **Work files per version:** new `scripts/cloud/pack_work.py` packs layout, site, project, masks, plans and camera paths into `work_v<n>.zip` next to the deliverables. A new session unpacks it instead of rebuilding the project from a published page or the PDF.
- **Cheap self-checks:**
  - `plan2d_simple.py` also writes `plan_v<n>.check.png`, a ~1000 px crop of the buildings, for Claude to read;
  - the full PNG goes only to the user;
  - renders and test frames are checked as one contact sheet;
  - reports are read as text.
- **Furniture on the plan and in the QA:** `plan2d_simple.py` draws the furniture (`PLAN_FURNITURE=0` hides it) and optional `plan_cars`. `validate_layout.py` warns about furniture in door swings, in front of low windows or glazed doors, or in openings.
- **Your own camera path:** new `scripts/cloud/camera_script.py`. It turns a shot list (`start`, `orbit_in`, `orbit`, `to_door`, `move`, `forward`, `pivot`, `turn_to`, `spin`, `stairs`, `rise`, `strafe`, `aerial`, `hold`; points by room, door, stair or x/z) into camera keys and the doors to open, with a preview PNG. Its `checks` flag glass crossed, walls crossed and eyes too close to a wall.
- **One Blender launcher:** new `scripts/blender/pipeline.py`, with modes `build`, `test`, `final` and `check`.
  - It is one detached MCP call; you then poll `pipeline_status.json`.
  - `test` renders the key frames plus the frame after each door, writes one contact sheet `tests/sheet.jpg` and estimates the time per frame.
  - `final` renders, encodes and keeps the measured s/frame and the ETA.
- `doors.py` reports `suspicious` leaves (size does not match the opening).
- **Flow:**
  - the approval gate asks one question ("Continue to 3D?");
  - video length and resolution are asked only in `drone-video`, when a video is wanted;
  - a change request with two readings is asked with the readings as options before drawing;
  - a fixed closing summary of 6 lines at most.
- `export.js … all` runs the GLB and the renders in one browser session; the renders double as the visual check, and `shot2.js` is for debugging only.
- Elevations and the sun report go with the version approved for 3D, not with every plan revision.
- `tools/release.sh <version>` bumps the version in every file and builds `dist/floorplan-to-3d-house.plugin`.

## 1.5.3 (2026-11-08)
- **Fix `doors.py`: doors on the camera path did not open.** The GLB writes flat-shaded boxes with split vertices, so splitting by edges cut each leaf into 6–12 separate faces and only one face swung. Loose parts are now grouped by shared edges *or* coincident vertex positions. Checked in a render: the front door of a test house opens fully.
- The threshold stops and hinge-side choice from 1.5.2 are confirmed in renders.

## 1.5.2 (2026-11-08)
- **Blender MCP on Windows:** when Smart App Control blocks the `uvx`-built `blender-mcp.exe` ("Connection closed"), run the server with the signed Python (`py -c "from blender_mcp.server import main; main()"`) in `claude_desktop_config.json`. Documented in Step 7b and `references/blender-pipeline.md`.
- `camera_path.py`: each stop now steps onto the threshold (`CAM_THRESHOLD`, 0.25 m into the room; 0 = previous behaviour). From 0.8 m back, narrow doorways showed only jambs and walls. *Not yet checked in a render.*
- `doors.py`: picks the hinge side that keeps the open leaf out of the camera's view when it looks into the room. *Not yet checked in a render.*

## 1.5.1 (2026-11-08)
- **Step 7b asks before launching Blender:** "Open the 3D model in Blender on your computer?", with the options "Yes" / "I don't have Blender" / "Not now". When computer use is available it checks the install first and shows the result (e.g. "Blender 5.2 found"), but it still asks. "I don't have Blender" skips Step 7b and the video, and points to the GLB and to blender.org. The question is asked once per session.

## 1.5.0 (2026-11-08)
- **New Step 7b: open the finished 3D in Blender.**
  - Right after the exports, the skill opens the model in Blender on the user's PC, without asking; it is not the video and needs no approval.
  - It runs through the Blender MCP when connected. Otherwise it types into an open Blender's Python console with computer use, or writes a `.bat`/`.command` launcher.
- New `scripts/blender/open_in_blender.py`:
  - strips `KHR_materials_volume`, clears the scene and imports the GLB;
  - looks through the aerial camera in Material Preview and saves `<name>.blend` next to the GLB;
  - starts the MCP add-on server, either BlenderMCP or the "MCP" extension (`blmcp.server_start`);
  - writes `<name>_blender_open.json`.
  - Tested on Blender 5.2 (Windows) with a 30 MB GLB of 4,230 objects.
- Troubleshooting note: if the add-on server is running and the Blender MCP still reports "Connection closed", Windows Smart App Control may be blocking `uvx`/`blender-mcp.exe` on the client side.

## 1.4.0 (2026-11-07)
- **Every video is a 360° orbit of the house**, starting and ending on the front-door side, above the tree crowns.
- **60 s video = orbit + the house from inside:** the camera comes down to the front door, the door opens, and it walks every storey (climbing straight stairs) to the doorway of every space, looking in; each door on the way opens toward the room, glass sliding doors are looked through. Open-plan rooms with no wall between them are linked.
- New `scripts/cloud/camera_path.py`: builds `camera_keys`, `frames_src`/`frames_out`, `doors`, the tour order and the spaces left out (with reasons) from `layout.json`; `--preview` draws the path over the plan. Tested on both examples (15 of 17 spaces on one storey: the detached garage and workshop are reached only from outside; 12 of 12 on two storeys).
- **Path approval before rendering:** `camera_path.py --preview` draws the orbit and, per storey, the walk on the approval plan's 2 m grid with numbered stops; the skill shows it and asks to approve or change the path (`--skip`, `--order`, `--radius`, `--height`, `--cw`) before any Blender work.
- New Blender pass `scripts/blender/doors.py` (run by `run_all.py`): splits the merged door leaves without edit-mode operators, puts each pivot on its hinge and keys a 95° swing toward the next room; the front-door handle swings with its leaf.

## 1.3.0 (2026-11-07)
- **Reference grid on the approval plan:** `plan2d_simple.py` draws a light lettered grid (columns A, B, C… west → east; rows 1, 2, 3… top → bottom; labels on all four sides) so the user can say where things go ("pool in K14", "garage from C3 to G5"). 2 m squares by default, `PLAN_GRID_STEP` / `PLAN_GRID=0` to override. Writes `<png>.grid.json` (cell → scene x/z) and an `A-GRID` layer in the DXF; the skill explains how to turn a cell into metres and confirm it.
- **Model only = no video questions:** when the user chooses only the 3D model (in the request, the intake or an earlier answer), the approval gate asks the approval question alone and the skill never asks the video length, resolution or render time; Step 8 and `drone-video` are skipped unless the user raises the video again.
- **Packaging (plugin review): no more `exec()` in the Blender pipeline.**
  - shader-node helpers moved from `materials.py` to `scripts/blender/nodes.py`, and `scatter_group` from `setup.py` to `scripts/blender/scatter.py`; the passes `import` them instead of exec'ing `materials.py` or slices of `setup.py`;
  - `run_all.py` runs each pass file with `runpy.run_path(..., init_globals={"PARAMS": P})`; entry point is now `runpy.run_path(r"<scripts>/blender/run_all.py", init_globals={"PARAMS": {...}})["result"]`.

## 1.2.0 (2026-11-06)
- Video resolution question: 1920×1080, 1600×900 (recommended) or 1280×720, each with its estimated render time for 15 / 30 / 60 s (RTX 4060 reference; 1600×900 measured, the others scaled by pixel count). Asked in the approval gate and in `/drone-video`; the estimate is replaced by the measured test-frame time before launching.

## 1.1.2 (2026-11-03)
- **Packaging (plugin review):**
  - the sky is now `scripts/web/tex/sky.jpg` (79 KB, sRGB at 1/4 radiance) instead of a 2 MB base64 `sky.txt`; `engine.js` decodes it back to linear half-float for the environment map and no longer needs `RGBELoader`;
  - author is now "Paulo Silva" in `plugin.json`, matching the marketplace owner;
  - `setup_workspace.sh` pins ezdxf to `v1.4.5` instead of cloning `master`.

## 1.1.1 (2026-11-02)
- **Fix (Blender pipeline):** `tweaks.py`, `tweaks2.py`, `tweaks4.py` and `terrain.py` imported the `materials.py` helpers (`HELPERS_ONLY`) without passing `PARAMS`, so `materials.py` failed with `KeyError: 'dir'` and `run_all.py` stopped after the first pass. The helpers namespace now carries `PARAMS`, and `materials.py` no longer requires `dir` when imported as helpers.

## 1.1.0 (2026-11-01)
- **Elevations & section:** `elevations.py` draws the four elevations (titled by true bearing, with level / eave / ridge marks, finished and natural ground) and a section through the stair. Output: PNG per view, one sheet and a layered DXF.
- **Style presets:**
  - `styles/` holds `portuguese-contemporary`, `white-minimal`, `rural-stone` (terracotta roof) and `nordic-timber`;
  - `project.json "style"` takes a preset name or an inline object;
  - `style_from_colors.py` turns colours sampled from style photos into a preset;
  - the GLB carries the style into Blender; older GLBs get it from an optional `restyle` step.
- **Sun & daylight report:** `sun_report.py` computes direct-sun hours per room through its exterior glazing on 21 Mar / 21 Jun / 21 Dec, with occlusion by walls, roofs, the designed ground and trees. It writes ground sun-hour maps and flags rooms with little winter sun or long summer sun on west glazing.
- **Two storeys:**
  - schema: `storey` on any element, `floors[].holes` for stair voids, `railings` and balconies;
  - 3D page: storey selector (cut-away), walk mode across storeys, glass balustrades;
  - per-storey plans: `storey_filter.py`, with a "down" arrow on upper plans;
  - QA: headroom over the stair, guards at voids and upper terraces, low glazing upstairs;
  - new example: `examples/two-storey/`.
- **Tests:**
  - `navtest.js` takes a route file (`NAV_ROUTE`);
  - `shot2.js` accepts `js:` actions;
  - page loads tolerate slow machines.
- New icon and GitHub banner (designed in Canva; flat SVG versions kept in `assets/`).

## 1.0.0 (2026-11-01): first community release
- Packaged as a Claude plugin with three skills: `floorplan-to-3d-house` (full workflow), `validate-plan` (QA + 2D plan) and `drone-video` (Blender video).
- Self-contained package: scripts, web engine, CC0 textures (Poly Haven), Blender passes, and an invented reference example (synthetic site).
- `project.json` drives:
  - name and texts;
  - UI language (`en`, `pt-PT`);
  - latitude, north, area cap, setbacks;
  - camera views, walk start, garden lights and level labels.
- Intake: optional 1–2 photos (style / site) and optional address or GPS, with privacy defaults (address never embedded in the page).
- Mandatory 2D approval gate before any 3D work; the video question moved there.
- `validate_layout.py`: area cap, setbacks, stair riser/going/2R+G/width/top landing, door widths, room sizes, corridors, trees vs buildings.
- `plan2d_simple.py`: localised approval plan with setbacks below the minimum flagged.
- Engine fixes:
  - stair treads render as steps;
  - terrain stays under slabs (rooms below garden level, under stairs).
- Blender:
  - distance haze (mist-pass compositor) and smaller, denser far trees;
  - doors opening on walkthrough paths;
  - idempotent `final.py`;
  - render time measured, not guessed.
