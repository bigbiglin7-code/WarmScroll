"""Pick the operating system layer. The rest of the app imports only this module."""
import sys

if sys.platform == 'win32':
    from host_windows import (DATA, INPUT_HELP, Hotkeys, Instance, Wheel, camera_allowed,
                              fatal, input_allowed, over_page)
else:
    from host_mac import (DATA, INPUT_HELP, Hotkeys, Instance, Wheel, camera_allowed,
                          fatal, input_allowed, over_page)
