// The picture: what the framebuffer shows now, BGRA8 or RGBA16F rows. The link
// reads it between lock and unlock (lock: false if there is none), when it is told the
// picture changed and has a client to send it to: at most kMaxFps times a second, and
// not at all if what it reads is what it sent last.
struct Picture {
  const uint8_t* pixels;
  uint32_t width, height;
  uint64_t bytes_per_row;
  bool rgba16f;
};
// Upper bound for the host-link scanout pacer. The actual rate is further limited by
// g_refresh_hz, which comes from the selected display mode; 144 Hz is the CAMON 50's
// fastest reported mode.
inline constexpr int kMaxFps = 144;
// Nominal-deadline scanout pacer: advances `next_scan_us` by the full refresh period while
// allowing bounded early delivery (period / 10) for VSync jitter. Steady refresh-rate swaps
// do not phase-beat against the throttle, idle gaps reset the deadline without accumulating
// burst credit, and sustained faster-than-refresh input stays capped at `cap_fps`.
struct ScanPacer {
  uint64_t next_scan_us = 0;