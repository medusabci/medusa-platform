
from medusa_platform import utils
from medusa_platform import constants, paths
from medusa_platform.gui.qt_widgets import dialogs
from PySide6.QtWidgets import *


class UpdatesManager:

    def __init__(self, medusa_interface):
        # Attributes
        self.medusa_interface = medusa_interface
        # Platform's releases, set by main_window when fetch_platform_versions
        # answers. The kernel is updated only with Platform releases (uv.lock)
        self.platform_versions_info = None

    def handle_exception(self, ex):
        # Send exception to gui main
        self.medusa_interface.error(ex)

    @staticmethod
    def fetch_platform_versions():
        """Platform's releases on GitHub. main_window runs it in the
        background. Raises api_client.WebError."""
        return utils.get_medusa_repo_releases_info(
            depth=0, repo='medusa-platform', exclude_prereleases=False)

    def show_check_for_updates_dialog(self):
        dialog = self.CheckForUpdatesDialog()
        return dialog.exec(), not dialog.prereleases_checkbox.isChecked()

    def check_for_medusa_platform_updates(self, exclude_prereleases=True):
        # Check versions info (could be none if there is no internet connection)
        if self.platform_versions_info is None:
            return False, False, None
        # Developer mode updates with git
        if not paths.is_installed():
            return False, False, None
        # The latest release of this major (none before its first release)
        latest_version_info = self.platform_versions_info.get(
            constants.PLATFORM_MAJOR)
        if latest_version_info is None:
            return False, False, None
        update = False
        rejected = False
        # TODO P15: compare versions, not tag strings
        if latest_version_info['depth_2_tag'] > 'v' + constants.VERSION:
            if latest_version_info['prerelease'] and exclude_prereleases:
                return False, False, latest_version_info
            dialog = self.UpdateAvailableDialog(latest_version_info)
            update = dialog.exec()
            rejected = not update
        return update, rejected, latest_version_info

    class CheckForUpdatesDialog(dialogs.MedusaDialog):

        def __init__(self):
            super().__init__('Check for updates', width=None, heigh=None)

        def create_layout(self):
            main_layout = QVBoxLayout()
            # Label
            self.label = QLabel('Click Ok to check for updates.')
            main_layout.addWidget(self.label)
            # Check for pre-releases
            self.prereleases_checkbox = QCheckBox(
                "Check pre-releases (only for advanced users)")
            main_layout.addWidget(self.prereleases_checkbox)
            # Function buttons
            func_btn_layout = QHBoxLayout()
            func_btn_layout.addItem(
                QSpacerItem(0, 0, QSizePolicy.Expanding, QSizePolicy.Minimum))
            self.ok_btn = QPushButton('Ok')
            self.ok_btn.clicked.connect(self.on_ok_btn_clicked)
            func_btn_layout.addWidget(self.ok_btn)
            self.cancel_btn = QPushButton('Cancel')
            self.cancel_btn.clicked.connect(self.on_cancel_btn_clicked)
            func_btn_layout.addWidget(self.cancel_btn)
            main_layout.addLayout(func_btn_layout)
            return main_layout

        def on_ok_btn_clicked(self):
            self.accept()

        def on_cancel_btn_clicked(self):
            self.reject()

    class UpdateAvailableDialog(dialogs.MedusaDialog):

        def __init__(self, latest_version):
            self.latest_version = latest_version
            super().__init__('Update available', width=None, heigh=None)

        def create_layout(self):
            main_layout = QVBoxLayout()
            # Main label
            # TODO P15: update through the MEDUSA installer
            info_msg = 'MEDUSA\u00A9 Platform %s is out! Open its download ' \
                       'page?' % self.latest_version['tag_name']
            self.label = QLabel(info_msg)
            main_layout.addWidget(self.label)
            # What's new text browser
            if 'new' in self.latest_version['params']:
                self.text_browser = QTextBrowser(
                    self.latest_version['params']['new'])
                main_layout.addWidget(self.text_browser)
            # Automatic updates
            # self.disable_updates_checkbox = QCheckBox(
            #     "Disable automatic updates")
            # main_layout.addWidget(self.disable_updates_checkbox)
            # Function buttons
            func_btn_layout = QHBoxLayout()
            func_btn_layout.addItem(
                QSpacerItem(0, 0, QSizePolicy.Expanding,
                            QSizePolicy.Minimum))
            self.ok_btn = QPushButton('Ok')
            self.ok_btn.clicked.connect(self.on_ok_btn_clicked)
            func_btn_layout.addWidget(self.ok_btn)
            self.cancel_btn = QPushButton('Cancel')
            self.cancel_btn.clicked.connect(self.on_cancel_btn_clicked)
            func_btn_layout.addWidget(self.cancel_btn)
            main_layout.addLayout(func_btn_layout)
            return main_layout

        def on_ok_btn_clicked(self):
            self.accept()

        def on_cancel_btn_clicked(self):
            self.reject()