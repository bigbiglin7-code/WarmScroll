"""Packaging check: load the model in a real worker and read one blank frame. No camera."""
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


def check():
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
