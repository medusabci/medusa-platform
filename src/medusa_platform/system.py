"""The only module that calls operating-system-specific APIs (TODO.md P10).
The rest of Platform is OS-independent: it asks this module instead.

Windows is the only supported OS today; on others these functions do nothing
or use Qt's portable equivalent.
"""

import sys
from pathlib import Path

from medusa_platform import constants

# Groups Platform's windows under one taskbar button, and matches the
# shortcuts the MEDUSA installer creates (medusa-installer I3). One per
# major, so majors installed side by side keep their own button.
APP_USER_MODEL_ID = f'GIB.MEDUSA.Platform.{constants.PLATFORM_MAJOR}'


def set_up_process():
    """Process-wide setup, for every process that imports Platform (its
    __init__.py calls it): the main process and the apps' processes.

    Under the MEDUSA launcher (medusa-platform-exe), Python runs inside
    medusa_platform.exe. Inside an environment, multiprocessing would start
    child processes with the base python.exe (bpo-35797), which does not
    work there. Instead they start through the launcher too, nested under
    "MEDUSA Platform" in Task Manager.
    """
    if sys.platform == 'win32' and Path(sys.executable).name.lower() not in \
            ('python.exe', 'pythonw.exe'):
        import multiprocessing.popen_spawn_win32
        multiprocessing.popen_spawn_win32.WINENV = False


def set_app_user_model_id():
    """Gives the process Platform's AppUserModelID (APP_USER_MODEL_ID), so
    Windows shows its windows as MEDUSA Platform, with its icon."""
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            APP_USER_MODEL_ID)


def open_folder(folder):
    """Opens a folder in the system's file manager, without a console."""
    # Imported here: every process imports this module, most without a GUI
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
