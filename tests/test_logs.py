"""Nothing Platform reports is lost: it all reaches one log file, from every
process (TODO.md P18). Under the MEDUSA launcher there is no console, so the
file is the only place an error can be found afterwards."""

import subprocess
import sys
from pathlib import Path

from medusa_platform import logs, paths


def test_everything_reaches_the_log_file():
    # logging_run.py plays Platform's main process, in a process of its own
    script = Path(__file__).with_name('logging_run.py')
    subprocess.run([sys.executable, str(script)], check=True, timeout=120,
                   capture_output=True)
    log = (paths.logs_dir() / logs.LOG_FILE).read_text(encoding='utf-8')

    # The run says what it is: version, mode, Python, system
    assert 'MEDUSA Platform' in log
    # A record of the main process, and a line of the log panel
    assert 'from the main process' in log
    assert 'shown in the log panel' in log
    # An exception nobody caught (errors.py), with its traceback
    assert 'Something went wrong.' in log
    assert 'RuntimeError: uncaught in a thread' in log
    assert 'in fail_in_thread' in log
    # A child process (an app) writes through the main process
    assert 'AppProcess' in log
    assert 'from the child process' in log
    assert 'ZeroDivisionError' in log
