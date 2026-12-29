"""Real macOS input against a separate test window. Skipped without permission."""
import ctypes as ct
from pathlib import Path
import subprocess
import sys
import time
import unittest

if sys.platform != "darwin":
    raise unittest.SkipTest("macOS input APIs are required")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import host_mac as mac

OTHER_WINDOW = """
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QPlainTextEdit
app = QApplication([])
page = QPlainTextEdit('\\n'.join(map(str, range(2000))))
page.setWindowFlag(Qt.WindowType.FramelessWindowHint)
page.setGeometry(200, 200, 500, 400)
page.show()
page.raise_()
page.activateWindow()
bar = page.verticalScrollBar()
bar.setValue(1000)
bar.valueChanged.connect(lambda value: print(value, flush=True))
QTimer.singleShot(1500, lambda: print('ready', flush=True))
QTimer.singleShot(20000, app.quit)
app.exec()
"""


class MacInputTests(unittest.TestCase):
    def test_invalid_steps(self):
        for invalid in (0.5, True, 101, -101):
            self.assertFalse(mac.Wheel().send(invalid))

    def test_hotkeys_start_released(self):
        keys = mac.Hotkeys()
        self.assertEqual(keys.poll(), [])
        self.assertEqual(keys.register(), {"F8": True, "F9": True})
        self.assertEqual(keys.poll(), [])
        keys.close()

    def test_pointer_and_scroll_direction(self):
        warp = mac._fn(mac._lib, "CGWarpMouseCursorPosition", ct.c_int32, mac.Point)
        other = subprocess.Popen([sys.executable, "-c", OTHER_WINDOW],
                                 stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(other.stdout.readline().strip(), "ready")
            warp(mac.Point(5, 500))
            time.sleep(0.3)
            outside = mac.over_page()
            warp(mac.Point(400, 400))
            time.sleep(0.3)
            self.assertTrue(mac.over_page())
            self.assertFalse(outside)
            if not mac._may_post():
                self.skipTest("Posting events is not permitted on this Mac")
            for steps in (-1, 1):
                self.assertTrue(mac.Wheel().send(steps))
                time.sleep(0.8)
        finally:
            other.terminate()
            rest = other.communicate(timeout=10)[0]
        values = [int(line) for line in rest.split()]
        self.assertTrue(values, "The test window did not scroll")
        self.assertGreater(values[0], 1000)
        self.assertLess(values[-1], max(values))


if __name__ == "__main__":
    unittest.main(verbosity=2)
