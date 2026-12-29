"""Test Wheel output with a real EDIT control on a private, inactive desktop.

The test replaces SendInput. It has no target HWND and is unsuitable for
isolation. Only the test's invisible EDIT receives WM_MOUSEWHEEL directly.
This verifies direction and scrolling but cannot test system input routing.
"""

import ctypes as ct
from ctypes import wintypes as wt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import uuid

if sys.platform != "win32":
    raise unittest.SkipTest("Windows input APIs are required")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import wininput as win


_user = ct.WinDLL("user32", use_last_error=True)
_kernel = ct.WinDLL("kernel32", use_last_error=True)


def _fn(name, returns, *args, lib=_user):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = returns
    return fn


create = _fn("CreateDesktopW", wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR, wt.LPVOID,
             wt.DWORD, wt.DWORD, wt.LPVOID)
thread_id = _fn("GetCurrentThreadId", wt.DWORD, lib=_kernel)
current = _fn("GetThreadDesktop", wt.HANDLE, wt.DWORD)
attach = _fn("SetThreadDesktop", wt.BOOL, wt.HANDLE)
close = _fn("CloseDesktop", wt.BOOL, wt.HANDLE)
make_edit = _fn("CreateWindowExW", wt.HWND, wt.DWORD, wt.LPCWSTR, wt.LPCWSTR,
                wt.DWORD, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.HWND,
                wt.HMENU, wt.HINSTANCE, wt.LPVOID)
destroy = _fn("DestroyWindow", wt.BOOL, wt.HWND)
message = _fn("SendMessageW", ct.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

WM_MOUSEWHEEL = 0x020A
EM_GETFIRSTVISIBLELINE = 0x00CE
EM_LINESCROLL = 0x00B6


def _checked(result):
    if not result:
        raise ct.WinError(ct.get_last_error())
    return result


class PrivateEditTests(unittest.TestCase):
    def test_native_scroll(self):
        # Windows lets the user turn wheel scrolling off completely.
        lines = wt.UINT()
        if _user.SystemParametersInfoW(0x0068, 0, ct.byref(lines), 0) and lines.value == 0:
            self.skipTest("Mouse wheel scrolling is disabled")
        # Windows requires a thread that has not created any windows.
        with ThreadPoolExecutor(max_workers=1) as pool:
            before, down, up = pool.submit(self._run_in_private_desktop).result()
        self.assertGreater(down, before)
        self.assertLess(up, down)
        self.assertEqual(up, before)

    def _run_in_private_desktop(self):
        previous = _checked(current(thread_id()))
        # READOBJECTS, CREATEWINDOW, WRITEOBJECTS only. No SWITCHDESKTOP access.
        desktop = _checked(create("WarmScroll_" + uuid.uuid4().hex, None, None,
                                  0, 0x0001 | 0x0002 | 0x0080, None))
        try:
            _checked(attach(desktop))
            try:
                self.assertEqual(current(thread_id()), desktop)
                lines = "\r\n".join(f"Sample line {i}" for i in range(1500))
                # WS_POPUP | WS_VSCROLL | ES_MULTILINE | ES_AUTOVSCROLL.
                # No WS_VISIBLE, no ShowWindow, no focus change.
                edit = _checked(make_edit(0, "EDIT", lines, 0x80200044, 0, 0,
                                          480, 360, None, None, None, None))
                try:
                    return self._check_scroll(edit)
                finally:
                    _checked(destroy(edit))
            finally:
                _checked(attach(previous))
        finally:
            _checked(close(desktop))

    def _check_scroll(self, edit):
        def forward(count, buf, size):
            event = ct.cast(buf, ct.POINTER(win._Input)).contents
            self.assertEqual((count, size, event.type, event.mi.dwFlags),
                             (1, ct.sizeof(win._Input), 0, 0x0800))
            wparam = (event.mi.mouseData & 0xFFFF) << 16
            message(edit, WM_MOUSEWHEEL, wparam, 0)
            return 1

        def first():
            return message(edit, EM_GETFIRSTVISIBLELINE, 0, 0)

        message(edit, EM_LINESCROLL, 0, 500)
        with patch.object(win, "_send_input", forward), patch.object(win, "_get_state", lambda key: 0):
            self.assertIs(win._send_input, forward)
            wheel = win.Wheel()
            before = first()
            self.assertTrue(wheel.send(-1))
            down = first()
            self.assertTrue(wheel.send(1))
            return before, down, first()


if __name__ == "__main__":
    unittest.main(verbosity=2)
