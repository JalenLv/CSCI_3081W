#ifndef MAPVIEWER_OBJEXPORT_H_
#define MAPVIEWER_OBJEXPORT_H_

// Command-line export of the start scene to a Wavefront OBJ file: terrain
// and buildings as two objects, in meters, y up. No window or GL context.

#include <string>

// Exports the tiles around config::kStartLat/kStartLon at config::kStartZoom.
// Returns false and sets `error` on failure.
bool exportStartSceneToObj(const std::string& path, std::string& error);

#endif
