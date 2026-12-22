"""Slow work off the GUI thread, so the window never waits for the network
(TODO.md P16): requests Platform makes on its own, and signing in."""

import threading

from PySide6.QtCore import QObject, Signal


class _Task(QObject):

    # The function's result, and the exception it raised (or None)
    done = Signal(object, object)

    def run(self, function):
        result, error = None, None
        try:
            result = function()
        except Exception as e:  # noqa: BLE001
            error = e
        try:
            self.done.emit(result, error)
        except RuntimeError:
            # Its parent closed meanwhile, so nobody waits for the result
            pass


def run(function, on_done, parent):
    """Runs function() in a thread, then calls on_done(result, error) on the
    thread of parent, a QObject (the GUI thread). error is the exception
    function() raised, or None. Nothing is called if parent is deleted first.
    """
    task = _Task(parent)
    task.done.connect(on_done)
    task.done.connect(task.deleteLater)
    threading.Thread(target=task.run, args=(function,), daemon=True).start()
