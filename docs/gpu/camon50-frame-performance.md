# CAMON 50 frame-pacing and refresh-rate investigation

Status: investigation plan; no production rendering code is changed by this document.

## Goal

Find and remove a demonstrated bottleneck in iDroid on TECNO CAMON 50 (MT6789,
Mali-G57 MC2), then verify the result on-device. The desired outcome is a stable
70–90 presented frames/s in representative interface interactions where the
physical display mode and the complete rendering pipeline permit it. 90/120 Hz
display operation is a separate capability and must not be reported as FPS.

The Android application ID must remain `dev.idroid.panel`. Do not change the
application ID, native library loading names, settings component names, or
firmware/data paths as part of a performance patch.

## Known facts from this repository

- `app/src/dev/idroid/panel/DisplayLink.java` obtains the Android display's live
  refresh rate and mode rate, forwards them to native code, and requests a frame
  rate for the panel layer.
- `app/jni/display.c` implements the native display layer and refresh-rate
  request path. A request is not proof that Android selected that mode.
- `gpu-host --trace-frames` and `tools/frame-report.py` report GPU-host request
  pipeline stage timings. The report explicitly does **not** represent
  SurfaceFlinger-presented FPS.
- `docs/gpu/powervr.md` documents a separate device where ADPF performance
  hints affected measured frame rate. That result cannot be assumed to transfer
  to Mali-G57.
- The previous CI runs reused the cached GPU distribution. A successful APK
  workflow alone is not evidence that GPU libraries or drivers were rebuilt.

## Measurement protocol (before code changes)

Record the exact APK commit, APK SHA-256, Android build fingerprint, iDroid
firmware version, selected GPU driver, physical display active mode, and
battery/thermal state for every run.

On the phone, with USB debugging enabled, collect:

```sh
adb shell getprop ro.build.fingerprint
adb shell dumpsys display
adb shell dumpsys SurfaceFlinger
adb shell dumpsys thermalservice
adb shell dumpsys power
adb shell dumpsys SurfaceFlinger --list
```

Some Android builds restrict or omit individual dumpsys sections. Record
unsupported commands as unavailable; do not infer a value from a missing field.

Capture a Perfetto trace while iDroid is visible and the same repeatable
interaction is performed (for example, a fixed-duration Home Screen scroll):

```sh
adb shell perfetto -o /data/misc/perfetto-traces/idroid-frame-test.pftrace -t 20s sched freq idle am wm gfx view binder_driver
adb pull /data/misc/perfetto-traces/idroid-frame-test.pftrace .
```

If the device build exposes FrameTimeline, inspect the trace for expected and
actual frame timeline tracks, SurfaceFlinger, app frame production, missed
deadlines, and frame present timestamps. If FrameTimeline tracks are absent,
record that limitation and use only telemetry actually present in the trace.
Do not label GPU-host request timings as presented FPS.

For each condition, perform at least three captures after the same warm-up:
- idle Home Screen;
- a repeatable scroll/drag interaction;
- a transition or animation that reproduces the reported stutter.

Keep brightness, refresh policy, power mode, background workload, and thermal
state as consistent as practical. Compare median and p90/p95 frame intervals,
missed-frame/deadline counts, and sustained presented rate. A nominal 90/120 Hz
mode is not a substitute for these measurements.

## Diagnostic decision tree

1. **Physical mode ceiling:** determine which display modes Android exposes and
   which mode is actually active while iDroid is foregrounded. If 90/120 Hz is
   not exposed or selected, investigate display policy and SurfaceFlinger
   constraints before touching Vulkan.
2. **App/guest production:** compare iDroid layer frame timestamps and guest /
   GPU-host pipeline timings. Long gaps before GPU work point away from GPU
   throughput.
3. **GPU execution:** only investigate shader/pipeline, synchronization, memory
   traffic, driver choice, or GPU-host scheduling when trace evidence places the
   delay there.
4. **Composition/presentation:** if app frames are ready but actual presentation
   misses deadlines, inspect SurfaceFlinger composition, buffer queue behavior,
   frame-rate compatibility, and display scheduling.
5. **Thermal/power:** correlate frequency and thermal tracks with frame-time
   regressions. Do not treat a short cool run as sustained performance.

## Patch acceptance criteria

A performance patch is acceptable only when all of the following hold:

- It addresses a bottleneck supported by captured evidence.
- It preserves application ID `dev.idroid.panel` and the existing settings entry
  points.
- The relevant native/GPU components are demonstrably rebuilt when changed;
  CI cache keys and build logs must show that, not merely a successful APK job.
- Existing host tests and relevant GPU/ABI tests pass.
- The APK's package ID, version, native libraries, and SHA-256 are inspected.
- At least three matched on-device captures show a repeatable improvement in
  presented frame intervals or missed deadlines, without regressions in
  stability, input latency, heat, or battery behavior.
- If the target 70–90 presented FPS cannot be reached because of a hardware,
  driver, OS policy, or architecture limit, document the measured ceiling and
  evidence instead of forcing a misleading refresh-rate request.

## Explicit non-goals

- Do not promise 70–90 FPS before measurement.
- Do not equate refresh rate (Hz), requested frame rate, GPU-host operation
  rate, and presented FPS.
- Do not change the application ID to a fork-specific identifier.
- Do not install an experimental APK over the official app during this work.
- Do not make speculative driver swaps or broad refactors as a first step.
- Do not delete existing branches or rewrite their history.

## Next engineering step

Implement or document a repeatable on-device capture path for this device, then
collect the baseline traces. Only after identifying the limiting stage should a
small, isolated production-code patch be proposed.
