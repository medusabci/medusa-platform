"""Platform's log: everything every process reports, in one file (TODO.md P18).

- The main process calls configure() first of all (__main__.py). It writes
  platform.log, in paths.logs_dir(), and also the console when there is one
  (developer mode; the MEDUSA launcher has none).
- The apps' processes call configure_child(). Their records travel through
  the queue they already share with the main process, so only one process
  writes the file.

Everything that used to go to a console that may not be there ends up in the
log too: uncaught exceptions, Qt's messages, Python warnings, and hard
crashes (crash.log, next to platform.log).

To log, a module uses the standard library:

    logger = logging.getLogger(__name__)
    logger.info('Connected to %s', address)

Never log passwords, emails or session cookies. Set the environment variable
MEDUSA_LOG_LEVEL=DEBUG to see debug records, such as every TCP message.
"""

import faulthandler
import logging
import logging.handlers
import os
import platform
import sys
import threading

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
_panel = logging.getLogger('medusa_platform.log_panel')
_qt = logging.getLogger('qt')
# Kept open for the life of the process: faulthandler writes to it on a crash
_crash_file = None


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
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    if sys.stderr is not None:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        root.addHandler(console_handler)
    _catch_everything()
    logger.info(
        'MEDUSA Platform %s [%s], %s, Python %s, %s, program folder %s',
        constants.VERSION, constants.CODENAME,
        'installed' if paths.is_installed() else 'developer mode',
        platform.python_version(), platform.platform(), paths.program_dir())


def configure_child(queue):
    """Sets up the log of a child process (an app): its records go to the
    main process through `queue`, the one it shares with it."""
    root = logging.getLogger()
    root.setLevel(_level())
    root.addHandler(_ToMainProcess(queue))
    _catch_everything()


def handle_child_record(record):
    """In the main process: writes a record that a child process sent."""
    logging.getLogger(record.name).handle(record)


def panel_line(message, style=None, mode='append'):
    """Writes a line of the log panel to the log too."""
    if mode == 'replace':
        # Progress lines that overwrite each other in the panel
        level = logging.DEBUG
    elif style == 'error':
        level = logging.ERROR
    elif style == 'warning':
        level = logging.WARNING
    else:
        level = logging.INFO
    _panel.log(level, '%s', message)


class _ToMainProcess(logging.handlers.QueueHandler):
    """Sends each record to the main process. QueueHandler first turns the
    record into plain text, traceback included, so it can cross processes."""

    def enqueue(self, record):
        self.queue.put({'info_type': INFO_LOG_RECORD, 'info': record})


def _level():
    level = os.environ.get(ENV_LEVEL, 'INFO').upper()
    return level if level in logging.getLevelNamesMapping() else 'INFO'


def _catch_everything():
    """Sends to the log what would otherwise go to the console."""
    global _crash_file
    for library in QUIET_LIBRARIES:
        logging.getLogger(library).setLevel(logging.WARNING)
    sys.excepthook = _log_uncaught
    threading.excepthook = _log_uncaught_in_thread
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


def _log_uncaught(exc_type, exc, traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc, traceback)
        return
    logger.critical('Uncaught exception',
                    exc_info=(exc_type, exc, traceback))


def _log_uncaught_in_thread(args):
    if args.exc_type is SystemExit:
        return
    name = args.thread.name if args.thread is not None else 'unknown'
    logger.critical('Uncaught exception in thread %s', name,
                    exc_info=(args.exc_type, args.exc_value,
                              args.exc_traceback))


def _log_qt_message(mode, context, message):
    from PySide6.QtCore import QtMsgType
    levels = {QtMsgType.QtDebugMsg: logging.DEBUG,
              QtMsgType.QtInfoMsg: logging.INFO,
              QtMsgType.QtWarningMsg: logging.WARNING,
              QtMsgType.QtCriticalMsg: logging.ERROR,
              QtMsgType.QtFatalMsg: logging.CRITICAL}
    _qt.log(levels.get(mode, logging.WARNING), '%s', message)
