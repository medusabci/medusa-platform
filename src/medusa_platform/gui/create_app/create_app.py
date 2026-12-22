# Built-in imports
import logging
import os
# External imports
from PySide6.QtUiTools import loadUiType
from PySide6 import QtGui, QtWidgets
# Medusa imports
from medusa_platform.gui import gui_utils
from medusa_platform import constants
from medusa_platform import errors
from medusa_platform import paths

logger = logging.getLogger(__name__)

# Load the .ui files
create_app_dialog = loadUiType(
    paths.resource('gui/ui_files/create_app_dialog.ui'))[0]


class CreateAppDialog(QtWidgets.QDialog, create_app_dialog):
    """ Main dialog class of the LSL config panel
    """
    def __init__(self, apps_manager, theme_colors=None):
        """ Class constructor

        Parameters
        ----------
        apps_manager: apps_manager.AppsManager
            Apps manager of medusa
        theme_colors: dict
            Dict with the theme colors
        """
        try:
            super().__init__()
            self.setupUi(self)
            # Initialize the gui application
            self.dir = os.path.dirname(__file__)
            self.theme_colors = gui_utils.get_theme_colors('dark') if \
                theme_colors is None else theme_colors
            self.stl = gui_utils.set_css_and_theme(self, self.theme_colors)
            self.setWindowIcon(QtGui.QIcon(
                paths.resource('gui/images/medusa_task_icon.png')))
            self.setWindowTitle('Create app ')
            # Attributes
            self.apps_manager = apps_manager
            # Show the buttons
            self.setModal(True)
            self.show()
        except Exception as e:
            self.handle_exception(e)

    def handle_exception(self, ex):
        errors.report(ex, doing='creating the app')

    def accept(self):
        """ This function updates the lsl_streams.xml file and saves it
        """
        try:
            # Get id and check
            app_id = self.lineEdit_app_id.text()
            if len(app_id) == 0:
                raise errors.PlatformError("Enter the app's id.")
            if app_id in self.apps_manager.apps_dict:
                raise errors.PlatformError(
                    'Another app has that id. Choose a different one.')

            # Get app name
            app_name = self.lineEdit_app_name.text()
            if len(app_name) == 0:
                raise errors.PlatformError("Enter the app's name.")
            app_extension = self.lineEdit_app_extension.text()
            if len(app_extension) == 0:
                raise errors.PlatformError(
                    "Enter the file extension of the app's recordings.")

            # Get template type
            app_template = self.listWidget_app_template.currentItem().text()
            if app_template == 'Empty project':
                app_template_path = paths.resource('templates/empty_template')
            elif app_template == 'Qt project':
                app_template_path = paths.resource('templates/qt_template')
            elif app_template == 'Unity project':
                app_template_path = paths.resource('templates/unity_template')
            else:
                raise ValueError('Unknown template!')

            # Install app
            self.apps_manager.install_app_template(
                app_id, app_name, app_extension, app_template_path)

            # Accept event and close
            super().accept()
        except Exception as e:
            self.handle_exception(e)

    def reject(self):
        """ This function cancels the creation of the app"""
        try:
            super().reject()
        except Exception as e:
            self.handle_exception(e)
