"""Windows 滚轮与非独占快捷键。所有调用均可在 GUI 线程完成。"""

import ctypes as ct
from ctypes import wintypes as wt


class _MouseInput(ct.Structure):
    _fields_ = [
        ("dx", wt.LONG),
        ("dy", wt.LONG),
        ("mouseData", wt.DWORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ct.c_size_t),
    ]


class _Input(ct.Structure):
    # MOUSEINPUT 是 INPUT 联合体中最大的成员，直接保留它即可满足对齐要求。
    _fields_ = [("type", wt.DWORD), ("mi", _MouseInput)]


_user32 = ct.WinDLL("user32", use_last_error=True)
_send_input = _user32.SendInput
_send_input.argtypes = (wt.UINT, ct.POINTER(_Input), ct.c_int)
_send_input.restype = wt.UINT
_get_state = _user32.GetAsyncKeyState
_get_state.argtypes = (ct.c_int,)
_get_state.restype = wt.SHORT

_MOUSEEVENTF_WHEEL = 0x0800
_WHEEL_DELTA = 120
_KEYS = {"F8": 0x77, "F9": 0x78}
_MODIFIERS = (0x11, 0x10, 0x12)  # Ctrl, Shift, Alt


def _down(vk: int) -> bool:
    return bool(_get_state(vk) & 0x8000)


class Wheel:
    def send(self, steps: int) -> bool:
        """正数向上，负数向下。零步或按住修饰键时安全跳过，失败返回 False。"""
        if type(steps) is not int:
            return False
        delta = steps * _WHEEL_DELTA
        if not -(1 << 31) <= delta < (1 << 31):
            return False
        if not steps or any(_down(vk) for vk in _MODIFIERS):
            return True  # 避免误触 Ctrl+滚轮缩放、Shift+滚轮横滚等组合操作。
        event = _Input()
        event.mi.mouseData = delta & 0xFFFFFFFF
        event.mi.dwFlags = _MOUSEEVENTF_WHEEL
        return _send_input(1, ct.byref(event), ct.sizeof(event)) == 1


class Hotkeys:
    """在 GUI 计时器里每 15–25 ms 轮询一次。按住不连发，不拦截其他程序的按键。"""

    def __init__(self):
        self._pressed: dict[str, bool] = {}

    def register(self) -> dict[str, bool]:
        # 先记下当前状态，启动时已经按住的键不算一次新操作。
        self._pressed = {name: _down(vk) for name, vk in _KEYS.items()}
        return dict.fromkeys(_KEYS, True)

    def poll(self) -> list[str]:
        events = []
        for name, was_down in self._pressed.items():
            is_down = _down(_KEYS[name])
            if is_down and not was_down:
                events.append(name)
            self._pressed[name] = is_down
        return events

    def close(self) -> None:
        self._pressed.clear()
