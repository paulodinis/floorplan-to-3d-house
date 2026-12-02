# Layout, QA and the 2D approval plan (Step 4 in detail)

## Layout + simplified 2D plan
Author `site3d/layout.json` following `references/layout-schema.md`. `examples/layout_generator_example.py` shows the Python way.
- **Faithful mode — the five fidelity rules** (all checked by `validate_layout.py`, errors in faithful mode):
  1. **Sizes from the cotas, areas as written.** Build every room from the dimension chain (`measure.json`), wall face to wall face; set `area_ref` (and `dims_ref`) from the drawing. Never stretch a room to make an area match: when the polygon and the written area disagree, re-read the cotas (recess, niche, wall thickness); if they still disagree, show it to the user as a drawing inconsistency.
  2. **Door swing as drawn.** For every hinged door: `hinge` = the arc's centre jamb, `side` = the side the arc lies on; `leaves: 2` for double doors.
  3. **Sliders into the wall as drawn.** `pocket` on every slider whose leaf runs into the wall (dashed or hidden leaf inside the wall on the drawing); kind `pocket` for opaque pocket doors.
  4. **Everything outside too:** every passeio / lajeta area (`paths`), every alpendre (`porches`, with `area_ref`), every outdoor step or stair (`ext_stairs`), and the legend totals in `meta.ref_areas`.
  5. **Wall thickness as measured** (`meta.wall_t`, every wall `t` one of them). Room polygons on the faces (centreline ± t/2) make a wrong thickness show up as an area error.
- Wall poché → rectangles. Openings come from `gaps.py`, classified by what is on each side; then add hinge / side / pocket by reading each one on the drawing.
- **Redesign:**
  - respect the plot, ceded strips, setbacks and the area cap;
  - follow the slope with split levels;
  - existing trees: keep them, or list them as removed or transplanted.

Run, in order:
1. `python3 scripts/cloud/validate_layout.py project.json --md export/qa.md`. Fix the errors, or present each one as a decision for the user.
2. `python3 scripts/cloud/plan2d.py export/plan.dxf /tmp/x.png` writes the DXF with layers A-WALL, A-GLAZ, A-DOOR, A-ROOM…
3. `python3 scripts/cloud/plan2d_simple.py site3d/layout.json site3d/site.json export/plan_v<n>.png export/plan.dxf site3d/tex/mask1.png` writes the approval PNG and adds setback dimensions, north and the reference grid (layer `A-GRID`) to the DXF. It also writes `export/plan_v<n>.grid.json`.

Two storeys: run steps 2–3 once per storey after `python3 scripts/cloud/storey_filter.py site3d/layout.json <k> site3d/layout_s<k>.json --label "<name>"` (`LAYOUT_JSON=site3d/layout_s<k>.json` for plan2d.py). See `references/multi-storey.md`.

`plan2d_simple.py` also writes `export/plan_v<n>.check.png`, a ~1000 px crop of the buildings. **Read that one, not the full PNG**, to check labels, door swings, furniture and setbacks; send the full PNG to the user.

The plan draws doors on their real hinge and side (a dot marks the hinge), pocket sliders with the dashed cavity in the wall and the leaf half out of it, paths / porches as paving with labels, outdoor stairs with treads and an arrow, and under each room name the computed area and inside dimensions (red with "≠ drawing" when the area differs from `area_ref`). `PLAN_PX_PER_M` (default 60) sets the resolution; `PLAN_DIMS=0` hides the room dimensions.

Furniture is drawn on the plan (light boxes; `PLAN_FURNITURE=0` hides it) and `validate_layout.py` warns when a piece sits in a door swing, in front of a low window or glazed door, or in an opening. Kitchen counters and laundry machines under a window sill are allowed. Optional `plan_cars: [[x0, z0, x1, z1]]` in the layout draws car outlines in garages (plan only).

**Reference grid.** The plan carries a light grid: letters = columns (west → east), numbers = rows (top → bottom of the sheet), labelled on all four sides. Squares are 2 m by default; `PLAN_GRID_STEP=<m>` changes it, `PLAN_GRID=0` turns it off. Past column Z the letters go on AA, AB… When the user places something by cell ("a piscina em K14", "sofá no canto nordeste de J9", "garagem de C3 a G5"):
- read `plan_v<n>.grid.json`: cell `<L><n>` spans x ∈ [x0 + i·step, x0 + (i+1)·step], z ∈ [z0 + (n−1)·step, z0 + n·step] (i = column index from 0, scene x east, z south);
- a cell alone = its centre; a corner word = that corner of the cell, on the sheet (top = row 1 side); a range = the rectangle from the first cell to the last;
- confirm in one line with the metres it resolves to and what it touches (wall, setback, tree), then apply it to `layout.json`.

