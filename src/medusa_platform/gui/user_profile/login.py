# Built-in imports
import sys, os, json, traceback, webbrowser, pickle
# External imports
from PySide6.QtUiTools import loadUiType
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt
# Medusa imports
from medusa_platform import api_client
from medusa_platform.gui import background, gui_utils
from medusa_platform import exceptions
from medusa_platform import constants
from medusa_platform import paths

# Load the .ui files
ui_main_dialog = loadUiType(paths.resource('gui/ui_files/login_dialog.ui'))[0]


class LoginDialog(QtWidgets.QDialog, ui_main_dialog):
    """ Dialog for Login to MEDUSA
    """

    error_signal = QtCore.Signal(Exception)

    def __init__(self, accounts_manager, theme_colors=None, email=None):
        """ Class constructor

        Parameters
        ----------
        accounts_manager: accounts_manager.AccountsManager
            Signs in, online or without internet
        theme_colors: dict
            Dict with the theme colors
        email: str
            To sign in again to the account already signed in: its email,
            which can't be changed
        """
        super().__init__()
        self.setupUi(self)

        # Initialize the gui application
        self.dir = os.path.dirname(__file__)
        self.theme_colors = gui_utils.get_theme_colors('dark') if \
            theme_colors is None else theme_colors
        self.stl = gui_utils.set_css_and_theme(self, self.theme_colors)

        medusa_task_icon = QtGui.QIcon(
            paths.resource('gui/images/medusa_task_icon.png'))
        self.setWindowIcon(medusa_task_icon)
        self.setWindowTitle('Log in to MEDUSA©' if email is None else
                            'Sign in again')

        # Form entries
        self.lineEdit_email.setProperty("class", "login-entry")
        self.lineEdit_password.setProperty("class", "login-entry")
        self.lineEdit_password.setEchoMode(QtWidgets.QLineEdit.Password)
        if email is not None:
            self.lineEdit_email.setText(email)
            self.lineEdit_email.setReadOnly(True)
            self.lineEdit_password.setFocus()

        # Buttons
        self.pushButton_login.clicked.connect(self.on_button_login_clicked)
        # Show_password
        self.visibleIcon = gui_utils.get_icon(
            "visibility_login.svg",
            custom_color=self.theme_colors['THEME_BG_DARK'])
        self.hiddenIcon = gui_utils.get_icon(
            "visibility_login_off.svg",
            custom_color=self.theme_colors['THEME_BG_DARK'])
        self.togglepasswordAction = self.lineEdit_password.addAction(
            self.visibleIcon, QtWidgets.QLineEdit.TrailingPosition)
        # self.showPassAction.setCheckable(True)
        self.togglepasswordAction.triggered.connect(
            self.on_toggle_password_Action)
        self.password_shown = False

        # TODO: remember me button
        # self.radioButton_remember

        # Initialization
        self.accounts_manager = accounts_manager
        self.success = False
        self.signing_in = False
        self.login_text = self.pushButton_login.text()

        # Show
        self.setModal(True)
        self.show()

    @exceptions.error_handler(scope='general')
    def on_toggle_password_Action(self):
        if not self.password_shown:
            self.lineEdit_password.setEchoMode(QtWidgets.QLineEdit.Normal)
            self.password_shown = True
            self.togglepasswordAction.setIcon(self.hiddenIcon)
        else:
            self.lineEdit_password.setEchoMode(QtWidgets.QLineEdit.Password)
            self.password_shown = False
            self.togglepasswordAction.setIcon(self.visibleIcon)

    def handle_exception(self, mds_ex):
        # Send exception to gui main
        self.error_signal.emit(mds_ex)

    @exceptions.error_handler(scope='general')
    def on_button_login_clicked(self):
        """Signs in, in the background: on a network that never answers, the
        request waits for its timeout before signing in without internet"""
        email = self.lineEdit_email.text()
        password = self.lineEdit_password.text()
        self.set_signing_in(True)
        background.run(
            lambda: self.accounts_manager.sign_in(email, password),
            self.on_signed_in, parent=self)

    def set_signing_in(self, signing_in):
        self.signing_in = signing_in
        self.pushButton_login.setEnabled(not signing_in)
        self.pushButton_login.setText(
            'Signing in…' if signing_in else self.login_text)
        if signing_in:
            self.label_error_msg.setText('')

    @exceptions.error_handler(scope='general')
    def on_signed_in(self, offline, error):
        self.set_signing_in(False)
        if error is None:
            self.success = True
            self.close()
        elif isinstance(error, api_client.WebError):
            self.label_error_msg.setText(str(error))
        else:
            raise error

    @exceptions.error_handler(scope='general')
    def closeEvent(self, event):
        # Closing during a sign-in would leave it signed in, with no window
        if self.signing_in:
            event.ignore()
        else:
            event.accept()


if __name__ == '__main__':
    pass
