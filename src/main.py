import sys

from PySide6.QtWidgets import QApplication

from accounts_manager import AccountsManager
from gui.main_window import GuiMainClass
from gui.qt_widgets import dialogs
from gui.user_profile import login
from user_session import UserSession


def sign_in(accounts_manager):
    """Shows the login dialog. Returns False if it is closed without
    logging in."""
    user_session = UserSession()
    login_dialog = login.LoginDialog(user_session=user_session)
    login_dialog.error_signal.connect(
        lambda ex: dialogs.error_dialog(str(ex), 'Error'))
    login_dialog.exec()
    if not login_dialog.success:
        return False
    accounts_manager.sign_in(user_session)
    return True


if __name__ == '__main__':
    # Init QT application
    application = QApplication(sys.argv)
    application.setStyle("WindowsVista")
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
    sys.exit(exit_code)
