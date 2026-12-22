"""Starts MEDUSA Platform: ``python -m medusa_platform``, which is what the
MEDUSA launcher runs.

Nothing here runs in the apps' processes: multiprocessing doesn't re-import a
package's __main__ in its children. Process-wide setup is in __init__.py.
"""

import logging
import sys

from medusa_platform import errors, logs

# First of all: whatever fails from here on is in the log (logs.py), and an
# exception nobody catches is reported (errors.py)
logs.configure()
errors.catch_uncaught()

from PySide6.QtWidgets import QApplication

from medusa_platform import paths, system
from medusa_platform.accounts_manager import AccountsManager
from medusa_platform.gui.main_window import GuiMainClass
from medusa_platform.gui.qt_widgets import dialogs
from medusa_platform.gui.user_profile import login

logger = logging.getLogger(__name__)


def sign_in(accounts_manager):
    """Shows the login dialog. Returns False if it is closed without
    logging in."""
    login_dialog = login.LoginDialog(accounts_manager)
    # TODO P18 step 3: the dialog's error_signal goes with the decorator
    login_dialog.error_signal.connect(
        lambda ex: errors.report(ex.exception, doing='signing in'))
    login_dialog.exec()
    return login_dialog.success


def main():
    system.set_app_user_model_id()
    application = QApplication(sys.argv)
    application.setStyle("WindowsVista")
    # paths.py finds every location from the program folder: the folder
    # holding src/ (P1). A copy of the package anywhere else can't run
    if not (paths.program_dir() / 'pyproject.toml').is_file():
        logger.critical('No pyproject.toml in the program folder, %s',
                        paths.program_dir())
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
        logger.info('Signed in as %s%s', accounts_manager.account,
                    ', without internet'
                    if accounts_manager.signed_in_offline else '')
        try:
            main_window = GuiMainClass(accounts_manager)
        except Exception as error:
            # The window that would show it doesn't exist: show it here
            errors.use_queue(None)
            errors.report(error, doing='starting MEDUSA Platform')
            return 1
        logger.info('Main window open')
        exit_code = application.exec()
        logger.info('Main window closed')
        if accounts_manager.signed_in:
            # Closed by the user
            break
    logger.info('MEDUSA Platform closed, exit code %s', exit_code)
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
