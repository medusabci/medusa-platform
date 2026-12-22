"""Platform starts: the main window builds every panel for a signed-in
account, with no internet, and closes saving its config. It never waits for
the network.

Panels catch their own errors (exceptions.error_handler) and only log them,
so a broken panel does not crash Platform. The tests record every error the
window reports, and fail on any.
"""

import threading
import time

import pytest
from PySide6.QtWidgets import QApplication, QDialog

from medusa_platform import api_client
from medusa_platform import config_store
from medusa_platform import constants
from medusa_platform.accounts_manager import AccountsManager
from medusa_platform.gui import main_window

DRAINED = '#test: interface queue drained#'
# The requests Platform makes on its own at start
CHECKS_AT_START = ('on_platform_versions', 'on_app_versions')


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


@pytest.fixture
def answered(monkeypatch):
    """Records which checks at start got their answer to the window."""
    answered = []
    for name in CHECKS_AT_START:
        def record(self, *args, _check=getattr(main_window.GuiMainClass, name),
                   _name=name):
            answered.append(_name)
            return _check(self, *args)
        monkeypatch.setattr(main_window.GuiMainClass, name, record)
    return answered


def wait_until(condition, what, timeout=10):
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, what
        QApplication.processEvents()
        time.sleep(0.01)


def wait_for_queue(window, reported):
    """Waits until every message queued so far reaches the window. Panels
    report errors through a queue that a thread reads (MedusaInterface)."""
    window.medusa_interface.log(DRAINED)
    wait_until(lambda: DRAINED in reported['logs'],
               'the interface queue did not drain')


def signed_in(medusabci):
    medusabci.add_account(1, 'test_user', 'test@example.org', 'password')
    accounts = AccountsManager()
    accounts.sign_in('test@example.org', 'password')
    return accounts


def describe(errors):
    return '\n\n'.join(
        f'{getattr(ex, "origin", "?")}: {getattr(ex, "traceback", ex)}'
        for ex in errors)


def test_main_window_starts_and_closes(qapp, reported, answered, medusabci):
    accounts = signed_in(medusabci)

    window = main_window.GuiMainClass(accounts)
    # The studies panel is built only in study mode
    window.change_study_mode()
    # Offline, the checks at start fail at once, and say nothing
    wait_until(lambda: set(CHECKS_AT_START) <= set(answered),
               'the checks at start did not answer')
    wait_for_queue(window, reported)
    window.close()

    assert not reported['errors'], describe(reported['errors'])
    assert not reported['dialogs'], reported['dialogs']
    gui_config = config_store.read(
        accounts.config_file(constants.GUI_CONFIG_FILE),
        constants.GUI_CONFIG_VERSION)
    assert gui_config['study_mode'] is True


def test_the_window_never_waits_for_the_network(qapp, reported, answered,
                                                 medusabci, monkeypatch):
    """On a network that drops requests without answering, as hospital
    firewalls do, each request waits for its timeout. The window is built
    meanwhile, and the checks at start say nothing when they time out."""
    accounts = signed_in(medusabci)
    waiting = []
    released = threading.Event()

    def no_answer(self, method, url, **kwargs):
        waiting.append(url)
        released.wait(20)
        raise api_client.TimedOut(f'{url} did not answer')

    monkeypatch.setattr(api_client.ApiClient, 'request', no_answer)
    started = time.monotonic()
    window = main_window.GuiMainClass(accounts)
    built_in = time.monotonic() - started
    try:
        assert built_in < 10, f'the window waited {built_in:.0f} s'
        # Both checks at start (Platform releases, app versions) are waiting
        wait_until(lambda: len(waiting) == 2, 'the checks at start did not run')
        assert not answered
    finally:
        released.set()
    wait_until(lambda: set(CHECKS_AT_START) <= set(answered),
               'the checks at start did not answer')
    wait_for_queue(window, reported)
    window.close()

    assert not reported['errors'], describe(reported['errors'])
    assert not reported['dialogs'], reported['dialogs']
    assert not any('Couldn' in str(log) for log in reported['logs'])
