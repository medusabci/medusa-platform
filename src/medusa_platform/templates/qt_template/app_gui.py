# Python modules
import os, time
# External modules
from PySide6 import QtGui, QtWidgets
from PySide6.QtCore import *
# Medusa modules
from medusa_platform.gui import gui_utils
from medusa_platform.gui.qt_widgets import dialogs
from medusa_platform import constants, exceptions
from medusa_platform import paths


class AppGui(QtWidgets.QMainWindow):

    """ This class provides graphical configuration for the app """

    def __init__(self, app_settings, run_state, queue_from_manager,
                 queue_to_manager, theme_colors=None):
        """Class constructor

        Parameters
        ----------
        app_settings: settings.Settings
             instance of class Settings defined in settings.py in the app
             directory
        run_state: multiprocessing.Value
            Run state of medusa
        queue_from_manager: multiprocessing.Queue
            Queue to receive messages from the manager thread
        queue_to_manager: multiprocessing.Queue
            Queue to send messages to the manager thread
        theme_colors: dict
            Theme colors
        """
        QtWidgets.QMainWindow.__init__(self)

        # Initialize the gui application
        self.theme_colors = gui_utils.get_theme_colors('dark') if \
            theme_colors is None else theme_colors
        self.stl = gui_utils.set_css_and_theme(self, self.theme_colors)
        self.setWindowIcon(QtGui.QIcon(
            paths.resource('gui/images/medusa_task_icon.png')))
        self.setWindowTitle('Template of Qt app')

        # Class attributes
        self.app_settings = app_settings
        self.run_state = run_state
        self.queue_from_manager = queue_from_manager
        self.queue_to_manager = queue_to_manager
        self.force_close = False

        # Create layout
        self.main_layout = QtWidgets.QVBoxLayout()

        # Label
        self.label = QtWidgets.QLabel('Number of received samples')

        # Spin box
        self.spin_box = QtWidgets.QSpinBox()
        self.spin_box.setMinimum(0)
        self.spin_box.setMaximum(9999999)
        self.spin_box.setValue(0)

        # Add widgets
        self.main_layout.addWidget(self.label)
        self.main_layout.addWidget(self.spin_box)

        # Add central widget
        self.central_widget = QtWidgets.QWidget()
        self.central_widget.setLayout(self.main_layout)
        self.setCentralWidget(self.central_widget)

        # Start working thread
        self.working_thread = AppGuiWorker(
            app_settings, run_state,
            self.queue_from_manager, self.queue_to_manager)
        self.working_thread.update_response_signal.connect(
            self.update_response_handler)
        self.working_thread.close_signal.connect(
            self.close_forced)
        self.working_thread.start()

        # Show application
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.show()

    def handle_exception(self, ex):
        # Notify exception to gui main
        self.queue_to_manager.put({'event_type': 'error', 'exception': ex})
        # Treat exception
        if isinstance(ex, exceptions.MedusaException):
            if ex.importance == 'critical':
                self.force_close = True
                self.close()

    def update_response_handler(self, value):
        self.spin_box.setValue(value)

    def close_forced(self):
        self.force_close = True
        return self.close()

    def closeEvent(self, event):
        """ This method is executed when the user wants to close the
        application. All the processes and threads have to be closed
        """
        try:
            if self.force_close is False:
                # POWERING_OFF only if the user press the stop button.
                if self.run_state.value == constants.RUN_STATE_STOP:
                    self.working_thread.stop = True
                    event.accept()
                else:
                    dialogs.info_dialog(
                        message='Please, finish the current run '
                                'pressing the stop button',
                        title='Warning'
                    )
                    event.ignore()
            else:
                event.accept()
        except Exception as ex:
            ex = exceptions.MedusaException(
                ex, importance='critical',
                scope='app',
                origin='AppGui/closeEvent')
            self.handle_exception(ex)


class AppGuiWorker(QThread):

    update_response_signal = Signal(int)
    close_signal = Signal()

    def __init__(self, app_settings, run_state, queue_from_manager,
                 queue_to_manager):
        super().__init__()
        self.app_settings = app_settings
        self.run_state = run_state
        self.queue_from_manager = queue_from_manager
        self.queue_to_manager = queue_to_manager
        self.stop = False

    def handle_exception(self, ex):
        # Notify exception to gui main
        self.queue_to_manager.put({'event_type': 'error', 'exception': ex})
        # Treat exception
        if isinstance(ex, exceptions.MedusaException):
            if ex.importance == 'critical':
                self.stop = True

    def run(self):
        try:
            while not self.stop:
                time.sleep(1/(self.app_settings.updates_per_min/60))
                if self.run_state.value == constants.RUN_STATE_RUNNING:
                    self.queue_to_manager.put({'event_type': 'update_request'})
                    resp = self.queue_from_manager.get()
                    if resp['event_type'] == 'update_response':
                        self.update_response_signal.emit(resp['data'])
                elif self.run_state.value == constants.RUN_STATE_STOP:
                    self.close_app()

        except Exception as ex:
            ex = exceptions.MedusaException(
                ex, importance='critical',
                scope='app',
                origin='AppGuiWorker/run')
            self.handle_exception(ex)

    def close_app(self):
        try:
            self.close_signal.emit()
            self.stop = True
        except Exception as ex:
            ex = exceptions.MedusaException(
                ex, importance='unknown',
                scope='app',
                origin='AppGuiWorker/finish_run')
            self.handle_exception(ex)
