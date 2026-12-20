#!/bin/bash
# Opens MapViewer for the demo. The display setting stops a crash at startup
# that happens here when EGL_PLATFORM is set to wayland.
cd "$(dirname "$0")/demo_app" && EGL_PLATFORM=x11 ./build/bin/MapViewer build/plugins
