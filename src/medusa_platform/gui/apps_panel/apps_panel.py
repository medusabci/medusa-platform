# PYTHON MODULES
import glob
import sys
import json
import importlib
import threading
import time
import warnings
import os
import queue
import logging
import webbrowser
import fnmatch
from logging.handlers import QueueHandler
# EXTERNAL MODULES
from PySide6.QtUiTools import loadUiType
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
# MEDUSA MODULES
from medusa_platform import api_client, errors
from medusa_platform import resources
from medusa_platform.gui import background
from medusa_platform.gui import gui_utils as gu
from medusa_platform.gui.qt_widgets import dialogs
from medusa_platform.gui.user_profile import login
from medusa_platform import constants, exceptions
from medusa_platform import paths
from medusa_platform.gui.qt_widgets.dialogs import ThreadProgressDialog

logger = logging.getLogger(__name__)

ui_plots_panel_widget = loadUiType(
    paths.resource('gui/ui_files/apps_panel_widget.ui'))[0]


class AppsPanelWidget(QWidget, ui_plots_panel_widget):

    error_signal = Signal(Exception)
    # The user chose another default folder for recordings
    recordings_folder_changed = Signal(str)

    def __init__(self, apps_manager, working_lsl_streams, app_state, run_state,
                 medusa_interface, apps_folder, recordings_folder, study_mode,
                 dev_mode, theme_colors):
        super().__init__()
        self.setupUi(self)
        # Attributes
        self.screen_size = self.screen().geometry().size()
        self.apps_manager = apps_manager
        self.account = apps_manager.accounts_manager.account
        self.recordings_folder = recordings_folder
        self.working_lsl_streams = working_lsl_streams
        self.app_state = app_state
        self.run_state = run_state
        self.medusa_interface = medusa_interface
        self.apps_folder = apps_folder
        self.study_mode = study_mode
        self.dev_mode = dev_mode
        self.theme_colors = theme_colors
        self.undocked = False
        self.apps_panel_grid_widget = None
        self.rec_info = self.get_default_rec_info()
        self.app_process = None
        self.app_settings = None
        self.current_app_key = None
        self.progress_dialog = None
        self.session_config = None
        self.fake_user = None
        # Create apps panel grid scroll area
        self.set_up_apps_area()
        # Set up tool bar
        self.set_up_tool_bar_app()

    def handle_exception(self, mds_ex):
        # Send exception to gui main
        self.error_signal.emit(mds_ex)

    def set_up_tool_bar_app(self):
        """ This method creates the QAction buttons displayed in the toolbar
        """
        # Create run buttons
        self.toolButton_app_power = QToolButton()
        self.toolButton_app_power.setIconSize(QSize(20, 20))
        self.toolButton_app_power.clicked.connect(self.app_power)
        self.horizontalLayout_apps_toolbar.addWidget(self.toolButton_app_power)
        self.toolButton_app_play = QToolButton()
        self.toolButton_app_play.setIconSize(QSize(20, 20))
        self.toolButton_app_play.clicked.connect(self.app_play)
        self.horizontalLayout_apps_toolbar.addWidget(self.toolButton_app_play)
        self.toolButton_app_stop = QToolButton()
        self.toolButton_app_stop.setIconSize(QSize(20, 20))
        self.toolButton_app_stop.clicked.connect(self.app_stop)
        self.horizontalLayout_apps_toolbar.addWidget(self.toolButton_app_stop)
        self.toolButton_app_config = QToolButton()
        self.toolButton_app_config.setIconSize(QSize(20, 20))
        self.toolButton_app_config.clicked.connect(self.app_config)
        self.horizontalLayout_apps_toolbar.addWidget(self.toolButton_app_config)
        self.toolButton_app_install = QToolButton()
        self.toolButton_app_install.setIconSize(QSize(20, 20))
        self.toolButton_app_install.clicked.connect(self.install_app)
        self.horizontalLayout_apps_toolbar.addWidget(
            self.toolButton_app_install)
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        self.horizontalLayout_apps_toolbar.addWidget(separator)
        # Create session buttons
        self.toolButton_session_load = QToolButton()
        self.toolButton_session_load.setIconSize(QSize(20, 20))
        self.toolButton_session_load.clicked.connect(self.load_session)
        self.horizontalLayout_apps_toolbar.addWidget(
            self.toolButton_session_load)
        self.toolButton_session_play = QToolButton()
        self.toolButton_session_play.setIconSize(QSize(20, 20))
        self.toolButton_session_play.clicked.connect(self.play_session)
        self.horizontalLayout_apps_toolbar.addWidget(
            self.toolButton_session_play)
        self.toolButton_session_config = QToolButton()
        self.toolButton_session_config.setIconSize(QSize(20, 20))
        self.toolButton_session_config.clicked.connect(self.config_session)
        self.horizontalLayout_apps_toolbar.addWidget(
            self.toolButton_session_config)
        self.toolButton_session_create = QToolButton()
        self.toolButton_session_create.setIconSize(QSize(20, 20))
        self.toolButton_session_create.clicked.connect(self.create_session)
        self.horizontalLayout_apps_toolbar.addWidget(
            self.toolButton_session_create)
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        self.horizontalLayout_apps_toolbar.addWidget(separator)
        # Recording info buttons
        self.toolButton_edit_rec_info = QToolButton()
        self.toolButton_edit_rec_info.setIconSize(QSize(20, 20))
        self.toolButton_edit_rec_info.clicked.connect(self.config_rec_info)
        self.horizontalLayout_apps_toolbar.addWidget(
            self.toolButton_edit_rec_info)
        # Create panel buttons
        hspacer = QSpacerItem(0, 0, QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.horizontalLayout_apps_toolbar.addItem(hspacer)
        self.toolButton_app_undock = QToolButton()
        self.toolButton_app_undock.setIconSize(QSize(20, 20))
        self.horizontalLayout_apps_toolbar.addWidget(
            self.toolButton_app_undock)
        # Set buttons icons
        self.reset_tool_bar_app_buttons()

    def reset_tool_bar_app_buttons(self):
        # Run icons
        self.toolButton_app_power.setIcon(
            gu.get_icon("power.svg", self.theme_colors))
        self.toolButton_app_power.setToolTip('Start selected app')
        self.toolButton_app_play.setIcon(
            gu.get_icon("play.svg", custom_color=self.theme_colors['THEME_GREEN']))
        self.toolButton_app_play.setToolTip('Play selected app')
        self.toolButton_app_stop.setIcon(
            gu.get_icon("stop.svg", custom_color=self.theme_colors['THEME_RED']))
        self.toolButton_app_stop.setToolTip('Stop selected app')
        self.toolButton_app_config.setIcon(
            gu.get_icon("settings.svg", self.theme_colors))
        self.toolButton_app_config.setToolTip('Configure selected app')
        self.toolButton_app_install.setIcon(
            gu.get_icon("add.svg", self.theme_colors))
        self.toolButton_app_install.setToolTip('Install new app')
        # Session icons
        if self.fake_user is None:
            self.toolButton_session_load.setIcon(
                gu.get_icon("load_session.svg", self.theme_colors))
            self.toolButton_session_load.setToolTip('Load session')
            self.toolButton_session_play.setIcon(
                gu.get_icon("fast_forward.svg",
                            custom_color=self.theme_colors['THEME_GREEN']))
            self.toolButton_session_play.setToolTip('Play session')
            self.toolButton_session_config.setIcon(
                gu.get_icon("config_session.svg", self.theme_colors))
            self.toolButton_session_config.setToolTip('Configure session')
            self.toolButton_session_create.setIcon(
                gu.get_icon("add_session.svg", self.theme_colors))
            self.toolButton_session_create.setToolTip('Create session')
            # Recording info icons
            self.toolButton_edit_rec_info.setIcon(
                gu.get_icon("save_as.svg", self.theme_colors))
            self.toolButton_edit_rec_info.setToolTip('Edit recording info')
        # Set panel icons
        if self.undocked:
            self.toolButton_app_undock.setIcon(
                gu.get_icon("open_in_new_down.svg", self.theme_colors))
            self.toolButton_app_undock.setToolTip(
                'Redock in main window')
        else:
            self.toolButton_app_undock.setIcon(
                gu.get_icon("open_in_new.svg", self.theme_colors))
            self.toolButton_app_undock.setToolTip('Undock')
        # Set button states
        if self.apps_panel_grid_widget.get_selected_app() is None:
            self.toolButton_app_power.setDisabled(True)
            self.toolButton_app_config.setDisabled(True)
        else:
            self.toolButton_app_power.setDisabled(False)
            self.toolButton_app_config.setDisabled(False)
        self.toolButton_app_play.setDisabled(True)
        self.toolButton_app_stop.setDisabled(True)
        if self.session_config is None:
            self.toolButton_session_play.setDisabled(True)
            self.toolButton_session_config.setDisabled(True)
        else:
            self.toolButton_session_play.setDisabled(False)
            self.toolButton_session_config.setDisabled(False)

    def set_up_apps_area(self):
        self.apps_panel_grid_widget = AppsPanelGridWidget(
            min_app_widget_width=int(0.1 * min(self.screen_size.width(),
                                               self.screen_size.height())),
            apps_folder=self.apps_folder,
            theme_colors=self.theme_colors)
        self.fill_apps_panel()
        self.apps_panel_grid_widget.arrange_panel(568)
        # Create scroll area
        self.scrollArea_apps = QScrollArea()
        self.scrollArea_apps.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)
        self.scrollArea_apps.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded)
        self.scrollArea_apps.setWidget(self.apps_panel_grid_widget)
        self.scrollArea_apps.setWidgetResizable(True)
        self.verticalLayout_apps_panel.addWidget(self.scrollArea_apps)

    def get_app_module(self, app_key, module):
        app_module = '%s.%s.%s' % \
                     (self.apps_manager.apps_package, app_key, module)
        return app_module

    @exceptions.error_handler(scope='general')
    def wait_until_app_closed(self, interval=0.1, timeout=1):
        success = True
        start = time.time()
        while self.app_process.is_alive():
            if time.time() - start > timeout:
                success = False
                break
            time.sleep(interval)
        return success

    @exceptions.error_handler(scope='general')
    def terminate_app_process(self, kill=False):
        """Terminates the app process. Kill should be True only if it is
        critical to close the app"""
        success = False
        if self.app_process is not None:
            # The app cannot be closed nicely because lives in other process!
            # Try to close the app nicely
            # self.app_process.close_app()
            # success = self.wait_until_app_closed(interval=0.05, timeout=2)
            # Kill the app
            if not success and kill:
                warnings.warn('Killing the app. This should not be '
                              'necessary if all exceptions are handled '
                              'correctly!')
                self.app_process.terminate()
                self.app_process.join()
                success = True
        if self.fake_user is not None:
            self.stop_session()
        return success

    def fill_apps_panel(self):
        # Create and fill apps panel
        self.apps_panel_grid_widget.reset()
        for app_key, app_params in self.apps_manager.apps_dict.items():
            widget = self.apps_panel_grid_widget.add_app_widget(
                app_key, app_params)
            widget.app_selected.connect(self.on_app_selected)
            widget.app_about.connect(self.about_app)
            widget.app_doc.connect(self.documentation_app)
            widget.app_update.connect(self.update_app)
            widget.app_package.connect(self.package_app)
            widget.app_uninstall.connect(self.uninstall_app)

    @exceptions.error_handler(scope='general')
    def on_app_selected(self, checked=None):
        self.toolButton_app_power.setDisabled(False)
        self.toolButton_app_config.setDisabled(False)

    @exceptions.error_handler(scope='general')
    def update_apps_panel(self):
        self.fill_apps_panel()
        self.apps_panel_grid_widget.arrange_panel(
            self.apps_panel_grid_widget.width())

    @exceptions.error_handler(scope='general')
    def update_working_lsl_streams(self, working_lsl_streams):
        self.working_lsl_streams = working_lsl_streams

    @exceptions.error_handler(scope='general')
    def resizeEvent(self, event):
        # w = event.size().width()
        w_scr = self.scrollArea_apps.width()
        self.apps_panel_grid_widget.arrange_panel(w_scr)

    def set_undocked(self, undocked):
        self.undocked = undocked
        self.reset_tool_bar_app_buttons()

    @exceptions.error_handler(scope='app')
    def app_power(self, checked=None):
        """ This function starts the paradigm. Once the paradigm is powered, it
        can only be stopped with stop button
        """
        # Check LSL streams
        if len(self.working_lsl_streams) == 0:
            resp = dialogs.confirmation_dialog(
                text='There are no LSL streams available. Do you want to '
                     'continue?',
                title='No LSL streams',
                theme_colors=self.theme_colors)
            if not resp:
                if self.fake_user is not None:
                    self.fake_user.continue_to_next_run = True
                return
        # Check app selected
        current_app_key = self.apps_panel_grid_widget.get_selected_app()
        if current_app_key is None:
            raise errors.PlatformError('Select an app first.')
        # Start app
        if self.app_state.value is constants.APP_STATE_OFF:
            # Get selected app modules
            app_process_mdl = importlib.import_module(
                self.get_app_module(current_app_key, 'main'))
            app_settings_mdl = importlib.import_module(
                self.get_app_module(current_app_key, 'settings'))
            same_sett_type = isinstance(
                self.app_settings, app_settings_mdl.Settings)
            if self.dev_mode:
                importlib.reload(app_process_mdl)
                importlib.reload(app_settings_mdl)
                if same_sett_type:
                    try:
                        self.app_settings = \
                            app_settings_mdl.Settings.from_serializable_obj(
                                self.app_settings.to_serializable_obj())
                    except Exception as e:
                        # The settings module might have changed
                        self.app_settings = None
            # Get app settings
            if self.app_settings is None or not same_sett_type:
                self.app_settings = app_settings_mdl.Settings()
            # Serialize working_lsl_streams
            ser_lsl_streams = [lsl_str.to_serializable_obj() for
                               lsl_str in self.working_lsl_streams]
            # Get app manager
            self.app_process = app_process_mdl.App(
                app_info=self.apps_manager.apps_dict[current_app_key],
                app_settings=self.app_settings,
                medusa_interface=self.medusa_interface,
                app_state=self.app_state,
                run_state=self.run_state,
                working_lsl_streams_info=ser_lsl_streams,
                rec_info=self.rec_info
            )
            self.app_process.start()
            # Enabling, disabling and changing the buttons in the toolbar
            self.toolButton_app_power.setDisabled(True)
            self.toolButton_app_power.setIcon(
                gu.get_icon("power.svg", self.theme_colors))
            self.toolButton_app_play.setDisabled(False)
            self.toolButton_app_play.setIcon(
                gu.get_icon("play.svg", custom_color=self.theme_colors[
                    'THEME_GREEN']))
            self.toolButton_app_stop.setDisabled(False)
            self.toolButton_app_stop.setIcon(
                gu.get_icon("stop.svg", custom_color=self.theme_colors[
                    'THEME_RED']))
            self.run_state.value = constants.RUN_STATE_READY
            self.current_app_key = current_app_key

    @exceptions.error_handler(scope='app')
    def app_play(self, checked=None):
        """ Starts a run with specified settings. The run will be recorded"""
        if self.app_state.value is constants.APP_STATE_ON and \
                self.run_state.value is not constants.RUN_STATE_FINISHED:
            if self.run_state.value is constants.RUN_STATE_READY:
                self.run_state.value = constants.RUN_STATE_RUNNING
                self.toolButton_app_play.setIcon(
                    gu.get_icon("pause.svg", self.theme_colors, enabled=True))
                # Feedback
                self.medusa_interface.log("Run started")
            elif self.run_state.value is constants.RUN_STATE_RUNNING:
                self.run_state.value = constants.RUN_STATE_PAUSED
                self.toolButton_app_play.setIcon(
                    gu.get_icon("play.svg", custom_color=self.theme_colors[
                        'THEME_GREEN']))
                # Feedback
                self.medusa_interface.log("Run paused")
            elif self.run_state.value is constants.RUN_STATE_PAUSED:
                self.run_state.value = constants.RUN_STATE_RUNNING
                self.toolButton_app_play.setIcon(
                    gu.get_icon("pause.svg", self.theme_colors, enabled=True))
                # Feedback
                self.medusa_interface.log("Run resumed")

    @exceptions.error_handler(scope='app')
    def app_stop(self, checked=None):
        """ Stops the run"""
        if self.app_state.value is constants.APP_STATE_ON:
            # Change state
            self.run_state.value = constants.RUN_STATE_STOP
            # Feedback
            self.medusa_interface.log("Run stopped")
            # Enabling, disabling and changing the buttons in the toolbar
            self.toolButton_app_power.setDisabled(False)
            self.toolButton_app_power.setIcon(
                gu.get_icon("power.svg", self.theme_colors, enabled=True))
            self.toolButton_app_play.setDisabled(True)
            self.toolButton_app_play.setIcon(
                gu.get_icon("play.svg", custom_color=self.theme_colors[
                    'THEME_GREEN']))
            self.toolButton_app_stop.setDisabled(True)
            self.toolButton_app_stop.setIcon(
                gu.get_icon("stop.svg", custom_color=self.theme_colors[
                    'THEME_RED']))
            # Avoid problems for some apps
            if self.fake_user is not None:
                self.fake_user.continue_to_next_run = True

    @exceptions.error_handler(scope='general')
    def app_config(self, checked=None):
        """ Launches the config UI for the selected run """
        # Check app selected
        current_app_key = self.apps_panel_grid_widget.get_selected_app()
        if current_app_key is None:
            dialogs.error_dialog(message='Please, select an app to config.',
                                 title='Error!',
                                 theme_colors=self.theme_colors)
        app_settings_mdl = importlib.import_module(
            self.get_app_module(current_app_key, 'settings'))
        same_sett_type = isinstance(
            self.app_settings, app_settings_mdl.Settings)
        if self.dev_mode:
            importlib.reload(app_settings_mdl)
            if same_sett_type:
                try:
                    self.app_settings = \
                        app_settings_mdl.Settings.from_serializable_obj(
                            self.app_settings.to_serializable_obj())
                except Exception as e:
                    # The settings module might have changed
                    self.app_settings = None
        try:
            app_config_mdl = importlib.import_module(
                self.get_app_module(current_app_key, 'config'))
            if self.dev_mode:
                importlib.reload(app_config_mdl)
            conf_window = app_config_mdl.Config
        except ModuleNotFoundError as e:
            if str(e).find('config') == -1:
                self.error_signal.emit(exceptions.MedusaException(e))
            conf_window = resources.BasicConfigWindow
        if self.app_settings is None or not same_sett_type:
            self.app_settings = app_settings_mdl.Settings()
        self.app_config_window = conf_window(
            self.app_settings,
            medusa_interface=self.medusa_interface,
            working_lsl_streams_info=self.working_lsl_streams,
            theme_colors=self.theme_colors)
        self.app_config_window.close_signal.connect(
            self.on_config_window_close_event)

    @exceptions.error_handler(scope='general')
    def on_config_window_close_event(self, settings):
        """ This method is called when config window is closed. See
        on_new_settings_button_clicked function
        """
        if settings is not None:
            self.app_settings = settings

    @exceptions.error_handler(scope='general')
    def installation_finished(self):
        # Update apps panel
        self.update_apps_panel()

    @exceptions.error_handler(scope='general')
    def install_app(self, checked=None):
        # Get app file
        filt = "MEDUSA app (*.app)"
        # Apps downloaded from the market are saved by the browser
        directory = QStandardPaths.writableLocation(
            QStandardPaths.DownloadLocation)
        app_file = QFileDialog.getOpenFileName(caption="MEDUSA app",
                                               dir=directory,
                                               filter=filt)[0]
        if app_file != '':
            # Initialize progress dialog
            self.progress_dialog = ThreadProgressDialog(
                window_title='Installing app...',
                min_pbar_value=0, max_pbar_value=100,
                theme_colors=self.theme_colors)
            self.progress_dialog.done.connect(self.installation_finished)
            self.progress_dialog.show()
            # Install, in the background
            progress_dialog = self.progress_dialog
            background.run(
                lambda: self.apps_manager.install_app_bundle(
                    app_file, progress_dialog),
                self.on_app_installed, parent=self)

    @exceptions.error_handler(scope='general')
    def on_app_installed(self, result, error):
        if error is None:
            return
        if not isinstance(error, api_client.WebError):
            # A bug, or a problem with the file itself (P2)
            raise error
        expired = isinstance(error, api_client.SessionExpired)
        sign_in_again = dialogs.error_dialog(
            str(error), "Couldn't install the app",
            theme_colors=self.theme_colors, details=error.details,
            action='Sign in again' if expired else None)
        if sign_in_again is True:
            self.sign_in_again()

    def sign_in_again(self):
        """Signs in again to the same account, to get a new medusabci.com
        session. The user then installs the file again."""
        accounts_manager = self.apps_manager.accounts_manager
        login_dialog = login.LoginDialog(
            accounts_manager, theme_colors=self.theme_colors,
            email=accounts_manager.current_session.user_info['email'])
        login_dialog.error_signal.connect(self.handle_exception)
        login_dialog.exec()
        if login_dialog.success and not accounts_manager.signed_in_offline:
            self.medusa_interface.log(
                'Signed in again. You can install the app now.')

    @exceptions.error_handler(scope='general')
    def about_app(self, app_key):
        # dialogs.info_dialog(
        #     '%s' % json.dumps(self.apps_manager.apps_dict[app_key], indent=4),
        #     'About %s' % self.apps_manager.apps_dict[app_key]['name'],
        #     self.theme_colors)
        curr_session = self.apps_manager.accounts_manager.current_session
        dialog = dialogs.AboutAppDialog(
            app_info=self.apps_manager.apps_dict[app_key],
            app_icon_path=self.get_icon_path(app_key), parent=self,
            alias=curr_session.user_info['alias'])
        dialog.exec()

    @exceptions.error_handler(scope='general')
    def get_icon_path(self, app_key):
        return '%s/%s/icon.png' % (self.apps_folder, app_key)

    @exceptions.error_handler(scope='general')
    def documentation_app(self, app_key):
        # No request first: the market redirects anonymous requests to its
        # login page (200), so a check couldn't tell a missing app anyway
        webbrowser.open(f"https://medusabci.com/market/{app_key}/")

    @exceptions.error_handler(scope='general')
    def update_app(self, app_key):
        if self.apps_manager.apps_dict[app_key]['update']:
            app_info = self.apps_manager.apps_dict[app_key]
            app_name = app_info['name']
            current_version = app_info['version']
            latest_version = app_info['update-version']['version']
            info_text = '%s %s is out! Do you want to update? ' % \
                        (app_name, latest_version)
            title_text = 'Update for %s %s available' % \
                         (app_name, current_version)
            resp = dialogs.confirmation_dialog(text=info_text, title=title_text,
                                               theme_colors=self.theme_colors)
            if resp:
                webbrowser.open('https://www.medusabci.com/market/%s' % app_key)
        else:
            app_name = self.apps_manager.apps_dict[app_key]['name']
            dialogs.warning_dialog('No available updates for %s' % app_name,
                                   'Update', self.theme_colors)

    @exceptions.error_handler(scope='general')
    def package_app(self, app_key):
        # Select files to exclude
        app_path = os.path.join(self.apps_folder, app_key)
        bundle_files_dialog = AppBundleDialog(
            app_path, gu.existing_folder(paths.data_dir(self.account)),
            theme_colors=self.theme_colors)
        if not bundle_files_dialog.exec_():
            return
        included_files = bundle_files_dialog.get_included_files()
        app_file = bundle_files_dialog.get_app_file()

        # Output path
        dir_name = os.path.dirname(app_file)
        base_name = os.path.basename(app_file).split('.zip')[0]
        output_path = '%s/%s' % (dir_name, base_name)

        # Create queue logger
        log_queue = queue.Queue(-1)
        queue_handler = QueueHandler(log_queue)
        logger = logging.getLogger("package_app")
        logger.setLevel(logging.INFO)
        logger.addHandler(queue_handler)

        # Initialize progress dialog
        self.progress_dialog = ThreadProgressDialog(
            window_title='Packaging app...',
            min_pbar_value=0, max_pbar_value=100,
            theme_colors=self.theme_colors)
        self.progress_dialog.done.connect(self.installation_finished)
        self.progress_dialog.show()

        # Package function
        th = threading.Thread(
            target=self.apps_manager.package_app,
            args=(app_key, included_files, output_path, logger,
                  self.progress_dialog))
        th.start()

    @exceptions.error_handler(scope='general')
    def uninstall_app(self, app_key):
        # Confirm dialog
        if not dialogs.confirmation_dialog(
                'Are you sure you want to uninstall %s? ' %
                self.apps_manager.apps_dict[app_key]['name'],
                'Uninstall', theme_colors=self.theme_colors):
            return
        # Uninstall directory
        try:
            self.apps_manager.uninstall_app(app_key)
        except PermissionError as e:
            dialogs.error_dialog(
                message='MEDUSA does not have permission to perform '
                        'this operation. Try to run as administrator',
                title='Permission error!',
                theme_colors=self.theme_colors)
        # Update apps panel
        self.update_apps_panel()

    @exceptions.error_handler(scope='general')
    def load_session(self, checked=None):
        # Get app file
        filt = "Session plan (*.session)"
        directory = gu.existing_folder(paths.settings_dir(self.account))
        session_path = QFileDialog.getOpenFileName(caption="Session config",
                                                   dir=directory,
                                                   filter=filt)[0]
        if len(session_path) > 0:
            with open(session_path, 'r') as f:
                self.session_config = json.load(f)
            # Check session format
            self.toolButton_session_config.setDisabled(False)
            if not isinstance(self.session_config, dict):
                raise errors.PlatformError(
                    "That file isn't a session plan. Configure the "
                    "session and save it again.")
            self.toolButton_session_play.setDisabled(False)

    @exceptions.error_handler(scope='app')
    def play_session(self, checked=None):
        if self.fake_user is None:
            self.fake_user = FakeUser(
                self.medusa_interface, self.app_state, self.run_state,
                self.session_config)
            self.fake_user.app_power.connect(self.on_play_session_app_power)
            self.fake_user.app_play.connect(self.app_play)
            self.fake_user.app_stop.connect(self.app_stop)
            self.fake_user.session_finished.connect(
                self.on_play_session_finished)
            self.fake_user.start()
            self.toolButton_session_play.setIcon(
                gu.get_icon("stop.svg",
                            custom_color=self.theme_colors['THEME_RED']))
        else:
            self.app_stop()
            self.fake_user.stop = True

    @exceptions.error_handler(scope='app')
    def stop_session(self):
        self.fake_user.stop = True
        # todo: this blocks the main thread. Is there a better way?
        self.fake_user.wait()
        self.fake_user = None

    @exceptions.error_handler(scope='app')
    def on_play_session_app_power(self, run):
        # Update rec info
        self.rec_info['rec_id'] = run['rec_id']
        self.rec_info['file_ext'] = run['file_ext']
        # Select app
        self.apps_panel_grid_widget.find_app_id(run['app_id'])
        # Load settings
        current_app_key = self.apps_panel_grid_widget.get_selected_app()
        # Check app
        if current_app_key is None:
            ex = ValueError('The app %s is not installed. Check the '
                            'configuration of the session!' % run['app_id'])
            raise exceptions.MedusaException(
                ex, importance='critical', scope='app')
        app_settings_mdl = importlib.import_module(
            self.get_app_module(current_app_key, 'settings'))
        sett = run['settings']['settings']
        if sett is not None:
            self.app_settings = \
                app_settings_mdl.Settings.from_serializable_obj(sett)
        # App power
        self.app_power()

    @exceptions.error_handler(scope='app')
    def on_play_session_finished(self, checked=None):
        self.toolButton_session_play.setIcon(
            gu.get_icon("fast_forward.svg",
                        custom_color=self.theme_colors['THEME_GREEN']))
        self.stop_session()

    @exceptions.error_handler(scope='general')
    def config_session(self, checked=None):
        self.config_session_dialog = ConfigSessionDialog(
            apps_manager=self.apps_manager,
            session_config=self.session_config,
            playing_session=not self.fake_user is None,
            theme_colors=self.theme_colors)
        self.config_session_dialog.accepted.connect(
            self.on_session_config_dialog_accepted)
        self.config_session_dialog.rejected.connect(
            self.on_session_config_dialog_rejected)
        self.config_session_dialog.exec_()

    @exceptions.error_handler(scope='general')
    def create_session(self, checked=None):
        self.config_session_dialog = ConfigSessionDialog(
            apps_manager=self.apps_manager,
            theme_colors=self.theme_colors)
        self.config_session_dialog.accepted.connect(
            self.on_session_config_dialog_accepted)
        self.config_session_dialog.rejected.connect(
            self.on_session_config_dialog_rejected)
        self.config_session_dialog.exec_()

    @exceptions.error_handler(scope='general')
    def on_session_config_dialog_accepted(self, checked=None):
        if self.fake_user is None:
            self.session_config = self.config_session_dialog.session_config
            if len(self.session_config['plan']) > 0:
                self.toolButton_session_play.setDisabled(False)
                self.toolButton_session_config.setDisabled(False)
            else:
                self.toolButton_session_play.setDisabled(True)
                self.toolButton_session_config.setDisabled(False)
            self.config_session_dialog = None
        else:
            self.config_session_dialog = None

    @exceptions.error_handler(scope='general')
    def on_session_config_dialog_rejected(self, checked=None):
        self.config_session_dialog = None

    @exceptions.error_handler(scope='general')
    def config_rec_info(self, checked=None):
        self.edit_rec_info_dialog = ConfigureRecInfoDialog(
            study_mode=self.study_mode,
            rec_info=self.rec_info,
            theme_colors=self.theme_colors
        )
        self.edit_rec_info_dialog.accepted.connect(
            self.on_edit_rec_info_dialog_accepted)
        self.edit_rec_info_dialog.rejected.connect(
            self.on_edit_rec_info_dialog_rejected)
        self.edit_rec_info_dialog.exec_()

    @exceptions.error_handler(scope='general')
    def on_edit_rec_info_dialog_accepted(self, checked=None):
        self.rec_info = self.edit_rec_info_dialog.rec_info
        # Outside study mode, the chosen folder becomes the default one
        path = self.rec_info['path']
        if not self.study_mode and path and path != self.recordings_folder:
            self.recordings_folder = path
            self.recordings_folder_changed.emit(path)

    @exceptions.error_handler(scope='general')
    def on_edit_rec_info_dialog_rejected(self, checked=None):
        self.rec_info = None

    @exceptions.error_handler(scope='general')
    def set_rec_info(self, rec_info):
        self.rec_info = rec_info
        available_session_files = glob.glob(
            '%s/*.session' % rec_info['path'])
        if len(available_session_files) == 1:
            if dialogs.confirmation_dialog(
                    'There is a session plan available for '
                    'this subject, do you want to load it?',
                    title='Session plan available'):
                with open(available_session_files[0], 'r') as f:
                    self.session_config = json.load(f)
                    # Enable session buttons
                    self.toolButton_session_play.setDisabled(False)
                    self.toolButton_session_config.setDisabled(False)

    def get_default_rec_info(self):
        rec_info = {
            'rec_id': None,
            'file_ext': None,
            'path': self.recordings_folder,
            'study_id': None,
            'subject_id': None,
            'session_id': None,
            'study_info': None
        }
        return rec_info


class AppBundleDialog(dialogs.MedusaDialog):

    def __init__(self, app_path, output_folder, theme_colors=None):
        self.app_path = app_path
        self.output_folder = output_folder
        super().__init__('Package app', theme_colors=theme_colors)
        # Qt window params
        screen_geometry = self.screen().availableGeometry()
        width = max(screen_geometry.width() // 6, 600)
        height = max(screen_geometry.height() // 3, 500)
        self.resize(width, height)

    def create_layout(self):
        layout = QVBoxLayout()

        info_label = QLabel('Check the files and folders that '
                            'will be INCLUDED in the package:')
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderHidden(True)
        layout.addWidget(self.tree_widget)

        # Populate
        self.populate_tree(self.app_path, self.tree_widget.invisibleRootItem())

        # Output file selection
        file_layout = QHBoxLayout()
        default_name = f"{os.path.basename(self.app_path)}.zip"
        default_path = os.path.join(self.output_folder, default_name)

        self.file_path_line_edit = QLineEdit(default_path)
        file_layout.addWidget(self.file_path_line_edit)

        browse_btn = QToolButton()
        browse_btn.setIcon(gu.get_icon("search.svg", self.theme_colors))
        browse_btn.clicked.connect(self.browse_output_file)
        file_layout.addWidget(browse_btn)

        layout.addLayout(file_layout)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        return layout

    def populate_tree(self, path, parent_item, check_item=True):

        items = os.listdir(path)
        items.sort()
        exclusions = [
            '.idea', '.vscode',     # IDE folders
            '.gitignore', '.git',   # Git files/folders
            '__pycache__', '*.pyc'  # Python cache files
        ]
        for item_name in items:
            item_path = os.path.join(path, item_name)
            tree_item = QTreeWidgetItem(parent_item, [item_name])
            tree_item.setFlags(
                tree_item.flags() | Qt.ItemIsUserCheckable |
                Qt.ItemIsAutoTristate)

            # Determine if this item should be checked
            # It inherits the check state from parent decision (check_item)
            # AND it must not be in the exclusion list
            is_excluded = False
            for pattern in exclusions:
                if fnmatch.fnmatch(item_name, pattern):
                    is_excluded = True
                    break
            should_check = check_item and not is_excluded

            if should_check:
                tree_item.setCheckState(0, Qt.Checked)
            else:
                tree_item.setCheckState(0, Qt.Unchecked)

            tree_item.setData(0, Qt.UserRole, item_path)

            if os.path.isdir(item_path):
                self.populate_tree(item_path, tree_item,
                                   check_item=should_check)

    def get_included_files(self):
        included = []
        it = QTreeWidgetItemIterator(
            self.tree_widget, QTreeWidgetItemIterator.Checked)
        while it.value():
            item = it.value()
            full_path = item.data(0, Qt.UserRole)
            if full_path:
                rel_path = os.path.relpath(full_path, self.app_path)
                included.append(rel_path)
            it += 1
        return included

    def browse_output_file(self):
        filt = "MEDUSA app (*.zip)"
        directory = self.file_path_line_edit.text()
        app_file = QFileDialog.getSaveFileName(caption="Make app bundle",
                                               dir=directory,
                                               filter=filt,
                                               parent=self)[0]
        if app_file:
            self.file_path_line_edit.setText(app_file)

    def get_app_file(self):
        return self.file_path_line_edit.text()



class AppsPanelGridWidget(QWidget):

    def __init__(self, min_app_widget_width, apps_folder, theme_colors):
        super().__init__()
        # Init attributes
        self.min_app_widget_width = min_app_widget_width
        self.apps_folder = apps_folder
        self.theme_colors = theme_colors
        # Create main layout
        main_layout = QVBoxLayout()
        # Create search bar
        search_bar_layout = QHBoxLayout()
        self.lineEdit_app_search = QLineEdit()
        self.lineEdit_app_search.setObjectName('lineEdit_app_search')
        self.lineEdit_app_search.textChanged.connect(self.app_search)
        self.lineEdit_app_search.addAction(
            gu.get_icon("search.svg", self.theme_colors),
            QLineEdit.TrailingPosition)
        # self.toolButton_app_search = QToolButton()
        # self.toolButton_app_search.setObjectName('toolButton_app_search')
        # # self.toolButton_app_search.setIconSize(QSize(20, 20))
        # self.toolButton_app_search.setIcon(
        #     gu.get_icon("search.svg", self.theme_colors))
        # self.toolButton_app_search.setToolTip('Search apps')
        search_bar_layout.addWidget(self.lineEdit_app_search)
        # search_bar_layout.addWidget(self.toolButton_app_search)
        main_layout.addLayout(search_bar_layout)
        # Create Grid
        self.grid = QGridLayout()
        self.grid.setSpacing(2)
        main_layout.addLayout(self.grid)
        # Create space
        spacer = QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding)
        main_layout.addItem(spacer)
        # self.grid.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Minimum)
        # Create wrappers
        # self.v_layout = QVBoxLayout()
        # self.v_layout.addLayout(self.grid)
        # self.v_layout.addItem(
        #     QSpacerItem(0, 0, QSizePolicy.Ignored, QSizePolicy.Expanding))

        # self.h_layout = QHBoxLayout()
        # self.h_layout.addLayout(self.v_layout)
        # self.h_layout.addItem(
        #     QSpacerItem(0, 0, QSizePolicy.Expanding, QSizePolicy.Ignored))
        # Size policy
        # self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Minimum)
        # Init
        self.items = []
        self.n_items = 0
        self.n_cols = None
        self.selected_app_key = None
        # Add layout
        self.setObjectName("apps-panel-widget")
        self.setLayout(main_layout)
        # Size policy
        # self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    @exceptions.error_handler(scope='general')
    def app_search(self, checked=None):
        curr_text = self.lineEdit_app_search.text()
        self.find_app(curr_text)

    def get_selected_app(self):
        return self.selected_app_key

    def add_app_widget(self, app_key, app_params):
        widget = AppWidget(self.min_app_widget_width, app_key, app_params,
                           self.apps_folder, self.theme_colors)
        widget.app_selected.connect(self.on_app_selected)
        self.items.append(widget)
        self.n_items = len(self.items)
        return widget

    def on_app_selected(self, app_key):
        for item in self.items:
            if item.app_key == app_key:
                gu.modify_property(
                    item, "background-color",
                    self.theme_colors['THEME_MENU_SELECTED'])
            else:
                gu.modify_property(
                    item, "background-color",
                    self.theme_colors['THEME_BG_DARK'])
        self.selected_app_key = app_key

    def arrange_panel(self, width):
        if self.n_cols is not None:
            if (width // self.n_cols) > 1.5 * self.min_app_widget_width or \
                    (width // self.n_cols) < 1.5 * self.min_app_widget_width:
                # self.n_cols += 1
                self.n_cols = width // self.min_app_widget_width
                self.set_app_widgets_on_grid()
            else:
                self.n_cols = self.n_cols
        else:
            self.n_cols = width // self.min_app_widget_width
            self.set_app_widgets_on_grid()
        # Check n_cols
        self.n_cols = self.n_cols if self.n_cols > 1 else 1

    def set_app_widgets_on_grid(self):
        # Clear grid
        # self.clear()
        # Add widgets
        row, col = 0, 0
        for item in self.items:
            self.grid.addWidget(item, row, col)
            row, col = (row + 1, 0) if col >= self.n_cols - 1 else (
                row, col + 1)

    def find_app(self, text):
        """ Finds an application based on a provided text. If a single application
        is found, it is selected.
        """
        text = text.lower()
        found_items = list()
        for item in self.items:
            if text in item.app_params['name'].lower() or \
                    text in item.app_params['id'].lower():
                found_items.append(item)
        if len(found_items) == 1:
            found_items[0].select()

    def find_app_id(self, text):
        """ Finds an application based on a provided text. If a single application
        is found, it is selected.
        """
        text = text.lower()
        found_items = list()
        for item in self.items:
            if text == item.app_params['id'].lower():
                found_items.append(item)
        if len(found_items) == 1:
            found_items[0].select()

    def clear(self):
        try:
            while self.grid.count() > 0:
                item = self.grid.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
                self.grid.removeItem(item)
        except Exception as e:
            self.handle_exception(e)

    def reset(self):
        self.clear()
        self.items = []
        self.n_items = 0
        self.n_cols = None


class AppWidget(QFrame):

    app_selected = Signal(str)
    app_about = Signal(str)
    app_doc = Signal(str)
    app_update = Signal(str)
    app_package = Signal(str)
    app_uninstall = Signal(str)

    def __init__(self, min_widget_width, app_key, app_params, apps_folder,
                 theme_colors):
        super().__init__()
        self.min_widget_width = min_widget_width
        self.app_key = app_key
        self.app_params = app_params
        self.apps_folder = apps_folder
        self.theme_colors = theme_colors
        self.pixmap_path = self.get_icon_path()
        self.main_layout = QStackedLayout()
        self.main_layout.setStackingMode(QStackedLayout.StackAll)
        # Icon
        self.pix_map = QPixmap(self.pixmap_path)
        self.icon = QLabel()
        self.icon.setPixmap(self.pix_map.scaledToWidth(
            int(0.75 * min_widget_width),
            Qt.TransformationMode.SmoothTransformation))
        self.icon.setAlignment(Qt.AlignCenter)
        self.icon.setMargin(0)
        self.icon.setContentsMargins(0, 0, 0, 0)
        # Label
        self.title = QLabel(app_params['name'])
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setMargin(0)
        self.title.setContentsMargins(0, 0, 0, 0)
        gu.set_point_size(self.title, 8)
        # Restrictions
        self.setMinimumWidth(self.min_widget_width)
        self.setMaximumHeight(int(1.1 * self.min_widget_width))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        # Add main widget
        self.main_widget = QWidget(self)
        main_widget_layout = QVBoxLayout()
        self.main_widget.setLayout(main_widget_layout)
        main_widget_layout.addWidget(self.icon)
        main_widget_layout.addWidget(self.title)
        main_widget_layout.addItem(
            QSpacerItem(0, 0, QSizePolicy.Ignored, QSizePolicy.Expanding))
        self.main_widget.setProperty("class", "app-widget")
        self.main_layout.addWidget(self.main_widget)
        # Update circle
        if self.app_params['update']:
            circle = self.CircleWidget(self.theme_colors)
            self.main_layout.addWidget(circle)
        # Set layout
        self.setLayout(self.main_layout)

    class CircleWidget(QWidget):
        def __init__(self, theme_colors):
            super().__init__()
            self.theme_colors = theme_colors
            self.setToolTip('Update available')

        def paintEvent(self, event):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)

            # Set brush color
            brush = QBrush('#77aaff')
            painter.setBrush(brush)

            # Set pen color to be transparent (eliminate the border)
            pen = painter.pen()
            pen.setColor(QColor(0, 0, 0, 0))
            painter.setPen(pen)

            # Draw a circle
            radius = 6
            painter.drawEllipse(self.width() - 2 * radius - 3, 3,
                                2 * radius, 2 * radius)

    class AppMenu(QMenu):

        def __init__(self, is_in_development):
            super().__init__()
            # Create actions
            if is_in_development:
                self.about_action = QAction('About')
                self.package_action = QAction('Package')
                self.uninstall_action = QAction('Uninstall')
                # Add actions
                self.addAction(self.about_action)
                self.addAction(self.package_action)
                self.addAction(self.uninstall_action)
            else:
                self.about_action = QAction('About')
                self.doc_action = QAction('Documentation')
                self.update_action = QAction('Update')
                self.uninstall_action = QAction('Uninstall')
                # Add actions
                self.addAction(self.about_action)
                self.addAction(self.doc_action)
                self.addAction(self.update_action)
                self.addAction(self.uninstall_action)

    def get_icon_path(self):
        return '%s/%s/icon.png' % (self.apps_folder, self.app_key)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.select()
        elif event.button() == Qt.RightButton:
            # Check if we have to create the development or normal version of
            # the menu
            is_in_development = \
                self.app_params['compilation-date'] == 'development'
            menu = self.AppMenu(is_in_development=is_in_development)
            if is_in_development:
                menu.about_action.triggered.connect(self.about)
                menu.package_action.triggered.connect(self.package)
                menu.uninstall_action.triggered.connect(self.uninstall)
                menu.exec_(event.globalPos())
            else:
                menu.about_action.triggered.connect(self.about)
                menu.doc_action.triggered.connect(self.documentation)
                menu.update_action.triggered.connect(self.update)
                menu.uninstall_action.triggered.connect(self.uninstall)
                menu.exec_(event.globalPos())

    def select(self):
        self.app_selected.emit(self.app_key)

    def about(self):
        self.app_about.emit(self.app_key)

    def documentation(self):
        self.app_doc.emit(self.app_key)

    def update(self):
        self.app_update.emit(self.app_key)

    def package(self):
        self.app_package.emit(self.app_key)

    def uninstall(self):
        self.app_uninstall.emit(self.app_key)


class AppsPanelWindow(QMainWindow):

    """This window holds the plots panel widget in undocked mode"""

    close_signal = Signal()

    def __init__(self, apps_panel_widget, theme_colors,
                 width=1200, height=900):
        super().__init__()
        self.theme_colors = theme_colors
        self.setCentralWidget(apps_panel_widget)
        gu.set_css_and_theme(self, self.theme_colors)
        # Window title and icon
        self.setWindowIcon(QIcon(
            paths.resource('gui/images/medusa_task_icon.png')))
        self.setWindowTitle('Apps panel')
        # Resize plots window
        self.resize(width, height)
        self.show()

    def closeEvent(self, event):
        self.close_signal.emit()
        event.accept()

    def get_plots_panel_widget(self):
        return self.centralWidget()


class ConfigureRecInfoDialog(dialogs.MedusaDialog):

    def __init__(self, study_mode, rec_info, theme_colors=None):
        self.study_mode = study_mode
        self.rec_info = rec_info
        # Key layout elements
        self.rec_line_edit = None
        self.file_ext_combo_box = None
        self.path_line_edit = None
        self.study_line_edit = None
        self.subject_line_edit = None
        self.subject_line_edit = None
        self.session_line_edit = None
        self.study_info_text_edit = None
        super().__init__('Configure recording info',
                         theme_colors=theme_colors)
        screen_geometry = self.screen().availableGeometry()
        width = max(screen_geometry.width() // 4, 640)
        height = max(screen_geometry.height() // 3, 360)
        self.resize(width, height)
        # Init
        self.init_layout_elements()

    def create_layout(self):
        # Main layout
        main_layout = QVBoxLayout()

        # Main params group box
        self.rec_line_edit = QLineEdit()
        self.file_ext_combo_box = QComboBox()
        self.file_ext_combo_box.addItems(['bson', 'mat', 'json'])
        self.path_line_edit = QLineEdit()
        search_button_color = self.theme_colors['THEME_MAIN_BUTTON_DARK']
        icon = gu.get_icon("search.svg", custom_color=search_button_color)
        search_action = QAction(icon, 'Search', self)
        search_action.triggered.connect(self.on_search_path)
        self.path_line_edit.addAction(search_action,
                                      QLineEdit.TrailingPosition)

        rec_params_box = QGroupBox('Recording params')
        rec_params_box.setToolTip('Set these parameters to save time when '
                                  'saving recordings')
        rec_params_layout = QFormLayout()
        rec_params_layout.addRow(QLabel('Rec id'), self.rec_line_edit)
        rec_params_layout.addRow(QLabel('File ext'), self.file_ext_combo_box)
        rec_params_layout.addRow(QLabel('Path'), self.path_line_edit)
        rec_params_box.setLayout(rec_params_layout)
        main_layout.addWidget(rec_params_box)

        # Study params group box
        self.study_line_edit = QLineEdit()
        self.subject_line_edit = QLineEdit()
        self.session_line_edit = QLineEdit()
        self.study_info_text_edit = QTextEdit()

        study_params_box = QGroupBox('Study params')
        study_params_box.setToolTip('Set these parameters to include '
                                    'additional info in recordings')
        study_params_layout = QFormLayout()
        study_params_layout.addRow(QLabel('Study id'), self.study_line_edit)
        study_params_layout.addRow(QLabel('Subject id'), self.subject_line_edit)
        study_params_layout.addRow(QLabel('Session id'), self.session_line_edit)
        study_params_layout.addRow(QLabel('Study info'), self.study_info_text_edit)
        study_params_box.setLayout(study_params_layout)
        main_layout.addWidget(study_params_box)

        # Buttons
        QBtn = QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        buttonBox = QDialogButtonBox(QBtn)
        buttonBox.accepted.connect(self.on_accept)
        buttonBox.rejected.connect(self.on_cancel)
        main_layout.addWidget(buttonBox)

        return main_layout

    def init_layout_elements(self):
        # Set rec info
        if self.rec_info is not None:
            if self.rec_info['rec_id'] is not None:
                self.rec_line_edit.setText(self.rec_info['path'])
            if self.rec_info['file_ext'] is not None:
                for i in range(self.file_ext_combo_box.count()):
                    if self.file_ext_combo_box.itemText(i) == \
                            self.rec_info['file_ext']:
                        self.file_ext_combo_box.setCurrentIndex(i)
                        break
                self.path_line_edit.setText(self.rec_info['path'])
            if self.rec_info['path'] is not None:
                self.path_line_edit.setText(self.rec_info['path'])
            if self.rec_info['study_id'] is not None:
                self.study_line_edit.setText(self.rec_info['study_id'])
            if self.rec_info['subject_id'] is not None:
                self.subject_line_edit.setText(self.rec_info['subject_id'])
            if self.rec_info['session_id'] is not None:
                self.session_line_edit.setText(self.rec_info['session_id'])
            if self.rec_info['study_info'] is not None:
                study_info_str = json.dumps(self.rec_info['study_info'],
                                            indent=4)
                self.study_info_text_edit.setText(study_info_str)
        # Study mode
        if self.study_mode:
            self.study_line_edit.setReadOnly(True)
            self.subject_line_edit.setReadOnly(True)
            self.session_line_edit.setReadOnly(True)
            self.study_info_text_edit.setReadOnly(True)

    def on_search_path(self):
        directory = self.path_line_edit.text()
        path = QFileDialog.getExistingDirectory(caption="Recording path",
                                                dir=directory)
        if path != '':
            self.path_line_edit.setText(path)

    def get_rec_info(self):
        rec_info = dict()
        rec_info['rec_id'] = self.rec_line_edit.text()
        rec_info['file_ext'] = self.file_ext_combo_box.currentText()
        rec_info['path'] = self.path_line_edit.text()
        rec_info['study_id'] = self.study_line_edit.text()
        rec_info['subject_id'] = self.subject_line_edit.text()
        rec_info['session_id'] = self.session_line_edit.text()
        try:
            study_info = json.loads(self.study_info_text_edit.toPlainText())
        except json.JSONDecodeError as e:
            study_info = self.study_info_text_edit.toPlainText()
        rec_info['study_info'] = study_info
        return rec_info

    def on_accept(self):
        self.rec_info = self.get_rec_info()
        self.accept()

    def on_cancel(self):
        self.rec_info = None
        self.reject()


class ConfigSessionDialog(dialogs.MedusaDialog):

    def __init__(self, apps_manager, session_config=None,
                 playing_session=False, theme_colors=None):
        self.apps_manager = apps_manager
        self.playing_session = playing_session
        # Load session config
        self.session_config = None
        self.init_session_config()
        if session_config is not None:
            if isinstance(session_config, dict):
                self.update_session_config(**session_config)
            else:
                raise ValueError('Incorrect session config')
        # Key layout elements
        self.study_line_edit = None
        self.subject_line_edit = None
        self.session_line_edit = None
        self.path_line_edit = None
        self.session_plan_table = None
        super().__init__('Configure session', theme_colors=theme_colors)
        # Qt window params
        screen_geometry = self.screen().availableGeometry()
        width = max(screen_geometry.width() // 3, 640)
        height = max(screen_geometry.height() // 3, 360)
        self.resize(width, height)

    def init_session_config(self):
        """Initializes the session config with default params"""
        self.session_config = dict()
        self.session_config['plan'] = list()

    def update_session_config(self, **kwargs):
        """Updates only the params that are passed to this function"""
        for k, v in kwargs.items():
            if k not in self.session_config:
                raise ValueError('Unknown session parameter %s' % k)
            self.session_config[k] = v

    def create_layout(self):
        # Main layout
        main_layout = QVBoxLayout()
        # Session plan table
        plan_layout = QHBoxLayout()
        self.session_plan_table = self.TableWidget(self.apps_manager,
                                                   self.theme_colors)
        plan_layout.addWidget(self.session_plan_table)
        self.session_plan_table.load_session_plan(self.session_config['plan'])
        # Table buttons
        table_buttons_layout = QVBoxLayout()
        add_row_button = QToolButton()
        add_row_button.setIconSize(QSize(20, 20))
        add_row_button.setIcon(
            gu.get_icon("add_element.svg",
                        custom_color=self.theme_colors['THEME_GREEN']))
        add_row_button.clicked.connect(self.add_run)
        table_buttons_layout.addWidget(add_row_button)
        remove_row_button = QToolButton()
        remove_row_button.setIconSize(QSize(20, 20))
        remove_row_button.setIcon(gu.get_icon(
            "remove.svg", custom_color=self.theme_colors['THEME_RED']))
        remove_row_button.clicked.connect(self.remove_run)
        table_buttons_layout.addWidget(remove_row_button)
        spacer = QSpacerItem(0, 0, QSizePolicy.Minimum,
                             QSizePolicy.Expanding)
        table_buttons_layout.addItem(spacer)
        plan_layout.addLayout(table_buttons_layout)
        main_layout.addLayout(plan_layout)
        # main_layout.addWidget(session_plan_box)
        # Bottom buttons
        dialog_buttons_layout = QHBoxLayout()
        clear_button = QPushButton('Clear')
        clear_button.clicked.connect(self.clear_session_config)
        dialog_buttons_layout.addWidget(clear_button)
        save_button = QPushButton('Save')
        save_button.clicked.connect(self.save_session_config)
        dialog_buttons_layout.addWidget(save_button)
        spacer = QSpacerItem(0, 0, QSizePolicy.Expanding,
                             QSizePolicy.Minimum)
        dialog_buttons_layout.addItem(spacer)
        ok_button = QPushButton('Ok')
        ok_button.clicked.connect(self.on_accept)
        dialog_buttons_layout.addWidget(ok_button)
        if self.playing_session:
            ok_button.setDisabled(True)
        cancel_button = QPushButton('Cancel')
        cancel_button.clicked.connect(self.on_cancel)
        dialog_buttons_layout.addWidget(cancel_button)
        main_layout.addLayout(dialog_buttons_layout)

        return main_layout

    def clear_session_config(self):
        self.init_session_config()
        self.session_plan_table.load_session_plan(self.session_config['plan'])

    def add_run(self):
        self.session_plan_table.add_row()

    def remove_run(self):
        self.session_plan_table.remove_row()

    def check_session_plan(self, plan):
        # todo: check rec file paths to avoid unwanted loss of information if
        #  the file already exists
        # Check app ids
        for i, run in enumerate(plan):
            if run['app_id'] is None:
                dialogs.error_dialog(
                    'Please, select an app in row %i' % (i + 1),
                    'Error!', theme_colors=self.theme_colors)
                return False
        return True

    def save_session_config(self):
        # Get session config
        plan = self.session_plan_table.get_session_plan()
        if not self.check_session_plan(plan):
            return
        # Update session config
        self.update_session_config(plan=plan)
        # Save file
        filt = "Session plan (*.session)"
        directory = gu.existing_folder(paths.settings_dir(
            self.apps_manager.accounts_manager.account))
        file_path = QFileDialog.getSaveFileName(caption="Session plan",
                                                dir=directory,
                                                filter=filt)[0]
        if file_path != '':
            with open(file_path, 'w') as f:
                json.dump(self.session_config, f, indent=4)

    def on_accept(self):
        # Get session plan and check
        plan = self.session_plan_table.get_session_plan()
        if not self.check_session_plan(plan):
            return
        # Update session config
        self.update_session_config(plan=plan)
        # Trigger accept event
        self.accept()

    def on_cancel(self):
        self.session_config = None
        self.reject()

    class TableWidget(QWidget):

        def __init__(self, apps_manager, theme_colors):

            super().__init__()
            self.apps_manager = apps_manager
            self.theme_colors = theme_colors
            main_layout = QVBoxLayout()
            # Create table
            self.tableWidget = QTableWidget(self)
            self.tableWidget.setColumnCount(6)
            self.tableWidget.setHorizontalHeaderLabels(
                ['RUN ID', 'APP ID', 'SETTINGS FILE', 'MAX TIME (s)',
                 'FILE EXT', 'AUTOPLAY'])
            self.tableWidget.setSizePolicy(
                QSizePolicy.Expanding, QSizePolicy.Minimum)
            self.tableWidget.horizontalHeader().setSectionResizeMode(
                QHeaderView.Stretch)
            self.tableWidget.horizontalHeader().setSectionResizeMode(
                5, QHeaderView.ResizeToContents)
            self.tableWidget.setSelectionBehavior(QAbstractItemView.SelectRows)
            main_layout.addWidget(self.tableWidget)
            # Update rec ids checkbox
            checkbox_layout = QHBoxLayout()
            checkbox_layout.setAlignment(Qt.AlignLeft)
            self.update_rec_ids_checkbox = QCheckBox(
                'Update default rec ids automatically')
            checkbox_layout.addWidget(self.update_rec_ids_checkbox)
            main_layout.addLayout(checkbox_layout)
            # Set layout
            self.setLayout(main_layout)

        def add_row(self, checked=None, rec_id=None, app_id=None,
                    settings=None, max_time=None, file_ext=None,
                    autoplay=True):
            row_position = self.tableWidget.currentRow()
            if row_position < 0:
                row_position = self.tableWidget.rowCount()
            else:
                row_position += 1
            self.tableWidget.insertRow(row_position)
            # Add run line edit widget to col 0
            rec_line_edit = QLineEdit()
            if rec_id is None:
                rec_id = 'R%i' % (row_position+1)
            rec_line_edit.setText(rec_id)
            self.tableWidget.setCellWidget(row_position, 0, rec_line_edit)
            # Rename default IDs
            update_rec_ids = self.update_rec_ids_checkbox.isChecked()
            if update_rec_ids:
                for r in range(row_position+1, self.tableWidget.rowCount()):
                    rec_line_edit = self.tableWidget.cellWidget(r, 0)
                    rec_id = rec_line_edit.text()
                    if rec_line_edit.text() == 'R%i' % (r):
                        new_rec_id = 'R%i' % (r+1)
                        rec_line_edit.setText(new_rec_id)
            # Add combo box to col 1
            cond_combo_box = QComboBox()
            cond_combo_box.addItem('Selection')
            for app_info in self.apps_manager.apps_dict.values():
                opt_text = '%s (%s)' % (app_info['name'],
                                        app_info['id'])
                opt_data = app_info['id']
                cond_combo_box.addItem(opt_text, userData=opt_data)
            self.tableWidget.setCellWidget(row_position, 1, cond_combo_box)
            if app_id is not None:
                for i in range(cond_combo_box.count()):
                    if cond_combo_box.itemData(i) == app_id:
                        cond_combo_box.setCurrentIndex(i)
                        break
            # Add settings line edit widget to col 2
            settings_line_edit = QLineEdit()
            settings_line_edit.setProperty("class", "line-edit-table")
            settings_line_edit.setSizePolicy(QSizePolicy.Expanding,
                                             QSizePolicy.Expanding)
            search_button_color = self.theme_colors['THEME_MAIN_BUTTON_DARK']
            icon = gu.get_icon("search.svg", custom_color=search_button_color)
            search_action = QAction(icon, 'Search', self)
            search_action.triggered.connect(
                lambda: self.on_search_settings_file(row_position))
            settings_line_edit.addAction(search_action,
                                         QLineEdit.TrailingPosition)
            self.tableWidget.setCellWidget(row_position, 2, settings_line_edit)
            if settings is not None:
                settings_line_edit.setText(settings['name'])
                settings_line_edit.settings = settings['settings']
            # Add lineEdit widget to col 3
            only_int_val = QIntValidator()
            only_int_val.setRange(0, 99999)
            max_time_line_edit = QLineEdit()
            max_time_line_edit.setValidator(only_int_val)
            self.tableWidget.setCellWidget(row_position, 3, max_time_line_edit)
            if max_time is not None:
                max_time_line_edit.setText(str(max_time))
            # Add extension widget to col 4
            file_ext_combo_box = QComboBox()
            file_ext_combo_box.addItems(['bson', 'mat', 'json'])
            if file_ext is not None:
                gu.select_entry_combobox_with_text(
                    combobox=file_ext_combo_box, entry_text=file_ext)
                # for i in range(file_ext_combo_box.count()):
                #     if file_ext_combo_box.itemText(i) == file_ext:
                #         file_ext_combo_box.setCurrentIndex(i)
                #         break
            self.tableWidget.setCellWidget(row_position, 4, file_ext_combo_box)
            # Add extension widget to col 5
            autoplay_checkbox = QCheckBox()
            autoplay_checkbox.setChecked(autoplay)
            autoplay_checkbox.setSizePolicy(QSizePolicy.Expanding,
                                            QSizePolicy.Expanding)
            self.tableWidget.setCellWidget(row_position, 5, autoplay_checkbox)

        def clear_table(self):
            self.tableWidget.setRowCount(0)

        def remove_row(self, update_rec_ids=False):
            row_position = self.tableWidget.currentRow()
            if row_position >= 0:
                self.tableWidget.removeRow(row_position)
                # Rename default IDs
                update_rec_ids = self.update_rec_ids_checkbox.isChecked()
                if update_rec_ids:
                    for r in range(row_position, self.tableWidget.rowCount()):
                        rec_line_edit = self.tableWidget.cellWidget(r, 0)
                        rec_id = rec_line_edit.text()
                        if rec_line_edit.text() == 'R%i' % (r+2):
                            new_rec_id = 'R%i' % (r+1)
                            rec_line_edit.setText(new_rec_id)

        def on_search_settings_file(self, row_position):
            directory = gu.existing_folder(paths.settings_dir(
                self.apps_manager.accounts_manager.account))
            file = QFileDialog.getOpenFileName(caption="App settings",
                                               dir=directory)[0]
            if file != '':
                # Load settings
                with open(file, 'r') as f:
                    settings = json.load(f)
                # Update line edit
                line_edit = self.tableWidget.cellWidget(row_position, 2)
                line_edit.setText(os.path.basename(file))
                line_edit.settings = settings

        def get_session_plan(self):
            session_plan = list()
            for i in range(self.tableWidget.rowCount()):
                # Get run id
                rec_id_line_edit = self.tableWidget.cellWidget(i, 0)
                rec_id = rec_id_line_edit.text()
                # Get app
                app_combo_box = self.tableWidget.cellWidget(i, 1)
                app_id = app_combo_box.currentData(Qt.UserRole)
                # Get settings
                settings_line_edit = self.tableWidget.cellWidget(i, 2)
                settings_name = settings_line_edit.text()
                settings = getattr(settings_line_edit, 'settings', None)
                # Max time
                max_time_line_edit = self.tableWidget.cellWidget(i, 3)
                max_time = max_time_line_edit.text()
                max_time = int(max_time) if len(max_time) > 0 else None
                # File extension
                file_ext_combo_box = self.tableWidget.cellWidget(i, 4)
                file_ext = file_ext_combo_box.currentText()
                # Aut0play
                autoplay_checkbox = self.tableWidget.cellWidget(i, 5)
                autoplay = autoplay_checkbox.isChecked()
                # Append to session plan
                run = dict()
                run['rec_id'] = rec_id
                run['app_id'] = app_id
                run['settings'] = {'name': settings_name, 'settings': settings}
                run['max_time'] = max_time
                run['file_ext'] = file_ext
                run['autoplay'] = autoplay
                session_plan.append(run)
            return session_plan

        def load_session_plan(self, session_plan):
            self.clear_table()
            for run in session_plan:
                self.add_row(rec_id=run['rec_id'],
                             app_id=run['app_id'],
                             settings=run['settings'],
                             max_time=run['max_time'],
                             file_ext=run['file_ext'],
                             autoplay=run['autoplay'])


class FakeUser(QThread):

    app_power = Signal(dict)
    app_play = Signal()
    app_stop = Signal()
    session_finished = Signal()

    def __init__(self, medusa_interface, app_state, run_state, session_config):
        super().__init__()
        self.medusa_interface = medusa_interface
        self.app_state = app_state
        self.run_state = run_state
        self.session_config = session_config
        self.continue_to_next_run = False
        self.stop = False

    def handle_exception(self, ex):
        # Treat exception
        if not isinstance(ex, exceptions.MedusaException):
            ex = exceptions.MedusaException(
                ex, importance='unknown', scope='app',
                origin='studies_panel/studies_panel/handle_exception')
        # # Notify exception to gui main
        self.medusa_interface.error(ex)

    def run(self):
        try:
            for run in self.session_config['plan']:
                self.continue_to_next_run = False
                while self.app_state.value != constants.APP_STATE_OFF:
                    # Check stop session
                    if self.stop or self.continue_to_next_run:
                        break
                    time.sleep(0.1)
                # Check continue
                if self.continue_to_next_run:
                    continue
                # Check stop session
                if self.stop:
                    break
                self.app_power.emit(run)
                # Wait until the app is ON
                while self.app_state.value != constants.APP_STATE_ON:
                    # Check stop session
                    if self.stop or self.continue_to_next_run:
                        break
                    time.sleep(0.1)
                # Check continue
                if self.continue_to_next_run:
                    continue
                # Check stop session
                if self.stop:
                    break
                if run['autoplay']:
                    self.app_play.emit()
                    play_time = time.time()
                # Wait until the run has finished
                while self.run_state.value != constants.RUN_STATE_FINISHED:
                    # Check stop session
                    if self.stop or self.continue_to_next_run:
                        break
                    # Check max time
                    if run['max_time'] is not None:
                        if time.time() - play_time > run['max_time']:
                            break
                    # Check manual interactions
                    if self.run_state.value == constants.RUN_STATE_STOP:
                        self.continue_to_next_run = True
                        break
                    time.sleep(0.1)
                # Check manual stop
                if not self.continue_to_next_run:
                    self.app_stop.emit()
                # Wait until the app is OFF
                while self.app_state.value != constants.APP_STATE_OFF:
                    # Check stop session
                    if self.stop:
                        break
                    time.sleep(0.1)
                # Check stop session
                if self.stop:
                    break

            # Wait until the app is OFF
            while self.app_state.value != constants.APP_STATE_OFF:
                # Check stop session
                if self.stop:
                    break
                time.sleep(0.1)

            self.session_finished.emit()

        except Exception as e:
            self.handle_exception(e)
            self.session_finished.emit()

    def debug_session_state(self, step):
        logger.debug('Session step %i: app state %i, run state %i', step,
                     self.app_state.value, self.run_state.value)


