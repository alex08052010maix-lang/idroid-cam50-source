#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Read-only CAMON 50 display/frame diagnostics. Run from the repository root.
# Usage: bash tools/camon50-frame-capture.sh [output-directory]
set -euo pipefail

OUT="${1:-camon50-frame-capture-$(date -u +%Y%m%dT%H%M%SZ)}"
mkdir -p "$OUT"

if ! command -v adb >/dev/null 2>&1; then
    echo "adb is required (Android platform-tools)." >&2
    exit 1
fi
if ! adb get-state >/dev/null 2>&1; then
    echo "No authorized ADB device. Connect the phone and authorize this computer." >&2
    exit 1
fi

capture() {
    local name="$1"
    shift
    echo "Capturing $name..."
    adb shell "$@" >"$OUT/$name.txt" 2>&1 || {
        echo "Command unavailable or denied: $*" >>"$OUT/$name.txt"
    }
}

adb get-serialno >"$OUT/adb-serial.txt" 2>&1
adb shell getprop ro.build.fingerprint >"$OUT/build-fingerprint.txt" 2>&1
adb shell getprop ro.build.version.release >"$OUT/android-release.txt" 2>&1
adb shell getprop ro.build.version.sdk >"$OUT/android-sdk.txt" 2>&1
capture display dumpsys display
capture surfaceflinger dumpsys SurfaceFlinger
capture thermal dumpsys thermalservice
capture power dumpsys power
capture surfaceflinger-layers dumpsys SurfaceFlinger --list

TRACE_REMOTE="/data/misc/perfetto-traces/idroid-camon50-$(date -u +%s).pftrace"
echo
echo "Starting a 20-second Perfetto capture."
echo "Bring iDroid to the foreground and perform the same scroll/drag interaction"
echo "during the capture window. Do not change refresh/power settings mid-run."
if ! adb shell perfetto -o "$TRACE_REMOTE" -t 20s sched freq idle am wm gfx view binder_driver; then
    echo "Perfetto capture failed. Check whether this Android build permits shell tracing." >&2
    exit 2
fi
adb pull "$TRACE_REMOTE" "$OUT/frame-timeline.pftrace"

cat >"$OUT/README.txt" <<'EOF'
CAMON 50 read-only frame diagnostics

Files:
- build-fingerprint/android-release/android-sdk: Android build identity
- display: exposed and active display modes (if reported by this build)
- surfaceflinger and surfaceflinger-layers: compositor/layer state
- thermal and power: state snapshots
- frame-timeline.pftrace: 20-second Perfetto trace

The trace is not automatically a presented-FPS report. Open it in
https://ui.perfetto.dev and inspect FrameTimeline expected/actual tracks,
SurfaceFlinger, app frame production, scheduler and frequency tracks when
available. If FrameTimeline is absent, record that limitation. Do not infer
presented FPS from gpu-host request-stage timestamps.

This script does not install, modify, or remove anything on the phone.
EOF

echo
echo "Capture saved to: $OUT"
echo "Review the trace in https://ui.perfetto.dev and share the output archive."
