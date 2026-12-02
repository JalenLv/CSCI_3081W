# Whole-area 3D building geometry for Minneapolis / UMN: free data sources and open-source pipelines (as of 2026-11-01)

Study bbox: S 44.939, W -93.288, N 45.009, E -93.168 (about 9.4 x 7.8 km, about 73 km²). When projected (WGS84 / UTM 15N, my own calculation), it spans easting 477,277–486,761 m and northing 4,976,188–4,983,991 m.

Method note: many findings below come from live API and bulk-index queries I ran on 2026-11-01 against this exact bbox. Those are cited to the query endpoint. Where a fact comes only from a search-engine summary, a secondary site, or a forum, I say so.

---

## 1. LiDAR point clouds covering the bbox: which projects, density/QL, how to download, license

### Takeaway
Two USGS 3DEP lidar collections cover the whole bbox:

- **The best one is 2022 QL1 `MN_CentralMissRiver_B22`.** It was collected May 2022 and is mostly Work Unit 4, with WU5 on the eastern edge. It was flown at 30 ppsm planned, and OpenTopography reports 64 pts/m² including all returns. It is free as LAZ tiles (USGS rockyweb/TNM), as an Entwine EPT stream (AWS `usgs-lidar-public`), and via OpenTopography (academic login).
- **The older one is 2011 QL3 DNR Metro.** It has fewer than 2 ppsm and USGS rates it "does not meet" 3DEP spec.
- **An unexpected third source is the 2012 NGA "133 Cities" Minneapolis lidar** on USGS. It includes point clouds, a first-return surface, and lidar-derived 2D/3D building vectors with roof attributes.

Important caveat: the 2022 data has no building class (6), so buildings must be isolated with footprints or a classification step.

### Cited Findings

**Coverage, measured with the USGS TNM API for this bbox**
- The TNM API returns 469 LPC (LAZ) tiles intersecting the bbox, split across three work units — [TNM Access API query](https://tnmaccess.nationalmap.gov/api/v1/products?bbox=-93.288,44.939,-93.168,45.009&datasets=Lidar%20Point%20Cloud%20(LPC)&max=200&outputFormat=JSON):
  - `MN_CentralMissRiver_B22/MN_CentralMissRiver_4_B22`: 278 tiles, 27.11 GB, published 2023-09-14.
  - `MN_CentralMissRiver_B22/MN_CentralMissRiver_5_B22`: 31 tiles, 2.32 GB, published 2024-01-10.
  - `Eastern_MN_State_LiDAR_Phases_3_4_and_5/MN_Phase4_Metro_Metro_2011`: 160 tiles, 8.85 GB, published 2016-02-26.
- Example direct-download URL pattern (plain HTTPS, no login): `https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/MN_CentralMissRiver_B22/MN_CentralMissRiver_4_B22/LAZ/USGS_LPC_MN_CentralMissRiver_B22_4770_49760.laz` (98 MB tile). Each TNM item also carries a ScienceBase `metaUrl` — [TNM Access API query](https://tnmaccess.nationalmap.gov/api/v1/products?bbox=-93.288,44.939,-93.168,45.009&datasets=Lidar%20Point%20Cloud%20(LPC)&max=200&outputFormat=JSON)

**Quality level and spec (USGS 3DEP Elevation Index / WESM, queried for the bbox)** — [3DEPElevationIndex MapServer layer 24](https://index.nationalmap.gov/arcgis/rest/services/3DEPElevationIndex/MapServer/24)
- MN_CentralMissRiver_4_B22:
  - QL 1 under "USGS Lidar Base Specification 2021 Revision A", linear-mode lidar.
  - Collected 2022-05-04 to 2022-05-24.
  - Source-DEM GSD 0.5 m.
  - Horizontal CRS EPSG:6344 (NAD83(2011) / UTM 15N); vertical EPSG:5703 (NAVD88), GEOID18.
  - Rated "Meets" for LPC, source DEM, 1 m DEM, and seamless.
- MN_CentralMissRiver_5_B22: also QL 1, same spec, collected 2022-05-13 to 2022-05-24, LPC published 2024-01-11.
- MN_Phase4_Metro_Metro_2011: QL 3, "Draft Version 13" spec, collected 2011-11-02 to 2011-11-15, EPSG:26915, GEOID09. Rated "Does not meet" with reason "Point density < 2 ppsm".

**WU4 mapping report (Woolpert/NV5, Feb 2023)** — [Lidar Mapping Report WU 300158](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/metadata/MN_CentralMissRiver_B22/MN_CentralMissRiver_4_B22/reports/MN_Central_Miss%20_River_4_2022_Lidar_Mapping_Report.pdf)
- Collected to "an aggregate nominal pulse spacing (ANPS) of ≤0.23 and 30-points per square meter (ppsm) covering 1,199 square miles … to meet USGS Quality Level 1 standards".
- The AOI map includes Minneapolis.
- Sensors were Riegl VQ1560ii and VQ780ii.
- Classification delivered is class 1 (unclassified), 2 (ground), 7 (low noise), 9 (water), 17 (bridge decks), 18 (high noise) and 20 (ignored ground). **There is no building class 6.**
- Tiles are 500 m x 500 m and named per the MN Statewide Tiling Index.
- Other deliverables: breaklines (Esri GDB), a 0.5 m hydro-flattened bare-earth DEM (GeoTIFF), 0.5 m intensity imagery, and a 1 m "Maximum Surface Height Raster".

**OpenTopography**
- The WU4 dataset page reports 215,065,503,920 points, **64.03 pts/m²**, 3,358 km², and survey dates 05/04/2022–05/24/2022 — [OpenTopography MN_CentralMissRiver_4_B22](https://portal.opentopography.org/usgsDataset?dsid=MN_CentralMissRiver_4_B22)
- Access on that page "is limited to the US academic community (with a .edu address), K-12 teachers, international academics … and OpenTopography+ members", and a login is required. It links a bulk download to the AWS registry — [same page](https://portal.opentopography.org/usgsDataset?dsid=MN_CentralMissRiver_4_B22)
- The OpenTopography catalog API for the bbox lists four point-cloud datasets — [otCatalog API query](https://portal.opentopography.org/API/otCatalog?productFormat=PointCloud&minx=-93.288&miny=44.939&maxx=-93.168&maxy=45.009&detail=true&outputFormat=json&include_federated=true):
  - "MN CentralMissRiver 4 B22"
  - "MN CentralMissRiver 5 B22"
  - "MN FullState"
  - "2011 MN DNR Lidar: Twin Cities Metro (Minneapolis/St. Paul & Maple Grove), MN" (2011-11-02 to 2011-11-15)

**Entwine Point Tiles (EPT) on AWS (streamable, no login)**
- Four public EPT resources intersect the bbox — [hobuinc/usgs-lidar resources.geojson](https://github.com/hobuinc/usgs-lidar/blob/master/boundaries/resources.geojson):

  | EPT resource | Points |
  |---|---|
  | `MN_CentralMissRiver_4_B22` | 215,065,503,920 |
  | `MN_CentralMissRiver_5_B22` | 83,069,293,873 |
  | `MN_FullState` | 291,760,609,591 |
  | `USGS_LPC_MN_Phase4_Metro_F_2011_LAS_2016` | 5,775,256,707 |

  `MN_CentralMissRiver_6_B22` also appeared in my bbox-envelope filter; its exact intersection was not verified.
- The WU4 EPT header is at `https://s3-us-west-2.amazonaws.com/usgs-lidar-public/MN_CentralMissRiver_4_B22/ept.json` — [ept.json](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/MN_CentralMissRiver_4_B22/ept.json):
  - The data are reprojected to EPSG:3857 (Web Mercator).
  - The data type is laszip.
  - Dimensions include Classification, ReturnNumber, NumberOfReturns, Intensity and GpsTime.

**Microsoft Planetary Computer**
- A STAC search of `3dep-lidar-copc`, `3dep-lidar-dsm` and `3dep-lidar-hag` for the bbox returned **0 items**. The `3dep-lidar-copc` collection's temporal extent is 2012-01-01 to 2022-01-01, so it predates the 2022 collection. Only `3dep-seamless` (10 m and 30 m) returned items — [Planetary Computer STAC collection 3dep-lidar-copc](https://planetarycomputer.microsoft.com/api/stac/v1/collections/3dep-lidar-copc)

**Minnesota state (MnGeo/DNR)**
- MnGeo's second-generation lidar program lists "Central Mississippi" as six work units across 19 counties, collected 2022-04-25 to 2022-06-02. The QL1 target was ANPS 0.35 m / 8 ppsm, with QL0 at 0.18 m / 30 ppsm, and the project produced 0.5 m hydro-flattened DEMs. This comes from a search-engine summary of [MnGeo lidar_gen2 page](https://mngeo.state.mn.us/chouse/elevation/lidar_gen2.html). That URL now 301-redirects to the generic `https://mn.gov/mngeo` (checked 2026-11-01).
- NOAA InPort lists "2022 - 2023 USGS Lidar: Central Mississippi River, MN" with Woolpert as contractor under a USGS task order — [NOAA InPort 73145](https://www.fisheries.noaa.gov/inport/item/73145)
- **Recent change:** `gisdata.mn.gov/dataset/...` URLs, such as the Central Miss WU4 DEM page, now 301-redirect to `https://gis.data.mn.gov/`. The Minnesota Geospatial Commons appears to have migrated, and old deep links break (checked 2026-11-01) — [gisdata.mn.gov WU4 link (redirects)](https://gisdata.mn.gov/dataset/elev-lidar-centralmiss2022-wu4)

**NGA "133 US Cities" lidar, Minneapolis (on USGS)**
- USGS hosts `NGA_US_Cities/Minneapolis_MN/` with two collections — [USGS rockyweb NGA Minneapolis_MN](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/Non_Standard_Contributed/NGA_US_Cities/Minneapolis_MN/):
  - `Minneapolis_20070602-08`: subfolders BE, FR, INT, LR, VEC.
  - `Minneapolis_20120420-30`: subfolders BE (bare earth), FR (first-return "reflective surface" .img), INT, LR, PC (about 750 .las files), PC_Footprint, VEC, not_loaded.
- The disclaimer says lidar was "acquired over 133 US Cities from 2003 to 2015. In 2017, this data was unclassified and made available to the public by NGA … many of the projects produced after 2008 include lidar point cloud data as well as vector shapefiles depicting forest areas, tree points, and building footprints." It also says USGS "makes no claims … concerning the validity, the reliability, or the accuracy" — [ArcGIS item quoting the NGA/USGS readme](https://www.arcgis.com/home/item.html?id=05d96fcad990491cb609394665719ff1)
- The 2012 point-cloud footprint shapefile envelope is easting 447,282–508,411, northing 4,945,363–5,008,511 (UTM). That envelope contains the bbox (477,277–486,761 E; 4,976,188–4,983,991 N, my projection) — [PC_Footprint shapefile](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/Non_Standard_Contributed/NGA_US_Cities/Minneapolis_MN/Minneapolis_20120420-30/PC_Footprint/)
- An Esri-community copy of the trees layer labels the license "US Government Open Data, downloaded through USGS" — [ArcGIS item NGA Minneapolis 3D Trees 2012](https://www.arcgis.com/home/item.html?id=4d6873fba35846a693569343e699598a)

### Inferences
- **2022 QL1 is the right primary source.** At 30 ppsm planned (64 pts/m² all returns), a 10 m x 10 m roof face gets thousands of points. That is far above the 8–10 pts/m² that 3DBAG's tools report working well with (see Section 4).
- **Download size is manageable.** The 2022 tiles in the bbox total about 29.4 GB of LAZ (278 + 31 tiles). Streaming only the bbox from EPT with PDAL (`readers.ept` with bounds) avoids downloading whole tiles. The EPT data are in EPSG:3857, so reproject to UTM 15N for metric work.
- **The 2011 data is only useful as a fallback** or for change detection; it is QL3 with fewer than 2 ppsm.
- **The NGA 2012 data is a useful second epoch** and already includes building vectors (Section 3). Its quality and density were not verified here.
- **Licensing is low-risk.** USGS 3DEP and NGA-released data are US federal products, and MnGeo states public domain for its DEM (Section 2). The main obligation is courtesy attribution and the USGS/NGA disclaimers. None of these sources impose ODbL-style share-alike. This is an inference; see Gaps.
- **Buildings must be isolated before reconstruction.** The 2022 LAZ has no building class, so "building points" have to be taken as non-ground points (class 1) inside footprint polygons, or classified first (PDAL/lidR/CloudCompare).

### Gaps
- I did not fetch an explicit USGS license statement (for example, the AWS Open Data registry page for USGS 3DEP) during this session. "Public domain" for 3DEP LPC is standard USGS policy but is not cited here.
- The MN_FullState EPT/OT dataset's vintage and density were not verified. It is presumably the first-generation statewide lidar from about 2008–2012.
- I did not find whether MnGeo redistributes the 2022 LAZ itself on its new portal. The new `gis.data.mn.gov` structure was not explored.
- No Hennepin County or City of Minneapolis lidar collection separate from 3DEP was found.
- The NGA 2012 point density, classification, and whether the actual coverage polygon (not just the envelope) covers the whole bbox were not verified.
- OpenTopography's on-demand processing limits (max area, DSM option) for 3DEP point clouds were not shown on the dataset page.

---

## 2. Higher-resolution DEM/DSM rasters and nDSM = DSM − DEM for per-building heights

### Takeaway
Bare-earth rasters at 1 m and 0.5 m from the 2022 QL1 lidar are freely available:

- the USGS 1 m DEM (4 tiles over the bbox),
- the USGS 0.5 m OPR source DEM, and
- the new MN statewide seamless 0.5 m DEM (Oct 2025, public domain, COG/VRT/STAC).

USGS does not publish a standard DSM for this area. The nearest products are:

- a 1 m "Maximum Surface Height Raster" staged as spatial metadata for the 2022 work unit (content not verified), and
- the 2012 NGA first-return surface.

A good nDSM can easily be made from the 2022 LAZ with PDAL. Per-building height is then a zonal statistic (for example, a high percentile of nDSM) inside each footprint.

OpenTopography's API does offer USGS1m beyond USGS10m. Its 1 m access is restricted to academic users, which UMN students qualify as.

### Cited Findings

**USGS 1 m DEM**
- The TNM API returns 4 tiles for the bbox, all from MN_CentralMissRiver_B22, published 2024-07-25, about 294–301 MB GeoTIFF each — [TNM Access API 1 m DEM query](https://tnmaccess.nationalmap.gov/api/v1/products?bbox=-93.288,44.939,-93.168,45.009&datasets=Digital%20Elevation%20Model%20(DEM)%201%20meter&max=100&outputFormat=JSON):
  - `USGS_1M_15_x47y498`
  - `USGS_1M_15_x47y499`
  - `USGS_1M_15_x48y498`
  - `USGS_1M_15_x48y499`
- Example URL: `https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/MN_CentralMissRiver_B22/TIFF/USGS_1M_15_x47y498_MN_CentralMissRiver_B22.tif`

**USGS 0.5 m source DEM (OPR) and the Maximum Surface Height Raster**
- The 3DEP index gives a source-DEM link of `https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/OPR/Projects/MN_CentralMissRiver_B22/MN_CentralMissRiver_4_B22` with `dem_gsd_meters: 0.5`. The S3 listing shows `TIFF/`, `browse/` and `metadata/` subfolders — [3DEP index layer 24](https://index.nationalmap.gov/arcgis/rest/services/3DEPElevationIndex/MapServer/24); [S3 listing](https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/OPR/Projects/MN_CentralMissRiver_B22/MN_CentralMissRiver_4_B22/)
- The WU4 spatial-metadata folder publicly stages `spatial_metadata/USGS/USGS_Maximum_Surface_Height_Raster/*.tif`, for example `4090_50375.tif` with `.tfw` and `.kml`. The first listing page held about 976 objects totalling about 139 MB. The mapping report describes this deliverable as "Maximum Surface Height Raster: 1-meter pixel size, 32-bit floating-point, GeoTIFF format" — [S3 listing](https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/metadata/MN_CentralMissRiver_B22/MN_CentralMissRiver_4_B22/spatial_metadata/USGS/); [Mapping report](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/metadata/MN_CentralMissRiver_B22/MN_CentralMissRiver_4_B22/reports/MN_Central_Miss%20_River_4_2022_Lidar_Mapping_Report.pdf)

**MN statewide seamless 0.5 m lidar DEM (2025)** — [mnatlas metadata](https://mnatlas.org/metadata/dem_lidar_2025.html)
- It is built from 2021–2023 second-generation collections, including "Central Mississippi: April to June 2022".
- Published 2025-10-28.
- Format: a VRT mosaic of 100k-tiled Cloud-Optimized GeoTIFFs at `https://g46prsaddst01.blob.core.windows.net/mntopo/dem_100k/2nd_Generation_Seamless_Lidar_DEM.vrt`, plus a STAC API at `https://stac.gisdata.mn.gov/`.
- Access constraints: "All data is in the public domain and there are no access constraints."
- The page lists the vertical datum inconsistently (Geoid09 in one place, Geoid18 in another). It is hydro-flattened bare earth; no DSM is mentioned.

**OpenTopography API**
- OpenTopography offers the USGS 3DEP rasters USGS30m, USGS10m and **USGS1m** through its `usgsdem` API — [OpenTopography: API access to USGS 3DEP rasters](https://www.opentopography.org/node/3534)
- Free API keys come from an OpenTopography account — [OpenTopography API keys](https://opentopography.org/node/3405)
- An OpenAPI spec copy says the 1 m DEM "is currently restricted to academic users. Academic users can request access via the OpenTopography portal". It gives these limits: 250 km² per USGS1m request, 25,000 km² for USGS10m, and rate limits of 200 calls/24 h for academics and 50 for non-academics. This is a secondary mirror of the spec — [api-evangelist mirror of OpenTopography OpenAPI](https://raw.githubusercontent.com/api-evangelist/opentopography-api/refs/heads/main/openapi/opentopography-api-public-api-openapi.yml)

**NGA 2012 rasters**
- Folders `BE/` (`minneapolis_bare_earth_0N.img`) and `FR/` (`minneapolis_reflective_surface_0N.img`, first return) exist for 2012. The listed .img files are only about 10 KB each, so they are probably headers with external data files — [USGS rockyweb NGA Minneapolis 2012](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/Non_Standard_Contributed/NGA_US_Cities/Minneapolis_MN/Minneapolis_20120420-30/)

**Making an nDSM with PDAL**
- `filters.hag_nn`, `filters.hag_delaunay` and `filters.hag_dem` replace the deprecated `filters.hag` — [PDAL commit](https://github.com/PDAL/PDAL/commit/9a3a9445bc3f6e452c2fadf8970df1eb75ab28bc)
- PDAL's workshop shows HAG computation after ground classification — [PDAL workshop capstone](https://pdal.io/workshop/capstone.html)
- Practical pitfall: a user found DSM and DTM from `writers.gdal` did not align unless both used the same explicit origin/bounds — [PDAL mailing list, June 2024](https://lists.osgeo.org/pipermail/pdal/2024-June/002806.html)

### Inferences
- **The bbox fits a single 1 m request.** It is about 73 km², under OpenTopography's 250 km² USGS1m limit. Equally, the 4 TNM tiles (about 1.2 GB) can simply be downloaded with no key.
- **For building heights, skip the DSM and compute height above ground on the points.** Run PDAL `filters.hag_*` (or lidR) on the 2022 LAZ, then take per-footprint statistics such as the 90th–98th percentile of HAG for eave or ridge. This avoids DSM/DEM grid-alignment issues.
- **A raster nDSM is still fine for an LOD1 "true height" pass.** At 1:20,000 scale, 1 mm on the model is 20 m on the ground, so 1 m rasters are more than enough.
- **The OpenTopography 10 m terrain the app uses now could be swapped** for the USGS 1 m DEM or the MN 0.5 m COG. Buildings would then sit on a terrain consistent with the lidar that measured them; both are the same 2022 collection.

### Gaps
- The pixel size and coverage of the staged "Maximum Surface Height Raster" files were not opened. File sizes suggest they may be QA products and not a full-resolution DSM.
- I did not confirm on OpenTopography's primary site whether it offers on-demand DSM (first-return/highest-hit) gridding for this 3DEP dataset, or its job-size limits.
- Whether the NGA 2012 FR/BE .img files are complete (external .ige data) and their resolution were not verified.
- No public DSM from Hennepin County or the City of Minneapolis was found.

---

## 3. Ready-made building datasets with heights covering the bbox (Overture, Microsoft, Google, USA Structures, city/county/state, UMN, OSM 3D renderers)

### Takeaway
No ready-made open dataset gives correct heights and roof shapes for the whole bbox.

- **Overture (2026-10-21 release)** fills heights for 63% of the 54,398 buildings in the bbox. Nearly all of those (33,777) are Microsoft ML estimates. Those estimates never exceed 33.6 m in Microsoft's own data for the bbox, so they cannot represent the downtown towers.
- **USA Structures** has heights on only 5,633 of 41,826 bbox structures (all sourced "NGA").
- **City planimetric footprints** have no heights.
- **Google Open Buildings 2.5D** does not cover the US.
- **The richest ready-made source is the 2012 NGA lidar-derived 3D building shapefile** on USGS. It has per-building top and base elevation, height above ground, roof type, slope and orientation, and is US-government open data, but is 14 years old.
- **OSM 3D renderers** (OSM Buildings, F4map, Cesium OSM Buildings) only reuse OSM tags plus defaults.

### Cited Findings

**Overture Maps buildings, queried for this bbox with DuckDB against `s3://overturemaps-us-west-2/release/2026-10-21.0/theme=buildings/`, on 2026-11-01** — [Overture buildings guide (S3 paths)](https://docs.overturemaps.org/guides/buildings)

Buildings fully inside the bbox:

| Attribute | Count | Notes |
|---|---|---|
| Buildings (total) | 54,398 | |
| `height` populated | 34,485 | min 0.04 m, median 5.29 m, max 237 m |
| `num_floors` | 4,337 | |
| `roof_shape` | 2,259 | |
| `roof_height` | 1 | |
| `has_parts` = true | 173 | |

Geometry source datasets:

| Source | Buildings |
|---|---|
| OpenStreetMap | 50,409 |
| Esri Community Maps | 3,365 |
| Microsoft ML Buildings | 624 |

- The `/properties/height` value is attributed to "Microsoft ML Buildings" for 33,777 buildings, so about 98% of the heights are ML estimates conflated onto mostly OSM footprints.
- `building_part` features in the bbox: 396, of which 80 have height and 133 have roof_shape. Per the guide, parts come only from OSM.
- The buildings theme "is published under the ODbL license" because it includes OSM. All sources must be ODbL or compatible (for example CC BY 4.0). OSM has "the highest conflation priority". Releases are monthly. Access is S3 `s3://overturemaps-us-west-2/release/2026-10-21.0/theme=buildings/type=building/*` or Azure Blob, as GeoParquet — [Overture buildings guide](https://docs.overturemaps.org/guides/buildings)
- Schema: `height` is "Height of the building or part in meters … from the lowest point to the highest point". The `sources` array gives per-property provenance in JSON Pointer form — [Overture buildings schema concepts](https://docs.overturemaps.org/schema/concepts/by-theme/buildings) (via search summary)
- Overture's initial release published "heights for over six million buildings estimated using over 34,000 km2 of open 3D Elevation Program (3DEP) lidar". In the current release I found no 3DEP-attributed heights for this bbox; the only property-level height source is Microsoft ML — [Overture Maps Foundation post](https://overturemaps.org/?p=365) (via search snippet); bbox result from my query

**Microsoft Global ML Building Footprints**
- License: "licensed by Microsoft under the CDLA Permissive 2.0" — [microsoft/GlobalMLBuildingFootprints](https://github.com/microsoft/GlobalMLBuildingFootprints). This conflicts with the OSM wiki, which says Microsoft footprint releases are "licensed under the same Open Database License (ODbL)" — [OSM wiki: Microsoft Building Footprints](https://wiki.openstreetmap.org/wiki/Microsoft_Building_Footprints). The OSM wiki likely describes older US releases.
- Height method: "We trained a neural network to estimate height above ground using imagery paired with height measurements". The value is the polygon-average height; "-1" means no estimate; no height accuracy metric is published. Recent 2026 US additions use Vexcel imagery from 2021–2025. The last refresh was 2026-08-13 — [GitHub README](https://github.com/microsoft/GlobalMLBuildingFootprints)
- For this bbox, the whole area is in level-9 quadkey `021333011` (UnitedStates, 83.0 MB `.csv.gz` of GeoJSON lines, upload date 2026-02-23). It contains 42,101 footprints with centroids in the bbox, of which 42,074 have height > 0. Heights run min 0.003 m, median 5.25 m, **max 33.6 m** — [dataset-links.csv](https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv) (my analysis of the downloaded tile)

**Google Open Buildings 2.5D Temporal**
- It covers "Africa, South Asia, Southeast Asia, and Latin America and the Caribbean" (a Global South subset), annually 2016–2023.
- Height is relative, 0–100 m, at 4 m effective resolution.
- It does **not** cover Minneapolis — [Google Research Open Buildings Temporal](https://sites.research.google/gr/open-buildings/temporal); [Earth Engine catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1)

**USA Structures (ORNL/FEMA)**
- The fields include `HEIGHT`, `H_ADJ_ELEV`, `L_ADJ_ELEV`, `SOURCE`, `IMAGE_DATE` and `VAL_METHOD` — [USA_Structures_View FeatureServer/0](https://services2.arcgis.com/FiaPA4ga0iQKduv3/ArcGIS/rest/services/USA_Structures_View/FeatureServer/0)
- Bbox query results (2026-11-01):
  - 41,826 structures in total.
  - `HEIGHT>0` on only 5,633, all with `SOURCE = 'NGA'` (mean 6.02 m).
  - The 36,193 `SOURCE = 'ORNL'` structures have null height.

  Source: [same service, queried](https://services2.arcgis.com/FiaPA4ga0iQKduv3/ArcGIS/rest/services/USA_Structures_View/FeatureServer/0)
- A 2022 ORNL article said a later phase would "tackle height and elevation needed for flood modeling" — [ORNL news](https://www.ornl.gov/news/deep-learning-underlies-geographic-dataset-used-hurricane-response)

**City of Minneapolis open data**
- `PW_Planimetric_Polygons` includes BUILDING polygons. Its fields are OBJECTID, PLAN_POLY_REVD, SOURCE, SOURCE_DATE, PLAN_POLY_CREATED and SYMBOL_NAME, with **no height or roof elevation**.
- License text: "To the extent possible under law, City of Minneapolis has waived all copyright and related or neighboring rights to Open Data."
- Exports: CSV, shapefile, GeoPackage, FileGDB, GeoJSON, KML and others.

  Source: [ArcGIS item PW_Planimetric_Polygons](https://www.arcgis.com/home/item.html?id=de15d2f88b4a42b4b951fc35606320a4); [FeatureServer](https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/PW_Planimetric_Polygons/FeatureServer)
- A search of the Minneapolis open data hub for "building" returned planimetric polygons, parcels (2017–2026), permits and zoning "Built Form", but no 3D or height dataset — [opendata.minneapolismn.gov search API](https://opendata.minneapolismn.gov/api/search/v1/collections/dataset/items?q=building)

**Esri Community Maps: Minneapolis buildings**
- 174,406 city building footprints "shared by the City as open data through the Esri Community Maps program". They were prepared for OSM, with `building` and `addr:state` tags and no height fields.
- License: CC BY 4.0. Esri and contributors agree that "Attribution by OpenStreetMap and its users through https://wiki.openstreetmap.org/wiki/Contributors is sufficient".
- This is the "Esri Community Maps" source inside Overture.

  Source: [ArcGIS item City of Minneapolis, MN Buildings](https://www.arcgis.com/home/item.html?id=1675851a307f4668b3f68028f1e5ebd3)

**Hennepin County**
- The Hennepin ArcGIS Hub search API returned nothing for "building" — [gis-hennepin hub search](https://gis-hennepin.hub.arcgis.com/api/search/v1/collections/dataset/items?q=building)
- A web search found no official Hennepin footprint layer with height. It did find a commercial reseller (Equator) and Anoka County footprints with a height field (via the City of Blaine) — [Equator Hennepin](https://gis.equatorstudios.com/minnesota_hennepin/); [Blaine MapServer](https://arcgis.blainemn.gov/server/rest/services/FeatureDatasets/Structure/MapServer/layers)

**NGA 2012 lidar-derived buildings (on USGS)**
- `VEC/BLD3/minneapolis_3d_buildings_01..02.shp` (dated 2017-04-05; file 01 has 350,047 records). Fields:
  - ID, BLDGID, SSR
  - **TOPELEV_M, BASEELEV_M, HGT_AGL**
  - MED_SLOPE, **ROOFTYPE**
  - AREA_M2, AVGHT_M, MINHT_M, MAXHT_M, BASE_M
  - LEN, WID, ORIENT8
- `VEC/BLD2/minneapolis_2d_buildings_01..02.shp` (file 01 has 330,194 records). Fields: AREA_M2, AVGHT_M, MINHT_M, MAXHT_M, BASE_M, ORIENT8, LEN, WID.
- CRS for both: WGS84 geographic.

  Source: [USGS NGA Minneapolis 2012 VEC](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/Non_Standard_Contributed/NGA_US_Cities/Minneapolis_MN/Minneapolis_20120420-30/VEC/)
- An Esri staff/community scene layer built from it adds `BLDGHEIGHT`, `ROOFFORM`, `ROOFDIR` and `EAVEHEIGHT` (procedural roof attributes) — [NGA_Minneapolis_MN_Buildings_2012 SceneServer](https://tiles.arcgis.com/tiles/QCty4ZXRXx9qyVVL/arcgis/rest/services/NGA_Minneapolis_MN_Buildings_2012/SceneServer)

**Existing Minneapolis LOD2 from 2022 lidar (Esri, view-only)**
- An ArcGIS Online web scene, "Extract LOD2 Buildings 2022 lidar for Minneapolis MN, NGA Buildings and Trees 2012 by Arthur Crawford" (modified about 2025-10-17), includes a "Minneapolis Planimetric Buildings LOD2" scene layer. Its fields RMSE, MEAN_ERR, PCT_HI_ERR, LOD and MP_VOL are characteristic of ArcGIS Pro's Extract LOD2 Buildings output. The item has **no license information** — [web scene item](https://www.arcgis.com/home/item.html?id=bc04d93e03b94b66b0c15d109d15bb66); [scene service](https://tiles.arcgis.com/tiles/jIL9msH9OI208GCb/arcgis/rest/services/MinnieapolisPlanimetricBuidlingsLOD2/SceneServer)

**UMN / U-Spatial**
- UMN's Esri site license gives students ArcGIS Pro and ArcGIS Online "at no cost" — [U-Spatial software](https://rc.umn.edu/uspatial/software)
- An ArcGIS Online search found no public UMN campus 3D or height building dataset — [ArcGIS Online search](https://www.arcgis.com/sharing/rest/search?q=University%20of%20Minnesota%20buildings%203D&f=json)

**OSM 3D renderers**
- Cesium OSM Buildings: when height is missing, the estimate comes from the number of levels "assuming a height of 3 meters per level and that all buildings have at least 1 level", exposed as `cesium#estimatedHeight` — [Cesium OSM Buildings](https://cesium.com/platform/cesium-ion/content/cesium-osm-buildings/)
- OSM Buildings reads height from `height`, `building:height`, `levels` and `building:levels` (per its tag-mapping table) — [osmbuildings fork README](https://github.com/zenweasel/osmbuildings). The main repo was last pushed 2021-04-29 (GitHub API) — [OSMBuildings/OSMBuildings](https://github.com/OSMBuildings/OSMBuildings)
- F4map: tagging only `building:levels` "is enough to create a 3d rendering" (2015 forum answer) — [OSM help forum](https://help.openstreetmap.org/questions/42626/my-newly-mapped-3d-building-is-not-showing-up-on-f4map)
- The osm2pgsql 3D example uses 4 m per level and a 12 m fallback — [osm2pgsql 3D buildings example](https://www.osm2pgsql.org/examples/3dbuildings/)

### Inferences
- **Overture's heights are a cheap upgrade over the app's 8 m default, but not "true heights".**
  - They come from imagery ML, not lidar, and have no published accuracy.
  - The Microsoft maximum in the bbox is 33.6 m, while Overture's maximum is 237 m (from OSM tags on downtown towers). Microsoft clearly under-represents tall buildings, and OSM must supply the towers.
  - Using Overture adds ODbL share-alike obligations: attribution, and any public derived database must be ODbL.
- **For lidar-true heights over all about 54k footprints, compute them yourself** from the 2022 QL1 points. The source data is public domain, so only footprint licenses matter: OSM is ODbL; City of Minneapolis footprints are public domain (waived).
- **Using City of Minneapolis planimetric footprints with 2022 lidar avoids ODbL entirely** for the parts of the bbox inside Minneapolis. The bbox's eastern part (Falcon Heights, St. Paul/St. Anthony Park) would need OSM or Microsoft footprints.
- **The NGA 2012 BLD3 shapefile is the closest thing to a ready-made LOD2-ish dataset.** Roof type, slope and orientation can drive simple procedural roofs. But 2012 predates many campus and downtown buildings (for example post-2012 construction).
- **USA Structures' NGA-sourced heights (5,633)** are probably derived from the same NGA program and add nothing beyond the raw NGA shapefiles.

### Gaps
- The USA Structures license and HEIGHT derivation were not confirmed from primary FEMA/ORNL metadata.
- I did not verify NGA BLD3's ROOFTYPE code meanings, its accuracy, or file 02's record count; a readme PDF exists in the folder.
- No UMN Facilities or U-Spatial campus building height/3D dataset was found publicly. The team may need to ask U-Spatial directly.
- The Hennepin County open data catalog could not be enumerated: its hub search API returned nothing.
- Microsoft height accuracy for US/Vexcel-era estimates is unpublished.
- Whether Overture's OSM-derived heights are attributed at the property level was not checked. 708 non-Microsoft heights exist in the bbox, presumably from OSM/Esri.

---

## 4. Open-source LiDAR to LOD2 reconstruction tools: usability, inputs, outputs, maturity, OS support

### Takeaway
**roofer (3DBAG/3DGI, GPLv3) is the most practical LOD2 tool for undergrads in weeks.**

- v1.0.0 was released 2026-04-20.
- Prebuilt binaries exist for Linux x86_64, macOS arm64 and Windows x86_64.
- It is one CLI call: point cloud + footprints → LoD1.2/1.3/2.2 CityJSONSeq.

Other options:

- **3dfier** (GPLv3, v1.5.0, 2026-09-08) gives LOD1 with direct OBJ/STL output.
- **City3D/PolyFit** (GPLv3) are research-grade and need a MIP solver.
- **PDAL and lidR** are the preprocessing workhorses.
- **LAStools** is mostly proprietary.
- **ArcGIS Pro "Extract LOD2 Buildings"** is not open source but costs $0 for UMN students via the Esri site license.

### Cited Findings

**roofer**
- It "performs fully automatic LoD2 building reconstruction from a pointcloud and a building roofprint polygon".
- Outputs: LoD1.2, LoD1.3 and LoD2.2; the CLI writes a CityJSONSequence.
- It can be used as a CLI or as a library with C++ and Python bindings.
- License: GPLv3.
- It was created in summer 2024 by refactoring Geoflow and gfp-building-reconstruction, and is maintained by 3DGI, a TU Delft spin-off.

  Source: [3DBAG/roofer](https://github.com/3DBAG/roofer)
- Releases via the GitHub API ([roofer releases](https://github.com/3DBAG/roofer/releases)):
  - **v1.0.0 (2026-04-20)** and **v1.1.0-beta.1 (2026-07-30)**.
  - Assets: `roofer-linux-x86_64`, `roofer-macOS-arm64` and `roofer-windows-x86_64`.
  - The repo was last pushed 2026-10-23.
  - An earlier page summary said "Releases section is empty", which the API contradicts.
- Install and usage — [roofer getting started](http://innovation.3dbag.nl/roofer/getting_started.html) (the docs moved from 3dbag.github.io to innovation.3dbag.nl):
  - Linux/macOS: `curl -fsSL https://raw.githubusercontent.com/3DBAG/roofer/refs/heads/main/distribution/install.sh | sh`.
  - Windows: a zip.
  - Docker image and build-from-source are also available.
  - Example: `roofer wippolder/wippolder.las wippolder/wippolder.gpkg output`.
  - Convert to CityJSON with `cjseq collect`.
- The geoflow bundle docs say input should be a point cloud "classified with at least ground and building classes" plus a 2D polygon per building, and "We achieve good results with 8-10 pts/m2 in the 3D BAG" — [geoflow-bundle](https://github.com/geoflow3d/geoflow-bundle) (via search summary)
- Method: plane detection, line detection, then graph-cut optimisation. Occlusion is a known issue — [TU Delft GEO1004 lecture](https://3d.bk.tudelft.nl/courses/backup/geo1004/2026/data/lod2recon.pdf)
- 3DBAG (about 10.8M Dutch buildings) is produced with this pipeline from AHN lidar + BAG footprints and is CC BY 4.0 — [3DBAG/roofer search summary](https://github.com/3DBAG/roofer)

**3dfier (TU Delft)**
- It "lifts 2D GIS polygons" to LOD1 using LiDAR.
- Outputs: OBJ, CityGML, CityJSON, CSV (ID + height), PostGIS and STL.
- It needs ASPRS-classified LAS/LAZ with at least class 2 ground, reads vectors through GDAL/OGR, and has Docker support.

  Source: [tudelft3d/3dfier](https://github.com/tudelft3d/3dfier)
- License GPL-3.0; latest release v1.5.0 on 2026-09-08 (GitHub API) — [3dfier](https://github.com/tudelft3d/3dfier)

**City3D / PolyFit**
- City3D is a hypothesis-and-selection reconstruction method from airborne LiDAR (Huang, Stoter, Peters, Nan, Remote Sensing 2022), "based on PolyFit".
- Footprints must be simple polygons, supplied in OBJ with Z=0 (shapefile → GeoJSON conversion suggested).
- License GPL-3.0; last push 2025-09-03.

  Source: [tudelft3d/City3D](https://github.com/tudelft3d/City3D)
- It needs Gurobi, which is free for academic use (IGN fork note) — [ignfab/City3D](https://github.com/ignfab/City3D)
- A 20k-building dataset accompanies it — [4TU dataset](https://data.4tu.nl/datasets/2d54ab85-7d5e-490d-be93-35090a2e313d)
- PolyFit: GPL-3.0, last push 2025-04-16 — [LiangliangNan/PolyFit](https://github.com/LiangliangNan/PolyFit)

**PDAL, lidR, cjio**
- PDAL: the repo was last pushed 2026-10-29. GitHub reports its license as "NOASSERTION" — [PDAL/PDAL](https://github.com/PDAL/PDAL)
- lidR (R): GPL-3.0, last push 2026-09-21 — [r-lidar/lidR](https://github.com/r-lidar/lidR)
- cjio (CityJSON I/O, Python): MIT, last push 2025-05-09 — [cityjson/cjio](https://github.com/cityjson/cjio)

**LAStools**
- LASlib and LASzip are LGPL; the rest of the toolset is proprietary.
- Licensed tools can be tested with `-demo`, limited to samples of about 1.5M points — [rapidlasso demo mode](https://rapidlasso.de/?p=5659)
- A licence file notes free use for education/evaluation and point-count limits in some free tools — [LAStools LICENSE.txt](https://lastools.osgeo.org/download/LICENSE.txt)
- The laslib README says DEM creation, clipping, tiling etc. need a licence for commercial/government use — [laslib README](https://lastools.osgeo.org/download/laslib_README.txt)
- A reseller lists €5,000/yr commercial and €2,000/yr academic seats (third-party, may be dated) — [fitgap LAStools](https://us.fitgap.com/products/lastools)

**ArcGIS Pro Extract LOD2 Buildings (3D Analyst)**
- Inputs are footprints plus a height source: raster, mosaic, or (in newer versions) a LAS dataset layer.
- Output is multipatch at LOD 1.2, 1.3 or 2.0.
- It requires the 3D Analyst extension.
- Classified lidar is not required, but the docs recommend Classify LAS Ground / Classify LAS Building first.
- Footprints must not overlap.

  Source: [Esri tool reference](https://pro.arcgis.com/en/pro-app/latest/tool-reference/3d-analyst/extract-lod2-buildings.htm)
- UMN provides ArcGIS Pro free to students; 3D Analyst inclusion is not confirmed — [U-Spatial software](https://rc.umn.edu/uspatial/software)

### Inferences
**Suggested low-effort pipeline (my synthesis)**
1. Get footprints: Overture/OSM GeoParquet, or City of Minneapolis planimetric buildings.
2. Reproject footprints to EPSG:6344 (UTM 15N).
3. Pull the 2022 QL1 points per footprint, either with PDAL `readers.ept` (bounds, reproject 3857 → 6344) or by downloading the LAZ tiles.
4. Because there is no building class, relabel non-ground points (class 1) as "building", or run `filters.hag_nn` plus a footprint clip. Drop noise classes 7/18.
5. Run `roofer` → CityJSONSeq → `cjseq collect` → CityJSON.
6. Convert to OBJ (for example with cjio or a small script) for the OpenGL app.

**Effort estimates**
- LOD1 "true heights": a few days (PDAL + Python zonal stats, or 3dfier).
- roofer LOD2 for the whole bbox: about 1–3 weeks including debugging. The binaries remove the C++/CGAL build burden.

**Which detail level matches the print scale**
- At 1:20,000, 1 mm on the model is 20 m on the ground, so roof shape is sub-millimetre and LOD1 with lidar heights suffices.
- At 1:500 (1 mm = 0.5 m), LOD2.2 roof planes from roofer are meaningful.

**Licensing and alternatives**
- roofer, 3dfier and City3D are GPLv3. Using them as separate CLI tools does not impose GPL on the team's C++ app. Linking roofer's C++ library into the app would.
- City3D/PolyFit need Gurobi or another solver and are slower; they suit a few showcase buildings, not about 54k.
- ArcGIS Pro Extract LOD2 is a reasonable fallback if roofer stalls, since it is free to UMN students. The output must then be exported from multipatch, and Esri license terms on outputs were not checked.

### Gaps
- roofer's required point-classification parameters and footprint CRS requirements were not visible on the fetched docs page. Its exact handling of unclassified building points needs testing.
- PDAL's license text was not verified; GitHub reports NOASSERTION.
- No benchmark of roofer run time for about 54k buildings at 30–64 pts/m² was found.
- Whether UMN's Esri license includes 3D Analyst was not confirmed.

---

## 5. Photorealistic / commercial 3D sources (Google, Cesium ion, Esri, Apple/Bing): can they be downloaded, stored, or fabricated?

### Takeaway
**No.** Google Photorealistic 3D Tiles and Cesium ion Asset Depot content (including Cesium OSM Buildings) cannot legally be cached, stored offline, or used to derive geometry for fabrication under their standard terms:

- Google's Map Tiles API policy explicitly forbids 3D objects "extracted, traced, or otherwise derived" from Photorealistic 3D Tiles, and all non-visualization or offline use.
- Cesium forbids copying or storing "Cesium Data Output" except for Clips.

Bing Maps for Enterprise free accounts ended 2025-06-30. No open path to Apple's 3D data was found. Esri-hosted scenes found for Minneapolis carry no license information, so they are not usable for fabrication.

### Cited Findings

**Google Map Tiles API policies** — [Map Tiles API Policies](https://developers.google.com/maps/documentation/tile/policies)
- "you must not pre-fetch, index, store, or cache any Content except under the limited conditions stated in the terms"
- "your client must respect the `max-age` value" (Cache-Control)
- "You may not use Map Tiles API for any non-visualization use cases, such as:" "Image analysis", "Machine interpretation", "Object detection or identification", "Geodata extraction or resale", and "Offline uses, including for any of the above"
- You may overlay your own 3D objects only if "the 3D objects aren't extracted, traced, or otherwise derived by hand or machine from Photorealistic 3D Tiles"
- Attribution: "You must include clear Google Maps attribution … Attribution should take the form of the Google Maps logo"
- The page does not mention 3D printing or physical models.

**Google Maps Platform Terms of Service §3.2.3** (secondary sources only; the primary page was truncated in my fetch)
- §3.2.3 covers restrictions including No Scraping, No Caching, and "No Creating Content From Google Maps Content" (tracing, digitizing, or building other datasets) — [Cesium "terms for Google" appendix](https://cesium.com/legal/terms-for-google/); [conductatlas summary](https://conductatlas.com/platform/google-maps/google-maps-platform-terms-of-service); [Google developer forum thread](https://discuss.google.dev/t/data-visualisations-with-routes-api-data/279145)
- A Cesium forum thread reports Google 3D Tiles change over time without versioning, and that caching is disallowed (user reports) — [Cesium community](https://community.cesium.com/t/google-photorealistic-3d-tiles-changed-over-time-is-there-any-way-to-lock-or-preserve-previous-data/44682)

**Cesium ion Terms of Service** (Major update Aug 20, 2025; minor Aug 27, 2025) — [Cesium Terms of Service](https://cesium.com/legal/terms-of-service/)
- §2.2.2 Offline Use: "You may not copy, store, or redistribute any portion of Cesium Data Output", except Clips under §2.3.
- The licence is "personal, non-exclusive, non-transferable, worldwide, non-sublicensable".
- Third-party content (Google Photorealistic 3D Tiles) is governed by Appendix B.
- Cesium staff on the forums say saving Asset Depot data (Cesium World Terrain, Cesium OSM Buildings, photogrammetry) for offline use is against the ToS. Separate paid offline licences exist for Cesium World Terrain, Sentinel-2 and Cesium OSM Buildings. Users may download only data they uploaded themselves — [Cesium forum: offline](https://community.cesium.com/t/does-cesium-for-unreal-work-offline/17271); [Cesium forum: Unity offline](https://community.cesium.com/t/offline-data-for-cesium-unity/25505); [Cesium forum: export to Blender](https://community.cesium.com/t/how-to-export-some-tiles-to-blender/27744)

**Bing Maps**
- "Bing Maps for Enterprise will be retired on June 30, 2028". Free (Basic) accounts could use services only "until June 30th, 2025". No new Enterprise customers have been accepted since June 30, 2024 — [Microsoft Maps FAQ / discontinued services](https://microsoft.com/maps/faq.aspx) (via search summary)

**Esri**
- The Minneapolis LOD2 / NGA web scenes found on ArcGIS Online have empty license fields, except the trees layer ("US Government Open Data, downloaded through USGS") — [LOD2 web scene item](https://www.arcgis.com/home/item.html?id=bc04d93e03b94b66b0c15d109d15bb66); [NGA trees item](https://www.arcgis.com/home/item.html?id=4d6873fba35846a693569343e699598a)
- The openly licensed Esri-channel data is the Community Maps building footprints (CC BY 4.0, Section 3).

### Inferences
- **Any fabricated model derived from Google 3D Tiles or Cesium ion streamed assets would violate the terms.** Screenshots for visual reference only are a different question, not covered here.
- **The legally clean route for fabrication is entirely USGS/NGA public-domain lidar plus public-domain or ODbL footprints**, reconstructed by the team.
- **Cesium OSM Buildings adds nothing geometric beyond OSM tags** with a 3 m/level estimate (Section 3), so even a licensed offline copy would not improve heights.
- **For Esri content, use the underlying open sources** (NGA on USGS; 2022 3DEP) instead of the Esri-hosted derived scenes.

### Gaps
- Primary text of Google Maps Platform ToS §3.2.3 was not retrieved; the fetch was truncated.
- Cesium ToS Appendix A (Cesium Global 3D Content) and Appendix B (Google) clauses were not quoted directly.
- No Apple Maps 3D / MapKit terms were found. Apple offers no known downloadable 3D city mesh, but this is unverified.
- Esri ArcGIS Online / Living Atlas terms on exporting scene-layer geometry were not checked.

---

## 6. Contributing back: improving OSM building heights with lidar-derived values

### Takeaway
Uploading lidar-derived heights to OSM for thousands of buildings counts as an import or automated edit. It requires:

- an ODbL-compatible source,
- local community buy-in and a Community Forum review (14 days after concerns are addressed),
- a wiki import plan, and
- a dedicated `_Import` account.

Precedents exist. TomTom's 2025–26 building-height imports (Netherlands 3D BAG, Berlin) set the pattern: fill only missing `height=*`, never overwrite, and skip low-quality values. USGS lidar is public domain, so licensing is not the obstacle; process is.

### Cited Findings

**OSM Import Guidelines** — [OSM wiki Import/Guidelines](https://wiki.openstreetmap.org/wiki/Import/Guidelines)
- "Your data must be compatible with the ODbL"; you "must obtain proper permissions and licenses to use the data in OSM from the data owner"; "do not import data of uncertain origin".
- "You **must not** import the data without local buy-in". Post a review to the Community Forum with `import` tags and wait 14 days after concerns are addressed.
- Write an import plan on the wiki: conflation, tag mapping, changeset sizes, revert plan, QA.
- Use a dedicated account named "(YourUsername)_Import", linked to the main account, with a different email.
- "Not following these guidelines puts your account at risk of being blocked"; the Data Working Group polices imports.
- The Automated Edits code of conduct also applies (linked from the guidelines; text not fetched).

**TomTom "Global – Building Height Imports"** (organised editing)
- Sub-projects are documented "in compliance with the OSMF Code of Conduct, Automated Edits Code of Conduct, and Import Guidelines". They include the Netherlands 3D BAG import (CC BY 4.0) and pending Japan PLATEAU and France IGN BD TOPO — [TomTom building height imports](https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities/TomTom/Global_-_Building_Height_Imports)
- The Netherlands import is additive: it fills only missing heights, skips any building that already has `height=*`, and skips those flagged unreliable by the source's quality flag — [NL 3D BAG height import](https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities/TomTom/Global_-_Building_Height_Imports/Netherlands_-_3D_BAG_Building_Heights_Import)
- Berlin ran a 20-building pilot under a bot account with an open community review window, offering to revert or stop — [Berlin Umweltatlas import](https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities/TomTom/Global_-_Building_Height_Imports/Germany_-_Berlin_Umweltatlas_Building_Heights_Import)

**Older community discussion**
- A 2016 thread distinguished manually verified, documented lidar-derived heights from a fully automated mechanical import — [OSM imports list, Bend OR, 2016](https://lists.openstreetmap.org/pipermail/imports/2016-October/004611.html)
- The San Francisco height import discussion settled on the `height` tag so renderers pick it up — [Talk:San Francisco Building Height Import](https://wiki.openstreetmap.org/wiki/Talk:San_Francisco_Building_Height_Import)

**Why this matters downstream**
- Overture gives OSM "the highest conflation priority" — [Overture buildings guide](https://docs.overturemaps.org/guides/buildings)
- Cesium OSM Buildings and OSM Buildings read OSM `height`/`building:levels` directly (Section 3).

### Inferences
- **A student project could realistically do a small, manual, verified contribution.** An example is adding `height=*` for campus buildings, checked against the 2022 lidar, via normal edits with `source:height=USGS 3DEP 2022 lidar`. That avoids import-scale process. Bulk upload of tens of thousands of heights would need the full import process and likely a semester of community engagement.
- **Mirror the TomTom rules in any bulk effort:** additive only, a quality threshold, and pilot first.
- **Improved OSM heights would flow automatically into Overture** (OSM has top priority) and into OSM-based 3D renderers. That benefits the app's existing Overpass pipeline too.

### Gaps
- The text of the OSM Automated Edits code of conduct was not fetched.
- No existing Minneapolis/Minnesota building-height import proposal was found. The Twin Cities OSM community's stance is unknown.
- Whether derived values (heights computed by the team from public-domain lidar) need explicit DWG or community approval beyond the standard import process was not addressed on the guidelines page.
