# Building appearance (facade/roof color, material, texture) for Minneapolis / UMN 3D models: sources, licenses, texturing techniques (as of Nov 2026)

Scope: appearance only (no lidar/geometry sources, no photogrammetry capture workflows, no fabrication file formats). Area: bbox S 44.939, W -93.288, N 45.009, E -93.168 (~50k buildings); "East Bank" spot checks below used W -93.245, S 44.968, E -93.222, N 44.982. Live API counts marked "measured" were run by this researcher on 2026-11-01 and are reproducible from the URLs given.

## 1. Open-licensed street-level imagery (Mapillary, KartaView, Panoramax, Wikimedia Commons): licenses, coverage, pose metadata, and whether facade textures can be legally extracted

### Takeaway
All four open sources are copyleft-or-better: Mapillary, KartaView and most Panoramax instances are CC BY-SA 4.0, and Commons files near campus are mostly CC BY / CC BY-SA. That means facade textures cut out of these photos may be exported, printed and shared, *if* the result carries attribution and is released share-alike. Two sources were measured. Panoramax has fresh (2025–2026) CC BY-SA coverage on the East Bank. Commons has ≥500 geotagged photos within 1.2 km of the East Bank centre, plus building-specific categories. Mapillary has the richest pose metadata (SfM-computed pose, camera intrinsics, per-cluster point clouds), but its coverage could not be measured without a token.

### Cited Findings
**Mapillary**
- Terms of Use: "Your use of any User Content provided by other users is subject to the Creative Commons Share Alike (CC BY-SA) license, unless we indicate otherwise." Mapillary "may provide access to certain User Content ... under a separate set of license terms (such as ... CC BY-NC-SA)". "Any use of the Mapillary Services for commercial purposes is subject to the additional terms in Section 12." — [Mapillary Terms](https://www.mapillary.com/terms)
- The same terms separately forbid copying/redistributing "all or portions of the Mapillary Services" and making "derivative works based upon the Mapillary Services". In context this covers the service/platform. User imagery falls under the CC BY-SA clause above. — [Mapillary Terms](https://www.mapillary.com/terms)
- Mapillary moved from CC BY-NC to CC BY-SA 4.0 in April 2014. — [Mapillary blog, "Mapillary Goes Creative Commons"](https://blog.mapillary.com/update/2014/03/17/mapillary-goes-creative-commons.html); [Wikipedia: Mapillary](https://en.wikipedia.org/wiki/Mapillary). Wikipedia also says large-dataset commercial use needs licensing; this was not confirmed in primary terms.
- Graph API v4 image fields useful for projecting photos onto facades:
  - `computed_geometry` (SfM-corrected location), `computed_compass_angle`, `computed_altitude`, `computed_rotation` (axis-angle), plus the raw `compass_angle`/`altitude`
  - `camera_parameters` (focal length, k1, k2), `camera_type` (perspective / fisheye / equirectangular / spherical)
  - `atomic_scale`, `merge_cc` (aligned-image group), `thumb_original_url`, `width`/`height`
  - `sfm_cluster` (URL to zlib-compressed JSON point cloud) and `mesh` (URL to a per-image mesh)
  - Rate limits: entity APIs 60,000/min, search 10,000/min, tiles 50,000/day. — [Mapillary API documentation](https://www.mapillary.com/developer/api-documentation)
- Measured: an unauthenticated request to `graph.mapillary.com/images?bbox=...` returns `"Invalid OAuth 2.0 Access Token"`, so every API query (including coverage) needs a free client token. — measured against [graph.mapillary.com](https://graph.mapillary.com/images?bbox=-93.245,44.968,-93.222,44.982&limit=5)

**KartaView**
- Imagery is listed as CC BY-SA; the apps and backend are proprietary. — [OSM Wiki: Street-level imagery services](https://wiki.openstreetmap.org/wiki/Street-level_imagery_services)

**Panoramax**
- The license is per instance. The IGN instance uses Etalab 2.0 (CC BY-like). The OSM France and most other instances use CC BY-SA 4.0. OSM France also grants a right to make non-photographic derivatives (e.g. map data) under CC BY or ODbL. — [OSM Wiki: Panoramax](https://wiki.openstreetmap.org/wiki/Panoramax); [Panoramax federated catalog docs](https://docs.panoramax.fr/federated-catalog/)
- Measured (East Bank bbox), from the [Panoramax search API](https://api.panoramax.xyz/api/search?bbox=-93.245,44.968,-93.222,44.982&limit=1000), no auth needed:
  - 725 pictures in 10 sequences, from mainly 2 contributors (373 and 351 photos).
  - Dates: 350 from 2025, 375 from 2026. License: all CC-BY-SA-4.0.
  - 375 are 360° panoramas; the rest are flat frames.
  - Per-image properties include `view:azimuth`, `pers:interior_orientation` (field of view), `quality:horizontal_accuracy` and full `exif`.
- Measured (whole project bbox): the same API returned the 1,000-result page limit, all CC-BY-SA-4.0 and dated 2025–2026, so coverage exceeds 1,000 images. — [Panoramax search API](https://api.panoramax.xyz/api/search?bbox=-93.288,44.939,-93.168,45.009&limit=1000)

**Wikimedia Commons**
- Measured: geosearch around 44.9755, -93.2340 (r = 1.2 km) hit the 500-file API cap. Sample titles: Mechanical Engineering Building, Lind Hall, Morrill Hall, Tate Lab of Physics.
  - Licenses of those 500: CC BY-SA 4.0 222; CC BY 2.0 128; CC BY-SA 2.0 64; CC BY-SA 3.0 61; CC BY 4.0 10; CC BY 3.0 7; CC0 5; public domain 2.
  - Median 8 MP; 142 files ≥12 MP.
  - — [Commons API geosearch](https://commons.wikimedia.org/w/api.php?action=query&list=geosearch&gscoord=44.9755|-93.2340&gsradius=1200&gsnamespace=6&gslimit=500&format=json)
- Measured category sizes:
  - "Buildings at the University of Minnesota (Minneapolis campus)": 133 files, 30 subcategories
  - "University of Minnesota Old Campus Historic District": 52 files
  - "Weisman Art Museum": 68 files
  - "Northrop Auditorium": 32 files
  - "Walter Library": 20 files
  - Per-building categories also exist for Ford, Smith, Fraser, Ferguson, Morrill, Civil Engineering, Mechanical Engineering, Wilson Library, Armory, Social Sciences and others.
  - — [Commons API categoryinfo](https://commons.wikimedia.org/w/api.php?action=query&prop=categoryinfo&format=json&titles=Category:Buildings%20at%20the%20University%20of%20Minnesota%20(Minneapolis%20campus))

**US copyright on photographing buildings**
- 17 U.S.C. §120(a): "The copyright in an architectural work that has been constructed does not include the right to prevent the making, distributing, or public display of pictures, paintings, photographs, or other pictorial representations of the work, if the building in which the work is embodied is located in or ordinarily visible from a public place." — [17 U.S.C. §120 (Cornell LII)](https://www.law.cornell.edu/uscode/text/17/120)

**Research on projecting street-level photos onto LoD2 facades**
- Texture2LoD3 (2025): rays cast from each camera find the facade it sees, and a simplified plane/quad is fitted. Panoramas are auto-rectified (pitch/roll from zenith estimates). Semantic-SAM + CLIP masks remove cars, pedestrians and eaves. Textures are sampled by ray-casting onto the plane. Inputs are position, heading, FOV and an *assumed* camera height of 1.7 m.
  - The experiments used Google Street View; Mapillary is mentioned only as an alternative source.
  - Reported result: about +10–11% IoU over unrectified projection, "comparable to manual 4-point texturing". Code and data are on the [project page](https://wenzhaotang.github.io/Texture2LoD3/).
  - Stated limitations: occlusions, lighting, and tuning on Munich data only. — [arXiv 2504.05249](https://arxiv.org/html/2504.05249v1)
- He et al. (2021) map CityGML textures from UAV or terrestrial photos and use a CNN to remove pedestrians, vehicles and trees. — [Remote Sensing 2021 (DOAJ)](https://doaj.org/article/137356abc53d46929fa0db017ba68774)
- Böhm (UCL) surveys LoD2 facade texturing from terrestrial imagery, including occlusion handling. — [Böhm, UCL Discovery](https://discovery-pp.ucl.ac.uk/id/eprint/20422/1/190Boehm.pdf)

### Inferences
- **Share-alike follows the texture.** A facade texture cropped, rectified or color-averaged from a CC BY-SA photo is an adaptation, so it must be released CC BY-SA with attribution (photographer, license, link).
  - A model whose texture atlas contains such patches should, at minimum, ship that atlas CC BY-SA.
  - CC BY-SA permits commercial use and physical prints. A printed or engraved model can meet attribution with a label or a QR code to a credits page.
  - CC BY sources (128 + 10 + 7 Commons files above) are less restrictive. CC0 and public-domain files (7) carry no obligations.
- **Color sampling from photos.** Sampling a single average wall color per building from a photo (e.g. "red-brown brick, #8B4A3A") arguably produces a fact rather than an adaptation. That is a lower-risk way to populate `building:colour`-like attributes at the 50k-building scale. This is a legal judgment, not verified.
- **Which source for a single-building pipeline.**
  - Mapillary is technically best for photo-to-facade projection: SfM-refined pose plus intrinsics plus point clouds remove the "coarse GNSS" problem Texture2LoD3 had to work around.
  - Panoramax is easiest to query (no token, STAC-like API, fresh 360° captures on the East Bank). Its pose is GNSS/EXIF-grade, so it needs manual or feature-based registration.
  - Commons photos are often higher quality and frontal, but have no pose. They suit hand-placed 4-point homography for one or a few hero buildings.
- **Freedom of panorama and 3D models.** §120(a) protects making and sharing *pictorial* representations (photos, textures) of publicly visible buildings. Whether a *3D scale model* counts as a "pictorial representation" is legally less clear.
  - Buildings constructed before 1 Dec 1990 are generally not protected as "architectural works" at all. That date comes from the Architectural Works Copyright Protection Act and was not verified in this session.
  - UMN trademarks (names, logos) on sold models are a separate issue from copyright.

### Gaps
- Mapillary coverage around East Bank, Washington Ave and Church St could not be measured: the API needs a free token. Measure with the `images?bbox=` endpoint or coverage vector tiles once the team has a token.
- The current text of Mapillary Terms §12 (commercial use) and its "last updated" date were not extracted.
- KartaView coverage near UMN could not be measured (API endpoint `api.openstreetcam.org/2.0/photo` did not respond).
- I found no published, ready-to-use pipeline that turns Mapillary `sfm_cluster`/pose data into textured LoD1/LoD2 facades. The `mesh` field's format is undocumented on the API page.

## 2. Terms for Google Street View, Google Photorealistic 3D Tiles, Apple Look Around and Bing Streetside on extracting textures or making derived 3D models

### Takeaway
All four prohibit what the team wants. Google explicitly bans extracting or scraping content and creating content from it; it bans 3D objects "derived by hand or machine" from Photorealistic 3D Tiles, offline use, and printing Street View. Apple bans copying, extracting, derivative works and caching. Bing bans derivative works and "tracing or extracting features from ... imagery." None can be used for exported, printed or shared textures or models, even at $0 and for coursework.

### Cited Findings
**Google Maps Platform Terms of Service** (last modified Aug 26, 2026), §3.2.3 "Restrictions Against Misusing the Services" — [Google Maps Platform ToS](https://cloud.google.com/maps-platform/terms):
- (a) No Scraping: "Customer will not export, extract, or otherwise scrape Google Maps Content for use outside the Services. For example, Customer will not: (i) pre-fetch, index, store, reshare, or rehost Google Maps Content outside the services; (ii) bulk download Google Maps tiles, Street View images, ..."
- (b) No Caching: "Customer will not cache Google Maps Content except as expressly permitted under the Maps Service Specific Terms."
- (c) No Creating Content From Google Maps Content: "Customer will not create content based on Google Maps Content. For example, Customer will not: (i) trace or digitize roadways, building outlines ... from the Maps JavaScript API Satellite base map type; (ii) create 3D building models from 45° Imagery from Maps JavaScript API; ... (v) construct an index of tree locations within a city from Street View imagery; ... (vii) use Google Maps Content to improve machine learning and artificial intelligence models..."
- (e) No Use With Non-Google Maps: e.g., Customer will not "(ii) display Street View imagery and non-Google Maps on the same screen". This matters because Gopher GIS draws Esri imagery.

**Map Tiles API policies** (covers Photorealistic 3D Tiles; page last updated 2026-10-30) — [Map Tiles API Policies](https://developers.google.com/maps/documentation/tile/policies):
- "You may not use Map Tiles API for any non-visualization use cases, such as: Image analysis; Machine interpretation; Object detection or identification; Geodata extraction or resale; Offline uses, including for any of the above."
- "You may overlay your own 3D objects on Photorealistic 3D Tiles as long as the 3D objects aren't extracted, traced, or otherwise derived by hand or machine from Photorealistic 3D Tiles."
- "Street View imagery may not be used for print purposes, as outlined in the Street View policies."
- Separate terms apply to customers with an EEA billing address.

**Google Maps Platform Service Specific Terms** (last modified Oct 28, 2026)
- Allows caching only of ID values, e.g. "(b) pano_ID, from Street View Static API". In the retrieved text I found no Map Tiles / 3D Tiles section granting extra caching rights. — [Maps Service Specific Terms](https://cloud.google.com/maps-platform/terms/maps-service-terms)

**Apple Maps Terms of Use** (Last Updated July 24, 2024) — [Apple Maps Terms of Use](https://www.apple.com/legal/internet-services/maps/terms-en.html):
- Users may not "copy, extract, scrape or reutilize any portion of the Service", make "unauthorized bulk downloads of content or data", or engage in "creation of any databases based upon data or content provided through the Service ... or training of any model" (§1.3(vi)).
- Also barred: "create derivative works, copy, or modify any portion of the Service" (§1.3(iii)); "cache, pre-fetch or store any part of the Service in any unauthorized manner" (§1.3(xiii)); "sell, resell, sublicense, transfer or distribute the Service in any way" (§1.3(x)).
- Look Around is not named; the Service is defined to include "any data, materials, content or other information made available therein."

**Microsoft Bing Maps Platform APIs Terms of Use** (Last Updated April 1, 2024) — [Bing Maps TOU](https://www.bingmapsportal.com/terms):
- "(c) No Derivative Works. You will not modify or create a derivative work based on any Content unless expressly permitted to do so under these TOU. For example, the following are prohibited: ... (ii) stitching multiple static map images together to create other imagery products; or (iii) tracing or extracting features from Microsoft's maps, including imagery, to create a new work."
- "Print rights" are available only if listed separately.
- The older OSM editor license allowed Streetside only "in read-only format solely as an additional source of corroborating ground truth within OpenStreetMap editing environments." — [Bing Imagery Editor license (OSM wiki PDF)](https://wiki.openstreetmap.org/w/images/d/d8/Bing_license.pdf)
- An OSM forum thread reports Streetside becoming unreachable on bing.com/maps (unverified). — [OSM Community: Bing Streetside discontinued?](https://community.openstreetmap.org/t/bing-streetside-discontinued/137189)

**Blosm (Blender add-on)**
- Advertises "few clicks import of Google 3D cities". — [blosm GitHub](https://github.com/vvoovv/blosm)

### Inferences
- **Google 3D cities via blosm.** Importing them into Blender and then exporting, printing or sharing the meshes or textures would conflict with the "no export/extract", "offline uses" and "derived by hand or machine" clauses above. A tool offering the import does not make export or printing permissible.
- **Research papers are not precedent.** Texture2LoD3 used Google Street View (Section 1). That does not mean the terms permit it for the team's use.
- **Allowed role for Google/Apple/Bing.** At most, these services can be viewed in their own apps as a visual reference for a modeler choosing colors and materials by eye. Even that sits close to "creating content based on" Google content, so it is a grey zone; prefer the open sources in Section 1 for any reference that ends up in a deliverable.

### Gaps
- Apple's developer-side MapKit / MapKit JS terms (Apple Developer Program License Agreement attachments) were not retrieved. The quotes above are the end-user Apple Maps terms.
- The separate Google "Street View policies" page itself was not fetched; the print ban is quoted from the Map Tiles policy page that cross-references it.
- The current status and retirement timeline of Bing Maps for Enterprise and Streetside were not verified from a primary Microsoft source.

## 3. Overhead imagery for roof textures: Esri World Imagery, USDA NAIP, MnGeo / Metro / Hennepin orthos, oblique imagery

### Takeaway
For roofs, use Minnesota public imagery, not Esri.
- **Twin Cities 7-county 2025 leaf-off ortho:** 30 cm, RGBI, explicitly public domain.
- **Hennepin County 6-inch (2021, 2022) and 3-inch (2018) natural-color spring orthos:** "Unrestricted"; finest resolution on campus.
- **NAIP 2025:** 60 cm summer leaf-on, statewide, credit requested.

Esri World Imagery is licensed under the Esri Master License Agreement and must be used with Esri software. Its FAQ forbids redistributing or self-hosting basemap tiles, so baking it into shared or exported models is not allowed. Oblique (Pictometry/EagleView) imagery for Hennepin is account-based for government staff, not public.

### Cited Findings
**Esri World Imagery** (item `10df2279...`; modified 2026-10-29)
- Credits: "Esri, Vantor, Earthstar Geographics, and the GIS User Community". Vantor is the former Maxar brand name used in the item.
- Sources:
  - Vantor Vivid at 15 cm (select metros) / 30 cm HD (US-wide)
  - Community aerial imagery "from 30-cm to 3-cm resolution"
- License text: "This work is licensed under the Esri Master License Agreement ... Export: This layer is not intended to be used to export tiles for offline. If you would like to export imagery for offline use in ArcGIS applications, you may use the World Imagery (for Export) layer." — [Esri World Imagery item JSON](https://www.arcgis.com/sharing/rest/content/items/10df2279f9684e4a9f6a7f08febac2a9?f=json)

**Esri's FAQ for Esri-owned ArcGIS Online items** (Last Updated April 21, 2025) — [Esri ToU summary PDF](https://www.esri.com/content/dam/arcgisonline/docs/tou_summary.pdf):
- With a subscription you may "Include screen captures or a printed or plotted map". Offline use is allowed only via "Esri Content Packages ... used exclusively with Esri software".
- You must "Provide attribution to Esri and its data providers" and "Use with Esri software".
- YOU MAY NOT:
  - "Systematically harvest basemap tiles through any method other than using Esri Content Packages"
  - "Redistribute basemap tiles"
  - "Download, redistribute or self-host any content hosted by Esri"
  - "Use content from ArcGIS Living Atlas for commercial use in your application or product"

**World Imagery (for Export)**
- Requires an org subscription or developer account. Basemap exports are capped by default at 100,000 tiles; Wayback export is capped at 150,000 tiles per request. — [Esri item 226d23f0... JSON](https://www.arcgis.com/sharing/rest/content/items/226d23f076da478bba4589e7eae95952?f=json); [Esri Support 000014855](https://support.esri.com/fr-fr/knowledge-base/problem-unable-to-export-a-tile-package-from-the-world--000014855); [ArcGIS Blog: Wayback export](https://www.esri.com/arcgis-blog/products/arcgis-living-atlas/imagery/wayback-export)

**USDA NAIP Minnesota 2025** — [NAIP MN 2025 metadata](https://mnatlas.org/metadata/2025_fsa.html); [MnGeo Image Service layers](https://mn.gov/mngeo/gis-data-and-maps/web-map-services/mngeo-image-service/data.jsp); [MnGeo NAIP page](https://mn.gov/mngeo/gis-data-and-maps/info-by-topic/air-photos/naip/)
- 60 cm GSD, collected at a nominal 30 cm and processed to 60 cm; 4-band RGB + NIR, 8-bit; summer (leaf-on); statewide.
- Added to MnGeo's image service in April 2026; WMS layers `fsa2025` / `fsa2025cir`.
- Access constraints "None". Use constraint: "The USDA-FPAC-BC Geospatial Enterprise Operations branch asks to be credited in derived products."
- NAIP 2023 (MN) is the previous edition. — [Geospatial Commons NAIP 2023](https://gisdata.mn.gov/sl/dataset/base-naip-2023-airphotos)

**Twin Cities 7-county ortho, Spring 2025, 1 ft** (Metropolitan Council / Kucera; published 12/2025) — [Metadata](https://mnatlas.org/metadata/2025_7_county.html)
- Flown April 5–16, 2025, leaf-off, with "a few remnant snow piles".
- 30 cm GSD (Ramsey from 15 cm, resampled); 4-band B, G, R, NIR; 268 DOQQ tiles; UTM NAD83(2011) 15N.
- Horizontal RMSE 31 cm (vendor) / 44.2 cm (MnDOT check).
- Use constraints: "None. This dataset is public domain under the Minnesota Government Data Practices Act (Minnesota Statutes Chapter 13)."
- Delivered via WMS only (too large to download): [MnGeo Geospatial Image Service](https://www.mngeo.state.mn.us/chouse/wms/geo_image_server.html), layers `met25` / `met25cir`.

**Hennepin County layers on the MnGeo image service**
- `hen22` (2022, 6-inch, spring, natural color); `hen21` (2021, 6-inch); `hen18` (2018). Earlier metro layers: 2020, 2016, 2010 (1 ft); 2012 and 2006 Twin Cities (0.3 m). — [MnGeo Image Service layers](https://mn.gov/mngeo/gis-data-and-maps/web-map-services/mngeo-image-service/data.jsp)
- Hennepin Spring 2018: 3-inch leaf-off natural color, captured May 4–18, 2018. Not downloadable because of size; served by WMS and the Hennepin County Aerial Imagery Viewer; access "Unrestricted". — [Metadata: Hennepin 2018 3-inch](https://mnatlas.org/metadata/2018_Hennepin_3_in.html); [Geospatial Commons](https://gisdata.mn.gov/dataset/base-hennepin-2018-airphotos)
- Note: MnGeo's layer table labels `hen18` "6-inch" although the dataset is titled 3-inch, so the served resolution may differ from the source.

**Oblique imagery (Pictometry / EagleView)**
- Hennepin County's GIS Office administers access to "Pictometry Connect" under agreements with outside organizations. — [Nine Mile Creek WD board item, Dec 2018](https://www.ninemilecreek.org/wp-content/uploads/Item-12a-2018-December-19-Nine-Mile-Creek-Board-Meeting-Hennepin-County-Updated-Pictometry-Contract-Renewal.pdf)
- The county extended access "free of charge to all government agencies within the County". — [NACo award summary](https://www.naco.org/resources/award-programs/gis-aerial-imagery-sharing)
- A 2025 catalog record refers to "county users with EagleView Pictometry accounts". — [BTAA Geoportal record](https://geo.btaa.org/catalog/8961b2d648dd473686d06cb30061d68b)

### Inferences
- **Recommended stack for roof textures (all exportable and shareable).**
  - Hennepin 2022 6-inch: roughly 15 cm per pixel, the sharpest on campus. Confirm its license on the Hennepin GIS Hub; MnGeo lists it without a stated constraint.
  - Metro 2025 30 cm leaf-off as the documented public-domain default.
  - NAIP 2025 60 cm as the fallback, with a USDA credit line.
- **Leaf-off advantage.** Leaf-off spring imagery shows roofs under tree canopy, which is better for residential roofs.
- **Ortho caveats.** These are standard (not "true") orthophotos, so tall buildings will lean and roofs will be offset from OSM footprints. Shadows are baked in.
- **Esri for display only.** Under Esri's terms, World Imagery can stay as the *on-screen* ground layer only within Esri's attribution and "use with Esri software" conditions; whether a custom C++/OpenGL client complies is itself questionable. Esri tiles must not appear in exported models, prints or shared files. Swapping the ground drape to Metro 2025 / NAIP via MnGeo WMS would make on-screen and exported appearance consistent and license-clean.
- **Getting WMS imagery into GeoTIFFs.** Because the Metro and Hennepin products are WMS-only, roof texture tiles must be requested per building bbox via WMS GetMap. That is lawful for public-domain data, but should be throttled.
- **UMN's Esri license.** UMN likely has an institutional ArcGIS subscription, which would satisfy the "subscription" condition. It would not lift the no-redistribution rule.
- **Oblique access.** No public route to Hennepin oblique imagery was found. A student would likely need sponsorship through a government agency or UMN unit, and even then the license would almost certainly bar redistribution.

### Gaps
- Whether Hennepin County flew a newer (2024–2026) 3- or 6-inch ortho, and its license, was not confirmed. Check the Hennepin GIS Hub.
- Esri's World Imagery source for Minneapolis specifically (Vantor vs community aerials, date) was not checked. The Wayback/Identify tools show this.
- The full Esri Master Agreement "product-specific terms" text was not retrieved; only the FAQ summary.
- Whether UMN U-Spatial or other units have EagleView licenses usable by students was not found.

## 4. Procedural/parametric facades and open material libraries: OSM2World, blosm (free vs paid), rule systems, ambientCG / Poly Haven

### Takeaway
At the 50k-building scale, only attribute-driven procedural appearance is feasible, because OSM color and material tags are nearly absent (0.1% / 0.7%).
- **OSM2World** (LGPL, Java) already does attribute-driven facade texturing with PBR materials, texture atlases and glTF export.
- **Blosm's** facade textures, materials and imagery draping are in the paid "Pro" version. Source code is GPL for both versions.
- **CC0 PBR libraries** (ambientCG, Poly Haven) supply brick, stone, concrete and glass with no legal strings for export, printing or sharing.

The result looks plausible but generic; per-building accuracy requires manual tagging or photo-sampled colors (Section 1).

### Cited Findings
**OSM2World**
- License GNU LGPL; exports `.gltf`, Wavefront `.obj`, `.pov`, and PNG renders; reads `building:material`, `roof:material` among other tags. — [OSM Wiki: OSM2World](https://wiki.openstreetmap.org/wiki/OSM2World)
- Version 0.3.0 (Dec 2022) added PBR materials, texture-atlas generation and glTF output. — [OSM2World 0.3.0 release](https://osm2world.org/blog/2022/12/27/release-0.3.0/)
- glTF is the "most feature-rich" export, with binary `.glb` and per-material mesh merging (FOSDEM 2026 talk). — [FOSDEM 2026 slides, via search](https://fosdem.org/2026/events/attachments/BMMGNT-osm2world_3d_rendering_openstreetmap_data/slides/266053/osm2world_49jn01v.pdf)
- Textures let a wall's material, color and window elements be set independently. — [OSM Community: Texturen in OSM2World](https://community.openstreetmap.org/t/texturen-in-osm2world/60206)
- The OSM Wiki "Texture Library" lists free repeatable textures for OSM 3D use, many brick/plaster/wood entries marked public domain. — [OSM Wiki: Texture Library](https://wiki.openstreetmap.org/wiki/Texture_Library)

**Blosm (formerly blender-osm)** — [blosm GitHub README](https://github.com/vvoovv/blosm); [OSM Wiki: Blender-osm](https://wiki.openstreetmap.org/wiki/Blender-osm); [BlenderNation 2019](https://www.blendernation.com/2019/01/20/blender-osm-textured-buildings-forests-satellite-imagery/)
- Free version: OSM buildings without textures, roof shapes, ~30 m terrain, roads, rivers and forests; source under GPL.
- Pro version adds:
  - "Default materials and textures to mimic lit windows"
  - Tileable building textures with UV mapping and custom-texture options
  - Satellite imagery and web maps projected on terrain
  - Baking multiple textures "into a single texture for 3D Tiles"
- Pro buyers "will get the addon source code under GPL license". The OSM wiki listed Pro at $17.80 on Gumroad (older figure).
- The add-on "does not provide real textures for each imported building".

**ambientCG**
- "All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License ... You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission." Credit not required. — [ambientCG license](https://docs.ambientcg.com/license/)

**Poly Haven**
- "Our assets are all licensed as CC0" (textures, HDRIs, models); usable "for any purpose" including commercial and in sold products; may be redistributed; no credit required.
- The site's ToS separately prohibits "Web scraping or data mining without express permission", so download assets through normal means or its API. — [Poly Haven license](https://polyhaven.com/license)

### Inferences
- **Practical recipe for the 50k-building LoD1 set, in Gopher GIS's own C++/OpenGL code.**
  1. Map a small set of CC0 PBR materials (red brick, buff brick, limestone, concrete, glass curtain wall, metal panel, stucco) to buildings using whatever exists: OSM `building:material` / `building:colour`, `building=*` type, `building:levels`, and footprint size/age heuristics.
  2. Wrap walls in world-space (meter-based) UVs so brick scale is constant.
  3. Generate window grids procedurally in the fragment shader from floor height (`height / building:levels`, ~3–4 m) and a bay width.
  - Roughly a few days of work for a student team. The look is "SimCity-plausible", not faithful.
- **Hero-building alternative.** For a handful of buildings, OSM2World is the zero-code path: tag the buildings carefully in OSM (or a local .osm copy), run OSM2World, get textured glTF, and import or convert it.
  - All output appearance is then LGPL-tool output built from CC0 / public-domain textures, so it is shareable. If OSM data is embedded, ODbL attribution for the geometry applies.
- **Blosm Pro.** It is the quickest Blender route, but costs money (outside the $0 budget unless "pay what you want" is used for the free tier only). Facade texture realism there is also generic, tileable textures.
- **CGA-style rule systems.** A shape-grammar approach in the style of Esri CityEngine is the "next level" of procedural facades. No free, maintained, CGA-equivalent tool was verified in this session, so a homegrown rule set (floors → bays → window/door tiles) is the realistic $0 option.

### Gaps
- OSM2World's current release number and whether it ships default textures (and their licenses) were not confirmed; the FOSDEM 2026 PDF was not readable (404 at the archive URL).
- Current blosm Pro price and exact feature split in late 2026 were not confirmed from the Gumroad page.
- No free, maintained CGA / shape-grammar facade tool was verified.

## 5. Texture-mapping techniques and appearance data models for LOD1/LOD2: wall UVs, ortho-to-roof projection, photo-to-facade projection, CityGML/CityJSON appearance, glTF PBR

### Takeaway
Use three mappings:
- **Walls (procedural):** perimeter-length × height world-space UVs.
- **Roofs:** planar projection of map coordinates into the ortho image, i.e. a georeferenced texture.
- **Photo-textured facades (hero buildings only):** camera projection using pose plus intrinsics (Mapillary SfM) or a manual 4-point homography (Commons/Panoramax).

Carry the result in glTF 2.0 PBR (`baseColorTexture`, `normalTexture`, etc.) for rendering and full-color export. Optionally also carry it in CityJSON `appearance`, which supports materials, themes and textures with explicit UVs (but no georeferenced textures, unlike CityGML).

### Cited Findings
**CityJSON 2.0.1 Appearance** — [CityJSON 2.0.1 spec](https://www.cityjson.org/specs/2.0.1/)
- Top-level `"appearance"` with `"materials"`, `"textures"`, `"vertices-texture"`, `"default-theme-texture"`, `"default-theme-material"`.
- Materials follow X3D: `name`, `diffuseColor`, `emissiveColor`, `specularColor`, `ambientIntensity`, `shininess`, `transparency`, `isSmooth`.
- Textures: `type` (PNG/JPG), `image` (URL or path), `wrapMode`, `textureType`, `borderColor`.
- Geometry links per *theme* (e.g. "winter"/"summer"). Each texture ring lists a texture index followed by UV indices.
- "CityJSON does not support `GeoreferencedTexture` or `TexCoordGen`", so UVs must be explicit. CityGML has those constructs; CityGML lists surfaces per texture, while CityJSON points from surface to texture.

**glTF 2.0 core material model** — [Khronos glTF 2.0 spec](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)
- `pbrMetallicRoughness` with `baseColorFactor`, `baseColorTexture`, `metallicFactor`, `roughnessFactor`, `metallicRoughnessTexture`.
- Plus `normalTexture`, `occlusionTexture`, `emissiveTexture`/`emissiveFactor`, `alphaMode`, `doubleSided`.
- Texture refs carry `index` and `texCoord`; samplers have `wrapS`/`wrapT`.

**Prior work on texturing city models**
- Automatic aerial texturing: derive hull polygons, pick the best oblique source image per polygon, and pack patches into a texture atlas with minimal resampling, stored as "LOD-2.5" CityGML. — [Frommholz et al., ISPRS Archives 2016 (DOAJ)](https://doaj.org/article/5800d331fa004a4abd61176ada912c6c)
- Adding windows and doors to textured LoD2 CityGML by detecting them in textures. Notes that many existing LoD2 textures (e.g. Berlin's) are low-resolution and partly occluded. — [Zhang et al., SciTePress 2019](https://scitepress.org/Papers/2019/75078/)
- Street-panorama projection onto facade planes, with rectification and occlusion masking. — [Texture2LoD3, arXiv 2504.05249](https://arxiv.org/html/2504.05249v1)
- Mapillary provides SfM-computed rotation, position, altitude and camera intrinsics (focal, k1, k2) per image. These are exactly what a projective texture-mapping step needs. — [Mapillary API docs](https://www.mapillary.com/developer/api-documentation)
- OSM2World generates texture atlases and PBR materials for glTF. — [OSM2World 0.3.0 release](https://osm2world.org/blog/2022/12/27/release-0.3.0/)

### Inferences (technique notes for implementers)
- **Extruded LOD1 walls.** For each footprint edge i of length Lᵢ, set u = (s₀ + s)/T_w, where s₀ is the cumulative perimeter length and T_w the texture's real-world width (e.g. a 2 m brick tile), and v = z/T_h.
  - This gives seamless, scale-correct brick.
  - Window grids look best when the bay width is snapped so each wall holds an integer number of bays: `bays = round(L/3.0)`.
- **Roofs from orthos.** Flat-roof UVs are u = (x − x_min)/(x_max − x_min), v = (y − y_min)/(y_max − y_min) in the image's projected CRS (UTM 15N for Metro 2025).
  - Do this per building, with a crop slightly larger than the footprint to absorb lean and misregistration; or use one atlas for the whole bbox.
  - Re-project OSM footprints from WGS84 to UTM 15N first.
  - In CityGML this can be stored as a `GeoreferencedTexture`; in CityJSON or glTF the UVs must be baked.
- **Photo-to-facade.**
  1. Build the projection matrix P = K[R|t] from Mapillary `camera_parameters` (focal normalized by image size) and `computed_rotation` / `computed_geometry` / `computed_altitude` converted to a local ENU frame.
  2. Project each facade texel's 3D position into the image.
  3. Reject texels that are occluded (depth test against the building model) or that see the wall at grazing angles.
  4. Blend across several images, then optionally mask people and cars as Texture2LoD3 does.
  - For Commons or Panoramax photos without SfM pose, a 4-point homography per planar facade is the low-effort route.
- **glTF as the bridge.** glTF is the natural hand-off format for both on-screen rendering (the same PBR fields map to an OpenGL shader) and full-color print pipelines that read per-vertex or per-texel color. CityJSON appearance is useful if the team wants a standards-based GIS archive with themes (e.g. a "procedural" theme vs. a "photo" theme).

### Gaps
- No open, maintained end-to-end tool was found that projects Mapillary/Panoramax imagery onto OSM LoD1/LoD2 buildings; Texture2LoD3's code status was not checked beyond the project-page link.
- The CityGML 3.0 Appearance module text (OGC) was not fetched directly; its features are inferred from the CityJSON comparison.

## 6. Existing textured 3D models of UMN / Minneapolis buildings with open licenses

### Takeaway
No openly licensed, textured model of a UMN East Bank building was found on Sketchfab.
- **Sketchfab, downtown Minneapolis:** low-poly CC BY models made for Cities: Skylines (Rand Tower, Flour Exchange, LaSalle Plaza, Milwaukee Road Depot, Loring Medical, Fur-Tex, Blackstone Apartments). Other Minneapolis landmarks there are "Standard" / "Editorial" licensed, so not reusable.
- **SketchUp 3D Warehouse:** models are not CC. Its FAQ forbids "commercial sale of exact, physical reproductions" and redistribution of aggregated models, so it is a poor source for printable, shareable models.
- **Official UMN models:** no public 3D model or BIM/CAD release from UMN Facilities / University Services / U-Spatial, or a Minneapolis city textured model, was found.

### Cited Findings
**Sketchfab searches** (measured)
- Searched "University of Minnesota", "UMN", "Northrop Auditorium", "Coffman Union", "Pillsbury Hall", "Walter Library", "Huntington Bank Stadium", "Bell Museum", "Weisman Art Museum", "Dinkytown". No UMN building exteriors were found.
- UMN-related hits:
  - Mostly museum objects, many CC BY-SA
  - "Middlebrook Hall Double Room" (interior; not downloadable, no license)
  - "Lion Carving (Pillsbury Hall, UMN)" by aisos (not downloadable, no license)
  - A "UMN" VGDC game-asset set (CC BY) — the search term matched it, but it is not buildings
  - — [Sketchfab API search](https://api.sketchfab.com/v3/search?type=models&q=University%20of%20Minnesota&count=24)
- "Minneapolis building" / "Minneapolis city" searches:
  - CC BY, downloadable low-poly models by user hamma085: Loring Medical Building (4,464 faces), The Flour Exchange Building, Fur-Tex Building, LaSalle Plaza (3,954), Rand Tower (15,684), Milwaukee Road Depot (8,344), Blackstone Apartments, plus generic "Midwestern House" models. The Loring Medical description says "This model was created for the game Cities Skylines".
  - Not reusable: IDS Center and US Bank Stadium by luminou are "Editorial"; Campbell Mithun Tower, Capella Tower and US Bank Plaza are "Standard".
  - — [Sketchfab API search](https://api.sketchfab.com/v3/search?type=models&q=Minneapolis%20building&count=24); [Sketchfab model 9f4938b0...](https://api.sketchfab.com/v3/models/9f4938b0477d4facbeea44a311f37a4f)

**SketchUp 3D Warehouse** — [3D Warehouse Terms of Use FAQ](https://help.sketchup.com/en/3d-warehouse/3d-warehouse-terms-use-faq); [3D Warehouse ToS](https://embed-3dwarehouse-classic.sketchup.com/tos/)
- Modifying is allowed, but "the unmodified version will still be owned by the original developer".
- 3D printing: "Yes. But the commercial sale of exact, physical reproductions of models is not permitted."
- Putting models on a members' site or in a published research project: "No, this is impermissible aggregation. You need the approval of each developer."
- The Terms forbid redistributing "3D Warehouse Materials ... except as expressly authorized".
- A web search did not surface a verified UMN campus building on 3D Warehouse. A 2007 "Weisman Art Museum" listing appeared, but its page could not be confirmed. — [web search summary; no primary page confirmed]

**UMN / city sources**
- Web searches for a UMN campus 3D model from U-Spatial, University Services or Facilities returned nothing official; only commercial generic campus models (CGTrader, Fab, etc.) and a UMD scale-model photo record. — [UMedia record](https://lib-umedia-prd-app-01.oit.umn.edu/item/p16022coll484:3660.json)

### Inferences
- The CC BY Sketchfab downtown models are usable (attribution required, commercial OK) but are game-grade (thousands of faces, likely baked textures). They are outside the UMN focus.
- **No ready-made UMN textures exist.** Campus appearance will have to be built from the Section 1 / 3 / 4 sources. The team's own textured hero models, released CC BY-SA, would likely be the first open ones.
- 3D Warehouse campus models (if any exist) would be fine as a *visual reference*. Under the FAQ they should not be redistributed as part of a model pack or sold as prints.
- **UMN BIM/CAD.** UMN Facilities building drawings, if obtainable, would likely come with internal-use restrictions. Ask UMN Facilities / U-Spatial directly rather than assuming they can be shared.

### Gaps
- 3D Warehouse search could not be run directly (JS-only site); a definitive list of UMN models and their authors and dates is missing.
- UMN Facilities / University Services BIM or CAD access policy for students was not found.
- Whether the City of Minneapolis publishes any textured 3D model was not found. Its untextured 3D/building datasets are covered by the geometry researcher.

## 7. Color and material at fabrication scale: what survives at 1:500 vs 1:20,000

### Takeaway
- **1:500 (one or a few buildings):** window grids, cornice bands and material color fields survive. Brick and stone *texture* does not, because brick courses come out sub-0.2 mm; it reads as a tone.
- **1:20,000 (whole bbox ≈ 47 × 39 cm):** facades are effectively invisible. Only roof color, building footprint and heights, and ground imagery survive.
- **Implications:** full-color printing pays off at 1:500 (facade color + window pattern) and for roof/ground color at 1:20,000. Engraving suits window grids at 1:500 and roof outlines or tone at 1:20,000. Ortho resolution beyond ~30 cm is wasted at 1:20,000.

### Cited Findings
- WJP full-color printing design limits (JLC3DP):
  - Minimum embossed/engraved stroke width and depth 0.8 mm; minimum stroke for text designed with color mapping 0.4 mm.
  - Minimum wall 1 mm (5–10 mm parts) to 2 mm (100 mm parts) and 3 mm (200 mm parts).
  - Dimensional accuracy ±0.2 mm within 100 mm; max build 390 × 340 × 240 mm.
  - — [JLC3DP WJP full-color design guidelines](https://jlc3dp.com/help/article/wjp-products-design-guidelines)
- PolyJet full-color: recommended minimum thickness 1.0 mm "to preserve strength and color reflection". — [FacFox: full-color design tips](https://facfox.com/docs/?p=88903)
- Imagery resolutions for roofs:
  - Hennepin 3-inch (2018) and 6-inch (2021/2022) — [MnGeo layers](https://mn.gov/mngeo/gis-data-and-maps/web-map-services/mngeo-image-service/data.jsp)
  - Metro 2025 30 cm — [metadata](https://mnatlas.org/metadata/2025_7_county.html)
  - NAIP 2025 60 cm — [metadata](https://mnatlas.org/metadata/2025_fsa.html)

### Inferences (arithmetic from the cited limits; the scale math is exact, the design implications are judgment)
- **1:500 (1 m → 2 mm; 1 mm on the model = 0.5 m real)**
  - A typical ~1.5 m window becomes 3 mm and a 3.5 m floor 7 mm, comfortably above a 0.4 mm color-mapped line, so window grids and floor bands print legibly in full color.
  - Relief windows need ≥0.8 mm features, so a 0.3 m reveal (0.6 mm) is marginal. Use color rather than geometry for mullions.
  - A brick course (~67 mm; assumed standard modular size, not sourced) becomes 0.13 mm, below printable detail. Brick reads only as hue and value, so a CC0 brick texture should be pre-filtered to its average color, plus perhaps a faint mortar tone, rather than printed raw.
  - Roof textures: Metro 30 cm pixels = 0.6 mm and NAIP 60 cm = 1.2 mm on the model (visible pixelation); Hennepin 6-inch (15 cm) = 0.3 mm. At 1:500, use the Hennepin 6-inch or 3-inch layers.
  - A 100 m building is 20 cm long at 1:500, so only a few buildings fit a typical full-color build volume (~39 cm max dimension per JLC3DP).
- **1:20,000 (1 m → 0.05 mm; 1 mm = 20 m)**
  - Bbox size: ~9.45 km E–W (0.12° lon × ~78.7 km/° at 44.97° N) × ~7.78 km N–S (0.07° × 111.1 km/°), which is ≈ 47 × 39 cm. That fits one large print or a laser bed.
  - A 50 m building = 2.5 mm, a 10 m house = 0.5 mm (below the 0.8 mm relief minimum), and a window = 0.075 mm. Facade appearance is irrelevant; at most one representative color per building or roof survives.
  - Any ortho source (even NAIP 60 cm = 0.03 mm/pixel) oversamples; downsampling to ~5–20 m/pixel (0.25–1 mm on the model) loses nothing visible.
  - Small houses fall below minimum wall thickness, so they must be merged into blocks or dropped. Color then carries the "realism": roofs from ortho, building blocks tinted by material class.
- **Laser-cut / engraved paper or wood.**
  - At 1:500, raster-engrave window grids and floor lines onto facade panels: features are millimeters, well above typical engraver spot sizes.
  - At 1:20,000, engraving can carry footprints and a grayscale roof/ground image only.
  - Engraving is monochrome (burn depth/tone), so material *color* must be reduced to value contrast. Brick vs glass vs limestone become dark / mid / light tones.
- **Full color vs engraving.** Full-color printing is the only route where real hue survives (red brick vs buff limestone vs blue-green glass), which is most valuable at 1:500. The photo-derived or CC0-derived textures from Sections 1 and 4, prefiltered to the model's printable resolution, are what should be baked into per-vertex or per-texel color.

### Gaps
- Primary design rules for powder-based full-color sandstone (e.g. Shapeways Full Color) and specific laser-engraver resolutions (DPI, spot size) were not retrieved. These belong to the fabrication-formats researcher, but the detail thresholds above rely on WJP/PolyJet proxies.
- The standard US modular brick height (~67 mm) used in the brick-course calculation is assumed, not sourced in this session.
