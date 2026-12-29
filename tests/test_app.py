"""Exercise the real Qt controls with a fake camera, clock and wheel."""
import os
from pathlib import Path
import sys
from threading import Event
import unittest
from unittest.mock import Mock, patch

if sys.platform != "win32":
    raise unittest.SkipTest("The UI depends on Windows input APIs")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from gesture import Pose

REST = Pose(3, 0, 2)
DOWN = Pose(13, 0, 2)
UP = Pose(-7, 0, 2)


class FakeSession:
    def __init__(self):
        self.preview = Event()
        self.preview.set()
        self.stamp = 0
        self.pose = REST
        self.closed = False
        self.error = False

    def poll(self):
        if self.error:
            return ("error", "camera")
        self.stamp += 0.05
        return ("sample", self.stamp, self.pose, "missing", None)

    def shutdown(self):
        self.closed = True


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, QT_QPA_PLATFORM="offscreen"):
            import panel
            cls.panel = panel
            cls.app = panel.QApplication.instance() or panel.QApplication([])

    def setUp(self):
        self.pointer = self.enterContext(patch.object(self.panel, "over_page", return_value=True))
        self.enterContext(patch.object(self.panel, "Wheel", return_value=Mock()))
        self.enterContext(patch.object(self.panel, "Hotkeys", return_value=Mock()))
        self.w = self.panel.Window(factory=FakeSession, settings=False)
        self.addCleanup(self.close_window)
        self.w.wheel.send.return_value = True
        self.w.hotkeys.poll.return_value = []
        self.w.show()
        self.app.processEvents()
        self.assertIsNone(self.w.camera)
        self.w.action.click()
        self.w.timer.stop()
        self.camera = self.w.camera
        self.assertTrue(self.camera.preview.is_set())
        self.feed(REST, 40)
        self.assertIsNotNone(self.w.controller.base)
        self.assertTrue(self.w.action.isEnabled())

    def close_window(self):
        from PySide6.QtCore import QEvent
        self.w.close()
        self.app.processEvents()
        # The floating control is an independent top-level window.
        self.w.mini.deleteLater()
        self.w.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        if hasattr(self, "camera"):
            self.assertTrue(self.camera.closed)

    def feed(self, pose, frames=20):
        self.camera.pose = pose
        for _ in range(frames):
            self.w.tick()
        self.app.processEvents()

    def activate(self):
        self.w.action.click()
        self.app.processEvents()
        self.assertTrue(self.w.live)
        self.assertTrue(self.w.mini.isVisible())
        self.assertFalse(self.camera.preview.is_set())
        self.feed(REST)

    def test_consent_before_camera_and_cancel(self):
        self.w.stop_camera()
        callback = Mock(side_effect=[False,True])
        self.w.consent = callback
        self.w.action.click()
        self.assertIsNone(self.w.camera)
        self.assertFalse(self.w.timer.isActive())
        self.w.action.click()
        self.assertIsInstance(self.w.camera,FakeSession)
        self.w.stop_camera()
        self.w.action.click()
        self.assertEqual(callback.call_count,2)
        self.assertIsInstance(self.w.camera,FakeSession)

    def test_preview_active_restore(self):
        self.feed(DOWN)
        self.assertIn("向下", self.w.status.text())
        self.feed(UP, 60)
        self.w.wheel.send.assert_not_called()
        self.activate()
        self.feed(DOWN)
        self.w.wheel.send.assert_called_with(-1)
        self.feed(REST)
        self.feed(UP)
        self.w.wheel.send.assert_called_with(1)
        self.w.wheel.send.reset_mock()
        self.w.mini.restore.click()
        self.feed(REST)
        self.feed(UP)
        self.assertTrue(self.camera.preview.is_set())
        self.w.wheel.send.assert_not_called()
        self.activate()
        self.w.showNormal()
        self.app.processEvents()
        self.assertFalse(self.w.live)
        self.assertFalse(self.w.mini.isVisible())
        self.feed(REST)
        self.feed(DOWN)
        self.w.wheel.send.assert_not_called()

    def test_minibar_pause_hotkeys_exit(self):
        self.activate()
        self.w.mini.pause.click()
        self.feed(DOWN)
        self.w.hotkeys.poll.return_value = ["F9"]
        self.feed(UP, 1)
        self.assertTrue(self.w.controller.paused)
        self.w.hotkeys.poll.return_value = ["F8"]
        self.feed(UP, 1)
        self.w.hotkeys.poll.return_value = []
        self.feed(UP)
        self.w.wheel.send.assert_not_called()
        self.feed(REST)
        self.feed(UP)
        self.w.wheel.send.assert_called_with(1)
        self.w.mini.stop.click()
        self.assertTrue(self.camera.closed)
        self.assertFalse(self.w.mini.isVisible())
        self.assertEqual(self.w.action.text(), "开启摄像头")

    def test_pointer_barrier_then_error(self):
        self.activate()
        self.pointer.return_value = False
        self.feed(DOWN)
        self.pointer.return_value = True
        self.feed(DOWN)
        self.w.wheel.send.assert_not_called()
        self.feed(REST)
        self.w.wheel.send.return_value = False
        self.feed(UP, 24)
        self.assertTrue(self.camera.closed)
        self.assertIn("已停止", self.w.status.text())

    def test_camera_failure(self):
        self.activate()
        self.camera.error = True
        self.w.tick()
        self.assertTrue(self.camera.closed)
        self.assertFalse(self.w.mini.isVisible())
        self.assertEqual(self.w.action.text(), "重试")
        self.w.action.click()
        self.assertIsNot(self.w.camera, self.camera)
        self.assertTrue(self.w.timer.isActive())


if __name__ == "__main__":
    unittest.main(verbosity=2)
