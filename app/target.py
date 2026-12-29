"""Skip our own controls, taskbar and desktop. Never move the pointer."""
import ctypes as ct
from ctypes import wintypes as wt
import os

user32 = ct.WinDLL('user32', use_last_error=True)
user32.WindowFromPoint.argtypes = (wt.POINT,)
user32.WindowFromPoint.restype = wt.HWND
user32.GetAncestor.argtypes = (wt.HWND, wt.UINT)
user32.GetAncestor.restype = wt.HWND
user32.GetWindowThreadProcessId.argtypes = (wt.HWND, ct.POINTER(wt.DWORD))
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.GetClassNameW.argtypes = (wt.HWND, wt.LPWSTR, ct.c_int)
user32.GetClassNameW.restype = ct.c_int
user32.GetCursorPos.argtypes = (ct.POINTER(wt.POINT),)
user32.GetCursorPos.restype = wt.BOOL


def over_page():
    pos = wt.POINT()
    if not user32.GetCursorPos(ct.byref(pos)):
        return False
    window = user32.WindowFromPoint(pos)
    if not window:
        return False
    root = user32.GetAncestor(window, 2) or window
    pid = wt.DWORD()
    if not user32.GetWindowThreadProcessId(root, ct.byref(pid)) or pid.value==os.getpid():
        return False
    name = ct.create_unicode_buffer(128)
    if not user32.GetClassNameW(root,name,len(name)):
        return False
    return name.value not in {'Shell_TrayWnd','Shell_SecondaryTrayWnd','Progman','WorkerW','#32768'}
