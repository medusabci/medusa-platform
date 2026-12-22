"""Platform starts: the main window builds every panel for a signed-in
account, with no internet, and closes saving its config.

Panels catch their own errors (exceptions.error_handler) and only log them,
so a broken panel does not crash Platform. The test records every error the
window reports, and fails on any.
"""

import time

import pytest
from PySide6.QtWidgets import QApplication, QDialog

import config_store
import constants
from accounts_manager import AccountsManager
from gui import main_window
from user_session import UserSession

DRAINED = '#test: interface queue drained#'


@pytest.fixture
def reported(monkeypatch):
    """Records what the main window reports instead of showing it."""
    reported = {'errors': [], 'logs': [], 'dialogs': []}

    def handle_exception(self, ex, mode='log'):
        reported['errors'].append(ex)

    def print_log(self, msg, style=None, mode='append'):
        reported['logs'].append(msg)

    def exec_dialog(self):
        # A modal dialog would block the test forever
        reported['dialogs'].append(self.windowTitle())
        return 0

    monkeypatch.setattr(main_window.GuiMainClass, 'handle_exception',
                        handle_exception)
    monkeypatch.setattr(main_window.GuiMainClass, 'print_log', print_log)
    monkeypatch.setattr(QDialog, 'exec', exec_dialog)
    monkeypatch.setattr(QDialog, 'exec_', exec_dialog)
    return reported


def wait_for_queue(window, reported, timeout=10):
    """Waits until every message queued so far reaches the window. Panels
    report errors through a queue that a thread reads (MedusaInterface)."""
    window.medusa_interface.log(DRAINED)
    deadline = time.monotonic() + timeout
    while DRAINED not in reported['logs']:
        assert time.monotonic() < deadline, 'the interface queue did not drain'
        QApplication.processEvents()
        time.sleep(0.01)


def describe(errors):
    return '\n\n'.join(
        f'{getattr(ex, "origin", "?")}: {getattr(ex, "traceback", ex)}'
        for ex in errors)


def test_main_window_starts_and_closes(qapp, reported):
    accounts = AccountsManager()
    session = UserSession()
    session.user_info = {'id': 1, 'alias': 'test_user', 'name': 'Test',
                         'email': 'test@example.org'}
    accounts.sign_in(session)

    window = main_window.GuiMainClass(accounts)
    # The studies panel is built only in study mode
    window.change_study_mode()
    wait_for_queue(window, reported)
    window.close()

    assert not reported['errors'], describe(reported['errors'])
    assert not reported['dialogs'], reported['dialogs']
    gui_config = config_store.read(
        accounts.config_file(constants.GUI_CONFIG_FILE),
        constants.GUI_CONFIG_VERSION)
    assert gui_config['study_mode'] is True
