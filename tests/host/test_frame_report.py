# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class FrameReportTest(unittest.TestCase):
    def test_summarizes_stage_timings_without_calling_them_presented_fps(self):
        log = (
            "frame: op=swap surface=1 state=drawn result=0 ns=100,110,120,130,140,160,180\\n"
            "frame: op=swap surface=1 state=pending result=0 ns=200,220,0,0,0,260,280\\n"
            "unrelated log line\\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "gpu-host.log"
            path.write_text(log)
            result = subprocess.run(
                [sys.executable, str(ROOT / "tools/frame-report.py"), str(path)],
                check=True, capture_output=True, text=True, timeout=10,
            )
        self.assertIn("Records: 2", result.stdout)
        self.assertIn("drawn=1", result.stdout)
        self.assertIn("pending=1", result.stdout)
        self.assertIn("Start->Ready: 0.000", result.stdout)
        self.assertIn("not SurfaceFlinger presented FPS", result.stdout)


if __name__ == "__main__":
    unittest.main()
