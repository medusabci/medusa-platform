"""Starts MEDUSA Platform: ``python -m medusa_platform``, which is what the
MEDUSA launcher runs.

Nothing here runs in the apps' processes: multiprocessing doesn't re-import a
package's __main__ in its children. Process-wide setup is in __init__.py.
"""

import sys

from PySide6.QtWidgets import QApplication

from medusa_platform import paths, system
from medusa_platform.accounts_manager import AccountsManager
from medusa_platform.gui.main_window import GuiMainClass
from medusa_platform.gui.qt_widgets import dialogs
from medusa_platform.gui.user_profile import login


def sign_in(accounts_manager):
    """Shows the login dialog. Returns False if it is closed without
    logging in."""
    login_dialog = login.LoginDialog(accounts_manager)
    login_dialog.error_signal.connect(
        lambda ex: dialogs.error_dialog(str(ex), 'Error'))
    login_dialog.exec()
    return login_dialog.success


def main():
    system.set_app_user_model_id()
    application = QApplication(sys.argv)
    application.setStyle("WindowsVista")
    # paths.py finds every location from the program folder: the folder
    # holding src/ (P1). A copy of the package anywhere else can't run
    if not (paths.program_dir() / 'pyproject.toml').is_file():
        dialogs.error_dialog(
            "MEDUSA Platform can't find its program folder, so it can't run "
            "from here. Install it with the MEDUSA installer, or run it from "
            "a clone of its repository (README.md).", 'MEDUSA Platform')
        return 1
    accounts_manager = AccountsManager()
    # Every main window belongs to one account. Signing out (or removing the
    # account) closes it, and another account can sign in
    exit_code = 0
    while accounts_manager.signed_in or sign_in(accounts_manager):
        main_window = GuiMainClass(accounts_manager)
        exit_code = application.exec()
        if accounts_manager.signed_in:
            # Closed by the user
            break
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
