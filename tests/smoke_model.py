"""Optional offline check of model loading, inference, preview and worker teardown.

Run after installing the face model with python tests/smoke_model.py.
The camera is replaced before the worker starts. Frames are generated in memory.
"""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from session import Camera


def synthetic_worker(pipe, stop, preview):
    import cv2 as cv
    import numpy as np
    from vision import Frames, run_camera

    def read(frames, backend, signal, index):
        blank = np.full((480, 640, 3), 128, dtype=np.uint8)
        while not signal.is_set():
            with frames.changed:
                frames.current = time.monotonic(), blank
                frames.changed.notify()
            signal.wait(0.05)

    with patch.object(Frames, "read", read), patch.object(
        cv, "VideoCapture", side_effect=AssertionError("Camera access forbidden")
    ):
        run_camera(pipe, stop, preview)


class ModelSmokeTest(unittest.TestCase):
    def test_blank_frame(self):
        cache = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, MPLCONFIGDIR=cache))
        camera = Camera(worker=synthetic_worker)
        try:
            deadline = time.monotonic() + 22
            opened = False
            got_preview = False
            while time.monotonic() < deadline:
                packet = camera.poll()
                if packet:
                    self.assertNotEqual(packet[0], "error", packet[:3])
                    if packet[0] == "opening":
                        opened = True
                    elif packet[0] == "sample":
                        self.assertTrue(opened)
                        self.assertEqual(packet[2:4], (None, "missing"))
                        if packet[4]:
                            self.assertTrue(packet[4].startswith(b"\xff\xd8"))
                            camera.preview.clear()
                            got_preview = True
                        elif got_preview:
                            break
                time.sleep(0.015)
            else:
                self.fail("Timed out waiting for blank frames with and without preview")
        finally:
            camera.shutdown()
        self.assertTrue(camera.stop.is_set())


if __name__ == "__main__":
    unittest.main(verbosity=2)
