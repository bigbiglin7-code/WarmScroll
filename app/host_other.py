"""Placeholder for systems without a native layer yet. Preview only, never scrolls."""
from pathlib import Path
import sys

# An installed .app must not write inside itself.
DATA = (Path.home()/'Library'/'Application Support'/'WarmScroll' if sys.platform=='darwin'
        else Path.home()/'.local'/'share'/'WarmScroll')
INPUT_HELP = '此系统暂时只能预览，还不能控制滚动。'


def over_page():
    return True


class Wheel:
    def send(self, steps):
        return False  # The window stops and shows INPUT_HELP.


class Hotkeys:
    def register(self):
        return {'F8': False, 'F9': False}

    def poll(self):
        return []

    def close(self):
        pass


class Instance:
    first = True

    def woken(self):
        return False

    def close(self):
        pass


def fatal(text):
    print(text,file=sys.stderr)
