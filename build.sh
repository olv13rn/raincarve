#!/bin/sh
# Build the Blood library for this computer, then pack the add-on into raincarve.zip.
# `./build.sh library` or `./build.sh pack` does only one of them.
set -e
cd "$(dirname "$0")"
if [ "$1" != pack ]; then
    # Build for any computer of this kind, not just this one.
    case "$(uname -s)" in
        Darwin) library=raincarve.dylib cpu=generic ;;
        MINGW* | MSYS*) library=raincarve.dll cpu=x86-64 ;;
        *) echo "Raincarve builds on macOS and Windows" >&2; exit 1 ;;
    esac
    mkdir -p out
    BLOOD_CPU=$cpu blood build raincarve.raincarve_carve --release --emit cdylib --emit-header out/raincarve.h -o "out/$library"
    cp "out/$library" "addon/$library"
fi
if [ "$1" != library ]; then
    "${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" --command extension build --source-dir addon --output-filepath raincarve.zip
fi
