# Fabrication Formats & Pipelines: Exporting a 3D City/Terrain Model to 3D Printing AND Laser-Cut Stacked Layers (as of Nov 2026)

Scope note: covers file formats, slicer and laser-software support, slicing tools, a format-agnostic pipeline design, color per layer, physical design rules, and local (UMN/Minneapolis) equipment access. It does not cover building-geometry or texture data sources, or photogrammetry. Research was done with web search plus fetches of primary pages (3MF spec repo, OrcaSlicer wiki, TouchTerrain README, GDAL docs, UMN pages). Many search results were summarized by the search tool. Where a claim rests only on a forum or third-party page, the note says so.

---

## Q1. 3D-printing formats and slicer support: which formats keep color and units, and what physical rules apply per process?

### Takeaway
3MF is the strongest single 3D container: it has explicit units, multiple objects, and an official Materials & Properties extension (v1.2.1, 2025) for per-vertex/per-triangle color groups and 2D textures. But slicers do not handle color the same way. Bambu Studio imports colors from OBJ (per-vertex or face colors, not texture maps). OrcaSlicer reads its own per-triangle `paint_color` attribute rather than the standard 3MF color resources. I found no evidence that PrusaSlicer or Cura turn imported file colors into multi-material assignments. So textured color reaches an FDM printer only after the texture has been reduced to a few filament colors, either by a separate tool or by the exporter itself.

### Cited Findings
**3MF spec / extensions**
- The 3MF Materials and Properties Extension is published at v1.2.1 (2025). Its chapters cover Color Groups, Texture 2D Groups with texture coordinates, and Texture 2D. These resources are OPTIONAL for producers but MUST be supported by consumers that claim the extension. — [3MF Materials Extension v1.2.1 PDF](https://3mf.io/wp-content/uploads/sites/106/2025/02/3MF_Materials_Extension_v1_2_1.pdf); [3mf.io extension page](https://3mf.io/?p=2162)
- In implementations, a ColorGroup holds color properties (vertex colors) and a Texture2DGroup holds texture-coordinate properties. Triangles reference them through `pid`/`pindex` (p1/p2/p3) attributes. — [threemf2 Rust crate source](https://docs.rs/crate/threemf2/latest/source/src/core/material.rs) (third-party implementation)
- The 3MF Slice Extension (v1.0.2, "Published", requires Core 1.x) stores stacks of 2D layers next to the core mesh. Producers can assign materials/properties to slice polygons and segments, "In this way lower-level printer data can be stored in the 3MF package." Every object must still have a core mesh, so consumers that ignore slices can still read the file. — [3MF Slice Extension spec (GitHub)](https://github.com/3MFConsortium/spec_slice/blob/master/3MF%20Slice%20Extension.md); [v1.0.2 PDF](https://3mf.io/wp-content/uploads/sites/106/2025/02/3MF_Slice_Extension_v1_0_2.pdf)
- Slice-extension details: `<slicestack id zbottom>` contains `<slice ztop>` elements, and `ztop` must increase monotonically. Each slice has `<vertices>` (x,y) and `<polygon startv>` with `<segment v2 p1 p2 pid>`, so properties such as color can be set per segment with interpolation. Polygons must be closed for "model" objects. `meshresolution="lowres"` marks a mesh too coarse to regenerate the slices from. Build transforms are restricted to planar ones (m22=1, etc.). — [3MF Slice Extension spec (GitHub)](https://github.com/3MFConsortium/spec_slice/blob/master/3MF%20Slice%20Extension.md)

**OrcaSlicer**
- Imports STL, 3MF, STEP, DRC (Draco), OBJ, AMF, SVG ("2D shapes are extruded into 3D models"), and ZIP. "STL: The basic format used for slicing. Other supported formats are converted to STL on import." Exports STL, DRC, generic 3MF, G-code, gcode.3MF, and the sliced preview as OBJ. The wiki does not say how OBJ/3MF colors are used on import. — [OrcaSlicer wiki: Import/Export](https://www.orcaslicer.com/wiki/general_settings/import_export)
- A Blender 3MF add-on developer reports that OrcaSlicer ignores 3MF `basematerials` for multi-color display. Painted color is stored as a per-triangle `paint_color` attribute (e.g., `paint_color="2C"` = filament slot 3). — [BlenderKit 3MF add-on page](https://www.blenderkit.com/addons/9a5b095b-304a-461f-b3ec-6e4a8044f9c0/) (third-party)
- The community fork "OrcaSlicer-FullSpectrum" says textured OBJs can keep texture/UV/vertex/face colors as editable model data, with textures embedded in its 3MF projects. It is a fork, not stock Orca. — [newreleases.io: OrcaSlicer-FullSpectrum v0.9.10](https://newreleases.io/project/github/ratdoux/OrcaSlicer-FullSpectrum/release/v0.9.10)

**Bambu Studio**
- Bambu's wiki says Bambu Studio "supports importing geometric data and color information from Obj files." An import dialog maps the detected colors to filaments. — [Bambu Lab wiki: Import OBJ](https://wiki.bambulab.com/en/software/bambu-studio/import_obj) (page returned HTTP 402 on fetch; quoted via search snippet)
- Users report that textured OBJs (MTL + image texture) often import without color. Bambu reads per-vertex RGB or per-face material colors, not texture maps. — [Bambu forum: can't import colored OBJ](https://forum.bambulab.com/t/cant-import-colored-obj-in-bambu-studio/231257/3); [PrintPal AMS converter page](https://printpal.io/tools/ams-converter) (third-party)
- A third-party web tool (PrintPal) converts a textured OBJ into a vertex-color OBJ quantized to 2–8 colors for Bambu Studio/OrcaSlicer. This is not a native slicer feature. — [PrintPal AMS converter](https://printpal.io/tools/ams-converter)
- A forum comparison of CAD-to-slicer paths found OBJ preserved face-level color in Bambu Studio more reliably than 3MF. — [Bambu forum: neutral slicers for coloring](https://forum.bambulab.com/t/neutral-slicers-for-coloring-printer-independent-workflows/200531)
- Users note that ".3mf files are not really universal": Bambu/Orca/Prusa project 3MFs carry vendor-specific data. — [Bambu forum thread](https://forum.bambulab.com/t/3mf-files-are-not-really-universal/7476)

**PrusaSlicer**
- A Prusa help page (SL1 product docs, Japanese) says material and texture information is ignored when an OBJ is imported. — [Prusa help (ja): 入力/出力](https://help.prusa3d.com/ja/product/sl1/%e5%85%a5%e5%8a%9b-%e5%87%ba%e5%8a%9b_209)
- A January 2025 Prusa forum reply says PrusaSlicer does not recognize colors in colored OBJ/MTL, 3MF, or 3DS files. Since 2.4, multi-material color is assigned by in-app painting (bucket fill/brush). — [Prusa forum: import model with color](https://forum.prusa3d.com/forum/prusaslicer/import-model-with-color/); [Prusa help: multi-material painting](https://help.prusa3d.com/article/multi-material-painting_262620)
- An OpenSCAD developer says PrusaSlicer's material selection depends on the 3MF having multiple parts/objects, not on color values. So exporting one object per color region is the dependable way to carry color into PrusaSlicer. — [OpenSCAD mailing list](https://lists.openscad.org/empathy/thread/2TYN7X4MXVY4VT5BSS5SAOJRA7VY6LON); see also [Prusa help: importing multi-material model](https://help.prusa3d.com/article/importing-multi-material-model_121191)

**UltiMaker Cura**
- UltiMaker's support article lists native loading of 3MF (including Cura projects), AMF, COLLADA (.dae/.zae), CTM, STL, 2D images, and G-code. OBJ is missing from that list but appears in community and older UltiMaker statements, so sources conflict on OBJ. No source shows Cura importing color. — [UltiMaker support: supported file types](https://support.ultimaker.com/articles/Knowledge/1667411286871); [Autodesk forum quoting UltiMaker](https://forums.autodesk.com/t5/fusion-support-forum/cura/m-p/8060936/highlight/true)

**Full-color processes**
- Full color is offered through 3D Systems ColorJet (binder jetting on gypsum), Stratasys PolyJet, HP Multi Jet Fusion color, and Mimaki inkjet. A vendor KB calls CJP, PolyJet, and HP MJF "the only 3 3D printing methods that currently support full-color production" (vendor claim). — [FacFox KB](https://facfox.com/docs/kb/cjp-polyjet-mjf-full-color); [All3DP full-color guide](https://all3dp.com/1/full-color-3d-printing-multicolor/?critical=1)
- Stratasys J55 (PolyJet): build volume about 140 x 200 x 190 mm, 18 µm resolution. HP Jet Fusion 580 Color: CMYK agents in nylon, about 190 x 332 x 248 mm build. A study recommends designing in CMYK for the HP 580. — [FacFox KB](https://facfox.com/docs/kb/cjp-polyjet-mjf-full-color); [3Dnatives Jet Fusion 580](https://www.3dnatives.com/en/3D-compare/imprimante/jet-fusion-580); [Emerald RPJ paper](https://www.emerald.com/insight/content/doi/10.1108/RPJ-04-2022-0136/full/html)
- Rize, which made the XRize full-color printer, closed in 2021. — [All3DP](https://all3dp.com/1/full-color-3d-printing-multicolor/?critical=1)

**Minimum feature rules**
- FDM: Formlabs' general guidance is roughly 1 mm walls, with wall thickness a multiple of nozzle diameter (e.g., 1.2 mm for a 0.4 mm nozzle). — [Formlabs blog: minimum wall thickness](https://formlabs.com/blog/minimum-wall-thickness-3d-printing/)
- TouchTerrain tells users to set print resolution "to the nozzle size of your printer typically around the diameter of the nozzle (~0.4 mm)." So for FDM, raster detail finer than about 0.4 mm is wasted. — [TouchTerrain README](https://github.com/ChHarding/TouchTerrain_for_CAGEO)
- Resin SLA (Formlabs Form 4): recommended 0.2 mm walls (supported/unsupported), 0.1 mm minimum embossed detail (measured 0.13 mm on Form 4, 0.24 mm on Form 3), 0.15 mm engraved detail, 0.4 mm clearance. An older Design Specs page lists 0.4 mm supported walls, so values depend on printer generation. — [Form 4 design guide (mirror PDF)](https://3d-edu.ch/wp-content/uploads/2025/09/Design-Guide-Form-4.pdf); [Formlabs Form 4 design guide](https://formlabs.com/global/white-papers/form-4-design-guide/); [Formlabs Design Specs](https://formlabs.com/support/Design-Specs/)
- SLS (Formlabs Fuse 1, for comparison): 0.6 mm vertical walls, 0.3 mm horizontal walls. — [TMU SLS design guide](https://torontomu.ca/content/dam/design-technology-lab/services/3d-printing/SLS_DesignGuide.pdf)

### Inferences
- General format properties (standard knowledge, not re-verified this session): STL has triangles only, with no units, color, or object grouping, and is usually read as mm. OBJ has no unit field but carries per-face material color via MTL, UV textures, and (as a common unofficial extension) per-vertex RGB after `v x y z`. PLY carries per-vertex color. AMF (XML) has units and color but saw little uptake. glTF/GLB is meters-based with PBR textures and is a common web/viewer format. I found no evidence that mainstream slicers accept glTF.
- Practical color tiers for the Gopher GIS export:
  1. Full-color texture: only via 3MF with Texture2D (for a print service or a PolyJet/HP/CJP machine) or a textured OBJ/glTF.
  2. Few-color FDM (2–8 filaments): the exporter should quantize itself, e.g., terrain green, water blue, buildings gray, roads dark. Write separate objects per color (works in Prusa/Orca/Bambu) and/or vertex-color OBJ (works in Bambu/Orca).
  3. Single color: STL/3MF geometry only.
- Doing the quantization inside Gopher GIS, not with third-party web tools, keeps the $0 open pipeline and avoids depending on how each slicer handles color.
- Watertightness: a DEM heightfield plus a flat base plus vertical side walls is closed by construction. Extruded building prisms should be booleaned (unioned) into the terrain, or at least sunk slightly below the terrain surface, so each object is manifold. Slicers convert everything to STL-like triangle soup internally (per the OrcaSlicer wiki), so non-manifold geometry causes slicing errors.
- lib3mf (the 3MF Consortium's official C++ library) is the natural choice for writing 3MF from a C++ app. Its API and license were not re-verified in this session.

### Gaps
- No current (2026) official PrusaSlicer changelog confirming or denying colored OBJ/3MF import. Evidence is a Jan 2025 forum post and a help page. PrusaSlicer 2.9.0 exists (Dec 2024), but its feature list was not read.
- SuperSlicer: no information found on its current status or color import.
- glTF/GLB import support in any slicer: no source found.
- Exact current Bambu wiki text (fetch blocked, HTTP 402).
- Whether OrcaSlicer (stock) reads 3MF `colorgroup`/`texture2dgroup` resources from non-Orca producers: not confirmed.

---

## Q2. Laser-cutting formats, design rules (kerf, registration, thickness, labels), and laser-control software

### Takeaway
SVG is the closest thing to a universal laser format. Every program checked (LightBurn, VisiCut, LaserGRBL, Glowforge, Inkscape-based flows) accepts it. PDF and DXF are second-tier: DXF often loses colors/layers, and Glowforge's DXF support is disputed. Vector paths are cut or scored, while embedded bitmaps (PNG/JPG) can only be raster-engraved. Plan for about 0.2 mm CO2 kerf in 3 mm plywood (half-kerf offset per side), and add registration features such as pin holes or engraved outlines of the next layer.

### Cited Findings
**Software and accepted formats**
- LightBurn: paid, with an unrestricted 30-day trial ("full software, with no watermarks and no limits"). It imports common vector and image formats. Third-party lists give AI, PDF, SVG, DXF, PLT, PNG, JPG, GIF, BMP. LightBurn's own docs say to check the Import dialog's "All Supported…" list. — [LightBurn home](https://lightburnsoftware.com/); [LightBurn download](https://lightburnsoftware.com/download); [LightBurn forum: input formats](https://forum.lightburnsoftware.com/t/input-file-formats-supported-by-lightburn/24646); [Longer3D guide](https://www.longer3d.com/blogs/software/lightburn-supports-file-formats-and-how-to-import-files) (third-party)
- LightBurn's Kerf Offset setting is reportedly available only for Ruida-controller lasers. — [LightBurn docs: Line mode cut settings](https://docs.lightburnsoftware.com/1.7/Reference/CutSettingsEditor/LineMode/) (via search summary)
- VisiCut (open source, LGPLv3, Java, Win/Mac/Linux, from RWTH Aachen) accepts SVG, DXF, EPS, LaserScript (.ls), and JPG (engraving only). DXF import is limited: "colors and layers are lost in most cases." The Inkscape extension is preferred over opening SVG directly. Text should be converted to paths. — [VisiCut manual (GitHub wiki)](https://github.com/t-oster/VisiCut/wiki/VisiCut-manual); [RWTH: VisiCut and DXF](https://hci.rwth-aachen.de/visicut-and-dxf?rCH=2); [RWTH: VisiCut and Inkscape](https://hci.rwth-aachen.de/visicut-and-inkscape); [RWTH export tips](https://hci.rwth-aachen.de/visicut-export-tipps); [RWTH: cut and engrave layers](https://hci.rwth-aachen.de/visicut-cut-and-engrave)
- LaserGRBL (GPLv3, for GRBL v0.9/1.1 diode/hobby lasers) imports raster images (jpg, bmp…) as line-by-line G-code or vectorized. Its only vector import is "svg only [Experimental]". It can also load and stream G-code. — [LaserGRBL GitHub](https://github.com/Gabrov/LaserGRBL)
- Glowforge: SVG and PDF vectors can be cut and scored. PNG/JPG are engrave-only, and bitmaps embedded in SVG/PDF are also engrave-only ("can't cut bitmaps"). DXF support is listed by some library guides but called unsupported in older forum posts. — [FGCU library: Glowforge formatting](https://library.fgcu.edu/glowforge/formatting); [Glowforge community: what file types cut](https://community.glowforge.com/t/what-types-of-files-will-allow-cuts/28281); [Glowforge community: won't cut SVG (bitmap)](https://community.glowforge.com/t/wont-cut-svg-or-pdf-file-says-its-a-bitmap/22844)

**Kerf**
- Typical CO2 kerf in 3 mm plywood is about 0.15–0.25 mm (about 0.20 mm for 3 mm birch ply). To compensate, offset the cut path by half the kerf per side: outer profiles outward, holes/slots inward. Measure with a test square plus frame (example: (20.30 − 19.70)/2 = 0.30 mm). Do not compensate twice if the operator/machine already offsets. — [Studio Matrx: kerf and materials (Aug 2026)](https://www.studiomatrx.org/students/digital-fabrication-robotics/kerf-and-materials); [Durmapress: laser kerf](https://www.durmapress.com/laser-cutting-kerf/); [1Laser wiki: kerf compensation](https://wiki.1laser.com/en/knowledge-base/popularization/kerf-compensation); [SendCutSend: what is kerf](https://sendcutsend.com/what-is-kerf-in-laser-cutting/)

**Layered topographic-map practice**
- QGIS workflow: Raster > Extraction > Contour, simplify geometry, cut each elevation layer separately, and use different stroke colors for cut and engrave so the laser can run both operations. — [RUC FabCloud: topographic map](https://fabcloud.ruc.dk/topographic-map/)
- Filter out very short contours, since tiny islands are hard to cut in wood. — [The Sham Blog: laser-cut topo map design](https://theshamblog.com/making-a-laser-cut-topo-map-the-design-phase/)
- Registration: engrave the outline of the layer above onto each layer as a placement guide, and/or add alignment pin holes through all layers. No hole sizes were given. Users of GIS-derived layered maps also struggle with "not enough layers", which is a vertical-resolution problem (see Q7). — [LightBurn forum: layered maps from GIS data](https://forum.lightburnsoftware.com/t/layered-maps-from-gis-data-struggling-with-not-enough-layers-is-there-a-better-way/90917)
- A Glowforge project scored alternate contours on one sheet and cut the others, then swapped on a second sheet so layers overlap. — [Glowforge community: Vail topo map](https://community.glowforge.com/t/vail-topo-trails-map/81383?page=2)
- Instructables guide to laser-cut contour maps. — [Instructables: Laser Cut Contour Maps](https://instructables.com/Laser-Cut-Contour-Maps)

### Inferences
- Recommended SVG conventions for the export (synthesized from the sources above):
  - Root `width`/`height` in mm, with `viewBox` in mm units.
  - Cut paths as hairline strokes, no fill, in one color (e.g., pure red #FF0000).
  - Score/engrave-outline paths (next layer's footprint, registration marks) in a second color (blue).
  - Raster engrave as a separate `<image>` or a separate PNG.
  - Layer ID text converted to paths.
  - One file per layer, plus an optional nested "sheet" file.
  - This matches the VisiCut and Glowforge rules (vectors cut, bitmaps engrave) and the LightBurn color-to-layer convention.
- Registration options for a stacked model:
  1. Two or more through-holes in a margin "frame" or in every layer, for dowels or bamboo skewers.
  2. Engraved outline of layer i+1 on layer i (no extra holes, and it shows where the next piece goes).
  3. A full-sheet "frame" approach: every layer is cut from same-size sheets with identical outer borders, so stacking edge-to-edge registers them. This works especially well for terrain, where low layers cover most of the area.
- Disconnected islands (hilltops, individual buildings) on a layer need either the engraved-outline guide on the layer below or a dowel. Otherwise their position is lost.
- Kerf compensation should be done in the exporter (polygon offset by ±k/2) with k as a user parameter defaulting to 0, so operators who compensate at the machine don't double-offset. Clipper2 (C++ polygon clipping/offsetting library) is a natural implementation choice (not re-verified this session).
- Layer labels: engrave the layer number and an orientation arrow in a spot that the layer above will cover. Then labels are invisible in the finished stack but useful during assembly.

### Gaps
- xTool Creative Space, K40 Whisperer, Epilog and Universal Laser Systems drivers (print-to-laser from PDF/Inkscape): not researched in this session. Formats and current status unverified.
- Specific dowel-hole size and tolerance recommendations: no source found.
- Kerf values for chipboard/cardboard and MDF, and for the specific UMN machines: not found.
- Minimum cuttable feature width (thin bridges and slivers) per material: no sourced figure found.

---

## Q3. What do UMN and Minneapolis makerspaces offer (laser cutters, 3D printers, full-color), and is student access free?

### Takeaway
UMN Libraries' makerspaces (the Toaster in Walter Library and the HSL Makerspace) are the clearest free option: "Equipment and materials are always free for UMN students, staff, and faculty." They have Prusa FDM printers, a Formlabs Form 3 resin printer, and a Universal Laser PLS 6.75 laser cutter, and they supply acrylic, MDF, and cardboard. CSE's Anderson Labs have laser cutters and about 20 printers with 24/7 U Card access after orientation, but costs were not found. No full-color (PolyJet/binder-jet) printer accessible to students was found, and no fabrication equipment was found at Hennepin County Library.

### Cited Findings
- UMN Libraries makerspaces: Walter Makerspace ("The Toaster Innovation Hub", Walter Library basement) and HSL Makerspace (Health Sciences Education Center 5-101). Equipment lists include Prusa i3 MK3S/MK3 and Prusa Mini printers, a FormLabs Form3 resin system, a Universal Laser PLS 6.75 laser cutter, Cricut Maker, Roland GS-24 vinyl cutter, AxiDraw V3 plotter, and Mayku Formbox. "Equipment and materials are always free for UMN students, staff, and faculty"; the spaces are "open to UMN folks from all majors, programs, and skill levels." — [UMN Libraries libguide: Getting started in the makerspaces](https://libguides.umn.edu/makerspaces/home)
- Per the UMN Libraries makerspaces page, prints must be started in person (no cloud printing), printers are first-come first-served without reservations, HSL also has Prusa MK4 printers, resin printing is at Walter, and the laser cutting materials provided are acrylic, MDF, and cardboard. — [UMN Libraries: Makerspaces](https://www.lib.umn.edu/spaces/makerspaces); [UMN Libraries makerspace code of conduct](https://www.lib.umn.edu/about/makerspace-use) (via search summary)
- UMN Libraries posted a makerspace project-assistant job in Jan 2026, so the spaces are actively staffed. — [Minitex news, Jan 2026](https://minitex.umn.edu/news/2026-01/university-minnesota-seeks-makerspace-project-assistant)
- Anderson Student Innovation Labs (CSE): Design Lab (ME 2-134) has 3D printers, laser cutters, electronics, vacuum forming, and more. Build Lab (CivE 335) has 3D printers, 3D scanners, CNC router, and wood/metal/welding shops. Polaris Machine Shop (ME 176) has a waterjet. Laser-cutter material storage is on shelf 5, and a "Laser Room" wall holds free-to-use scraps. — [Anderson Labs: Makerspaces](https://cse.umn.edu/andersonlabs/makerspaces)
- Completing the Anderson Labs orientation grants 24/7 U Card access to the Design Lab and Build Lab. — [Anderson Labs: Hours and Locations](https://cse.umn.edu/andersonlabs/hours-and-locations)
- At the labs' opening: "four laser cutters where students can cut wood, plastic and cardboard," and 20 3D printers (16 DIY, 4 high-end), "the largest 3D printing facility on campus." These counts date from the 2017 opening and may have changed. — [CSE: New innovation labs](https://cse.umn.edu/node/41051); [CSE by the numbers: Anderson Labs](https://cse.umn.edu/college/news/cse-numbers-anderson-innovation-labs)
- College of Design runs a digital fabrication lab ("DigiFabLab") in Rapson Hall. Sources are 2011–2016, so equipment is unknown. A Digital Fabrication Specialist (Justin Kindelspire, 139 Rapson Hall) supports students in the fabrication shops. — [The Line Media 2011](https://www.thelinemedia.com/innovationnews/digifablab110911.aspx); [Rhino blog 2012](https://blog.rhino3d.com/2012/05/new-rhinofablab-at-univ-of-minnesota.html); [UMN Design directory](https://design.umn.edu/directory/justin-kindelspire)
- Hennepin County Library: searches of hclib.org found the Best Buy Teen Tech Center in Minneapolis Central (music/video/graphic design/programming) and Blender on library computers, but no 3D printer or laser cutter listing. — [HCL: Best Buy Teen Tech Center](https://www.hclib.org/about/locations/bbttc); [HCL: Computers and technology](https://www.hclib.org/en/programs/computers-technology/)

### Inferences
- For a $0 budget, the UMN Libraries makerspaces are the default target. Free materials (cardboard, MDF, acrylic) suit the laser-layer route, and Prusa FDM printers suit the 3D-print route.
- The PrusaSlicer/Prusa printer fleet means the 3D-print color path at UMN is PrusaSlicer-based (MMU painting or per-object filament assignment). So "one object per color" 3MF export matters more than vertex-color OBJ.
- The Universal Laser PLS line is normally driven through a Windows print driver, so the practical input at the makerspace is likely a PDF/SVG printed from Inkscape or a similar program. This needs confirming with staff.
- Because the Form 3 is available, resin is an option for the "one or a few buildings" scale (fine detail), and FDM for the whole-area terrain.

### Gaps
- PLS 6.75 bed size and the exact Anderson Labs laser models: not confirmed from official pages. Ask lib-maker-vr@umn.edu and Anderson Labs staff.
- Anderson Labs fees and filament costs, and accepted file formats at any UMN space: not found.
- Full-color 3D printing (PolyJet/CJP/HP) at UMN available to students: no evidence found. The College of Design inventory is unknown.
- Minneapolis public makerspaces outside HCL (e.g., community makerspaces): not researched.

---

## Q4. Tools that slice a mesh into layers, and GIS-to-print tools

### Takeaway
Few current open-source tools slice a mesh into per-layer cut files. PrusaSlicer dropped Slic3r's `--export-svg`, but it can still export SLA layers as PNG. Kiri:Moto (browser, free) has a laser mode that outputs SVG/DXF cross-sections. OpenSCAD `projection(cut=true)` in a loop and Blender add-ons also work. Autodesk Slicer for Fusion is deprecated (final 2020 build). For a 2.5D terrain+buildings heightfield, GDAL's `gdal_contour -p` can make filled contour polygons directly from a raster, which skips mesh slicing entirely. TouchTerrain (v3.6) is the most capable free DEM-to-STL/OBJ tool.

### Cited Findings
- PrusaSlicer CLI has no `--export-svg`. The original Slic3r had it ("export an SVG file containing slices instead of G-code"), and users asked why it was removed (issue #1805, no clear resolution). PrusaSlicer has `--export-sla` / `--sla`: "Slice the model and export SLA printing layers as PNG." — [PrusaSlicer GitHub issue #1805](https://github.com/prusa3d/PrusaSlicer/issues/1805); [PrusaSlicer CLI wiki (marked unmaintained)](https://github.com/prusa3d/PrusaSlicer/wiki/Command-Line-Interface); [Debian man page prusa-slicer (trixie)](https://dyn.manpages.debian.org/trixie/prusa-slicer/prusa-slicer.1); [Debian buster slic3r-prusa man page](https://dyn.manpages.debian.org/buster/slic3r-prusa/slic3r-prusa3d.1)
- Kiri:Moto laser mode "intelligently slices a 3D model and lays out the cross sections for export to DXF or SVG." — [Thingiverse: Kiri:Moto app](https://www.thingiverse.com/apps/kirimoto)
- Kiri:Moto behavior, per the forum (older posts):
  - Layer height 0 makes it pick midpoints between Z vertices, which suits stepped building models.
  - A minimum slice height option was added for auto-detect.
  - Per-polyline height annotations were added to the SVG output.
  - The developer floated variable thickness (comma-separated heights) but had not implemented it.
  - There was no option for one DXF per slice (logged as a feature request).
  - Exported SVG keeps per-layer colors, which LightBurn reads as separate layers.

  — [grid.space forum: varying heights](https://forum.grid.space/t/laser-mode-support-varying-heights/95); [grid.space forum: multiple DXFs](https://forum.grid.space/t/large-scale-laser-slicing-multiple-dxfs/1067); [grid.space forum: no color for merged slicing](https://forum.grid.space/t/laser-mode-no-color-for-merged-slicing/90)
- Autodesk Slicer for Fusion 360 is "no longer maintained", and the technology is deprecated without support. A final release for Mac/Windows is still offered (page dated Aug 14, 2020). — [Autodesk support: Slicer for Fusion 360](https://knowledge.autodesk.com/support/fusion-360/troubleshooting/caas/downloads/content/slicer-for-fusion-360.html)
- Blender: "Laser Slicer" (free, rgsouthall) exports object slices to SVG for laser cutting. It was built for Blender 2.8, problems are reported on newer versions, and it ignores depth/overlap. "B.slicer" (paid, $10+) slices along an axis with set thickness and exports organized SVG layers. — [Laser Slicer source](https://git.tdem.in/rgsouthall/laser_slicer); [BlenderArtists: Laser Slicer 2.8](https://blenderartists.org/t/laser-slicer-blender-2-8/1141692); [B.slicer](https://blender-addons.org/b-slicer/); [B.slicer Gumroad](https://bill3dd.gumroad.com/l/Bslicer)
- OpenSCAD: `projection(cut=true)` cuts at Z=0. Translating the model in Z inside a loop produces layers, which are laid out in a grid and exported as SVG/DXF, then nested in Inkscape. The cut output carries no color. The `laserscad` library automates sheet layout and DXF export. — [Makerspace Leiden wiki: slicing a 3D object to SVG](https://wiki.makerspaceleiden.nl/mediawiki/index.php/Slicing_a_3D_object_to_SVG); [OpenSCAD mailing list](https://lists.openscad.org/empathy/thread/S5JN2PG33PSD26BKJCUHOEAFAWFPWDFQ); [laserscad (GitHub)](https://github.com/mbugert/laserscad/)
- GDAL `gdal_contour`: `-p` "Generate contour polygons rather than contour lines". `-fl` sets fixed levels ("at least two levels are required in polygon mode"). `-i` sets the interval. `-off` sets the offset. `-amin`/`-amax` name the min/max elevation attributes on each polygon. Polygons are created "for values between each level", and MIN/MAX can be included as special values. — [GDAL docs: gdal_contour](https://gdal.org/en/stable/programs/gdal_contour.html)
- TouchTerrain (Iowa State, Harding & Hasiuk):
  - The README is titled version 3.6, with a 3.6.1 option noted.
  - Outputs binary STL ("preferred"), ASCII STL, OBJ, or GeoTIFF only.
  - Parameters include `tilewidth` (mm), `printres` (≈ nozzle size), `ntilesx/ntilesy`, `basethick`, and `zscale` ("Vertical exaggeration versus horizontal units", default 1.0).
  - Accepts any GDAL-readable local DEM via `importedDEM`, with `printres=-1` for native resolution.

  — [TouchTerrain GitHub README](https://github.com/ChHarding/TouchTerrain_for_CAGEO); [TouchTerrain AGU 2020 poster](https://public.vrac.iastate.edu/~charding/TouchTerrain%20AGU%202020%20poster.htm)
- A 2021 paper says Terrain2STL and The Terrainator are similar free web apps but "appear not to be in active development" and lack TouchTerrain's DEM sources and features. — [ISPRS IJGI 10(3):108 (PDF)](https://mdpi-res.com/d_attachment/ijgi/ijgi-10-00108/article_deploy/ijgi-10-00108.pdf)
- CADMAPPER: free extracts up to 1 km² (account needed); larger areas up to 100 km² for "a small fee" with an academic discount; exports DXF, SKP, 3DM, 3DS. Third-party sources only. — [Arch2O guide (2026)](https://www.arch2o.com/cad-mapper-free-cad-files-of-any-area-in-the-world/); [Schwarzplan provider comparison](https://schwarzplan.eu/en/city-map-cad-providers/)

### Inferences
- Gopher GIS should not depend on external slicers for laser layers. Its geometry is 2.5D: a DEM plus extruded building heights, i.e., a digital surface model (DSM). For any slice height z, the solid cross-section is exactly the region where DSM(x,y) ≥ z. So:
  1. Rasterize the buildings into a DSM grid at the target resolution (DEM height, replaced by roof height inside footprints).
  2. For each layer level z_i, threshold the grid and extract polygons with marching squares (the same as `gdal_contour -p -fl z_i …`), or use the exact footprint polygons for building walls.
  3. Simplify, drop islands below a minimum area, offset by kerf, and add registration features.

  This handles flat-roof prisms exactly, and LOD2 roofs or overhangs only approximately. Overhangs (photogrammetry meshes) would need true mesh-plane intersection, as in Kiri:Moto or OpenSCAD.
- External tools are useful for validating the exporter's output, e.g., opening the exported 3MF/STL in Kiri:Moto laser mode and comparing outlines.
- PrusaSlicer's SLA PNG export proves the "PNG stack" representation is a mainstream printer format (see Q5).

### Gaps
- OSM2STL, Map2Model, and blosm (Blender OSM add-on): not researched in this session. Current status and licenses unknown.
- Official Kiri:Moto laser-mode documentation (docs.grid.space) was not retrieved. Behavior is from older forum posts.
- Whether the GDAL version introducing `gdal_contour -p` is ≥ 2.4: the docs page doesn't say.
- Terrain2STL current status (2026): not checked directly.

---

## Q5. Is there a genuinely "universal" format for both 3D printing and laser cutting? Evaluation of candidate canonical artifacts and pipeline architecture

### Takeaway
No single file is accepted natively by both slicers and laser software. 3MF is universal on the 3D-print side, and SVG (plus PNG) on the laser side. The most "universal" single container on paper is 3MF with the Materials extension (color/texture) plus the Slice Extension (per-layer polygons with properties), but no laser software found reads 3MF. The robust answer is one internal canonical model, a watertight, colored, unit-aware solid in mm, and an exporter that writes a bundle: `model.3mf` (plus optional STL/OBJ) for printing, and `layers/NNN.svg` + `layers/NNN.png` + `manifest.json` for laser/paper stacks, all derived from the same coordinates.

### Cited Findings
- 3MF core plus the Slice Extension lets one package hold both the mesh and a slicestack of 2D polygons. Producers can attach properties (via `pid`/`p1`/`p2`) to slice segments. A mesh is still required, so non-slice-aware consumers stay compatible. — [3MF Slice Extension spec](https://github.com/3MFConsortium/spec_slice/blob/master/3MF%20Slice%20Extension.md)
- 3MF Materials extension supports color groups and 2D textures (v1.2.1). — [3MF Materials Extension v1.2.1](https://3mf.io/wp-content/uploads/sites/106/2025/02/3MF_Materials_Extension_v1_2_1.pdf)
- OrcaSlicer imports SVG and extrudes 2D shapes into 3D, so SVG crosses into the 3D-print side in a limited way. — [OrcaSlicer wiki](https://www.orcaslicer.com/wiki/general_settings/import_export)
- Laser programs accept SVG broadly (LightBurn, VisiCut, LaserGRBL, Glowforge), but none was found to accept 3MF/STL directly. Kiri:Moto is the bridge, taking a 3D model in and putting SVG/DXF out. — [VisiCut manual](https://github.com/t-oster/VisiCut/wiki/VisiCut-manual); [LaserGRBL](https://github.com/Gabrov/LaserGRBL); [FGCU Glowforge formatting](https://library.fgcu.edu/glowforge/formatting); [Thingiverse Kiri:Moto](https://www.thingiverse.com/apps/kirimoto)
- PNG layer stacks are a native printer format for masked-SLA/DLP: PrusaSlicer exports "SLA printing layers as PNG". — [Debian prusa-slicer man page](https://dyn.manpages.debian.org/trixie/prusa-slicer/prusa-slicer.1)
- Vendor project 3MFs (Bambu/Orca/Prusa) are not fully interchangeable. OrcaSlicer exports a "Generic 3MF ... without printer, material, or process information" for interchange. — [Bambu forum: 3MF not universal](https://forum.bambulab.com/t/3mf-files-are-not-really-universal/7476); [OrcaSlicer wiki](https://www.orcaslicer.com/wiki/general_settings/import_export)

### Inferences
**Candidate (a): watertight mesh (3MF; OBJ/STL fallback) as the canonical artifact, then slice per process**
- Pros: every slicer accepts it, it carries units and color (3MF), it is the true geometry, and laser layers can be derived by slicing (Kiri:Moto, OpenSCAD, or Gopher's own slicer).
- Cons: laser users need an extra tool. Color per layer is not automatic. Slicers mostly ignore 3MF color resources.

**Candidate (b): per-layer vector outlines (SVG/DXF) plus per-layer color PNGs as the canonical artifact**
- Pros: directly cuttable or engravable. Also printable on paper (inkjet the PNG, then cut the SVG), which matches the assignment wording "matching stacks of slice images and cutting-plane images". Color is explicit per layer.
- Cons: geometry is quantized to the layer thickness, so it is lossy and tied to one sheet thickness and scale. Re-slicing for a different material thickness needs the source model. A 3D print rebuilt by extruding each SVG (Orca's SVG import) gives a terraced model and loses the smooth terrain.

**Candidate (c): voxel/volume (PNG slice stack as in resin printers; OpenVDB)**
- Pros: handles any topology, and color per voxel is natural. It is native to SLA/DLP and to full-color voxel printing workflows.
- Cons: huge files at fine resolution. Laser software needs vectors, so (b) would have to be re-vectorized. FDM slicers don't accept it.

**Recommendation (architecture)**
- Canonical internal model, in memory:
  - A closed solid in physical mm after applying scale and vertical exaggeration, with color as either UV texture (satellite drape) or quantized per-face labels.
  - Store the transform (geographic CRS to model mm, z-exaggeration) once.
- Exporter writes a bundle from the same transform:
  1. `model.3mf`:
     - Unit mm.
     - Terrain and buildings as separate objects, or one object per quantized color class (works in PrusaSlicer/Orca/Bambu).
     - Optional texture2dgroup for full-color services.
     - Optional slicestack holding exactly the same polygons as the SVGs.
  2. `model.stl` / `model_vertexcolor.obj` as fallbacks.
  3. `layers/layer_000.svg …`:
     - mm units.
     - Cut = red hairline, score/next-layer guide = blue, label text as paths.
     - Registration holes at identical coordinates in every file.
     - Kerf offset applied or not, per the manifest.
  4. `layers/layer_000.png …`:
     - Same extent and origin as the SVG, at a known DPI/px-per-mm.
     - Color of the region visible from above on that layer (see Q6).
  5. `manifest.json`:
     - Scale (1:N), z-exaggeration, layer thickness, z of each layer, kerf, material, sheet size, CRS, and bounding box.
- One code path computes layer polygons (DSM threshold or mesh-plane intersection), and both the SVG and the 3MF slicestack serialize it, so the outputs line up. The "universal format" answer for the team: 3MF for printers plus SVG+PNG for cutters, generated together. The 3MF Slice Extension is the closest standard way to bundle both in one file, but laser tools won't read it.

### Gaps
- No laser-control program was found that reads the 3MF Slice Extension, and no slicer was confirmed to read the slicestack (rather than ignoring it).
- OpenVDB/voxel color formats for printing (e.g., PolyJet voxel-print workflows) were not researched.
- AMF and glTF were not evaluated against current slicers.

---

## Q6. Producing per-layer color images aligned to cut outlines; precedents (LOM, Mcor, layered paper)

### Takeaway
Mcor's Selective Deposition Lamination (SDL) is the commercial precedent for colored layered paper models. Each sheet was inkjet-printed in color, then glued and cut, which is the same "matching stack of slice images and cutting outlines" idea. Mcor stopped trading in 2019. For Gopher GIS, an aligned per-layer color image can be rendered with the existing OpenGL pipeline: an orthographic top-down view clipped to each layer's z-band, at the same mm-to-pixel mapping as the SVG.

### Cited Findings
- Mcor's SDL process (developed 2003) selectively deposited water-based adhesive on each sheet of paper before laying the next. Color came from printing each sheet "using a modified 2-dimensional inkjet printer, and Mcor's special water-based ink." The IRIS was described as the first 3D printer to follow a global color-accuracy standard, and IRIS HD offered "360° high-definition colour." — [TCT Magazine: Mcor IRIS color standard](https://www.tctmagazine.com/additive-manufacturing-3d-printing-news/mcor-iris-1st-3d-printer-to-embrace-international-colour-acc/); [3D Printing Industry: IRIS HD](https://3dprintingindustry.com/news/mcor-presents-picture-perfect-color-3d-printing-new-iris-hd-49389/); [Wikipedia: Mcor Technologies](https://en.wikipedia.org/wiki/Mcor_Technologies_Ltd)
- Mcor assets and IP were acquired by CleanGreen3D Limited in Nov 2019, and Mcor ceased trading. This is from a database entry; no primary press release was found. — [Dealroom: Mcor Technologies](https://dealroom.co/companies/mcor-technologies/)
- Staples planned to offer Mcor IRIS color paper printing in copy centers (2012). — [Fabbaloo 2012](https://www.fabbaloo.com/2012/11/breaking-staples-to-use-mcor-iris-in-copy-centers-html)
- OpenSCAD `projection(cut=true)` slices carry no color, so tool-based slicing gives outlines without imagery. — [OpenSCAD mailing list (2026 thread summary)](https://lists.openscad.org/empathy/thread/S5JN2PG33PSD26BKJCUHOEAFAWFPWDFQ)
- The 3MF Slice Extension lets properties (e.g., color) be set at segment endpoints with interpolation. That colors the outline/edge, not filled per-pixel imagery. — [3MF Slice Extension spec](https://github.com/3MFConsortium/spec_slice/blob/master/3MF%20Slice%20Extension.md)
- Laser-cut topo makers engrave the outline of the next layer onto each layer as a visual and registration guide, a monochrome form of a "layer image". — [LightBurn forum](https://forum.lightburnsoftware.com/t/layered-maps-from-gis-data-struggling-with-not-enough-layers-is-there-a-better-way/90917)

### Inferences
- What each layer's image should show: in a stack, the visible part of layer i is its top face minus the area covered by layer i+1 (plus its edge, if thick). So the image for layer i should be the texture or color of the model surface over {DSM ≥ z_i}, rendered from above. Pixels where DSM ≥ z_{i+1} will be covered and can be left as is, or masked to save ink.
- OpenGL implementation sketch for Gopher GIS:
  - Set up an orthographic camera looking straight down, framing the layer sheet extent in mm. Viewport size = sheet_mm × px_per_mm (e.g., 300 dpi ≈ 11.8 px/mm).
  - Render the textured terrain+building mesh with a clip plane (`gl_ClipDistance`) discarding geometry below z_i. Read back with `glReadPixels` and save as PNG.
  - The cut outline (same transform) comes from the DSM threshold at z_i. Mask the PNG by the outline (alpha) so image and cut align by construction.
  - Building walls (vertical faces) are invisible from above. For paper/cardboard models, an optional "edge band" can be printed, or the facade texture can be wrapped onto layer edges. That is research-grade, so leave it out of the MVP.
- Output usage per process:
  - Paper or cardstock: print the PNG with an inkjet, then laser- or knife-cut using the SVG. Registration needs printed crop or registration marks matching the SVG holes, or print-then-cut alignment on the laser by camera, or a jig.
  - Wood or MDF: raster-engrave a grayscale version of the PNG (laser engraving is single-tone), then vector-cut.
  - 3D print: the PNG stack is unused, and color goes through the 3MF.
- Engraving a grayscale satellite image on wood gives a sepia-like image. Engraving power maps to darkness, and dithering mode matters (LightBurn/LaserGRBL image modes).

### Gaps
- Academic work on colored laminated paper models or "paper layer sculptures" beyond Mcor (e.g., HCI fabrication papers on layered/laminated color models) was not found within the search budget.
- Print-then-cut registration methods for UMN's specific laser (camera alignment?): unknown.
- Whether CleanGreen3D sells a successor paper/color process (as of 2026): not verified.

---

## Q7. Physical scale feasibility: sizes, minimum features, vertical exaggeration, and layer counts

### Takeaway
At whole-area scale (9.4 x 7.8 km), real buildings are below FDM and even laser resolution, and city relief is only a few millimetres. Vertical exaggeration (TouchTerrain exposes it as `zscale`) is needed, buildings should be treated as exaggerated blocks or dropped, and the terrain becomes only a handful of layers unless thin (≈1 mm) sheets are used. At building scale (1:200–1:1000), both FDM and laser-stack processes resolve storeys and roofs well.

### Cited Findings
- FDM minimum walls are about 1–1.2 mm for a 0.4 mm nozzle, and resolution should be about the nozzle diameter (~0.4 mm). — [Formlabs blog](https://formlabs.com/blog/minimum-wall-thickness-3d-printing/); [TouchTerrain README](https://github.com/ChHarding/TouchTerrain_for_CAGEO)
- Resin (Form 4): about 0.2 mm walls and 0.1 mm embossed detail. — [Form 4 design guide](https://3d-edu.ch/wp-content/uploads/2025/09/Design-Guide-Form-4.pdf)
- TouchTerrain's `zscale` is "Vertical exaggeration versus horizontal units" (default 1.0). The README suggests large z-scales (100–500) combined with its `sqrt` option for terrain spanning huge elevation ranges, and about 0.5 for its synthetic sample. It gives no general recommended value. — [TouchTerrain README](https://github.com/ChHarding/TouchTerrain_for_CAGEO)
- CO2 kerf is about 0.2 mm in 3 mm plywood. — [Studio Matrx](https://www.studiomatrx.org/students/digital-fabrication-robotics/kerf-and-materials)
- Users making GIS-derived laser-cut maps report "not enough layers" for low-relief terrain. — [LightBurn forum](https://forum.lightburnsoftware.com/t/layered-maps-from-gis-data-struggling-with-not-enough-layers-is-there-a-better-way/90917)
- Formlabs Form 4: 0.13 mm measured embossed detail. HP 580 build is about 190 x 332 x 248 mm and J55 about 140 x 200 x 190 mm, so the largest full-color machines still need tiling or a smaller scale for the whole area. — [Form 4 guide](https://3d-edu.ch/wp-content/uploads/2025/09/Design-Guide-Form-4.pdf); [FacFox KB](https://facfox.com/docs/kb/cjp-polyjet-mjf-full-color)

### Inferences
Rules of thumb computed from the stated area and the cited process limits. Model size (mm) = real size (m) × 1000 / N for a scale of 1:N.

**Whole area (9.4 x 7.8 km)**

| Scale | Model footprint | Fits |
|---|---|---|
| 1:20,000 | 470 x 390 mm | Larger than typical ~250 mm desktop FDM beds, so needs 2x2 tiles (TouchTerrain's `ntilesx/y` approach) or a large laser bed |
| 1:40,000 | 235 x 195 mm | About one desktop FDM bed |
| 1:26,000 | ≈ 362 x 300 mm | Example: whole area on a 600 x 300 mm laser bed |

**Buildings at whole-area scale**

| Real size | 1:20,000 | 1:40,000 |
|---|---|---|
| 8 m tall | 0.4 mm (1–2 FDM layers at 0.2 mm) | 0.2 mm |
| 20 m footprint | 1.0 mm (≈ minimum FDM wall) | 0.5 mm (below FDM minimum, about resin minimum) |
| 100 m tower | 5 mm | — |

- At 1:40,000, only large buildings survive.
- Choose one of: buildings exaggerated 3–5x vertically and merged into blocks; only landmarks; or buildings dropped at whole-area scale.
- The resin/Form 3 route improves this about 2–5x (0.2 mm features ≈ 4–8 m real at 1:20,000–1:40,000).

**Terrain relief and exaggeration**
- Relief R metres at 1:N becomes R × 1000/N mm. Example (illustrative, not the actual study-area relief): 60 m relief at 1:40,000 is 1.5 mm, less than one 3 mm plywood layer.
- With vertical exaggeration V, layer count ≈ (R × 1000 × V / N) / t, where t is sheet thickness (mm). Equivalently, real elevation per layer = t × N / (1000 × V).
- Example: 1:40,000, 1 mm chipboard, V = 10 gives 4 m of elevation per layer and 15 layers for 60 m relief. With 3 mm ply and V = 10 it is 12 m/layer and 5 layers.
- Judgment, not sourced: layer-cake maps seem to need about 10–30 layers to read well, so expect V ≈ 5–20 for a city-scale area. Disclose V on the model label/manifest.
- Exaggeration should apply uniformly to terrain and buildings, or the manifest must record separate factors. Otherwise buildings look squat or towering relative to the terrain.

**Building scale (one to a few buildings)**

| Scale | 8 m building | Real height per 3 mm ply layer | Real height per 1 mm chipboard layer | FDM ~1 mm wall equals |
|---|---|---|---|---|
| 1:1000 | 8 mm | 3 m (≈ 1 storey per layer) | 1 m | 1 m real |
| 1:500 | 16 mm | 1.5 m | — | — |
| 1:200 | 40 mm | 0.6 m | 0.2 m (40 layers) | 0.2 m real |

- At 1:200 a 1 mm FDM wall is about 0.2 m real, so even parapets and roof forms print well.
- LOD2 roofs at these scales favor 3D printing (smooth slopes). The laser stack terraces roofs into steps of thickness t.

**Minimum cut features (laser)**
- With about 0.2 mm kerf, slivers narrower than a few kerf widths and islands smaller than a few mm² should be removed or merged. Exact thresholds depend on material and need testing.
- At 1:40,000, 1 mm on the model is 40 m real, so small parks, courtyards, and narrow ridges vanish. The exporter needs a configurable minimum-area and minimum-width filter (morphological open/close on the DSM mask).

**Implication for the team**
- Make scale, V, layer thickness, kerf, nozzle/min-feature, and sheet size explicit export parameters.
- Provide presets:
  - "Whole area – FDM": 1:40,000, V≈5–10, buildings as blocks.
  - "Whole area – laser cardboard": 1:26,000, 1 mm sheets, V≈10.
  - "Building – FDM/resin": 1:500.
  - "Building – laser ply": 1:200, 3 mm.
- Warn when features fall below the process minimum.

### Gaps
- The study area's actual elevation range (the relief R) was not looked up here; it falls under other researchers' data-source scope. Substitute it into the formulas above.
- No authoritative published guideline on "standard" vertical exaggeration for urban terrain models was found. TouchTerrain only documents the parameter.
- Exact bed sizes of the UMN laser cutters and printers (PLS 6.75, Prusa MK3S/MK4/Mini) were not confirmed from official specs in this session.
