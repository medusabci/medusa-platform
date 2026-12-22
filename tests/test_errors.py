"""How errors are reported (errors.py, TODO.md P18): what the user reads, and
where they see it. A wrong rule here is silent: errors would be shown in the
wrong place, or not at all."""

import logging
import pickle
import sys
import threading

import pytest

from medusa_platform import api_client, errors, exceptions, logs


def raised(error):
    """The error with a traceback, as when it is caught."""
    try:
        raise error
    except Exception as caught:  # noqa: BLE001
        return caught


def report(expected=False, gui_thread=True, stopped=None, times=1):
    return errors.Report('m', '', expected, gui_thread, stopped, 'key',
                         times)


@pytest.fixture(autouse=True)
def fresh_counts():
    """No error of another test counts as a repeat of this one's."""
    errors._counts.clear()


def test_an_expected_error_says_what_to_do():
    error = errors.PlatformError('Select an app first.', details='no app')
    error_report = errors.describe(error)
    assert error_report.expected
    assert error_report.message == 'Select an app first.'
    assert error_report.details == 'no app'


def test_an_unexpected_error_says_what_platform_was_doing():
    error_report = errors.describe(raised(KeyError('fs')),
                                   doing='starting the app')
    assert not error_report.expected
    assert 'Something went wrong while starting the app.' in \
        error_report.message
    assert "KeyError: 'fs'" in error_report.message
    # The traceback is for the log and "Show details"
    assert 'Traceback' in error_report.details
    # One line for the log panel
    assert '\n' not in error_report.line


def test_a_report_names_what_stopped():
    error_report = errors.describe(errors.PlatformError('No signal from EEG.'),
                                   stopped=errors.APP)
    assert error_report.message == 'The app has stopped. No signal from EEG.'


def test_a_hint_raised_where_qt_calls_reads_as_raised(qapp, monkeypatch):
    """A dialog's accept(), which the OK button of its .ui file calls, raises
    a hint. PySide changes its text on the way to the hooks; the user must
    read it as it was raised."""
    from PySide6.QtCore import SIGNAL, SLOT, QEventLoop, QObject, QTimer
    from PySide6.QtWidgets import QDialog, QDialogButtonBox

    class Dialog(QDialog):
        def accept(self):
            raise errors.PlatformError("Enter the app's id.")

    caught = []
    monkeypatch.setattr(sys, 'excepthook',
                        lambda kind, error, tb: caught.append(error))
    dialog = Dialog()
    buttons = QDialogButtonBox(QDialogButtonBox.Ok, parent=dialog)
    # What setupUi() does with the connections of a .ui file
    QObject.connect(buttons, SIGNAL('accepted()'), dialog, SLOT('accept()'))
    # The user clicks: from the event loop. A click from Python would hand
    # the exception back to the caller instead of the hooks
    QTimer.singleShot(0, buttons.button(QDialogButtonBox.Ok).click)
    loop = QEventLoop()
    QTimer.singleShot(50, loop.quit)
    loop.exec()

    assert len(caught) == 1
    assert errors.describe(caught[0]).message == "Enter the app's id."


def test_requests_and_lsl_errors_are_expected_errors():
    assert issubclass(api_client.WebError, errors.PlatformError)
    assert errors.describe(exceptions.LSLStreamTimeout()).expected


def test_reports_and_expected_errors_cross_processes():
    # They travel through a multiprocessing queue, which pickles them
    error_report = errors.describe(raised(ValueError('x')),
                                   stopped=errors.APP)
    assert pickle.loads(pickle.dumps(error_report)) == error_report
    error = pickle.loads(pickle.dumps(exceptions.LSLStreamTimeout()))
    assert 'amplifier' in str(error)


def test_report_knows_the_gui_thread(qapp):
    assert errors.in_gui_thread()
    in_worker = []
    worker = threading.Thread(
        target=lambda: in_worker.append(errors.in_gui_thread()))
    worker.start()
    worker.join()
    assert in_worker == [False]


@pytest.mark.parametrize('error_report, run_in_progress, dialog', [
    # The GUI thread: the user did something
    (report(), False, True),
    (report(expected=True), False, True),
    # ... also during a run: the user is looking at Platform
    (report(), True, True),
    # A worker thread or the app's process: the log panel
    (report(gui_thread=False), False, False),
    (report(gui_thread=False, expected=True), False, False),
    # Something stopped: a dialog, except the plots during a run
    (report(gui_thread=False, stopped=errors.APP), True, True),
    (report(gui_thread=False, stopped=errors.PLOTS), False, True),
    (report(gui_thread=False, stopped=errors.PLOTS), True, False),
    # Again: a hint is shown every time, a bug only the first time
    (report(expected=True, times=2), False, True),
    (report(times=2), False, False),
])
def test_when_a_dialog_opens(error_report, run_in_progress, dialog):
    assert errors.opens_dialog(error_report, run_in_progress) is dialog


def test_the_same_error_again_is_counted(caplog):
    def fail():
        raise RuntimeError('the plot could not be drawn')

    def report_failure():
        try:
            fail()
        except RuntimeError as error:
            return errors.describe(error)

    reports = [report_failure() for _ in range(1000)]
    assert [r.times for r in reports[:3]] == [1, 2, 3]
    assert reports[1].line == 'Something went wrong. RuntimeError: the ' \
                              'plot could not be drawn (x2)'
    # A different error has its own count
    assert errors.describe(raised(ValueError('another'))).times == 1

    # The window gets every time, to count them; the log file the 1st,
    # 10th, 100th and 1000th
    shown = []
    logs.show_in(shown.append)
    try:
        with caplog.at_level(logging.ERROR, logger='medusa_platform.errors'):
            for error_report in reports:
                errors.send(error_report)
    finally:
        logs.show_in(None)
    assert len(shown) == 1000
    first_lines = [record.getMessage().splitlines()[0]
                   for record in caplog.records
                   if logs._not_every_repeat(record)]
    assert len(first_lines) == 4
    assert first_lines[0].endswith('could not be drawn')
    assert [line.rsplit(' ', 1)[1] for line in first_lines[1:]] ==         ['(x10)', '(x100)', '(x1000)']
