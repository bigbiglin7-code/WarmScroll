"""Camera subprocess. No saved frames, network requests, or simulated input."""
from math import atan2, degrees, hypot
from pathlib import Path
import sys
from threading import Condition, Thread
from time import monotonic, sleep

from gesture import Pose

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))


def extract(result):
    if len(result.face_landmarks) > 1:
        return None, 'multiple'
    if not result.face_landmarks or len(result.facial_transformation_matrixes) != 1:
        return None, 'missing'
    pts = result.face_landmarks[0]
    left, right = pts[33], pts[263]
    if hypot(right.x-left.x, right.y-left.y) < 0.063:
        return None, 'far'
    if not all(0.01 < pts[k].x < 0.99 and 0.01 < pts[k].y < 0.99
               for k in (1, 33, 263, 13)):
        return None, 'align'
    r = result.facial_transformation_matrixes[0]
    return Pose(
        degrees(atan2(-r[1, 2], hypot(r[0, 2], r[2, 2]))),
        degrees(atan2(r[0, 2], r[2, 2])),
        degrees(atan2(r[1, 0], r[0, 0]))
    ), ''


class Landmarks:
    def __init__(self):
        import cv2
        import mediapipe as mp
        self.cv2, self.mp = cv2, mp
        cv2.setNumThreads(1)
        vision = mp.tasks.vision
        options = vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_buffer=(ROOT / 'assets' / 'face_landmarker.task').read_bytes()),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=2,
            min_face_detection_confidence=0.55,
            min_face_presence_confidence=0.55,
            min_tracking_confidence=0.5,
            output_facial_transformation_matrixes=True)
        self.model = vision.FaceLandmarker.create_from_options(options)

    def detect(self, frame, stamp_ms):
        cv, mp = self.cv2, self.mp
        rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
        im = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        return extract(self.model.detect_for_video(im, stamp_ms))

    def close(self):
        self.model.close()


class Frames:
    """Keep a single fresh observation even if inference temporarily runs slowly."""
    def __init__(self):
        self.changed = Condition()
        self.current = None
        self.error = ''

    def read(self, cv, stop, index):
        try:
            backends = ((cv.CAP_DSHOW, cv.CAP_MSMF) if sys.platform == 'win32' else
                        (cv.CAP_AVFOUNDATION,) if sys.platform == 'darwin' else (cv.CAP_ANY,))
            for backend in backends:
                if stop.is_set():
                    return
                capture = cv.VideoCapture()
                try:
                    if not capture.open(index, backend):
                        continue
                    capture.set(cv.CAP_PROP_FRAME_WIDTH, 640)
                    capture.set(cv.CAP_PROP_FRAME_HEIGHT, 480)
                    misses = 0
                    while not stop.is_set():
                        ok, frame = capture.read()
                        if stop.is_set():
                            return
                        if not ok or frame is None or frame.size == 0:
                            misses += 1
                            if misses >= 10:
                                break
                            sleep(0.045)
                            continue
                        misses = 0
                        with self.changed:
                            self.current = monotonic(), frame
                            self.changed.notify()
                except cv.error:
                    pass
                finally:
                    capture.release()
        finally:
            with self.changed:
                self.error = 'camera'
                self.changed.notify()


def run_camera(pipe, stop, preview, index=0):
    model = None
    reader = None
    stage = 'model'
    try:
        model = Landmarks()
        if stop.is_set():
            return
        stage = 'camera'
        pipe.send(('opening',))
        cv = model.cv2
        frames = Frames()
        reader = Thread(target=frames.read, args=(cv, stop, index), daemon=True)
        reader.start()
        last = 0.0
        last_picture = 0.0
        while not stop.is_set():
            with frames.changed:
                if not frames.error and frames.current is None:
                    frames.changed.wait(0.1)
                if frames.error:
                    pipe.send(('error', frames.error))
                    return
                pair = frames.current
                frames.current = None
            if pair is None:
                continue
            stamp, frame = pair
            if stamp-last < 0.038:
                continue
            last = stamp
            stage = 'detect'
            if frame.shape[1] > 720:
                frame = cv.resize(frame, (640, round(frame.shape[0]*640/frame.shape[1])),
                                  interpolation=cv.INTER_AREA)
            pose, reason = model.detect(frame, int(stamp*1000))
            photo = None
            if preview.is_set() and stamp-last_picture >= 0.060:
                h, w = frame.shape[:2]
                small = cv.resize(frame, (432, round(h*432/w)), interpolation=cv.INTER_AREA)
                ok, jpeg = cv.imencode('.jpg', cv.flip(small, 1), [cv.IMWRITE_JPEG_QUALITY, 83])
                if ok:
                    photo = jpeg.tobytes()
                    last_picture = stamp
            pipe.send(('sample', stamp, pose, reason, photo))
    except (EOFError, BrokenPipeError):
        pass
    except Exception as exc:
        try:
            pipe.send(('error', stage, type(exc).__name__))
        except (EOFError, OSError):
            pass
    finally:
        stop.set()
        if reader is not None:
            reader.join(1.0)
        if model is not None:
            model.close()
        pipe.close()
