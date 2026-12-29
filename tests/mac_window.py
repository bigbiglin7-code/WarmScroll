"""Show the native window with a fake camera and save two small pictures.

Run on macOS with python tests/mac_window.py OUTPUT_FOLDER. No camera is used.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_app import DOWN, REST, FakeSession
import panel
from unittest.mock import Mock


def run(app, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    app = panel.QApplication([])
    panel.input_allowed = lambda parent: True
    panel.over_page = lambda: True
    w = panel.Window(factory=FakeSession, settings=False)
    w.wheel = Mock()
    w.wheel.send.return_value = True
    w.show()
    run(app, 0.5)
    w.grab().toImage().scaledToWidth(760).save(str(folder/'window.jpg'), quality=60)
    w.action.click()
    run(app, 2)
    assert w.controller.base is not None, 'not calibrated'
    w.action.click()
    run(app, 2)
    assert w.live and w.isMinimized() and w.mini.isVisible(), 'floating bar is not active'
    w.camera.pose = DOWN
    run(app, 1)
    assert w.wheel.send.called and w.live, 'no scrolling while the main window is minimised'
    w.mini.grab().save(str(folder/'mini.jpg'), quality=80)
    w.camera.pose = REST
    w.mini.restore.click()
    run(app, 2)
    assert not w.live and not w.isMinimized() and not w.mini.isVisible(), 'not restored'
    w.close()
    print('window ok')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
