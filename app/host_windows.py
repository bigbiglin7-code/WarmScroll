"""Windows layer: single instance, error dialog, data folder, wheel and target."""
import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path

from target import over_page
from wininput import Hotkeys, Wheel

# The portable build keeps its data next to the program.
DATA = Path(__file__).resolve().parents[1]/'runtime'
INPUT_HELP = 'Windows 未接受滚轮输入。请在普通权限的窗口中使用。'


class Instance:
    """Named event shared by every copy. A second start only wakes the first."""
    def __init__(self, name=r'Local\WarmScrollMain_20261229'):
        kernel = self.kernel = ct.WinDLL('kernel32', use_last_error=True)
        kernel.CreateEventW.argtypes = (wt.LPVOID, wt.BOOL, wt.BOOL, wt.LPCWSTR)
        kernel.CreateEventW.restype = wt.HANDLE
        kernel.SetEvent.argtypes = (wt.HANDLE,)
        kernel.WaitForSingleObject.argtypes = (wt.HANDLE,wt.DWORD)
        kernel.CloseHandle.argtypes = (wt.HANDLE,)
        self.wake = kernel.CreateEventW(None,False,False,name)
        self.first = not (self.wake and ct.get_last_error()==183)
        if self.first:
            ct.windll.shell32.SetCurrentProcessExplicitAppUserModelID('WarmScroll.Desktop.1')
        else:
            kernel.SetEvent(self.wake)
            self.close()

    def woken(self):
        return bool(self.wake) and self.kernel.WaitForSingleObject(self.wake,0)==0

    def close(self):
        if self.wake:
            self.kernel.CloseHandle(self.wake)
            self.wake = None


def camera_allowed(parent):
    return True  # Windows has no prompt for desktop apps.


def input_allowed(parent):
    return True


def fatal(text):
    ct.windll.user32.MessageBoxW(None,text,'暖页',0x10)
