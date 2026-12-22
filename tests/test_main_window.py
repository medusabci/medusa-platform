"""Platform starts: the main window builds every panel for a signed-in
account, with no internet, and closes saving its config. It never waits for
the network.

The window is also where everything the user must see ends up (logs.py,
errors.py): the tests read its log panel and record its dialogs, and the
first two fail on any error.
"""

import logging
import logging.handlers
import sys
import threading
import time
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QDialog

from medusa_platform import api_client
from medusa_platform import config_store
from medusa_platform import constants
from medusa_platform import errors
from medusa_platform import logs
from medusa_platform.accounts_manager import AccountsManager
from medusa_platform.gui import main_window
from medusa_platform.gui.qt_widgets import dialogs

# The requests Platform makes on its own at start
CHECKS_AT_START = ('on_platform_versions', 'on_app_versions')


@pytest.fixture
def reported(monkeypatch):
    """Records what the main window shows the user, instead of showing it:
    the errors that reach it and its dialogs."""
    reported = {'errors': [], 'dialogs': []}
    show_error = main_window.GuiMainClass.show_error

    def record_error(self, error_report):
        reported['errors'].append(error_report)
        show_error(self, error_report)

    def error_dialog(message, title, **kwargs):
        reported['dialogs'].append(message)

    def exec_dialog(self):
        # A modal dialog would block the test forever
        reported['dialogs'].append(self.windowTitle())
        return 0

    monkeypatch.setattr(main_window.GuiMainClass, 'show_error', record_error)
    monkeypatch.setattr(dialogs, 'error_dialog', error_dialog)
    monkeypatch.setattr(QDialog, 'exec', exec_dialog)
    monkeypatch.setattr(QDialog, 'exec_', exec_dialog)
    # No error of another test counts as a repeat of this one's
    errors._counts.clear()
    yield reported
    # A window that a failed test didn't close shows nothing more
    logs.show_in(None)


@pytest.fixture
def hooks(monkeypatch):
    """Platform's hooks for uncaught exceptions (errors.catch_uncaught),
    restored after the test."""
    monkeypatch.setattr(sys, 'excepthook', sys.excepthook)
    monkeypatch.setattr(threading, 'excepthook', threading.excepthook)
    errors.catch_uncaught()


def as_qt_does(method):
    """Calls a method the way Qt calls a slot: an exception it raises goes
    to the hooks, not to the caller."""
    QTimer.singleShot(0, method)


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
        # A short event loop, as Platform runs them: an exception in a slot
        # goes to the hooks. processEvents() would raise it here instead
        loop = QEventLoop()
        QTimer.singleShot(10, loop.quit)
        loop.exec()


def panel(window):
    """The lines of the window's log panel."""
    text = window.log_panel_widget.text_log.toPlainText()
    return [line.strip().removeprefix('>> ') for line in text.splitlines()]


def wait_for_records(window):
    """Waits until every record logged so far for the user reaches the
    window: they are queued to its thread (logs.show_in)."""
    marker = '#test: records shown %i#' % time.monotonic_ns()
    logs.get_logger(__name__).info(marker, show=True)
    wait_until(lambda: marker in panel(window),
               'the records did not reach the window')


def signed_in(medusabci):
    medusabci.add_account(1, 'test_user', 'test@example.org', 'password')
    accounts = AccountsManager()
    accounts.sign_in('test@example.org', 'password')
    return accounts


def describe(error_reports):
    return '\n\n'.join(f'{report.message}\n{report.details}'
                       for report in error_reports)


def test_main_window_starts_and_closes(qapp, reported, answered, medusabci):
    accounts = signed_in(medusabci)

    window = main_window.GuiMainClass(accounts)
    # The studies panel is built only in study mode
    window.change_study_mode()
    # Offline, the checks at start fail at once, and say nothing
    wait_until(lambda: set(CHECKS_AT_START) <= set(answered),
               'the checks at start did not answer')
    wait_for_records(window)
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
    wait_for_records(window)
    lines = panel(window)
    window.close()

    assert not reported['errors'], describe(reported['errors'])
    assert not reported['dialogs'], reported['dialogs']
    assert not any('Couldn' in line for line in lines)


def fail_in_worker(message):
    """An error in a worker thread, as in the LSL or plot workers."""
    def fail():
        try:
            raise RuntimeError(message)
        except RuntimeError as error:
            errors.report(error, doing='reading the signal')
    thread = threading.Thread(target=fail)
    thread.start()
    thread.join()


def fail_in_gui_thread(message):
    """An error in the GUI thread, as when the user clicks a button."""
    try:
        raise RuntimeError(message)
    except RuntimeError as error:
        errors.report(error)


def test_where_an_error_happens_decides_where_it_shows(qapp, reported,
                                                       medusabci):
    window = main_window.GuiMainClass(signed_in(medusabci))

    # A worker thread: a line in the log panel, no dialog
    fail_in_worker('the amplifier vanished')
    wait_until(lambda: reported['errors'], 'the error did not arrive')
    assert not reported['dialogs']
    assert any('Something went wrong while reading the signal.' in line
               for line in panel(window))
    assert 'Traceback' in reported['errors'][0].details

    # The GUI thread: a dialog too
    fail_in_gui_thread('the button failed')
    wait_until(lambda: len(reported['errors']) == 2,
               'the error did not arrive')
    window.close()
    assert len(reported['dialogs']) == 1
    assert 'the button failed' in reported['dialogs'][0]


def test_the_same_error_again_updates_its_line(qapp, reported, medusabci):
    window = main_window.GuiMainClass(signed_in(medusabci))
    for _ in range(3):
        fail_in_worker('no signal from EEG')
    wait_until(lambda: len(reported['errors']) == 3,
               'the errors did not arrive')
    lines = [line for line in panel(window) if 'no signal from EEG' in line]
    window.close()
    assert len(lines) == 1
    assert lines[0].endswith('(x3)')


def test_a_run_is_interrupted_only_by_the_user_or_the_app(qapp, reported,
                                                          medusabci):
    window = main_window.GuiMainClass(signed_in(medusabci))
    window.run_state.value = constants.RUN_STATE_RUNNING
    window.watch_app()

    # Platform's own problems: the log panel, as they happen
    fail_in_worker('a plot could not be drawn')
    wait_until(lambda: reported['errors'], 'the error did not arrive')
    assert not reported['dialogs']
    assert any('a plot could not be drawn' in line for line in panel(window))

    # Something the experimenter does in Platform: a dialog
    fail_in_gui_thread('stop failed')
    wait_until(lambda: len(reported['errors']) == 2,
               'the error did not arrive')
    assert len(reported['dialogs']) == 1

    # When the run ends, one more line sums up what only went to the panel
    window.run_state.value = constants.RUN_STATE_FINISHED
    window.watch_app()
    wait_until(lambda: '1 problem during this run, see above.' in
               panel(window), 'the run was not summed up')
    # The app closes, so the window can
    window.run_state.value = constants.RUN_STATE_READY
    window.close()


def test_an_app_that_dies_is_noticed(qapp, reported, medusabci):
    window = main_window.GuiMainClass(signed_in(medusabci))
    # As after a crash, or after ending it from Task Manager
    window.app_state.value = constants.APP_STATE_ON
    window.apps_panel_widget.app_process = SimpleNamespace(
        is_alive=lambda: False, exitcode=1)

    window.watch_app()
    wait_until(lambda: reported['errors'], 'the dead app was not reported')
    state = window.app_state.value
    window.close()

    assert any('The app has stopped.' in dialog and 'exit code 1' in dialog
               for dialog in reported['dialogs'])
    assert state == constants.APP_STATE_OFF
    assert window.apps_panel_widget.app_process is None


def test_an_error_is_shown_once_every_time(qapp, reported, hooks,
                                           medusabci):
    """A panel has one route to report an error: with two (its own dialog
    and the main window's), the user got two dialogs for one mistake. And
    making the same mistake again shows it again."""
    hint = ('Select an element of the tree first: the new one is created '
            'inside it.')
    window = main_window.GuiMainClass(signed_in(medusabci))
    window.change_study_mode()

    # A hint: creating a study element with nothing selected in the tree
    as_qt_does(window.studies_panel_widget.on_create_element)
    wait_until(lambda: reported['errors'], 'the hint did not arrive')
    wait_for_records(window)
    assert reported['dialogs'] == [hint]
    assert reported['errors'][0].expected

    # The user closes the dialog and tries again, at once
    as_qt_does(window.studies_panel_widget.on_create_element)
    wait_until(lambda: len(reported['errors']) == 2,
               'the second time, nothing happened')
    wait_for_records(window)
    window.close()
    assert reported['dialogs'] == [hint, hint]


def test_what_an_app_tells_the_user_reaches_the_log_panel(qapp, reported,
                                                          medusabci):
    """An app tells the user things as Platform does, with show=True. In
    the app's process, each record goes to the main window through the
    queue they share, and the log panel shows it: coloured by its level or
    with its own style, a repeat counted, a named line updated in place."""
    window = main_window.GuiMainClass(signed_in(medusabci))

    # What the app logs, kept as its process would (here, the same process)
    logger = logs.get_logger('test_app.main')
    in_the_app = logging.handlers.BufferingHandler(capacity=100)
    logger.logger.addHandler(in_the_app)
    logger.logger.propagate = False
    try:
        for _ in range(3):
            logger.warning('No signal from %s. Trying to reconnect...',
                           'EEG', show=True)
        logger.info('Unity is ready', show=True,
                    style={'font-style': 'italic'})
        logger.info('Saving: %i%%', 45, show=True, line='saving')
        logger.info('Saving: %i%%', 90, show=True, line='saving')
        # Only for the file: not shown
        logger.info('Sent the settings to Unity')
    finally:
        logger.logger.removeHandler(in_the_app)
        logger.logger.propagate = True
    # ... and sent as logs.configure_child() does: through the queue the
    # app's process shares with the window
    to_window = logs._ToMainProcess(window.interface_queue)
    for record in in_the_app.buffer:
        to_window.handle(record)
    wait_until(lambda: 'Saving: 90%' in panel(window),
               "the app's lines did not reach the log panel")
    wait_for_records(window)
    lines = panel(window)
    html = window.log_panel_widget.text_log.toHtml()
    window.close()

    assert lines[-4:-1] == ['No signal from EEG. Trying to reconnect... (x3)',
                            'Unity is ready', 'Saving: 90%']
    assert not any('Sent the settings' in line for line in lines)
    assert 'italic' in html
