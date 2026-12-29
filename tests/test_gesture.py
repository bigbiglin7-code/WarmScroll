"""Controller tests using synthetic camera observations and a deterministic clock.

Run from the project root with python -B tests/test_gesture.py.
"""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from gesture import Controller, Options, Pose


FRONT = Pose(0, 0, 0)
DOWN = Pose(9, 0, 0)
UP = Pose(-9, 0, 0)
LEFT = Pose(0, 0, -26)
RIGHT = Pose(0, 0, 26)


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.controller = Controller()
        self.time = 0.0

    def frame(self, pose=FRONT, dt=0.05, reason='missing'):
        self.time += dt
        return self.controller.feed(self.time, pose, reason)

    def series(self, pose, n, **kw):
        return [self.frame(pose, **kw) for _ in range(n)]

    def idle(self, readings):
        self.assertFalse(any(x.steps for x in readings), readings)

    def calibrate(self, pose=FRONT):
        r = self.series(pose, 32)
        self.idle(r)
        self.assertEqual(r[-1].state, 'ready')
        self.assertEqual(self.controller.base, pose)

    def test_calibration_needs_stable_single_face(self):
        self.idle(self.series(Pose(0, 38, 0), 36))
        self.idle(self.series(FRONT, 19))
        self.assertEqual(self.frame(None, reason='multiple').state, 'multiple')
        self.idle(self.series(FRONT, 19))
        self.assertIsNone(self.controller.base)
        self.assertEqual(self.frame(DOWN).state, 'steady')
        self.idle(self.series(DOWN, 14))
        self.assertIsNone(self.controller.base)
        self.calibrate(DOWN)

    def test_nonzero_natural_posture_and_jitter(self):
        self.calibrate(Pose(14, 5, -13))
        for i in range(120):
            r = self.frame(Pose(14 + 4 * math.sin(i / 5), 6, -16))
            self.assertEqual(r.steps, 0)
        self.assertIn(-1, [r.steps for r in self.series(Pose(23, 6, -15), 20)])

    def test_brief_pitch_and_isolated_outlier_ignored(self):
        self.calibrate()
        for pose in (DOWN, UP, Pose(22, 0, 0)):
            self.idle(self.series(pose, 4))
            self.idle(self.series(FRONT, 12))

    def test_direction_and_reverse(self):
        for reverse in (False, True):
            for pose, normal in ((DOWN, -1), (UP, 1)):
                with self.subTest(reverse=reverse, pose=pose):
                    self.controller = Controller(Options(reverse=reverse))
                    self.calibrate()
                    readings = self.series(pose, 30)
                    moves = [r.steps for r in readings if r.steps]
                    self.assertGreaterEqual(len(moves), 2)
                    self.assertEqual(set(moves), {-normal if reverse else normal})
                    self.idle(self.series(FRONT, 30))

    def test_interval_and_no_backlog_on_slow_frames(self):
        self.calibrate()
        self.controller.options.interval = 0.4
        times = []
        for _ in range(40):
            r = self.frame(DOWN, dt=0.115)
            self.assertIn(r.steps, (0, -1))
            if r.steps:
                times.append(self.time)
        self.assertGreater(len(times), 3)
        self.assertTrue(all(b-a >= 0.4 - 1e-9 for a, b in zip(times, times[1:])))
        self.controller.options.interval = 0.08
        self.frame(DOWN, dt=0.29)  # Previously scheduled slower tick may still be pending.
        self.assertEqual(self.frame(DOWN, dt=0.29).steps, -1)
        self.assertEqual(self.frame(DOWN, dt=0.01).steps, 0)

    def test_single_requires_neutral_between_detents(self):
        self.controller.options.single = True
        self.calibrate()
        self.assertEqual([r.steps for r in self.series(DOWN, 100) if r.steps], [-1])
        self.idle(self.series(FRONT, 2))
        self.idle(self.series(UP, 24))
        self.idle(self.series(FRONT, 14))
        self.assertEqual([r.steps for r in self.series(UP, 60) if r.steps], [1])

    def test_return_stops_immediately_even_if_due(self):
        self.calibrate()
        self.controller.options.interval = 0.02
        self.assertEqual(self.series(DOWN, 20)[-1].steps, -1)
        self.assertEqual(self.frame(FRONT).steps, 0)
        self.idle(self.series(FRONT, 15))
        self.assertEqual(self.series(UP, 20)[-1].steps, 1)
        self.idle(self.series(DOWN, 20))  # Reversing without returning to neutral.

    def test_side_hold_toggle_once_until_centered(self):
        self.calibrate()
        self.idle(self.series(LEFT, 65))
        self.assertTrue(self.controller.paused)
        self.idle(self.series(None, 6))
        self.idle(self.series(LEFT, 35))
        self.assertTrue(self.controller.paused)
        self.idle(self.series(FRONT, 10))
        self.idle(self.series(DOWN, 20))
        self.idle(self.series(RIGHT, 60))
        self.assertFalse(self.controller.paused)
        self.idle(self.series(DOWN, 20))
        self.idle(self.series(FRONT, 14))
        self.assertIn(-1, [r.steps for r in self.series(DOWN, 20)])

    def test_short_interrupted_or_disabled_side_hold(self):
        self.calibrate()
        for p in (RIGHT, LEFT, RIGHT, None, RIGHT, FRONT):
            self.idle(self.series(p, 14))
        self.assertFalse(self.controller.paused)
        self.controller.options.tilt = False
        self.idle(self.series(Pose(12, 0, 26), 50))
        self.assertFalse(self.controller.paused)

    def test_gap_or_clock_reset_while_scrolling_requires_recenter(self):
        for gap in (0.5, -1):
            with self.subTest(gap=gap):
                self.controller.calibrate()
                self.calibrate()
                self.assertIn(-1, [r.steps for r in self.series(DOWN, 20)])
                self.assertEqual(self.frame(DOWN, dt=gap).steps, 0)
                self.idle(self.series(DOWN, 20))
                self.idle(self.series(FRONT, 12))
                self.assertIn(1, [r.steps for r in self.series(UP, 20)])

    def test_missing_multiple_invalid_and_sideways_stop_motion(self):
        for pose, reason in ((None, 'missing'), (None, 'multiple'),
                             (Pose(float('nan'), 0, 0), 'missing'),
                             (Pose(9, float('inf'), 0), 'missing'),
                             (Pose(9, 24, 0), 'align'), (Pose(30, 0, 0), 'align'),
                             (Pose(9, 0, 18), 'align')):
            with self.subTest(pose=pose, reason=reason):
                self.controller.calibrate()
                self.calibrate()
                self.assertIn(-1, [r.steps for r in self.series(DOWN, 20)])
                r = self.frame(pose, reason=reason)
                self.assertEqual((r.state, r.steps), (reason, 0))
                self.idle(self.series(DOWN, 25))
                self.idle(self.series(FRONT, 15))
                self.assertIn(-1, [r.steps for r in self.series(DOWN, 20)])

    def test_manual_pause_and_resume_while_head_is_down(self):
        self.calibrate()
        self.assertIn(-1, [r.steps for r in self.series(DOWN, 20)])
        self.controller.toggle()
        self.idle(self.series(DOWN, 24))
        self.controller.toggle()
        self.idle(self.series(DOWN, 24))
        self.idle(self.series(FRONT, 14))
        self.assertIn(-1, [r.steps for r in self.series(DOWN, 24)])

    def test_max_continuous_run_then_rearm(self):
        self.calibrate()
        readings = self.series(DOWN, int(self.controller.MAX_RUN / 0.05) + 35)
        self.assertIn(-1, [r.steps for r in readings[:25]])
        self.idle(readings[-22:])
        self.idle(self.series(FRONT, 12))
        self.assertIn(-1, [r.steps for r in self.series(DOWN, 24)])

    def test_explicit_recalibration_discards_old_motion(self):
        self.calibrate()
        self.assertIn(-1, [r.steps for r in self.series(DOWN, 24)])
        self.controller.calibrate()
        self.calibrate(DOWN)
        self.idle(self.series(DOWN, 25))
        self.assertIn(1, [r.steps for r in self.series(FRONT, 24)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
