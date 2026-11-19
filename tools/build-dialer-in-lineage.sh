#!/usr/bin/env bash
# Build the patched Dialer module inside an already-synced LineageOS 21.0 tree.
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 /path/to/lineage-21.0-tree <lunch-product>" >&2
  echo "Example: $0 ~/android/lineage lineage_arm64" >&2
  exit 2
fi

BUILD_TOP="$(cd "$1" && pwd)"
PRODUCT="$2"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIALER_DIR="$BUILD_TOP/packages/apps/Dialer"

if [[ ! -f "$BUILD_TOP/build/envsetup.sh" ]]; then
  echo "Not an Android/LineageOS source tree: missing build/envsetup.sh" >&2
  exit 1
fi
if [[ ! -f "$DIALER_DIR/Android.bp" ]]; then
  echo "Missing packages/apps/Dialer/Android.bp. Sync the LineageOS 21.0 Dialer project first." >&2
  exit 1
fi

echo "[1/3] Applying Android 14 automatic-recording patch..."
python3 "$SCRIPT_DIR/apply-automatic-recording.py" "$DIALER_DIR"

echo "[2/3] Configuring build target: ${PRODUCT}-userdebug"
cd "$BUILD_TOP"
# shellcheck disable=SC1091
source build/envsetup.sh
lunch "${PRODUCT}-userdebug"

echo "[3/3] Building the Dialer platform module..."
m Dialer

APK="$(find "$BUILD_TOP/out/target/product" -type f \
  -path '*/product/priv-app/Dialer/Dialer.apk' -print -quit)"
if [[ -z "$APK" ]]; then
  echo "Build command completed, but the expected privileged product APK was not found." >&2
  echo "Inspect out/target/product for the actual module output." >&2
  exit 1
fi

echo
echo "Dialer APK built successfully:"
echo "$APK"
