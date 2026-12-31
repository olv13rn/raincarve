#!/bin/sh
# Build the Blood library, then pack the add-on into raincarve.zip.
set -e
cd "$(dirname "$0")"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
BLOOD_CPU=generic blood build raincarve.raincarve_carve --release --emit cdylib --emit-header raincarve.h -o addon/raincarve.dylib
"$BLENDER" --command extension build --source-dir addon --output-filepath "$PWD/raincarve.zip"
