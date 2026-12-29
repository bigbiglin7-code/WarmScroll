"""Isolated Windows tests. Neither keyboard states nor actual wheel input are used."""

import ctypes as ct
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

if sys.platform != "win32":
    raise unittest.SkipTest("Windows input APIs are required")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import wininput as win


class WinInputTests(unittest.TestCase):
    def setUp(self):
        self.state = {}
        self.received = []
        self.inject_result = 1
        self.state_calls = []

        def get_state(vk):
            self.state_calls.append(vk)
            return self.state.get(vk, 0)

        def receive(count, inputs, size):
            event = inputs[0]
            signed_delta = ct.c_int32(event.mi.mouseData).value
            mi = event.mi
            self.received.append((count, size, event.type, mi.dx, mi.dy,
                                  signed_delta, mi.dwFlags, mi.time, mi.dwExtraInfo))
            return self.inject_result

        # Match the native ABI. Never call the actual Windows SendInput or keyboard API.
        stub = ct.WINFUNCTYPE(win._send_input.restype, *win._send_input.argtypes)
        self.enterContext(patch.object(win, "_send_input", stub(receive)))
        self.enterContext(patch.object(win, "_get_state", get_state))
        self.wheel = win.Wheel()
        self.keys = win.Hotkeys()

    def test_input_layout(self):
        is64 = ct.sizeof(ct.c_void_p) == 8
        self.assertEqual(ct.sizeof(win._Input), 40 if is64 else 28)
        self.assertEqual(win._Input.mi.offset, 8 if is64 else 4)
        self.assertEqual(win._MouseInput.dwExtraInfo.offset, 24 if is64 else 20)

    def test_signed_wheel(self):
        for steps in (1, -1, 3, -4):
            self.assertTrue(self.wheel.send(steps))
            self.assertEqual(self.received[-1], (1, ct.sizeof(win._Input), 0, 0, 0,
                                                steps * 120, 0x800, 0, 0))
        self.assertEqual(len(self.received), 4)

    def test_rejected_input(self):
        self.inject_result = 0
        self.assertFalse(self.wheel.send(1))
        self.assertEqual(len(self.received), 1)

    def test_zero_and_invalid(self):
        self.assertTrue(self.wheel.send(0))
        for invalid in (0.5, True, 2**31, -(2**31)):
            self.assertFalse(self.wheel.send(invalid))
        self.assertFalse(self.received)

    def test_modifiers(self):
        for modifier in (0x11, 0x10, 0x12):
            self.state = {modifier: -32768}
            self.assertTrue(self.wheel.send(-1))
            self.assertFalse(self.received)
        self.state = {0x11: 1}
        self.assertTrue(self.wheel.send(-1))
        self.assertEqual(len(self.received), 1)

    def test_registration_and_close(self):
        self.assertEqual(self.keys.poll(), [])
        self.state[0x77] = -32768
        self.assertEqual(self.keys.register(), {"F8": True, "F9": True})
        self.assertEqual(self.keys.poll(), [])
        self.keys.close()
        self.keys.close()
        self.state_calls.clear()
        self.state[0x78] = -32768
        self.assertEqual(self.keys.poll(), [])
        self.assertEqual(self.state_calls, [])

    def test_edges_only(self):
        self.keys.register()
        self.state[0x77] = 1
        self.assertEqual(self.keys.poll(), [])
        self.state[0x77] = -32767
        self.assertEqual(self.keys.poll(), ["F8"])
        self.assertEqual(self.keys.poll(), [])
        self.state[0x78] = -32768
        self.assertEqual(self.keys.poll(), ["F9"])
        self.state.clear()
        self.assertEqual(self.keys.poll(), [])
        self.state = {0x77: -32768, 0x78: -32768}
        self.assertEqual(self.keys.poll(), ["F8", "F9"])
        self.assertEqual(set(self.state_calls), {0x77, 0x78})
        self.assertFalse(self.received)


if __name__ == "__main__":
    unittest.main(verbosity=2)
