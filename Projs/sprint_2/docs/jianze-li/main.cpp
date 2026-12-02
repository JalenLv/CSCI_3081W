#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <locale>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;
struct Point { double x, y, z; };
using Triangle = std::array<Point, 3>;
using Loop = std::vector<Point>;
struct Segment { Point a, b; };

void check(bool valid, const std::string& message) {
    if (!valid) throw std::runtime_error(message);
}

bool finitePoint(Point p) {
    return std::isfinite(p.x) && std::isfinite(p.y) && std::isfinite(p.z);
}

// Read positions and faces. Texture/normal indices in f v/vt/vn are ignored.
std::vector<Triangle> readObj(const fs::path& path) {
    std::ifstream input(path);
    check(input.is_open(), "Cannot open OBJ: " + path.string());
    std::vector<Point> vertices;
    std::vector<Triangle> triangles;
    std::string line;
    int lineNumber = 0;
    while (std::getline(input, line)) {
        ++lineNumber;
        std::istringstream row(line);
        std::string type;
        row >> type;
        const std::string location = " at OBJ line " + std::to_string(lineNumber);
        if (type == "v") {
            Point p{};
            check(bool(row >> p.x >> p.y >> p.z) && finitePoint(p), "Invalid vertex" + location);
            vertices.push_back(p);
        } else if (type == "f") {
            std::vector<Point> face;
            std::string token;
            while (row >> token && token[0] != '#') {
                const std::string indexText = token.substr(0, token.find('/'));
                std::size_t used = 0;
                const long long index = std::stoll(indexText, &used);
                check(used == indexText.size() && index != 0, "Invalid face index" + location);
                const auto count = static_cast<long long>(vertices.size());
                check(index >= -count && index <= count, "Face index out of range" + location);
                face.push_back(vertices[static_cast<std::size_t>(index > 0 ? index - 1 : count + index)]);
            }
            check(face.size() >= 3, "Face needs at least three vertices" + location);
            // Fan triangulation: input faces must be planar and convex.
            for (std::size_t i = 1; i + 1 < face.size(); ++i)
                triangles.push_back({face[0], face[i], face[i + 1]});
        }
    }
    check(!input.bad(), "Failed while reading OBJ.");
    check(!triangles.empty(), "OBJ has no usable faces.");
    return triangles;
}

std::uint32_t readLe32(const unsigned char* bytes) {
    return std::uint32_t(bytes[0]) | (std::uint32_t(bytes[1]) << 8) |
           (std::uint32_t(bytes[2]) << 16) | (std::uint32_t(bytes[3]) << 24);
}

double readStlFloat(const unsigned char* bytes) {
    static_assert(sizeof(float) == 4 && std::numeric_limits<float>::is_iec559,
                  "Binary STL requires IEEE 754 single-precision floats.");
    const auto bits = readLe32(bytes);
    float value;
    std::memcpy(&value, &bits, sizeof(value));
    return value;
}

std::vector<Triangle> readBinaryStl(std::istream& input, std::uint32_t count) {
    check(count > 0, "Binary STL has no triangles.");
    std::vector<Triangle> mesh;
    mesh.reserve(count);
    std::array<unsigned char, 50> record{};
    for (std::uint32_t i = 0; i < count; ++i) {
        input.read(reinterpret_cast<char*>(record.data()), record.size());
        if (!input) throw std::runtime_error("Truncated binary STL facet " + std::to_string(i + 1));

        // The 12-byte normal and 2-byte attribute field do not affect slicing.
        Triangle triangle;
        for (std::size_t vertex = 0; vertex < triangle.size(); ++vertex) {
            const auto* p = record.data() + 12 + vertex * 12;
            triangle[vertex] = {readStlFloat(p), readStlFloat(p + 4), readStlFloat(p + 8)};
            if (!finitePoint(triangle[vertex])) {
                throw std::runtime_error("Non-finite binary STL vertex in facet " + std::to_string(i + 1));
            }
        }
        mesh.push_back(triangle);
    }
    return mesh;
}

std::vector<Triangle> readAsciiStl(std::istream& input) {
    input.imbue(std::locale::classic());
    std::vector<Triangle> mesh;
    std::string word;
    const auto expect = [&](const char* keyword) {
        if (!(input >> word) || word != keyword) {
            throw std::runtime_error("Invalid ASCII STL near facet " +
                                     std::to_string(mesh.size() + 1) + ": expected " + keyword + ".");
        }
    };
    bool inSolid = false;
    while (input >> word) {
        if (!inSolid) {
            check(word == "solid", "Invalid STL: expected an ASCII solid or a valid binary facet count.");
            std::getline(input, word);  // Optional solid name.
            inSolid = true;
        } else if (word == "endsolid") {
            std::getline(input, word);
            inSolid = false;
        } else {
            check(word == "facet", "Invalid ASCII STL: expected facet or endsolid.");
            expect("normal");
            Point normal;
            check(bool(input >> normal.x >> normal.y >> normal.z), "Invalid ASCII STL facet normal.");
            expect("outer");
            expect("loop");
            Triangle triangle;
            for (auto& p : triangle) {
                expect("vertex");
                check(bool(input >> p.x >> p.y >> p.z) && finitePoint(p), "Invalid ASCII STL vertex.");
            }
            expect("endloop");
            expect("endfacet");
            mesh.push_back(triangle);
        }
    }
    check(input.eof() && !input.bad() && !inSolid, "Incomplete ASCII STL: expected endsolid.");
    check(!mesh.empty(), "ASCII STL has no triangles.");
    return mesh;
}

std::vector<Triangle> readStl(const fs::path& path) {
    std::ifstream input(path, std::ios::binary);
    check(input.is_open(), "Cannot open STL: " + path.string());
    std::array<unsigned char, 84> header{};
    if (input.read(reinterpret_cast<char*>(header.data()), header.size())) {
        const auto count = readLe32(header.data() + 80);
        // Binary headers are arbitrary and may themselves start with "solid".
        if (fs::file_size(path) == 84 + std::uint64_t{50} * count) {
            return readBinaryStl(input, count);
        }
    }
    input.clear();
    input.seekg(0);
    check(bool(input), "Cannot read STL: " + path.string());
    return readAsciiStl(input);
}

std::vector<Triangle> readMesh(const fs::path& path) {
    auto ext = path.extension().string();
    std::transform(ext.begin(), ext.end(), ext.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    if (ext == ".obj") return readObj(path);
    if (ext == ".stl") return readStl(path);
    throw std::runtime_error("Unsupported input format: " + path.string() + " (expected .obj or .stl).");
}

// Translate the bounding-box minimum to zero; scale all axes equally.
double scaleModel(std::vector<Triangle>& mesh, double size) {
    Point lo = mesh[0][0], hi = lo;
    for (const auto& triangle : mesh) for (const auto& p : triangle) {
        lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)};
        hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)};
    }
    const double extent = std::max({hi.x - lo.x, hi.y - lo.y, hi.z - lo.z});
    check(std::isfinite(extent) && extent > 0 && hi.z > lo.z,
          "Model must have finite dimensions and a nonzero Z height.");
    for (auto& triangle : mesh) for (auto& p : triangle) {
        p = {(p.x - lo.x) / extent * size, (p.y - lo.y) / extent * size,
             (p.z - lo.z) / extent * size};
    }
    return (hi.z - lo.z) / extent * size;
}

bool near(Point a, Point b, double epsilon) {
    return std::hypot(a.x - b.x, a.y - b.y) <= epsilon;
}

std::vector<Segment> slice(const std::vector<Triangle>& mesh, double z, double epsilon) {
    std::vector<Segment> segments;
    for (const auto& triangle : mesh) {
        const auto [bottom, top] = std::minmax({triangle[0].z, triangle[1].z, triangle[2].z});
        if (bottom > z + epsilon || top < z - epsilon) continue;

        std::array<Point, 3> hits{};
        int hitCount = 0;
        int onPlane = 0;
        const auto add = [&](Point p) {
            if (std::none_of(hits.begin(), hits.begin() + hitCount,
                             [&](Point q) { return near(p, q, epsilon); })) {
                hits[hitCount++] = p;
            }
        };
        for (int i = 0; i < 3; ++i) {
            const auto a = triangle[i], b = triangle[(i + 1) % 3];
            const double da = a.z - z, db = b.z - z;
            if (std::abs(da) <= epsilon) { add(a); ++onPlane; }
            if ((da < -epsilon && db > epsilon) || (da > epsilon && db < -epsilon)) {
                // Neighboring facets interpolate the same edge in the same direction.
                const Point low = a.z < b.z ? a : b;
                const Point high = a.z < b.z ? b : a;
                const double t = (z - low.z) / (high.z - low.z);
                add({low.x + t * (high.x - low.x), low.y + t * (high.y - low.y), 0});
            }
        }
        check(onPlane != 3, "Slice coincides with a face; try a different layer count.");
        if (hitCount == 2) segments.push_back({hits[0], hits[1]});
    }
    return segments;
}

Loop simplifyContour(const Loop& loop, double size) {
    const auto collinear = [size](Point a, Point b, Point c) {
        const double ux = (b.x - a.x) / size, uy = (b.y - a.y) / size;
        const double vx = (c.x - b.x) / size, vy = (c.y - b.y) / size;
        const double length = std::hypot(ux + vx, uy + vy);
        return ux * vx + uy * vy > 0 && std::abs(ux * vy - uy * vx) <= 1e-9 * length;
    };

    std::deque<Point> kept;
    for (Point p : loop) {
        while (kept.size() >= 2 && collinear(kept[kept.size() - 2], kept.back(), p)) {
            kept.pop_back();
        }
        kept.push_back(p);
    }
    while (kept.size() > 3) {
        if (collinear(kept.back(), kept.front(), kept[1])) kept.pop_front();
        else if (collinear(kept[kept.size() - 2], kept.back(), kept.front())) kept.pop_back();
        else break;
    }
    check(kept.size() >= 3, "Degenerate slice contour.");
    return Loop(kept.begin(), kept.end());
}

std::vector<Loop> joinContours(const std::vector<Segment>& segments, double size) {
    const double epsilon = size * 1e-9;
    struct Node { Point point; std::vector<std::size_t> neighbors; };
    std::vector<Node> nodes;
    std::map<std::pair<double, double>, std::size_t> endpointIds;
    std::set<std::pair<std::size_t, std::size_t>> edges;
    const auto index = [&](Point p) {
        const auto [it, inserted] = endpointIds.emplace(std::make_pair(p.x, p.y), nodes.size());
        if (inserted) nodes.push_back({p, {}});
        return it->second;
    };
    for (const auto& segment : segments) {
        const auto a = index(segment.a), b = index(segment.b);
        if (a != b && edges.emplace(std::min(a, b), std::max(a, b)).second) {
            nodes[a].neighbors.push_back(b);
            nodes[b].neighbors.push_back(a);
        }
    }

    // Keep existing closed vertices intact. Search nearby cells only for loose ends.
    const auto cell = [epsilon](Point p) {
        return std::make_pair(static_cast<std::int64_t>(std::floor(p.x / epsilon)),
                              static_cast<std::int64_t>(std::floor(p.y / epsilon)));
    };
    std::map<std::pair<std::int64_t, std::int64_t>, std::vector<std::size_t>> looseEnds;
    for (std::size_t i = 0; i < nodes.size(); ++i) {
        const auto degree = nodes[i].neighbors.size();
        check(degree <= 2, "Branched slice contour.");
        if (degree == 1) looseEnds[cell(nodes[i].point)].push_back(i);
    }
    for (std::size_t i = 0; i < nodes.size(); ++i) {
        if (nodes[i].neighbors.size() != 1) continue;
        const auto [x, y] = cell(nodes[i].point);
        auto match = nodes.size();
        for (int dx = -1; dx <= 1; ++dx) for (int dy = -1; dy <= 1; ++dy) {
            const auto it = looseEnds.find({x + dx, y + dy});
            if (it == looseEnds.end()) continue;
            for (auto j : it->second) {
                if (j == i || nodes[j].neighbors.size() != 1) continue;
                if (near(nodes[i].point, nodes[j].point, epsilon)) {
                    check(match == nodes.size(), "Ambiguous endpoints in slice contour.");
                    match = j;
                }
            }
        }
        check(match != nodes.size(), "Open slice contour.");
        const auto neighbor = nodes[match].neighbors.front();
        check(neighbor != i && neighbor != nodes[i].neighbors.front(), "Degenerate slice contour.");
        auto& adjacent = nodes[neighbor].neighbors;
        std::replace(adjacent.begin(), adjacent.end(), match, i);
        nodes[i].neighbors.push_back(neighbor);
        nodes[match].neighbors.clear();
    }

    std::vector<Loop> loops;
    std::vector<bool> visited(nodes.size(), false);
    for (std::size_t start = 0; start < nodes.size(); ++start) {
        if (visited[start] || nodes[start].neighbors.empty()) continue;
        Loop loop;
        auto current = start, previous = nodes.size();
        do {
            const auto& node = nodes[current];
            check(!visited[current] && node.neighbors.size() == 2, "Invalid slice contour.");
            visited[current] = true;
            loop.push_back(node.point);
            const auto next = node.neighbors[0] == previous ? node.neighbors[1] : node.neighbors[0];
            previous = current;
            current = next;
        } while (current != start);
        loops.push_back(simplifyContour(loop, size));
    }
    return loops;
}

void writeDxf(const fs::path& path, const std::vector<Loop>& loops) {
    std::ofstream out;
    out.imbue(std::locale::classic());
    out.exceptions(std::ios::failbit | std::ios::badbit);
    out.open(path);
    out << std::setprecision(17)
        << "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1015\n"
           "9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n";
    for (const auto& loop : loops) {
        out << "0\nLWPOLYLINE\n100\nAcDbEntity\n8\n0\n100\nAcDbPolyline\n90\n"
            << loop.size() << "\n70\n1\n38\n0\n";
        for (const auto& p : loop) out << "10\n" << p.x << "\n20\n" << p.y << '\n';
    }
    out << "0\nENDSEC\n0\nEOF\n";
    out.close();
}

int main(int argc, char** argv) {
    constexpr const char* usage = "Usage: ./mesh_to_dxf --input FILE [--size MM] [--layers COUNT]\n";
    try {
        if (argc == 2 && std::string(argv[1]) == "--help") {
            std::cout << usage << "Supports OBJ and binary or ASCII STL. Size and layer count default to 20.\n";
            return 0;
        }
        fs::path inputPath;
        double size = 20;
        int layers = 20;
        for (int i = 1; i < argc; i += 2) {
            const std::string option = argv[i];
            check((option == "--input" || option == "--size" || option == "--layers") && i + 1 < argc,
                  usage);
            const std::string value = argv[i + 1];
            if (option == "--input") {
                inputPath = value;
                continue;
            }
            std::size_t used = 0;
            if (option == "--size") {
                size = std::stod(value, &used);
            } else {
                check(!value.empty() && std::all_of(value.begin(), value.end(),
                      [](char c) { return c >= '0' && c <= '9'; }), "Layers must be a positive integer.");
                layers = std::stoi(value, &used);
            }
            check(used == value.size(), "Invalid value for " + option);
        }
        check(std::isfinite(size) && size > 0 && std::isfinite(size * size) && size * size > 0,
              "Size must be a finite positive number within the supported numerical range.");
        check(layers > 0 && layers <= 100000, "Layers must be between 1 and 100000.");
        check(!inputPath.empty(), usage);
        check(fs::is_regular_file(inputPath), "Input file missing or not a regular file: " + inputPath.string());
        auto mesh = readMesh(inputPath);
        const double height = scaleModel(mesh, size);
        const double thickness = height / layers;
        check(thickness > size * 1e-9, "Model is too thin for the chosen layer count.");

        fs::create_directories("output");
        fs::path folder;
        for (int run = 1; ; ++run) {
            std::ostringstream name;
            name << "run_" << std::setw(3) << std::setfill('0') << run;
            folder = fs::path("output") / name.str();
            if (!fs::exists(folder) && fs::create_directory(folder)) break;
        }
        const int digits = std::max(4, static_cast<int>(std::to_string(layers).size()));
        for (int i = 0; i < layers; ++i) {
            const double z = (i + 0.5) * thickness;
            try {
                const auto loops = joinContours(slice(mesh, z, size * 1e-9), size);
                std::ostringstream name;
                name << "layer_" << std::setw(digits) << std::setfill('0') << i + 1 << ".dxf";
                writeDxf(folder / name.str(), loops);
            } catch (const std::exception& error) {
                throw std::runtime_error("Layer " + std::to_string(i + 1) + " (z=" + std::to_string(z) +
                                         " mm): " + error.what() + " Output directory: " + folder.string());
            }
        }
        std::cout << "Read " << inputPath.filename().string() << " (" << mesh.size()
                  << " triangles); longest side: " << size << " mm; Z height: " << height
                  << " mm; layer thickness: " << thickness << " mm.\nExported " << layers
                  << " DXF files to " << folder.string() << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << '\n';
        return 1;
    }
}
