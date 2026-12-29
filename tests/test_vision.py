"""Validate synthetic face data and the pitch-to-wheel sign convention."""
from math import cos, radians, sin
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from gesture import Controller
from vision import extract


class Matrix(list):
    """Supply the two-axis indexing used by the detector, without loading its SDK."""
    def __getitem__(self, key):
        row, col = key
        return super().__getitem__(row)[col]


def sample(matrix):
    points = [SimpleNamespace(x=0.5, y=0.5) for _ in range(478)]
    points[33].x = 0.4
    points[263].x = 0.6
    return SimpleNamespace(
        face_landmarks=[points],
        facial_transformation_matrixes=[matrix],
    )


def rotation_x(angle):
    c, s = cos(radians(angle)), sin(radians(angle))
    return Matrix([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]])


class VisionTests(unittest.TestCase):
    def test_pitch_to_wheel(self):
        for pitch, step in [(10, -1), (-10, 1)]:
            with self.subTest(pitch=pitch):
                controller = Controller()
                rest, _ = extract(sample(rotation_x(0)))
                pose, reason = extract(sample(rotation_x(pitch)))
                self.assertEqual(reason, "")
                self.assertAlmostEqual(pose.pitch, pitch)
                for i in range(35):
                    self.assertEqual(controller.feed(i * 0.05, rest).steps, 0)
                steps = {controller.feed(i * 0.05, pose).steps for i in range(35, 55)}
                self.assertEqual(steps, {0, step})

    def test_turn_and_tilt_are_separate_from_pitch(self):
        angle = radians(25)
        c, s = cos(angle), sin(angle)
        turn = Matrix([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        tilt = Matrix([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        for matrix, expected_yaw, expected_roll in [(turn, 25, 0), (tilt, 0, 25)]:
            pose, _ = extract(sample(matrix))
            self.assertAlmostEqual(pose.pitch, 0)
            self.assertAlmostEqual(pose.yaw, expected_yaw)
            self.assertAlmostEqual(pose.roll, expected_roll)

    def test_face_count_and_matrix_mismatch(self):
        result = sample(rotation_x(0))
        result.facial_transformation_matrixes.clear()
        self.assertEqual(extract(result), (None, "missing"))
        result.face_landmarks *= 2
        self.assertEqual(extract(result), (None, "multiple"))
        result.face_landmarks.clear()
        self.assertEqual(extract(result), (None, "missing"))

    def test_small_and_partially_visible_faces_are_rejected(self):
        result = sample(rotation_x(0))
        points = result.face_landmarks[0]
        points[1].y = 1.1
        self.assertEqual(extract(result), (None, "align"))
        points[1].y = 0.5
        points[263].x = points[33].x + 0.03
        self.assertEqual(extract(result), (None, "far"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
