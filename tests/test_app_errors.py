"""The contract for apps (TODO.md P18): an app raises exceptions, and one that
leaves its code stops the app, reaches the user, and lets the app close what
it opened. Every app relies on this, and a mistake here would be silent: an
app that dies with nobody told."""

import multiprocessing
import queue

import pytest

from medusa_platform import errors, logs, resources


class FailingApp(resources.AppSkeleton):
    """An app whose main() fails, as a bug in an app does."""

    closed = False

    def check_lsl_config(self, working_lsl_streams_info):
        pass

    def check_settings_config(self, app_settings):
        pass

    def manager_thread_worker(self):
        pass

    def main(self):
        raise RuntimeError('the paradigm crashed')

    def process_event(self, event):
        pass

    def stop_on_error(self):
        FailingApp.closed = True


@pytest.fixture
def to_main_window(monkeypatch):
    """The queue an app's process shares with the main window. The app runs
    in this process here, so what run() sets up for its own process is
    left out, and restored after the test."""
    monkeypatch.setattr(logs, 'configure_child', lambda queue: None)
    monkeypatch.setattr(errors, 'catch_uncaught', lambda: None)
    monkeypatch.setattr(errors, '_queue', None)
    return queue.Queue()


def test_an_error_that_leaves_an_app_stops_it(to_main_window):
    app = FailingApp(
        app_info={'id': 'failing', 'name': 'Failing'}, app_settings=None,
        medusa_interface=resources.MedusaInterface(to_main_window),
        app_state=multiprocessing.Value('i', 0),
        run_state=multiprocessing.Value('i', 0),
        working_lsl_streams_info=[], rec_info={})

    app.run()

    message = to_main_window.get(timeout=5)
    assert message['info_type'] == errors.INFO_REPORT
    report = message['info']
    assert report.stopped == errors.APP
    assert report.message.startswith(
        'The app has stopped. Something went wrong while running the app.')
    assert 'the paradigm crashed' in report.message
    # The app closed what it opened (e.g. Unity)
    assert FailingApp.closed
