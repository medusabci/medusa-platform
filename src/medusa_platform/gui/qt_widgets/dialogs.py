# Python imports
import logging
import multiprocessing
import os, time
# External imports
from PySide6.QtUiTools import loadUiType
from PySide6.QtCore import Signal, Qt, QThread
from PySide6.QtGui import (QIcon, QTextCursor, QPixmap, QFont,
                           QFontDatabase)
from PySide6.QtWidgets import *

from medusa_platform import constants
from medusa_platform import paths
# Medusa imports
from medusa_platform.gui import gui_utils

logger = logging.getLogger(__name__)


# PREDEFINED DIALOG GUIS
gui_about = loadUiType(paths.resource('gui/ui_files/about.ui'))[0]
gui_about_app = loadUiType(paths.resource('gui/ui_files/about_app.ui'))[0]


class MedusaDialog(QDialog):
    """Dialog skeleton for medusa, Inherit from this class to create custom
    dialogs with the proper style
    """
    def __init__(self, window_title, theme_colors=None, width=480, heigh=270,
                 pos_x=None, pos_y=None):
        try:
            super().__init__()
            # Set style
            self.theme_colors = gui_utils.get_theme_colors('dark') if \
                theme_colors is None else theme_colors
            self.stl = gui_utils.set_css_and_theme(self, self.theme_colors)
            self.setWindowIcon(QIcon(
                paths.resource('gui/images/medusa_task_icon.png')))
            self.setWindowTitle(window_title)
            if pos_x is not None and pos_y is not None:
                self.move(pos_x, pos_y)
            if width is not None and heigh is not None:
                self.resize(width, heigh)

            layout = self.create_layout()
            if layout is None:
                raise ValueError('Layout is None')
            self.setLayout(layout)
        except Exception as ex:
            raise ex

    def create_layout(self):
        """Creates the layout of the dialog. Reimplement this method to create
        your custom layout.
        """
        label = QLabel('Empty layout')
        layout = QVBoxLayout()
        layout.addWidget(label)
        return layout


def confirmation_dialog(text, title, informative_text=None, theme_colors=None,
                        icon_path=None):
    """ Shows a confirmation dialog with 2 buttons that displays the input
    message.

    :param text: string
        Message to display
    :param title: string
        Window title
    """
    msg = QMessageBox()
    msg.setIcon(QMessageBox.Information)
    msg.setText(text)
    if informative_text is not None:
        msg.setInformativeText(informative_text)
    msg.setWindowTitle(title)
    msg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    if icon_path is None:
        msg.setWindowIcon(QIcon(
            paths.resource('gui/images/medusa_task_icon.png')))
    else:
        msg.setWindowIcon(QIcon(icon_path))
    msg.setWindowFlags(msg.windowFlags() | Qt.WindowStaysOnTopHint)
    theme_colors = gui_utils.get_theme_colors('dark') if \
        theme_colors is None else theme_colors
    stl = gui_utils.set_css_and_theme(msg, theme_colors)
    res = msg.exec_()
    if res == QMessageBox.Yes:
        return True
    else:
        return False


def info_dialog(message, title, theme_colors=None):
    """ Shows an error dialog with an 'Ok' button that displays the input
    message.

    :param message: string
        Message to display
    :param title: string
        Window title
    """
    msg = QMessageBox()
    msg.setIcon(QMessageBox.Information)
    msg.setText(message)
    msg.setWindowTitle(title)
    msg.setStandardButtons(QMessageBox.Ok)
    msg.setWindowIcon(QIcon(paths.resource('gui/images/medusa_task_icon.png')))
    msg.setWindowFlags(msg.windowFlags() | Qt.WindowStaysOnTopHint)
    theme_colors = gui_utils.get_theme_colors('dark') if \
        theme_colors is None else theme_colors
    stl = gui_utils.set_css_and_theme(msg, theme_colors)
    return msg.exec_()


def error_dialog(message, title, theme_colors=None, details=None,
                 action=None, warning=False):
    """ Shows an error in an ErrorDialog and waits until it is closed.

    :param message: string
        Message to display: what happened and what to do
    :param title: string
        Window title
    :param details: string
        Technical details (a traceback, api_client.WebError.details), in a
        box that "Show details" opens
    :param action: string
        Label of a button that does something about the error, shown with
        'Close' instead of 'OK'
    :param warning: bool
        True for a problem the user can fix (errors.PlatformError): it gets
        a warning icon instead of the error one.
    :return: bool
        True if the action button was clicked.
    """
    dialog = ErrorDialog(message, title, theme_colors, details, action,
                         warning)
    dialog.exec()
    return dialog.action_clicked


class ErrorDialog(QDialog):
    """An error for the user: an icon, the message, and the technical
    details in a box that opens on demand. It can be resized, so that a long
    traceback can be read, and its text can be selected and copied."""

    def __init__(self, message, title, theme_colors=None, details=None,
                 action=None, warning=False):
        super().__init__()
        self.message = message
        self.details = details
        self.action_clicked = False
        theme_colors = gui_utils.get_theme_colors('dark') if \
            theme_colors is None else theme_colors
        gui_utils.set_css_and_theme(self, theme_colors)
        self.setWindowIcon(QIcon(
            paths.resource('gui/images/medusa_task_icon.png')))
        self.setWindowTitle(title)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setSizeGripEnabled(True)

        # The icon and the message
        icon = QLabel()
        icon.setPixmap(self.style().standardIcon(
            QStyle.SP_MessageBoxWarning if warning
            else QStyle.SP_MessageBoxCritical).pixmap(40, 40))
        icon.setAlignment(Qt.AlignTop)
        text = QLabel(message)
        # Plain text: an exception's message is not HTML
        text.setTextFormat(Qt.PlainText)
        text.setWordWrap(True)
        text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        text.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        text.setMinimumWidth(420)
        top = QHBoxLayout()
        top.setSpacing(16)
        top.addWidget(icon)
        top.addWidget(text, 1)

        # The details, closed at first
        self.details_box = QPlainTextEdit(details or '')
        self.details_box.setReadOnly(True)
        self.details_box.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.details_box.setFont(
            QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.details_box.setMinimumHeight(160)
        self.details_box.hide()

        # The buttons: about the details on the left, to close on the right
        buttons = QHBoxLayout()
        if details:
            self.details_button = QPushButton('Show details')
            self.details_button.clicked.connect(self.toggle_details)
            buttons.addWidget(self.details_button)
            self.copy_button = QPushButton('Copy')
            self.copy_button.setToolTip(
                'Copy the message and the details, to send them')
            self.copy_button.clicked.connect(self.copy)
            buttons.addWidget(self.copy_button)
        buttons.addStretch(1)
        if action is not None:
            action_button = QPushButton(action)
            action_button.clicked.connect(self.on_action)
            buttons.addWidget(action_button)
        close_button = QPushButton('OK' if action is None else 'Close')
        close_button.setDefault(True)
        close_button.clicked.connect(self.accept)
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(16)
        layout.addLayout(top)
        layout.addWidget(self.details_box, 1)
        layout.addLayout(buttons)

    def toggle_details(self):
        show = self.details_box.isHidden()
        self.details_box.setVisible(show)
        self.details_button.setText('Hide details' if show
                                    else 'Show details')
        if show:
            # Room for a traceback; the user can resize it further
            self.resize(max(self.width(), 780), max(self.height(), 460))
        else:
            self.adjustSize()

    def copy(self):
        QApplication.clipboard().setText(
            '%s\n\n%s' % (self.message, self.details))
        self.copy_button.setText('Copied')

    def on_action(self):
        self.action_clicked = True
        self.accept()


def warning_dialog(message, title, theme_colors=None):
    """ Shows a warning dialog with an 'Ok' button that displays the input
    message.

    :param message: string
        Message to display
    :param title: string
        Window title
    """
    msg = QMessageBox()
    msg.setIcon(QMessageBox.Warning)
    msg.setText(message)
    msg.setWindowTitle(title)
    msg.setStandardButtons(QMessageBox.Ok)
    msg.setWindowIcon(QIcon(paths.resource('gui/images/medusa_task_icon.png')))
    msg.setWindowFlags(msg.windowFlags() | Qt.WindowStaysOnTopHint)
    theme_colors = gui_utils.get_theme_colors('dark') if \
        theme_colors is None else theme_colors
    stl = gui_utils.set_css_and_theme(msg, theme_colors)
    return msg.exec_()


class ThreadProgressDialog(MedusaDialog):
    """ This class implements a progress bar dialog. The dialog does not block
    the main process and can be controlled through several functions. It is
    designed to be used with a working thread that updates the values of the
    dialog.

    Examples
    --------
    Usage example:

    def update(progress_dialog):
        value = 0
        while True:
            time.sleep(0.5)
            value += 1
            progress_dialog.update_value(value)
            progress_dialog.update_action('Action %i' % (value // 5))
            progress_dialog.update_log('Action %i' % (value // 2))

            if progress_dialog.abort:
                break

        logger.debug('Thread terminated')

    # Show dialog
    progress_dialog = ThreadProgressDialog('Progress bar test', 0, 100)
    progress_dialog.show()

    # Start working thread
    th = threading.Thread(target=update, args=(progress_dialog, ))
    th.start()
    """

    done = Signal()

    def __init__(self, window_title, min_pbar_value, max_pbar_value,
                 theme_colors=None):
        """Class constructor.

        Parameters
        ----------
        min_pbar_value: int
            Minimum value of the progress bar
        max_pbar_value: int
            Maximum value of the progress bar
        theme_colors: dict or None
            Theme colors
        """
        # Attributes
        self.min_pbar_value = min_pbar_value
        self.max_pbar_value = max_pbar_value
        self.queue = multiprocessing.Queue()
        self.abort = False
        self._finished = False

        # Set layout
        super().__init__(window_title, theme_colors)

        # Start listener
        self.listener = self.Listener(self.queue)
        self.listener.update_action_signal.connect(self.__update_action)
        self.listener.update_value_signal.connect(self.__update_value)
        self.listener.update_log_signal.connect(self.__update_log)
        self.listener.start()

        # Show
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setModal(True)

    def create_layout(self):
        # Create widgets
        self.action_label = QLabel('Action')
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(self.min_pbar_value, self.max_pbar_value)
        self.log_box = QTextBrowser()
        self.ok_button = QPushButton('Ok')
        self.ok_button.setEnabled(False)
        self.ok_button.clicked.connect(self.on_ok_button_clicked)
        # Create layout
        layout = QVBoxLayout()
        # Add widgets
        layout.addWidget(self.action_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.log_box)
        layout.addWidget(self.ok_button)
        return layout

    def update_action(self, action):
        self.queue.put(('action', action))

    def __update_action(self, action):
        self.action_label.setText(action)

    def update_value(self, value):
        self.queue.put(('value', value))

    def __update_value(self, value):
        self.progress_bar.setValue(value)

    def update_log(self, message, style=None):
        self.queue.put(('log', [message, style]))

    def __update_log(self, message, style):
        # Default styles
        if isinstance(style, str):
            if style == 'error':
                style = {'color': self.theme_colors['THEME_RED']}
            elif style == 'warning':
                style = {'color': self.theme_colors['THEME_YELLOW']}
            else:
                raise ValueError('Custom style %s not recognized' % style)
        elif isinstance(style, dict):
            pass
        elif style is None:
            style = {}
        else:
            raise ValueError('Unrecognized style type')
        # Append message
        formatted_msg = self.format_log_msg(message, **style)
        self.log_box.append(formatted_msg)
        self.log_box.moveCursor(QTextCursor.End)

    def format_log_msg(self, msg, **kwargs):
        # Default style
        kwargs.setdefault('color', self.theme_colors['THEME_TEXT_LIGHT'])
        kwargs.setdefault('font-size', '9pt')
        # Format css
        style = ''
        for key, value in kwargs.items():
            if not isinstance(value, str):
                raise ValueError('Type of %s must be str' % key)
            style += '%s: %s;' % (key, value)
        return '<p style="margin:0;margin-top:2;%s"> >> %s </p>' % (style, msg)

    def on_ok_button_clicked(self, checked=None):
        self.close()

    def finish(self):
        self._finished = True
        self.ok_button.setEnabled(True)

    def closeEvent(self, event):
        if not self._finished:
            self.abort = True
            # todo: implement abort functionality
            error_dialog('The operation must finish before closing the '
                         'dialog', 'Wait')
            event.ignore()
            return
        self.listener.finish()
        self.done.emit()
        event.accept()

    class Listener(QThread):

        update_action_signal = Signal(str)
        update_value_signal = Signal(int)
        update_log_signal = Signal(str, object)

        def __init__(self, queue):
            super().__init__()
            self.queue = queue
            self.stop = False

        def run(self):
            while not self.stop:
                el, val = self.queue.get()
                if el == 'action':
                    self.update_action_signal.emit(val)
                elif el == 'value':
                    self.update_value_signal.emit(val)
                elif el == 'log':
                    self.update_log_signal.emit(val[0], val[1])

        def finish(self):
            self.stop = True
            self.queue.put((None, None))
            self.wait()


class AboutDialog(QDialog, gui_about):

    def __init__(self, parent=None, alias=''):
        super().__init__(parent)
        self.setupUi(self)
        theme_colors = gui_utils.get_theme_colors('dark')
        self.stl = gui_utils.set_css_and_theme(self, theme_colors)
        self.setWindowIcon(QIcon(
            paths.resource('gui/images/medusa_task_icon.png')))
        self.setWindowTitle('About MEDUSA©')

        # Details
        self.label_date.setText(
            '' if paths.is_installed() else 'Developer mode')
        self.label_version.setText(
            '%s [%s]' % (constants.VERSION, constants.CODENAME))
        self.label_license.setText('Licensed to ' + alias)

        # Textbrowser
        TEXT_BROWSER_TEMPLATE = \
            '<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" ' \
            '"http://www.w3.org/TR/REC-html40/strict.dtd"><html><head> <meta ' \
            'name="qrichtext" content="1" /><meta charset="utf-8"/> ' \
            '<style>%s</style></head><body>%s</body></html>'
        style = 'p, li { white-space: pre-wrap; } p { font-family: "Roboto ' \
                'Mono"; font-size: 8pt;} a {text-decoration: ' \
                'none; color:#bb22b3;}'
        body_ = '<p align="justify">Please cite us: ' \
                'Eduardo Santamaría-Vázquez, Víctor Martínez-Cagigal, ' \
                'Diego Marcos-Martínez, Víctor Rodríguez-González, Sergio ' \
                'Pérez-Velasco, Selene Moreno-Calderón, Roberto Hornero, ' \
                '"MEDUSA: A Novel Brain-Computer Interface Platform based on ' \
                'Python", Computer Methods & Programs in Biomedicine, 2022.' \
                '<br><br>' \
                'More information at <a ' \
                'href="https://medusabci.com/">www.medusabci.com</a>. ' \
                'Powered by <a ' \
                'href="https://gib.tel.uva.es/">Grupo de ' \
                'Ingeniería Biomédica</a>, University of Valladolid, Spain.</p>'
        self.about_details.setText(TEXT_BROWSER_TEMPLATE % (style, body_))

        self.setModal(True)


class AboutAppDialog(QDialog, gui_about_app):

    def __init__(self, app_info, app_icon_path, parent=None, alias=''):
        super().__init__(parent)
        self.setupUi(self)
        self.resize(800, 325)
        theme_colors = gui_utils.get_theme_colors('dark')
        self.stl = gui_utils.set_css_and_theme(self, theme_colors)
        self.setWindowIcon(QIcon(
            paths.resource('gui/images/medusa_task_icon.png')))
        self.setWindowTitle('About')
        dev_app = app_info['compilation-date'] == 'development'
        # Icon
        pixmap = QPixmap(app_icon_path)
        # Set the maximum width for the image
        max_width = 300
        scaled_pixmap = pixmap.scaledToWidth(max_width)
        self.icon.setPixmap(scaled_pixmap)

        # Details
        self.label_app_name.setText(app_info['name'])
        if dev_app:
            # Set title style
            self.label_app_name.setAlignment(Qt.AlignCenter)
            # Set development version label
            self.label_target.setText('Development version')
            font = QFont()
            font.setPointSize(12)
            self.label_target.setFont(font)
            self.label_target.setAlignment(Qt.AlignCenter)
            # Set creation date
            self.label_installation_date.setText(
                'Created on %s' % app_info['installation-date'])
            self.label_installation_date.setAlignment(Qt.AlignCenter)
            # Hide unused labels
            self.label_version.setVisible(False)
            self.label_compilation_date.setVisible(False)
            self.label_license.setVisible(False)
            self.about_details.setVisible(False)
            self.resize(600, 325)
        else:
            # Labels
            self.label_version.setText('[%s]' % (app_info['version']))
            self.label_target.setText(
                'For MEDUSA PLATFORM %s' % app_info['target'])
            self.label_compilation_date.setText(
                'Built on %s' % app_info['compilation-date'])
            self.label_installation_date.setText(
                'Installed on %s' % app_info['installation-date'])
            self.label_license.setText('Licensed to %s' % alias)
            # Text browser
            TEXT_BROWSER_TEMPLATE = \
                '<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" ' \
                '"http://www.w3.org/TR/REC-html40/strict.dtd"><html><head> ' \
                '<meta name="qrichtext" content="1" /><meta charset="utf-8"/> ' \
                '<style>%s</style></head><body>%s</body></html>'
            style = 'p, li { white-space: pre-wrap; } p { font-family: "Roboto ' \
                    'Mono"; font-size: 8pt;} a {text-decoration: none; ' \
                    'color:#bb22b3;}'
            body_ = '<p align="justify">%s</p>' \
                    'More information at <a href="https://medusabci.com/market/%s">' \
                    'www.medusabci.com/market/%s</a>.' % \
                    (app_info['description'], app_info['id'], app_info['id'])
            self.about_details.setText(TEXT_BROWSER_TEMPLATE % (style, body_))
        self.setModal(True)


if __name__ == '__main__':
    import sys, threading

    def update(progress_dialog):
        value = 0
        while True:
            time.sleep(0.1)
            value += 1
            progress_dialog.update_value(value)
            progress_dialog.update_log('Operation #%i' % value)
            if value % 5 == 0:
                progress_dialog.update_action('Action %i' % (value // 5))

            if progress_dialog.abort:
                break

        logger.debug('Thread terminated')

    application = QApplication(sys.argv)
    # Show dialog
    progress_dialog = ThreadProgressDialog('Progress bar test', 0, 100)
    progress_dialog.show()
    # Start thread
    th = threading.Thread(target=update, args=(progress_dialog, ))
    th.start()
    sys.exit(application.exec_())

