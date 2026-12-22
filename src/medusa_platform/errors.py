"""How Platform reports errors (TODO.md P18).

There are two kinds of error:

- Expected: a PlatformError. Platform knows what happened, and the error's
  message tells the user what happened and what to do.
- Unexpected: any other exception. A bug, or a failure nobody foresaw.

Code doesn't catch errors in order to report them: it lets them rise. They
end up in report(), called by the hooks for uncaught exceptions or by the few
places that catch them on purpose. report() writes the error to the log and
shows it to the user, depending on where it happened:

    Where the error happened                    The user sees
    ------------------------------------------  ----------------------------
    The GUI thread: the user clicked, typed or  a dialog
    confirmed a dialog
    A worker thread, or the app's process       a line in the log panel
    Something stopped (stopped=APP or PLOTS)    a dialog that names it; the
                                                plots, not during a run

Every error also gets a line in the log panel. opens_dialog() is that table
as code.

The same error again (same type, message and line of code) is counted:

- the log panel updates its line, "... (x57)", instead of adding one;
- an unexpected error opens its dialog only the first time;
- a hint the user causes again (expected, in the GUI thread) is shown again;
- the log file records it the 1st, 10th, 100th... time.

Work the user waits for that runs in a worker thread goes through
gui/background.run, so that its error comes back to the GUI thread.
"""

import logging
import sys
import threading
import traceback
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# What can stop because of an error: report(error, stopped=errors.APP)
APP = 'app'
PLOTS = 'plots'
STOPPED = {APP: 'The app has stopped.', PLOTS: 'The plots have stopped.'}

# Type of the messages that carry a Report in the queue that the apps'
# processes share with the main process (resources.MedusaInterface)
INFO_REPORT = 'error_report'


class PlatformError(Exception):
    """A problem Platform expects and can explain.

    str() is the message for the user: what happened and what to do. `details`
    is technical information, for the log and for "Show details".
    """

    def __init__(self, message, details=''):
        super().__init__(message)
        self.message = message
        self.details = details


@dataclass
class Report:
    """An error as plain text, so it can travel between threads and
    processes (an exception object can't always)."""
    message: str            # For the user
    details: str            # For the log and "Show details"
    expected: bool          # A PlatformError
    gui_thread: bool        # It happened in the GUI thread: a user waits
    stopped: str | None     # APP, PLOTS or None
    key: str                # The same error has the same key
    times: int              # How many times it happened so far

    @property
    def line(self):
        """The message in one line, for the log panel."""
        line = ' '.join(self.message.split())
        return line if self.times == 1 else '%s (x%i)' % (line, self.times)


def report(error, doing=None, stopped=None):
    """Reports an error: to the log, and to the user as the table in this
    module's docstring says.

    Parameters
    ----------
    error: Exception
        A PlatformError, or any other exception (unexpected).
    doing: str or None
        What Platform was doing, to complete "Something went wrong while
        ...": 'starting the app'. Only used for unexpected errors.
    stopped: str or None
        What stopped because of the error: APP, PLOTS or None.
    """
    send(describe(error, doing, stopped, in_gui_thread()))


def describe(error, doing=None, stopped=None, gui_thread=False):
    """The Report of an exception, counting it as one more time."""
    expected = isinstance(error, PlatformError)
    if expected:
        message = str(error)
        details = error.details
    else:
        message = 'Something went wrong while %s.' % doing if doing else \
            'Something went wrong.'
        message += '\n\n%s: %s' % (type(error).__name__, error)
        details = ''.join(traceback.format_exception(error))
    if stopped is not None:
        message = '%s %s' % (STOPPED[stopped], message)
    key = _key(error)
    return Report(message, details, expected, gui_thread, stopped, key,
                  _count(key))


def send(error_report):
    """Writes a Report to the log and passes it on to be shown."""
    if error_report.stopped or _milestone(error_report.times):
        level = logging.WARNING if error_report.expected else logging.ERROR
        logger.log(level, '%s\n%s', error_report.line, error_report.details)
    if _queue is not None:
        _queue.put({'info_type': INFO_REPORT, 'info': error_report})
    else:
        _show_without_main_window(error_report)


def opens_dialog(error_report, run_in_progress):
    """True if the user must see this Report in a dialog, besides its line
    in the log panel."""
    if error_report.stopped == APP:
        return True
    if error_report.stopped == PLOTS:
        # A dialog would interrupt the run, which goes on without the plots
        return not run_in_progress
    if not error_report.gui_thread:
        return False
    # A hint, every time; a bug, the first time
    return error_report.expected or error_report.times == 1


def in_gui_thread():
    """True in the GUI thread of a process with a GUI: the thread that runs
    what the user does."""
    from PySide6.QtCore import QThread
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    return app is not None and QThread.currentThread() is app.thread()


# ------------------------- WHERE THE REPORTS GO ----------------------------- #
# The queue to the main window, which shows the reports (GuiMainClass). None
# before it exists: start-up and the sign-in dialog
_queue = None


def use_queue(queue):
    """Sends the reports of this process through `queue` from now on. The
    main window calls it with its own queue, and each app's process with the
    one it shares with the main window. None goes back to showing them here.
    """
    global _queue
    _queue = queue


def _show_without_main_window(error_report):
    """Shows a Report in a dialog, if that's what it needs and this is the
    GUI thread. Otherwise the log is all there is."""
    if not in_gui_thread() or not opens_dialog(error_report, False):
        return
    from medusa_platform.gui.qt_widgets import dialogs
    dialogs.error_dialog(
        error_report.message, title(error_report),
        details=error_report.details, warning=error_report.expected)


def title(error_report):
    """Title of the dialog that shows a Report."""
    return 'MEDUSA Platform' if error_report.expected else 'Unexpected error'


# ------------------------------- UNCAUGHT ---------------------------------- #
def catch_uncaught():
    """Reports the exceptions nobody caught: in a Qt slot or timer (PySide
    passes them to sys.excepthook, and the event loop goes on), or in a
    thread. Without this they would only reach a console, which the MEDUSA
    launcher doesn't have. The hooks run in the thread of the error, so
    report() knows where it happened even when PySide calls them late."""
    sys.excepthook = _report_uncaught
    threading.excepthook = _report_uncaught_in_thread


def _report_uncaught(exc_type, exc, exc_traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc, exc_traceback)
        return
    report(exc)


def _report_uncaught_in_thread(args):
    if args.exc_type is not SystemExit:
        report(args.exc_value)


# -------------------------------- REPEATS ----------------------------------- #
# How many times each error happened in this process
_counts = {}
_counts_lock = threading.Lock()


def _key(error):
    """The same error: same type, same message, raised by the same line."""
    last_frame = traceback.extract_tb(error.__traceback__)[-1:]
    where = ['%s:%s' % (frame.filename, frame.lineno) for frame in last_frame]
    return '%s: %s @ %s' % (type(error).__name__, error, ' '.join(where))


def _count(key):
    with _counts_lock:
        _counts[key] = _counts.get(key, 0) + 1
        return _counts[key]


def _milestone(times):
    """True the 1st, 10th, 100th... time: when a repeated error is logged."""
    while times % 10 == 0:
        times //= 10
    return times == 1
