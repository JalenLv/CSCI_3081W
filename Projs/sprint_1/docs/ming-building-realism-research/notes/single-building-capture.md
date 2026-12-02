# Zero-cost capture of individual UMN East Bank buildings as detailed, textured 3D models (as of Nov 2026)

Context for the report writer: the team's dev machine (checked locally with `lspci`/`free`/`nproc` on 2026-11-01) has an **AMD Radeon RX 6600-class GPU (Navi 23, RDNA2, 8 GB), ~15 GB RAM, 16 CPU threads, Debian Linux, and no NVIDIA/CUDA GPU**. Many "free" tools assume an NVIDIA CUDA GPU, so GPU support matters a lot below.

Scale sanity check (arithmetic, not sourced): at 1:200, 1 mm on the print = 0.2 m on the building; at 1:500, 0.5 m; at 1:1000, 1 m. A 0.4 mm FDM nozzle line is therefore about 8 cm (1:200) to 40 cm (1:1000) of real building. Centimeter-level capture accuracy is far finer than what can be printed. The real problems are **completeness (roofs, occluded courtyards), scale/georeferencing, and getting a watertight mesh**, not raw accuracy.

## 1. Photogrammetry with a phone or DSLR using free software: which tools, licenses, Linux and GPU needs

### Takeaway
On Linux with an AMD GPU, the realistic $0 stack is **COLMAP (BSD; 4.x adds global SfM, mesh texturing and decimation; 4.2 added ROCm/HIP dense stereo) + OpenMVS (AGPL; CPU-capable densify/mesh/refine/texture)**, or **OpenDroneMap/WebODM (AGPL, Docker, CPU by default)**. **RealityScan (ex-RealityCapture) is free for students** and gives the best results, but it is primarily Windows; it needs NVIDIA CUDA or (since 2.2, June 2026) an RDNA3/RDNA4 AMD card on Windows only, and the Linux build is CLI-only and NVIDIA-only. Meshroom still needs CUDA for full depth maps. Metashape is not free; it is cheap only through an institution's educational license. Phone apps (Polycam, Scaniverse, KIRI) are free to capture with, but their free tiers restrict exports to varying degrees.

### Cited Findings
**COLMAP**
- License: "The COLMAP library is licensed under the new BSD license" (dependencies licensed separately; building with them "may affect the resulting COLMAP license") — [COLMAP LICENSE](https://github.com/colmap/colmap/blob/main/LICENSE)
- Latest stable release is 4.2.1 (2026-09-29). 4.2.0 came out 2026-09-01, 4.1.0 on 2026-06-26, and 4.0.1 on 2026-03-15 — [COLMAP releases](https://github.com/colmap/colmap/releases)
- COLMAP 4.0 notes: "Integrated GLOMAP global SfM pipeline into COLMAP as a first-class alternative to the incremental/hierarchical mappers" (GLOMAP is now maintained in the COLMAP repo). Also "Added mesh simplification using Quadric Error Metric (QEM) decimation" and "Added mesh texture mapping for producing textured meshes from calibrated images", plus ALIKED/LightGlue features and EXIF auto-rotation — [COLMAP 4.0.0 release notes](https://github.com/colmap/colmap/releases/tag/4.0.0)
- COLMAP 4.2.0: "Added ROCm/HIP acceleration for `patch_match_stereo`, enabling dense reconstruction on supported AMD GPUs through the `HIP_ENABLED` build option. CUDA and HIP builds are mutually exclusive." — [COLMAP 4.2.0 release notes](https://github.com/colmap/colmap/releases/tag/4.2.0)
- Install docs: distribution packages "do not come with CUDA or HIP/ROCm support". CUDA (≥11.x) is a recommended, optional dependency. The HIP/ROCm backend "accelerates dense reconstruction (`patch_match_stereo`) and GPU SIFT feature extraction and matching". A Docker image with CUDA is provided, and VCPKG/conda builds are documented. The docs footer shows 4.3.0.dev0 (2026-10-30) — [COLMAP install docs](https://colmap.github.io/install.html)

**OpenMVS**
- License AGPL-3.0. Latest release v2.4.0 (2026-01-20), and the repo is active (pushed 2026-10-31) — [openMVS GitHub](https://github.com/cdcseacave/openMVS)
- Scope: takes camera poses + sparse cloud and outputs "a textured mesh" via dense reconstruction, "mesh reconstruction", "mesh refinement", and "mesh texturing". `MvsScalablePipeline.py` splits scenes that do not fit in memory into sub-scenes that are reconstructed and merged — [openMVS README](https://github.com/cdcseacave/openMVS)

**Meshroom / AliceVision**
- License MPL-2.0 (both Meshroom and AliceVision) — [Meshroom COPYING](https://github.com/alicevision/Meshroom/blob/develop/COPYING.md); [AliceVision COPYING](https://github.com/alicevision/AliceVision/blob/develop/COPYING.md)
- Latest stable is Meshroom 2025.1.0 (2025-08-18/19, AliceVision 3.3.0). "A NVIDIA CUDA-enabled GPU is recommended", and binaries are built with CUDA 12 for compute capability ≥5.0. Without a supported NVIDIA GPU, only "Draft Meshing" is available — [Meshroom 2025.1.0 release](https://github.com/alicevision/Meshroom/releases/tag/v2025.1.0)
- A June 2026 mailing-list post says SYCL (non-CUDA GPU) support was merged into AliceVision. The same poster reports there has been no stable Meshroom release since, and that their dev builds did not work. A ZLUDA attempt on depth-map estimation failed — [AliceVision Google Group](https://groups.google.com/g/alicevision/c/z-ICK-THNZI/m/afybV0QtAgAJ)

**OpenDroneMap / WebODM**
- ODM and WebODM are both AGPL-3.0, and both repos are active (ODM latest release v3.6.2, 2026-08-12) — [ODM GitHub](https://github.com/OpenDroneMap/ODM); [WebODM GitHub](https://github.com/OpenDroneMap/WebODM)
- Docker is "the easiest way to run ODM". GPU SIFT feature extraction is optional (`opendronemap/odm:gpu` image, `--gpus all`) at about 2x CPU speed and needs NVIDIA (GTX 9xx or newer). Without it, the CPU path is the default — [ODM README](https://github.com/opendronemap/odm)
- WebODM README (as mirrored in a fork) recommends 100 GB free disk and 16 GB RAM for a standalone install with NodeODM. A community user found 16 GB insufficient for some datasets (forum report, not official) — [WebODM fork README](https://github.com/matijazigic/WebODM); [ODM community forum](https://community.opendronemap.org/t/enable-gpu-in-native-windows-environment/18068)

**RealityScan (formerly RealityCapture), Epic Games. Licensing changed recently.**
- Current license: "Free to use" for students, educational institutions, and individuals/companies under $1M USD revenue (trailing 12 months), with all features included. Above $1M: "$1250 per seat per year" via the Epic Developer Portal; contact Epic for >25 seats — [RealityScan license page](https://www.realityscan.com/license)
- The download page says it is free for "students, educators, and individuals and companies with an annual gross revenue below $1 million USD", and educators/schools have no revenue limit — [RealityScan download](https://www.realityscan.com/download)
- History: RealityCapture moved to the free-under-$1M model starting April 2024 — [All3DP](https://all3dp.com/4/realitycapture-price-change-incoming-goes-free-starting-april/); [Capturing Reality pricing changes](https://capturingreality.com/pricing-changes). It was then rebranded as RealityScan 2.0 in 2025, which "includes a subscription requirement for individuals and businesses that make over $1 million" — [RealityScan 2.0 news](https://www.realityscan.com/news/realityscan-20-new-release-brings-powerful-new-features-to-a-rebranded-realitycapture)
- Platform/GPU: runs primarily on Windows. The Linux version is recommended only for CLI workflows and needs an NVIDIA GPU (download page lists Ubuntu 24.04/Fedora 39, ≥16 GB RAM, NVIDIA ≥8 GB VRAM). Windows minimum is NVIDIA with CUDA 3.5 and 1 GB VRAM; recommended is CUDA compute capability 6.1+ and 16 GB RAM — [Epic hardware requirements](https://dev.epicgames.com/documentation/realityscan/hardware-and-software-requirements); [RealityScan for Linux](https://dev.epicgames.com/documentation/en-us/realityscan/realityscan-for-linux)
- WSL2/VirtualBox/VMware typically do not expose full NVIDIA compute/CUDA to guests — [RealityScan Linux known issues](https://dev.epicgames.com/documentation/ja-jp/realityscan/known-issues-and-limitations-linux)
- RealityScan 2.2 (released 2026-06-25) added AMD GPU acceleration for **RDNA 3 and RDNA 4** (Radeon RX 7000/9000, Pro W7000, AI Pro 9000, Ryzen AI Max "Strix Halo"). "AMD GPUs are currently only supported on Windows systems"; Linux is "coming later". It also added Pano2Views for 360° footage. RDNA 2 (RX 6000) is not named — [CG Channel](https://www.cgchannel.com/2026/06/epic-games-releases-realityscan-2-2-with-amd-gpu-support/); [Digital Production](https://digitalproduction.com/2026/06/26/realityscan-2-2-widens-gpu-support/)
- Third-party guides say that without CUDA you can align photos but cannot mesh or texture (written before 2.2) — [flypix guide](https://flypix.ai/reality-capture-requirements/)

**Agisoft Metashape (not free)**
- Educational licenses are limited to accredited institutions, "their students and employees", and "strictly prohibit any commercial use". They are feature-identical to commercial licenses. Floating licenses are Pro-only. A registration code converts the demo into the full version, but trial length and limits are not stated on that page — [Agisoft licensing options](https://www.agisoft.com/buy/licensing-options/)
- Prices: Agisoft's store lists an educational Standard→Professional upgrade at $490 — [Agisoft store](https://www.agisoft.com/buy/online-store/upgrade/educational-license/). Resellers list Standard educational at about $82 CAD — [Volatus](https://volatusdrones.ca/products/agisoft-metashape-standard-edition-node-locked-educational) — and Pro educational at about €619 — [drone-parts-center](https://drone-parts-center.com/en/buying-guide-agisoft-metashape-licenses/)

**Phone apps**
- Polycam Free: "GLTF exports only". OBJ, FBX, STL, point cloud and floorplan exports need Basic/Business/Enterprise. Images/video are watermarked on Free — [Polycam help: export file types](https://learn.poly.cam/hc/en-us/articles/27756102599572-What-File-Types-Can-Polycam-Export)
- Scaniverse (Niantic Spatial) app listing: exports meshes as OBJ, FBX, GLB, USDZ, LAS and splats as PLY/SPZ — [App Store](https://apps.apple.com/us/app/scaniverse-lidar-3d-scanner/id1541433223). A 2026 third-party comparison says free "Classic" mode keeps unlimited on-device splat generation and mesh export, while new paid Plus/Pro tiers ($20/$50/month) add cloud processing (not confirmed on an official pricing page) — [SkyeBrowse comparison](https://www.skyebrowse.com/news/posts/polycam-vs-scaniverse.md)
- KIRI Engine FAQ (undated): free Photo Scan accepts up to 150 photos, uses the same algorithm as Pro, and gives "unlimited free export" — [KIRI FAQ](https://www.kiriengine.app/faq/is-kiri-engine-free)

### Inferences
- **Best fit for this team's hardware (Linux + RX 6600, 15 GB RAM)**: COLMAP 4.x for SfM (CPU SIFT, or GLOMAP global mapper for speed), then OpenMVS on CPU for densify/mesh/texture. COLMAP's own patch-match dense stereo needs CUDA or HIP. The HIP build is new (Sept 2026), and RDNA2 consumer cards are not on AMD's official ROCm list; community workarounds such as `HSA_OVERRIDE_GFX_VERSION` are commonly used but were not verified here. Plan on CPU dense reconstruction via OpenMVS as the reliable path. WebODM in Docker is the easiest GUI option, though it is tuned for nadir drone imagery; ground-level facade sets usually work, but expect tuning.
- **RealityScan is the highest-quality $0 option**, but only if someone on the team (or a campus lab) has a Windows PC with an NVIDIA GPU or an RX 7000/9000 card. It will not mesh on the RX 6600 under Linux. Campus computer labs with NVIDIA GPUs (not verified) or a teammate's gaming laptop are the likely routes.
- Meshroom on this machine would be limited to Draft Meshing (lower quality). It is not recommended unless a CUDA machine is available.
- Metashape is $0 only if a UMN lab already holds a license. AISOS (see §5) trains on Agisoft PhotoScan, its predecessor, so a lab license probably exists there (inference).
- Phone apps: Polycam Free's GLTF-only export is still usable, since GLTF can be converted to OBJ/STL in Blender. Phone-app photo modes and server processing cap photo counts (e.g., KIRI 150). That is enough for one facade or a small building but tight for a whole 30 m building. Desktop COLMAP/OpenMVS has no cap.
- Rough time cost (not sourced, from typical practice): capture of one 20–40 m building from the ground is about 300–800 photos and 1–3 hours walking (including multiple distances and heights, overcast light preferred). CPU-only COLMAP+OpenMVS processing on a 16-thread/15 GB machine is likely several hours to overnight. Downscaling images (e.g., OpenMVS `--resolution-level 1`) keeps it within 15 GB RAM. Cleanup and georeferencing take another several hours.
- Failure modes to plan for (general photogrammetry knowledge, not from a single source): glass curtain walls and windows (reflection/transparency produce holes and noise), repetitive brick and window patterns (mismatches), moving people and trees, strong sun and shadow changes across a session, and the tops of setbacks and roofs not visible from the street.

### Gaps
- I did not verify the output-ownership/content-license terms for Polycam, Scaniverse, KIRI, or the RealityScan EULA (whether the user owns the models, and any rights granted to the vendor). The license page's EULA FAQ text was not retrievable.
- No official 2026 confirmation of Scaniverse paid tiers, KIRI current limits, or Polycam free-tier scan caps. Third-party sources conflict.
- No source tested COLMAP 4.2 HIP on an RX 6600 (gfx1032).
- Metashape trial length and restrictions were not found on the official page.

## 2. Phone LiDAR (iPhone/iPad Pro) range, ground-only capture limits, and filling roofs

### Takeaway
Apple LiDAR's effective range is about **5 m**. That is enough for the ground-floor facade, entrances and overhang soffits, but not for a 20–40 m building's upper floors or roof. Facade accuracy studies report errors from millimeters within range up to **about 4–5 cm RMS on building facades**. For full buildings, phone LiDAR is a supplement to photogrammetry, not a replacement. Roofs and rooftop penthouses mostly cannot be seen from the ground and must come from elsewhere (aerial data, a sanctioned drone flight, views from neighboring tall buildings, or manual modeling).

### Cited Findings
- A peer-reviewed study of iPad LiDAR for architectural objects notes the sensor's range is capped at 5 m, which "greatly limits the size of objects that can be recorded" and excludes most buildings — [PMC9657006 (Sensors, iPad LiDAR accuracy vs photogrammetry)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9657006/)
- An EGU 2026 abstract comparing iPhone LiDAR apps reports RMS errors from 1.34 cm (small heritage objects) to 4.6 cm (building facades). Modelar was the most accurate of the three apps tested — [EGU26-2752](https://meetingorganizer.copernicus.org/EGU26/EGU26-2752.html)
- Other studies collected in the same search: an iPhone 12 Pro Max facade scan checked with a total station gave mm-level accuracy within range; an iPhone 13 Pro BIM study found 27.27% of measurements at mm level and 72.73% at cm level; a large cliff gave about ±10 cm — [Geodetski vestnik (Yanchuk)](https://geodetski-vestnik.com/arhiv/70/1/47_Yanchuk.pdf); [UPM Anales de Edificación](https://polired.upm.es/index.php/anales_de_edificacion/article/download/5476/5844/20571); [TUHH thesis](https://tore.tuhh.de/bitstreams/d888f6e1-7923-4027-bd2f-518d76b24b2e/download) (the exact mapping of numbers to papers comes from search snippets; verify in the full texts)
- UMN Libraries recommend "apps like Polycam or 3D Scanner App on your phone for 3D scanning" — [UMN Libraries makerspaces guide](https://libguides.umn.edu/makerspaces/3dprint)

### Inferences
- Ground-only photogrammetry of a 20–40 m building works for facades if photos are taken from several distances, such as across Washington Ave or from plazas. Upward-looking shots foreshorten the upper floors, and **roofs, recessed penthouses, and the top surfaces of setbacks will be missing or noisy**.
- Practical, zero-cost ways to fill roofs (in priority order):
  1. Use a roof shape/height from aerial lidar or OSM `roof:*` tags and merge it with the photogrammetry walls. The datasets themselves are covered by other researchers.
  2. Model the penthouse and rooftop boxes manually in Blender from aerial imagery.
  3. Photograph roofs from upper floors or terraces of adjacent taller buildings or parking ramps, with permission.
  4. A drone flight through a sanctioned course or research program (see §4).
- iPhone LiDAR is useful for overhang undersides, entrance canopies, and arcade soffits within 5 m, where photogrammetry from far away is weak.

### Gaps
- No source gave a quantitative comparison of ground-only versus drone coverage for multi-story buildings.

## 3. Neural methods (NeRF / 3D Gaussian Splatting: nerfstudio, gsplat, 2DGS, SuGaR, PGSR): watertight, printable meshes?

### Takeaway
Gaussian-splat and NeRF methods can produce meshes, typically by rendering depth and fusing it with TSDF. 2DGS and PGSR give the best geometry among them. But they **need an NVIDIA CUDA GPU in practice**, the most mesh-oriented ones (2DGS, PGSR, SuGaR) carry **non-commercial research-only licenses**, and output meshes still need cropping, hole filling, and manifold repair. At 1:200–1:1000 they offer no fabrication advantage over COLMAP+OpenMVS. They are mainly useful if the team also wants a photoreal splat viewer.

### Cited Findings
- nerfstudio README: "You must have an NVIDIA video card with CUDA installed". It was tested with CUDA 11.7/11.8 and tiny-cuda-nn. License Apache-2.0; last repo push 2025-07-29 and latest release v1.1.5 (2024-11) — [nerfstudio GitHub](https://github.com/nerfstudio-project/nerfstudio)
- gsplat is Apache-2.0, latest release v1.5.3 (2025-07) — [gsplat GitHub](https://github.com/nerfstudio-project/gsplat). AMD documents a ROCm-enabled gsplat — [AMD ROCm-Simulation docs](https://rocm.docs.amd.com/projects/rocm-simulation/en/latest/index.html). A third-party report says that fork supports only MI300X/MI325X datacenter GPUs, and that a consumer build needed patching — [sleepingrobots blog](https://sleepingrobots.com/dreams/hy-world-2-strix-halo)
- OpenSplat (AGPL-3.0, based on splatfacto, reads nerfstudio/COLMAP data) can be built with `-DGPU_RUNTIME="HIP"`. AMD support is labeled "more testing needed" — [OpenSplat GitHub](https://github.com/pierotofy/opensplat)
- 2DGS: mesh extraction fuses rendered depth maps with TSDF. Bounded mode requires tuning `depth_trunc` ("No mesh / Broken mesh" otherwise). An unbounded mode (space contraction + adaptive TSDF truncation, added 2024-05) "does not require tuning the parameters but is less efficient". It needs a CUDA surfel rasterizer — [2DGS GitHub README](https://github.com/hbb1/2d-gaussian-splatting)
- The 2DGS paper reports DTU Chamfer distance 0.80 — [2DGS paper, arXiv 2403.17888](https://arxiv.org/pdf/2403.17888). Meshes from 2DGS, GOF and PGSR are extracted "in a post-processing step using TSDF fusion" — [2D Triangle Splatting, arXiv 2506.18575](https://arxiv.org/pdf/2506.18575). A PGSR package maintainer reports DTU Chamfer 0.47 after tuning (community figure) — [pgsr on PyPI](https://pypi.org/project/pgsr/)
- Licenses: 2DGS and SuGaR ship the Inria/MPII "Gaussian-Splatting License", which grants use "for research purposes ... free of charge" and "non-commercially" — [graphdeco-inria LICENSE](https://github.com/graphdeco-inria/gaussian-splatting/blob/main/LICENSE.md); [2DGS LICENSE](https://github.com/hbb1/2d-gaussian-splatting/blob/main/LICENSE.md); [SuGaR LICENSE](https://github.com/Anttwo/SuGaR/blob/main/LICENSE.md). PGSR permits use "for educational, research and non-profit purposes only" — [PGSR LICENSE](https://github.com/zju3dv/PGSR/blob/main/LICENSE.md). PGSR and SuGaR repos have not been pushed since Dec 2024 and Sep 2024 respectively — [PGSR GitHub](https://github.com/zju3dv/PGSR); [SuGaR GitHub](https://github.com/Anttwo/SuGaR)
- Scaniverse produces Gaussian splats on-device and exports PLY/SPZ — [App Store](https://apps.apple.com/us/app/scaniverse-lidar-3d-scanner/id1541433223). RealityScan 2.2 coverage shows splats appearing in mainstream tools — [radiancefields.com](https://radiancefields.com/realityscan-2.2-adds-360-and-amd-gpu-support)

### Inferences
- TSDF + marching cubes produces a closed surface only within the fused volume. For a building, that still includes ground, trees, neighboring buildings, and unobserved roofs as fill or gaps. So the "watertight" output still needs cropping to the footprint, capping, and manifold repair (same post-processing as §7).
- Effort: setting up CUDA training environments (2DGS/PGSR/SuGaR) is a multi-hour task even on NVIDIA hardware. On this team's RX 6600 it is likely infeasible except via OpenSplat-HIP (splats, not meshes) or borrowed NVIDIA compute. For a course project, splats are best treated as an optional "photoreal view" extra, not the fabrication path.
- Licensing: a student course project is non-commercial, so the Inria/PGSR licenses are likely acceptable for the work itself. Redistributing the code inside the team's app would not be. The models produced are the team's data, but check with the instructor if the app is ever published.

### Gaps
- No source reported watertightness rates or building-scale (Tanks & Temples) mesh quality for 2DGS/PGSR/SuGaR in a form comparable to MVS.
- No confirmation of nerfstudio splatfacto running on ROCm, or of any GS mesh method working on RDNA2.

## 4. Drones: FAA rules, airspace over UMN East Bank, UMN drone policy, and campus drone resources

### Takeaway
**Recreational flying (the free TRUST route) is banned by UMN policy on and over University property.** Student flights are allowed only for "mission-related" activity, meaning coursework in an enrolled class or for-credit research. A program plan must go to the UAS Safety Board ≥5 business days ahead (it usually responds within 3 business days). There is also a 3-hours-before/after ban around Huntington Bank Stadium events, and restrictions near the **on-campus hospital heliport (MY65)**. In FAA terms, the **MSP Class B surface-area boundary runs through the south side of East Bank**. FAA UAS Facility Map grids there show **400 ft LAANC ceilings** (LAANC enabled for Part 107 and §44809). The north part of campus (Northrop Mall/stadium) has no LAANC grid: it is Class G at the surface beneath a 2,300 ft MSL Class B shelf. A drone is feasible only if the instructor sponsors it as coursework and a certificated/registered pilot and drone are available. No UMN unit was found that lends drones to students.

### Cited Findings
**UMN policy ("Use of Unmanned Aircraft Systems (Drones)", effective Nov 2016)**
- Mission-related use (teaching, research, outreach) on or over University property requires a program plan to the UAS Safety Board (UASSB): "In all cases, the program plan must be submitted at least five business days prior to commencement". Forms: z.umn.edu/uas1 (mission-related) and z.umn.edu/uas2 (PR/commercial). Contact: Jeff Lessard, Director, Public Safety Emergency Communication Center, 612-624-1583 — [UMN Policy: Drones](https://policy.umn.edu/operations/drones)
- Students may fly for mission-related activity (coursework in an enrolled class or for-credit research). Student orgs affiliated with an academic program are reviewed case by case. Student orgs not affiliated with an academic program are prohibited. Use for "all other purposes, including recreation, is prohibited on University property" — [UMN Policy: Drones](https://policy.umn.edu/operations/drones)
- "All UAS, regardless of ownership, must be registered with the FAA and MN/DOT Office of Aeronautics". The University holds a blanket FAA COA. The more restrictive of UMN policy and FAA rules governs — [UMN Policy: Drones](https://policy.umn.edu/operations/drones)
- Appendix A restricts operations near airports, helipads, and major stadiums. Outdoor UAS use is prohibited "three hours before, during, and three hours after main bowl events" at Huntington Bank Stadium (stricter than FAA). The policy contains no data/privacy provisions — [UMN Policy: Drones](https://policy.umn.edu/operations/drones)
- FAQ: the UASSB "usually responds ... within three business days or less". One plan covers all flights in its date range and area. It does not enforce FAA rules, and the operator is responsible for legal compliance. Indoor enclosed-classroom flights need no plan — [UMN Drones FAQ](https://policy.umn.edu/operations/drones-faq)

**FAA airspace at the East Bank (queried live from the FAA's ArcGIS services on 2026-11-01)**
- FAA UAS Facility Map: 30-arc-second grid cells centered at lat 44.97084 (spanning about 44.9667–44.9750), at lon -93.2375 and -93.2292 (covering the Washington Ave SE / Church St SE area), show `CEILING 400 ft`, `AIRSPACE_1 = B`, airport MSP, `APT1_Enabled = 107-AA,107-FC,44809-AA`, `MAP_EFF 10/29/2026`. Points farther north (e.g., 44.9765,-93.2353 near Northrop, and 44.9765,-93.2245 near the stadium) return **no grid** — [FAA UAS Facility Map Data (ArcGIS FeatureServer)](https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_UAS_FacilityMap_Data/FeatureServer/0)
- FAA Class Airspace layer: the "MINNEAPOLIS CLASS B" surface (SFC) polygon's northern edge across campus is at about lat 44.9703 (lon -93.245), 44.9719 (-93.236), 44.9724 (-93.232), 44.9729 (-93.228), 44.9733 (-93.224) and 44.9737 (-93.220). These values were computed by this researcher from the polygon vertices. All campus points also sit under Class B shelves with floors of 2,300/3,000/4,000 ft MSL and Class E5 from 700 ft AGL — [FAA Class_Airspace (ArcGIS FeatureServer)](https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/Class_Airspace/FeatureServer/0)
- FAA airport layer lists two private-use heliports within 2.5 km of Church St/Washington Ave: **MY65 "University of Mn Hospitals & Clinics"** at 44°58'16.34"N 93°13'51.28"W (≈44.9712, -93.2309), elevation 951 ft, and **9MN4 "Fairview Riverside Medical Center"** (West Bank) at 44°58'01.4"N 93°14'14.8"W — [FAA US_Airport (ArcGIS FeatureServer)](https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/US_Airport/FeatureServer/0)
- LAANC allows near-real-time authorizations in some, but not all, controlled airspace, and urban grids can have low ceilings. Check B4UFLY or an approved LAANC app before flying — [Pilot Institute](https://pilotinstitute.com/faa-airspace-authorization/); [Rotate Pilot (Minnesota)](https://rotatepilot.com/drone/where-to-fly/minnesota); [FAA JO 7210.3 Ch.12 §9 LAANC](https://www.faa.gov/air_traffic/publications/atpubs/foa_html/chap12_section_9.html)
- Stadium TFR: UAS are prohibited within 3 NM of qualifying stadiums during events — [FAA Stadiums and Sporting Events](https://www.faa.gov/uas/recreational_fliers/where_can_i_fly/airspace_restrictions/sports_stadiums). Blanket NOTAM FDC 4/3621 covers stadiums with ≥30,000 seats, up to 3,000 ft AGL, from 1 hour before to 1 hour after events, and UAS are "aircraft" subject to it — [FAA Sports TFR UAS handout](https://www.faa.gov/sites/faa.gov/files/uas/resources/policy_library/Sports_TFR-UAS_Handout.pdf); [FAASafety NOTAM 4/3621 PDF](https://www.faasafety.gov/files/notices/2014/Oct/NEW_Sporting_Event_4-3621.pdf); [AutoPylot](https://www.autopylot.io/airspace/stadium-tfrs-drone/). A forum post claims FDC 7/4319 replaced 4/3621 (unverified) — [MavicPilots](https://mavicpilots.com/threads/tfrs-at-sports-stadiums.94855/)

**UMN drone resources**
- U-Spatial (Research Computing, OVPR; directed by Len Kne) offers spatial data, training, and consulting, including statewide lidar/DEM access. No student-facing drone or capture service was found. UMN's NRRI flew a WingtraOne Gen2 for a 2024 habitat dataset with U-Spatial as a collaborator — [CLA MGIS story](https://cla.umn.edu/mgis/news-events/story/worlds-first-spatial-university-university-minnesota-advancing-spatial-sciences-and-workforce); [MIT GeoData record](https://geodata.libraries.mit.edu/record/gisogm:edu.wisc:370b4dfa72f7)

### Inferences
- **Buildings near Washington Ave & Church St SE sit right at the Class B surface-area edge.** The computed boundary is about 44.9724–44.9729 lat at these longitudes, and the LAANC grid cell extends to 44.975, so most apps will show them as needing LAANC up to 400 ft. Buildings south of Washington Ave (the hospital complex) are inside the surface area. The **MY65 rooftop heliport** is only a few hundred meters south of Washington Ave at Church/Harvard St, so UMN Appendix A helipad restrictions and air-ambulance traffic make this one of the worst spots on campus for a drone. Choose a target building north of Washington Ave (e.g., on or near Northrop Mall) if a drone flight is pursued.
- Under the FAA, a Part 107 Remote Pilot Certificate requires a paid knowledge test, which is not $0. The team's legal paths:
  1. A faculty member or lab with a Part 107 pilot, a registered drone, and an approved UASSB program plan flies for the course.
  2. A team member who already holds Part 107 flies under a course-sponsored program plan.
  Recreational TRUST flights over campus are banned by UMN policy regardless of FAA rules.
- The whole East Bank lies within 3 NM of Huntington Bank Stadium, so game days are out under both FAA and UMN rules.
- Time cost: about 1 week of lead time (5 business days plus review), plus LAANC (near-instant if within the grid ceiling), plus a 20–40 minute orbit/facade flight per building.

### Gaps
- I could not fetch the FAA's "Educational Users" page (HTTP 403). So I could not verify whether students flying for coursework may use the §44809 recreational exception (2018 FAA Reauthorization §350) or must use Part 107. Moot on campus because UMN bans recreational use, but relevant to the definition.
- No UMN source found on drone lending to students (Aerospace UAV lab, CSE, or U-Spatial). The UMN Libraries equipment list does not include drones (see §5).
- Part 107 test fee and MnDOT aircraft registration fees were not verified in this session.
- I did not obtain the text of UMN policy Appendix A (exact standoff distances from helipads).

## 5. Free equipment and expertise at UMN (scanners, terrestrial lidar, cameras, photogrammetry help)

### Takeaway
UMN has no free building-scale scanner or terrestrial lidar available to students that I could confirm. What is free: **DSLR cameras and tripods from the Libraries** (next-day loans, Walter Library), **object-scale 3D scanners** at Anderson Labs (CSE) and **AISOS** (CLA: photogrammetry turntable, structured light, RTI, GigaMacro), and **expert photogrammetry advice at AISOS**. Terrestrial lidar for buildings would have to come from a research group in Civil/Geo Engineering or Earth Sciences, which was not found or verified.

### Cited Findings
- UMN Libraries makerspaces (Walter Library "Breakerspace" in the Toaster, and the Health Sciences Library makerspace) list 3D printers only, no scanners. For scanning, the guide recommends phone apps (Polycam, 3D Scanner App) or contacting campus labs with photogrammetry equipment, naming **AISOS** and **Anderson Innovation Labs** — [UMN Libraries 3D printing & scanning guide](https://libguides.umn.edu/makerspaces/3dprint); [Makerspaces home](https://libguides.umn.edu/makerspaces/home)
- UMN Libraries loan cameras, tripods and camcorders, including a "Canon Rebel DSLR camera", to UMN students/staff/faculty. "Most items are due the following day by closing", first-come first-served, at Walter Library and St. Paul Campus Library. No 360 cameras, drones, scanners or LiDAR iPads are listed — [Libraries "Beyond books" guide](https://libguides.umn.edu/c.php?g=1288900); [Loanable equipment](https://www.lib.umn.edu/services/media-equipment/loanable-equipment)
- AISOS is a facility for "macro- and meso-scale imaging of objects in two and three dimensions", a joint project of Anthropology, other departments, and LATIS (CLA). Its training modules cover a GigaMacro, photogrammetry turntable, RTI domes, DAVID5 structured-light scanning, and an Agisoft PhotoScan tutorial — [AISOS](https://aisos.umn.edu/); [AISOS training](https://aisos.umn.edu/training). A 2018 conference abstract describes AISOS as open to anyone at the institution, undergraduates through faculty — [Macalester LibTech 2018 session](https://digitalcommons.macalester.edu/libtech_conf/2018/sessions/17)
- Anderson Student Innovation Labs (CSE): the Build Lab / Student Shop (Civil Engineering Bldg, 3rd floor) has 3D printers and "a 3D scanner for digitizing objects". The Design Lab (ME 2-134) has printers and laser cutters — [Anderson Labs makerspaces](https://cse.umn.edu/andersonlabs/makerspaces); [Student Shop](https://cse.umn.edu/cege/clifford-i-and-nancy-c-anderson-student-innovation-labs-student-shop)
- A Northrop/Libraries event "Get Your Own 3D Scan from the University of Minnesota Libraries" was a 2014 one-off, not a current service — [Northrop event page](https://www.northrop.umn.edu/events/get-your-own-3d-scan-university-minnesota-libraries)
- MSI (Minnesota Supercomputing Institute) lists GPU partitions for AI work. Whether undergraduates in a course can get MSI GPU time was not confirmed — [MSI AI resources](https://msi.umn.edu/our-resources/ai-resources-msi)

### Inferences
- Object-scale scanners (Anderson, AISOS) are useful for scanning a **printed or physical miniature**, or architectural details, not a whole building. AISOS staff are the best free on-campus photogrammetry consultants, and they likely have Agisoft software.
- A borrowed DSLR (fixed focal length, manual exposure, RAW) typically gives sharper, more consistent photogrammetry input than a phone. The next-day loan period means one capture session per checkout.
- If the course instructor holds an MSI allocation, NVIDIA GPU nodes there would unlock COLMAP CUDA dense stereo, nerfstudio, and 2DGS/PGSR (inference; verify with MSI).

### Gaps
- No public listing found of terrestrial laser scanners (e.g., Leica/FARO) in CEGE, Earth & Environmental Sciences, or U-Spatial that lend to undergraduates.
- No confirmation of current AISOS hours, eligibility for non-CLA students, or whether it does building-scale consults.
- MSI class-account policy for undergraduate courses was not found.

## 6. Existing UMN data that might avoid capture (drawings, BIM, campus 3D models, HABS/HAER)

### Takeaway
No public UMN BIM or campus 3D model and no public Facilities Management drawing-request process were found. **Historical blueprints for some East Bank buildings are digitized in UMedia** (University Archives "Campus Maps and Blueprints", e.g., Walter Library, Wulling Hall, Field House). The **Northwest Architectural Archives** holds architects' drawings. **No HABS/HAER records for East Bank academic buildings were found**; UMN-sponsored HABS work covers other Minneapolis/St. Paul sites. Drawings can supply exact heights, setbacks and penthouse dimensions to correct or complete a photogrammetry mesh, especially the roof.

### Cited Findings
- UMedia "Campus Maps and Blueprints" (University Archives) includes Minneapolis items such as Walter Library, Wulling Hall and the Field House — [UMedia item example](https://lib-umedia-prd-app-01.oit.umn.edu/item/p16022coll244:686.json); [another item](https://lib-umedia-prd-app-01.oit.umn.edu/item/p16022coll244:700.json). The University Archives Photograph Collection also catalogs some architectural drawings (e.g., Smith Hall, Kolthoff Hall) — [UMedia record](https://lib-umedia-prd-app-01.oit.umn.edu/item/p16022coll175:21465.json)
- The Northwest Architectural Archives (UMN Libraries) collects drawings, photographs and job files of Minnesota architects and engineers — [MNopedia](https://mnopedia.org/node/6558); [Minnesota Digital Library](https://mndigital.org/node/316)
- A School of Physics & Astronomy handbook page lists construction drawings for the Physics & Nanotechnology (PAN) building as of 2012. It is a departmental page last modified in 2016, which shows that drawings exist internally — [Physics handbook: building drawings](https://zzz.physics.umn.edu/handbook/building_drawings)
- Other universities restrict building drawings to affiliates or require ticketed requests (e.g., Colorado State, Oregon, UIC), which suggests UMN may also restrict them — [Colorado State FM](https://www.fm.colostate.edu/floorplans/); [UO request records](https://cpfm.uoregon.edu/request-drawings-and-specifications); [UIC FIM](https://pspm.uic.edu/fim/fimrequests)
- HABS records sponsored by the UMN School of Architecture exist for non-campus sites, e.g., the Minnesota Veterans Home (Minneapolis) and Jackson Street Shops (St. Paul) — [LOC mn0121](https://www.loc.gov/item/mn0121); [LOC mn0167](https://www.loc.gov/item/mn0167); [LOC mn0288](https://www.loc.gov/resource/hhh.mn0288.sheet); [LOC mn0367](https://loc.gov/pictures/item/mn0367/). The HABS/HAER/HALS collection consists mainly of measured drawings, large-format photos, and data pages — [NPS Heritage Documentation](https://www.nps.gov/subjects/heritagedocumentation/unique-items.htm)

### Inferences
- For a well-documented older building (e.g., Walter Library or another Northrop Mall building with digitized blueprints), a "drawings + photos" approach may beat pure capture. Model the massing and setbacks from blueprint elevations and sections in Blender, georeference to the OSM footprint, then texture-project facade photos. This yields clean, watertight geometry with accurate rooftop features, at the cost of manual modeling time (likely 1–3 days per building).
- Facilities Management (University Services) is the likely holder of current CAD/BIM. A request through the course instructor is more likely to succeed than a student cold-request.

### Gaps
- No UMN University Services / Facilities Management drawing-request page or BIM availability was found. Policy unknown.
- No public UMN campus 3D model (SketchUp/CityGML/BIM) was found.
- The LOC HABS search could not be queried directly (loc.gov blocked automated requests with 403/non-JSON responses). A manual search at loc.gov/pictures (collection "hh") for each target building is still needed. The rights status of HABS drawings (generally treated as U.S. government works) was not verified in this session.
- UMedia rights statements and resolution for blueprint scans were not checked.

## 7. Post-processing for fabrication: scaling, georeferencing, decimation, hole filling, watertightness, achievable accuracy

### Takeaway
A free toolchain covers everything:
- **Alignment and georeferencing:** CloudCompare point-pair alignment with scale estimation (≥3 pairs) to known coordinates (OSM footprint corners plus DEM ground elevation, or surveyed GCPs), then ICP.
- **Cleanup:** MeshLab/PyMeshLab (GPL-3) for decimation, hole closing, and Poisson re-meshing.
- **Watertightness checks:** Blender's 3D-Print Toolbox (Blender 4.2+; "Make Manifold", scale-to-bounds, hollow, STL/PLY/OBJ export) or the Manifold library (Apache-2.0) for guaranteed-manifold booleans.
- **Simplification and texturing:** COLMAP 4.x itself now does QEM decimation and texturing.

Expected absolute accuracy after OSM/DEM-based alignment is limited by the reference data (likely decimeters to about 1 m). That is still below one printed millimeter at 1:500–1:1000.

### Cited Findings
- CloudCompare "Align (point pairs picking)" registers two entities from matched point pairs and works on meshes since v2.6. It can optionally estimate scale (uncheck "fixed scale"), which makes the matrix affine. It needs at least 3 pairs. It is often better than ICP when the clouds differ greatly, while ICP is the automatic fine-registration step — [CloudCompare wiki: Align](https://www.cloudcompare.org/doc/wiki/index.php/Align). CloudCompare is GPL — [CloudCompare GitHub](https://github.com/CloudCompare/CloudCompare)
- Blender 3D-Print Toolbox extension computes volume and area, detects bad geometry and fixes it "with Make Manifold", offers Hollow (uniform wall thickness), rotate-face-to-bed, and scale to bounds/volume, and exports STL/PLY/OBJ. It needs "Blender 4.2 LTS and newer" and is GPL-3.0-or-later — [Blender Extensions: 3D Print Toolbox](https://extensions.blender.org/add-ons/print3d-toolbox/)
- MeshLab and PyMeshLab are GPL-3.0 and actively maintained (MeshLab pushed 2026-08, PyMeshLab 2026-02) — [MeshLab GitHub](https://github.com/cnr-isti-vclab/meshlab); [PyMeshLab GitHub](https://github.com/cnr-isti-vclab/PyMeshLab)
- Manifold (geometry library for guaranteed-manifold mesh booleans) is Apache-2.0 and actively developed (pushed 2026-11-01) — [Manifold GitHub](https://github.com/elalish/manifold)
- COLMAP 4.0 added QEM decimation and mesh texture mapping — [COLMAP 4.0.0 release notes](https://github.com/colmap/colmap/releases/tag/4.0.0). OpenMVS provides mesh refinement and texturing, and splits large scenes to fit in RAM — [openMVS README](https://github.com/cdcseacave/openMVS)
- Accuracy references:
  - A smartphone photogrammetry model of the Ljubljana Castle patio with 14 GCPs differed by about 2 cm from a TLS cloud (vendor case study) — [3Dsurvey](https://3dsurvey.si/?p=4636)
  - Handheld-DSLR photogrammetry of damaged buildings was less accurate than laser scanning but "accepted as accurate enough" for official compensation calculations — [ISPRS Archives XLII-3-W4 (2018)](https://isprs-archives.copernicus.org/articles/XLII-3-W4/527/2018/)
  - Smartphone vs. Leica C10 TLS comparisons of facades and heritage buildings also exist (numeric results not extracted) — [ISPRS XLI-B5 (2016)](https://isprs-archives.copernicus.org/articles/XLI-B5/581/2016/isprs-archives-XLI-B5-581-2016.pdf); [ISPRS XLII-2-W17 (2019)](https://isprs-archives.copernicus.org/articles/XLII-2-W17/287/2019/isprs-archives-XLII-2-W17-287-2019.pdf); [ISPRS XLVIII-M-2 (2023)](https://isprs-archives.copernicus.org/articles/XLVIII-M-2-2023/1119/2023/isprs-archives-XLVIII-M-2-2023-1119-2023.pdf)
  - iPhone LiDAR on facades: about 4.6 cm RMS — [EGU26-2752](https://meetingorganizer.copernicus.org/EGU26/EGU26-2752.html)

### Inferences
- Suggested free pipeline:
  1. Capture.
  2. COLMAP SfM, then OpenMVS dense, mesh, refine and texture (or WebODM).
  3. Pick at least 4 building corners in CloudCompare and pair them with OSM footprint corners projected to the app's local ENU/UTM frame. Use a Z from the USGS DEM at the base of each corner, solve a similarity transform (scale on), then optionally ICP against an extruded LOD1 block.
  4. Crop to the footprint, delete ground and vegetation, and cap the base.
  5. Decimate (MeshLab quadric edge collapse / COLMAP QEM) to a polygon budget the app can render.
  6. Run Screened Poisson or close holes, then Blender 3D-Print Toolbox "Make Manifold". Or rebuild the volume as a union of boxes plus the photogrammetry facade via Manifold booleans.
  7. Check minimum wall/feature thickness at the target scale, since thin cornices and railings vanish at 1:500.
- Scale without GCPs: a single tape-measured facade length or OSM footprint edge gives scale to about 1%. Georeferencing accuracy depends on OSM footprint accuracy (often traced from imagery, likely sub-meter but unverified) and DEM resolution.
- Textures (facade JPEGs) serve the in-app display. For fabrication, color is dropped unless the printer is full-color. File formats and slicers are out of scope here.
- For laser cutting, the useful products are orthographic facade elevations and footprint outlines. These can be rendered straight from the georeferenced textured mesh in Blender (orthographic camera).

### Gaps
- No source quantified OSM building-footprint positional accuracy for UMN or Minneapolis (relevant to georeferencing). This may be covered by other researchers.
- I did not verify OpenDroneMap's GCP-file workflow or COLMAP's geo-registration (`model_aligner`) in docs during this session, though both are standard features.

## 8. Privacy and ethics: photographing people on campus and publishing models

### Takeaway
UMN's drone policy has no data/privacy provisions, and no UMN-specific photography rule for public outdoor spaces was found. The practical safeguards:
- Capture at low-traffic times.
- Avoid shooting into windows.
- **Blur faces and license plates in the source images before reconstruction**, because photogrammetry textures bake people into the model.

Free, permissively licensed tools exist for this: **EgoBlur** (Meta, Apache-2.0, faces and plates) and **deface** (MIT, faces).

### Cited Findings
- UMN drone policy "contains no data or privacy provisions" (per the policy page review) — [UMN Policy: Drones](https://policy.umn.edu/operations/drones)
- EgoBlur (Meta): open-source detection and blurring of faces and license plates in images and videos, Apache-2.0, `pip install egoblur` with CLIs for PNG/JPEG/MP4 — [EgoBlur GitHub](https://github.com/facebookresearch/EgoBlur); [PyPI egoblur](https://pypi.org/project/egoblur/)
- deface: a Python CLI that "automatically blurs human faces in pictures or videos" (blur/solid/mosaic modes), MIT license (repo last pushed 2024-10) — [deface GitHub](https://github.com/ORB-HD/deface); [LinuxTLDR guide](https://linuxtldr.com/deface-faces-in-pictures-and-videos/)

### Inferences
- Run blurring on the image set after SfM/MVS reconstruction but before texturing, or simply before the whole pipeline. Blurred faces rarely affect building feature matching, since people are transient and masked anyway. Also consider masking people out entirely (COLMAP and OpenMVS accept image masks) so they do not appear as ghost geometry.
- Avoid capturing into office and lab windows and residence-hall rooms. Prefer early weekend mornings in overcast weather, which also gives better, shadow-free textures.
- If drone flights are used, UMN's UASSB program plan is a natural place to state a privacy and blurring plan, even though the policy does not require it.
- If the model will be published (e.g., Sketchfab, GitHub), check for security-sensitive features. Hospitals and labs near Washington Ave may have concerns about rooftop equipment. Ask the instructor or University Services before publishing detailed models of hospital or research buildings.

### Gaps
- No source found on Minnesota law or UMN policy for still photography of people in outdoor campus spaces, or for publishing 3D models of University buildings (trademark/brand use of building likeness). This needs a check with UMN University Relations or the Office of the General Counsel if publication is planned.
- No evaluation found of EgoBlur or deface detection rates on small, distant faces typical of building photogrammetry sets.
