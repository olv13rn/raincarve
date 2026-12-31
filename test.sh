#!/bin/sh
# Test the Blood code, then the add-on in a separate Blender setup that's thrown away afterwards.
# `./test.sh addon` only tests the raincarve.zip that's already here.
set -e
cd "$(dirname "$0")"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
export BLENDER
if [ "$1" != addon ]; then
    blood test
    ./build.sh
fi
setup="$(mktemp -d)"
trap 'rm -rf "$setup"' EXIT
BLENDER_USER_RESOURCES="$setup"
if command -v cygpath >/dev/null; then BLENDER_USER_RESOURCES="$(cygpath -w "$setup")"; fi
export BLENDER_USER_RESOURCES
"$BLENDER" --command extension install-file -r user_default raincarve.zip
"$BLENDER" --background --python-exit-code 1 --python tests/test_addon.py
