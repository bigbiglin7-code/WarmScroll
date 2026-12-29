"""Packaging check: load the model in a real worker and read one blank frame. No camera."""
import sys
from time import monotonic, sleep


def blank_worker(pipe, stop, preview):
    import numpy as np
    from vision import Landmarks
    model = Landmarks()
    try:
        pose, reason = model.detect(np.full((480, 640, 3), 128, dtype=np.uint8), 1)
        pipe.send(('sample', monotonic(), pose, reason, None))
        stop.wait(5)
    finally:
        model.close()
        pipe.close()


def camera_prompt_ready():
    # Qt answers Denied when the bundle lacks its permission plugin or usage text.
    from PySide6.QtCore import QCameraPermission, QCoreApplication, Qt
    app = QCoreApplication([])
    status = app.checkPermission(QCameraPermission())
    print('camera permission', status.name)
    return status != Qt.PermissionStatus.Denied


def check():
    if sys.platform == 'darwin' and not camera_prompt_ready():
        return 1
    from session import Camera
    camera = Camera(worker=blank_worker)
    try:
        for _ in range(1500):
            packet = camera.poll()
            if packet:
                print('check', packet[0], packet[2:4])
                return 0 if packet[0] == 'sample' and packet[3] == 'missing' else 1
            sleep(0.02)
        return 1
    finally:
        camera.shutdown()
