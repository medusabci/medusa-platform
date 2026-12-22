"""Platform's log: everything every process reports (TODO.md P18).

Logging is the only way to say anything, from any module, thread or app's
process. Each module has one logger:

    from medusa_platform import logs
    logger = logs.get_logger(__name__)

    logger.debug('Message from Unity: %s', message)  # the file, when asked
    logger.info('Connected to %s', address)          # the file
    logger.info('Run started', show=True)            # the log panel too
    logger.warning('No signal from %s', name, show=True)

The level says how serious it is; show=True, that the user reads it too. The
log panel colours a line by its level, and the same line again updates the
last one: "... (x3)". Two more keywords change a shown line:

    logger.info('Saving: %i%%', pct, show=True, line='saving')
    logger.info(msg, show=True, style={'font-style': 'italic'})

`line` names a line that updates in place, such as progress. `style` is CSS
that replaces the colour of the level.

Errors are not logged by hand: they are raised, and errors.py reports them.

Where records go:

- The main process calls configure() first of all (__main__.py). Records go
  to platform.log, in paths.logs_dir(), and to the console when there is one
  (developer mode; the MEDUSA launcher has none). The main window shows what
  the user must see through show_in(), in its own thread.
- The apps' processes call configure_child(). Their records travel to the
  main process through the queue they share with it, and from there go the
  same way. So only one process writes the file.

Everything that used to go to a console that may not be there ends up in the
log too: Qt's messages, Python warnings, and hard crashes (crash.log, next to
platform.log). errors.py reports the exceptions nobody caught.

Never log passwords, emails or session cookies. Set the environment variable
MEDUSA_LOG_LEVEL=DEBUG to see debug records, such as every TCP message.
"""

import faulthandler
import logging
import logging.handlers
import os
import platform
import sys

from medusa_platform import constants, paths

LOG_FILE = 'platform.log'
CRASH_FILE = 'crash.log'
ENV_LEVEL = 'MEDUSA_LOG_LEVEL'
FORMAT = ('%(asctime)s %(levelname)-8s %(processName)s/%(threadName)s '
          '%(name)s: %(message)s')
# Libraries that would log request details or flood the file
QUIET_LIBRARIES = ('urllib3', 'requests', 'matplotlib', 'PIL', 'asyncio')
# Type of the messages that carry a child process's records in the queue it
# shares with the main process (resources.MedusaInterface)
INFO_LOG_RECORD = 'log_record'

logger = logging.getLogger(__name__)
_qt = logging.getLogger('qt')
# Kept open for the life of the process: faulthandler writes to it on a crash
_crash_file = None
# Where this process's records reach a window: the main window's handler
# (show_in), or the queue to the main process (configure_child)
_window = None


def get_logger(name):
    """The logger of a module, in Platform and in apps:

        logger = logs.get_logger(__name__)

    A standard logger, whose calls also take show=True and, for a shown
    line, `line` and `style` (this module's docstring).
    """
    return Logger(logging.getLogger(name))


class Logger(logging.LoggerAdapter):
    """A standard logger that takes three more keywords in each call:

    show: bool
        The user reads it too, in the log panel.
    line: str or None
        Names a shown line that updates in place.
    style: dict or None
        CSS for a shown line, instead of the colour of its level.

    They travel as fields of the record, also to the main process.
    """

    def process(self, msg, kwargs):
        show = kwargs.pop('show', False)
        line = kwargs.pop('line', None)
        style = kwargs.pop('style', None)
        if show or line is not None or style is not None:
            kwargs['extra'] = {**(kwargs.get('extra') or {}), 'show': True,
                               'line': line, 'style': style}
        return msg, kwargs


def configure():
    """Sets up the log of the main process. Call it before anything else."""
    folder = paths.logs_dir()
    folder.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(_level())
    formatter = logging.Formatter(FORMAT)
    file_handler = logging.handlers.RotatingFileHandler(
        folder / LOG_FILE, maxBytes=1_000_000, backupCount=5,
        encoding='utf-8')
    handlers = [file_handler]
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    for handler in handlers:
        handler.setFormatter(formatter)
        handler.addFilter(_not_every_repeat)
        root.addHandler(handler)
    _catch_everything()
    logger.info(
        'MEDUSA Platform %s [%s], %s, Python %s, %s, program folder %s',
        constants.VERSION, constants.CODENAME,
        'installed' if paths.is_installed() else 'developer mode',
        platform.python_version(), platform.platform(), paths.program_dir())


def configure_child(queue):
    """Sets up the log of a child process (an app): its records go to the
    main process through `queue`, the one it shares with it."""
    global _window
    root = logging.getLogger()
    root.setLevel(_level())
    _window = _ToMainProcess(queue)
    root.addHandler(_window)
    _catch_everything()


def handle_child_record(record):
    """In the main process: handles a record that a child process sent, as
    if it had been logged here."""
    logging.getLogger(record.name).handle(record)


def show_in(show):
    """From now on, calls show(record), in any thread, for each record the
    user must see: the ones logged with show=True, and the errors that
    errors.py reports. The main window passes a Qt signal's emit, which runs its slot
    in the window's thread. None stops it."""
    global _window
    root = logging.getLogger()
    if _window is not None:
        root.removeHandler(_window)
        _window = None
    if show is not None:
        _window = _ToWindow(show)
        root.addHandler(_window)


def reaches_window():
    """True if what this process logs for the user reaches a window."""
    return _window is not None


def milestone(times):
    """True the 1st, 10th, 100th... time: when a repeated error is logged."""
    while times % 10 == 0:
        times //= 10
    return times == 1


class _ToWindow(logging.Handler):

    def __init__(self, show):
        super().__init__()
        self.show = show

    def emit(self, record):
        if getattr(record, 'show', False) or hasattr(record, 'report'):
            self.show(record)


class _ToMainProcess(logging.handlers.QueueHandler):
    """Sends each record to the main process. QueueHandler first turns the
    record into plain text, traceback included, so it can cross processes;
    the fields passed as `extra` travel with it."""

    def enqueue(self, record):
        self.queue.put({'info_type': INFO_LOG_RECORD, 'info': record})


def _not_every_repeat(record):
    """The file and the console get a repeated error the 1st, 10th, 100th...
    time. The window gets every one, to count them (errors.py)."""
    report = getattr(record, 'report', None)
    return report is None or bool(report.stopped) or milestone(report.times)


def _level():
    """DEBUG if MEDUSA_LOG_LEVEL asks for it, INFO otherwise. It can only add
    detail: what the user must read (INFO and up) is never left out."""
    debug = os.environ.get(ENV_LEVEL, '').upper() == 'DEBUG'
    return logging.DEBUG if debug else logging.INFO


def _catch_everything():
    """Sends to the log what would otherwise go to the console."""
    global _crash_file
    for library in QUIET_LIBRARIES:
        logging.getLogger(library).setLevel(logging.WARNING)
    logging.captureWarnings(True)
    # Imported here: Qt is only needed once a process logs
    from PySide6.QtCore import qInstallMessageHandler
    qInstallMessageHandler(_log_qt_message)
    # A hard crash (e.g. inside Qt) can't be logged: faulthandler dumps where
    # each thread was into crash.log
    folder = paths.logs_dir()
    folder.mkdir(parents=True, exist_ok=True)
    _crash_file = open(folder / CRASH_FILE, 'a', encoding='utf-8')
    faulthandler.enable(_crash_file)


def _log_qt_message(mode, context, message):
    from PySide6.QtCore import QtMsgType
    levels = {QtMsgType.QtDebugMsg: logging.DEBUG,
              QtMsgType.QtInfoMsg: logging.INFO,
              QtMsgType.QtWarningMsg: logging.WARNING,
              QtMsgType.QtCriticalMsg: logging.ERROR,
              QtMsgType.QtFatalMsg: logging.CRITICAL}
    _qt.log(levels.get(mode, logging.WARNING), '%s', message)
