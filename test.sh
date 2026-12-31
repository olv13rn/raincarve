#!/bin/sh
# Test the Blood code, then the add-on in a separate Blender setup that's thrown away afterwards.
set -e
cd "$(dirname "$0")"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
blood test
./build.sh
BLENDER_USER_RESOURCES="$(mktemp -d)"
export BLENDER_USER_RESOURCES
trap 'rm -rf "$BLENDER_USER_RESOURCES"' EXIT
"$BLENDER" --command extension install-file -r user_default raincarve.zip
"$BLENDER" --background --python-exit-code 1 --python tests/test_addon.py
