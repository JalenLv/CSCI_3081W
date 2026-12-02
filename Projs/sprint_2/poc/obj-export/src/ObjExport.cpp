#include "ObjExport.h"

#include <fstream>
#include <numeric>
#include <vector>

#include "Buildings.h"
#include "Config.h"
#include "Elevation.h"
#include "Graphics.h"
#include "Scene.h"

namespace {
// Scene coordinates are z up; OBJ readers such as Blender expect y up.
void writeVector(std::ostream& out, const char* tag, const float* v) {
    out << tag << ' ' << v[0] << ' ' << v[2] << ' ' << -v[1] << '\n';
}

// Writes indexed triangles. Each vertex is `stride` floats with the position
// first and the normal at `normalOffset`. `base` is the OBJ index (1-based)
// of the first vertex and advances past the written ones.
void writeMesh(std::ostream& out, size_t& base, const std::vector<float>& verts, size_t stride,
               size_t normalOffset, const std::vector<uint32_t>& indices) {
    const size_t count = verts.size() / stride;
    for (size_t i = 0; i < count; i++) writeVector(out, "v", &verts[i * stride]);
    for (size_t i = 0; i < count; i++) writeVector(out, "vn", &verts[i * stride + normalOffset]);
    for (size_t i = 0; i + 2 < indices.size(); i += 3) {
        out << 'f';
        for (size_t k = 0; k < 3; k++) {
            const size_t v = base + indices[i + k];
            out << ' ' << v << "//" << v;
        }
        out << '\n';
    }
    base += count;
}
}

bool exportStartSceneToObj(const std::string& path, std::string& error) {
    const int z = int(config::kStartZoom);
    const int n = 1 << z;
    const int cx = geo::tileIndex(geo::lonToMercX(config::kStartLon), n);
    const int cy = geo::tileIndex(geo::latToMercY(config::kStartLat), n);
    const int r = config::kExportTileRadius;
    const geo::MercBounds coverage = { double(cx - r) / n, double(cy - r) / n,
                                       double(cx + r + 1) / n, double(cy + r + 1) / n };

    SceneFrame frame;
    frame.build(coverage, z);
    ElevationGrid elevation;
    std::string note;
    if (!elevation.load(frame.latLon, note)) {
        error = "terrain: " + note;
        return false;
    }
    frame.elevation = &elevation;
    frame.useElevation = true;
    frame.exaggeration = 1.0f;  // building heights are not exaggerated

    BuildingData buildings;
    if (!buildings.load(frame.latLon, note)) {
        error = "buildings: " + note;
        return false;
    }

    std::ofstream out(path);
    if (!out) {
        error = "cannot open " + path;
        return false;
    }
    size_t base = 1;

    out << "o terrain\n";
    std::vector<float> verts;
    std::vector<uint32_t> indices;
    for (int y = cy - r; y <= cy + r; y++) {
        for (int x = cx - r; x <= cx + r; x++) {
            buildTileGrid(frame, x, y, z, config::kTerrainGridPerTile, verts, indices);
            writeMesh(out, base, verts, 8, 5, indices);
        }
    }

    out << "o buildings\n";
    gfx::ColorMesh mesh;
    buildBuildingMesh(mesh, frame, buildings);
    std::vector<uint32_t> order(mesh.pendingVertices());
    std::iota(order.begin(), order.end(), 0u);
    writeMesh(out, base, mesh.data(), 9, 3, order);

    if (!out) {
        error = "failed writing " + path;
        return false;
    }
    return true;
}
