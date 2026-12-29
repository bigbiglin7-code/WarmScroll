"""macOS layer: permissions, error dialog, data folder, wheel, hotkeys and target."""
import ctypes as ct
from pathlib import Path
import os
import subprocess
import sys

# An installed .app must not write inside itself.
DATA = Path.home()/'Library'/'Application Support'/'WarmScroll'
SETTINGS = '「系统设置 › 隐私与安全性 › {}」'
INPUT_HELP = '请在' + SETTINGS.format('辅助功能') + '里打开 WarmScroll，然后重开暖页。'


class Point(ct.Structure):
    _fields_ = [('x', ct.c_double), ('y', ct.c_double)]


class Rect(ct.Structure):
    _fields_ = [(k, ct.c_double) for k in ('x', 'y', 'w', 'h')]


_lib = ct.CDLL('/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices')
_cf = ct.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')


def _fn(lib, name, returns, *args):
    fn = getattr(lib, name)
    fn.restype = returns
    fn.argtypes = args
    return fn


_ref = ct.c_void_p
_release = _fn(_cf, 'CFRelease', None, _ref)
_count = _fn(_cf, 'CFArrayGetCount', ct.c_long, _ref)
_item = _fn(_cf, 'CFArrayGetValueAtIndex', _ref, _ref, ct.c_long)
_value = _fn(_cf, 'CFDictionaryGetValue', _ref, _ref, _ref)
_number = _fn(_cf, 'CFNumberGetValue', ct.c_bool, _ref, ct.c_long, _ref)
_rect = _fn(_lib, 'CGRectMakeWithDictionaryRepresentation', ct.c_bool, _ref, ct.POINTER(Rect))
_event = _fn(_lib, 'CGEventCreate', _ref, _ref)
_location = _fn(_lib, 'CGEventGetLocation', Point, _ref)
_windows = _fn(_lib, 'CGWindowListCopyWindowInfo', _ref, ct.c_uint32, ct.c_uint32)
_scroll = _fn(_lib, 'CGEventCreateScrollWheelEvent2', _ref, _ref, ct.c_uint32, ct.c_uint32,
              ct.c_int32, ct.c_int32, ct.c_int32)
_post = _fn(_lib, 'CGEventPost', None, ct.c_uint32, _ref)
_flags = _fn(_lib, 'CGEventSourceFlagsState', ct.c_uint64, ct.c_int32)
_key = _fn(_lib, 'CGEventSourceKeyState', ct.c_bool, ct.c_int32, ct.c_uint16)
_may_post = _fn(_lib, 'CGPreflightPostEventAccess', ct.c_bool)
_ask_post = _fn(_lib, 'CGRequestPostEventAccess', ct.c_bool)

LINES = 3  # Lines per step, close to one Windows wheel detent.
MODIFIERS = 0x20000 | 0x40000 | 0x80000 | 0x100000  # Shift, Control, Option, Command
KEYS = {'F8': 100, 'F9': 101}


def _int(info, key):
    number = _value(info, _ref.in_dll(_lib, key))
    out = ct.c_int64(-1)
    if number:
        _number(number, 4, ct.byref(out))  # kCFNumberSInt64Type
    return out.value


def over_page():
    """True above an ordinary window of another app. Menus, Dock and overlays are ignored."""
    event = _event(None)
    if not event:
        return False
    pos = _location(event)
    _release(event)
    windows = _windows(1 | 16, 0)  # On screen, without desktop elements, front to back.
    if not windows:
        return False
    try:
        for i in range(_count(windows)):
            info = _item(windows, i)
            own = _int(info, 'kCGWindowOwnerPID') == os.getpid()
            if not own and _int(info, 'kCGWindowLayer') != 0:
                continue
            bounds = _value(info, _ref.in_dll(_lib, 'kCGWindowBounds'))
            r = Rect()
            if (bounds and _rect(bounds, ct.byref(r))
                    and r.x <= pos.x < r.x+r.w and r.y <= pos.y < r.y+r.h):
                return not own
        return False
    finally:
        _release(windows)


class Wheel:
    def send(self, steps):
        """Positive scrolls up. Skips while a modifier is held, False when not permitted."""
        if type(steps) is not int or abs(steps) > 100 or not _may_post():
            return False
        if not steps or _flags(0) & MODIFIERS:
            return True
        event = _scroll(None, 1, 1, steps*LINES, 0, 0)  # kCGScrollEventUnitLine
        if not event:
            return False
        _post(0, event)
        _release(event)
        return True


class Hotkeys:
    """Polled from the window timer. Never blocks the key for other apps."""
    def __init__(self):
        self._pressed = {}

    def register(self):
        self._pressed = {name: _key(0, code) for name, code in KEYS.items()}
        return dict.fromkeys(KEYS, True)

    def poll(self):
        events = []
        for name, was_down in self._pressed.items():
            down = _key(0, KEYS[name])
            if down and not was_down:
                events.append(name)
            self._pressed[name] = down
        return events

    def close(self):
        self._pressed.clear()


class Instance:
    """Launch Services already keeps a single copy of an .app running."""
    first = True

    def woken(self):
        return False

    def close(self):
        pass


def _tell(parent, title, text):
    from PySide6.QtWidgets import QMessageBox
    QMessageBox.information(parent, title, text)


def camera_allowed(parent):
    """Show the system camera prompt from the app itself. The worker cannot show it."""
    if not getattr(sys, 'frozen', False):
        return True  # From source, the terminal owns the permission.
    from PySide6.QtCore import QCameraPermission, QCoreApplication, QEventLoop, Qt
    app = QCoreApplication.instance()
    status = app.checkPermission(QCameraPermission())
    if status == Qt.PermissionStatus.Undetermined:
        loop = QEventLoop()
        app.requestPermission(QCameraPermission(), parent, lambda *_: loop.quit())
        loop.exec()
        status = app.checkPermission(QCameraPermission())
    if status == Qt.PermissionStatus.Granted:
        return True
    _tell(parent, '还不能使用摄像头', '请在' + SETTINGS.format('摄像头') +
          '里打开 WarmScroll，然后重开暖页。')
    return False


def input_allowed(parent):
    if _may_post():
        return True
    _ask_post()  # Adds the app to the Accessibility list and shows the system prompt.
    if _may_post():
        return True
    _tell(parent, '还差一步才能控制滚动', '暖页需要「辅助功能」权限，才能替你滚动页面。\n\n' + INPUT_HELP)
    return False


def fatal(text):
    subprocess.run(['/usr/bin/osascript', '-e', 'on run argv', '-e',
                    'display alert "暖页" message (item 1 of argv) as critical',
                    '-e', 'end run', text], check=False)
