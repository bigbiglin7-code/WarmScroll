"""The platform split: single instance, packaging list and import without Windows."""
import os
from pathlib import Path
import subprocess
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

# Third-party and standard modules load first, on the real platform. Then Windows
# disappears, so any direct use of its API by the app fails as it would on a Mac.
WITHOUT_WINDOWS = """
import ctypes, multiprocessing.connection, sys
from unittest.mock import MagicMock
from PySide6 import QtCore, QtGui, QtSvg, QtWidgets
if sys.platform != 'darwin':
    ctypes.CDLL = MagicMock()
sys.platform = 'darwin'
for name in ('WinDLL', 'windll', 'oledll', 'WINFUNCTYPE', 'WinError'):
    if hasattr(ctypes, name):
        delattr(ctypes, name)
sys.path.insert(0, sys.argv[1])
import start, host, panel
assert not {'host_windows', 'target', 'wininput'} & set(sys.modules)
app = QtWidgets.QApplication([])
w = panel.Window(settings=False)
assert host.Instance().first
assert w.hotkeys.poll() == []
assert host.DATA.parts[-2:] == ('Application Support', 'WarmScroll')
print('ready')
"""


class HostTests(unittest.TestCase):
    def test_app_imports_without_windows(self):
        done = subprocess.run(
            [sys.executable, "-B", "-c", WITHOUT_WINDOWS, str(ROOT / "app")],
            env=dict(os.environ, QT_QPA_PLATFORM="offscreen"),
            capture_output=True, text=True, timeout=60)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "ready"), done.stderr)

    def test_package_contains_every_windows_module(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        import build_windows
        modules = {p.name for p in (ROOT / "app").glob("*.py")} - {"host_mac.py"}
        self.assertEqual(set(build_windows.APP), modules)

    @unittest.skipUnless(sys.platform == "win32", "Windows named events are required")
    def test_second_start_wakes_the_first(self):
        import host
        name = "Local\\WarmScrollTest_" + uuid.uuid4().hex
        first = host.Instance(name)
        self.addCleanup(first.close)
        self.assertTrue(first.first)
        self.assertFalse(first.woken())
        self.assertFalse(host.Instance(name).first)
        self.assertTrue(first.woken())
        self.assertFalse(first.woken())
        first.close()
        again = host.Instance(name)
        self.addCleanup(again.close)
        self.assertTrue(again.first)


if __name__ == "__main__":
    unittest.main(verbosity=2)
