# EXTERNAL MODULES
import html
import logging

from PySide6.QtUiTools import loadUiType
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
# MEDUSA MODULES
from medusa_platform.gui import gui_utils as gu
from medusa_platform import paths


ui_plots_panel_widget = loadUiType(
    paths.resource('gui/ui_files/log_panel_widget.ui'))[0]


class LogPanelWidget(QWidget, ui_plots_panel_widget):

    def __init__(self, data_folder, theme_colors):
        super().__init__()
        self.setupUi(self)
        # Attributes
        # Data folder of the account, where logs are saved by default
        self.data_folder = data_folder
        self.theme_colors = theme_colors
        self.log_settings = None
        self.undocked = False
        # The last line, to update it instead of adding the same one again
        self.last_key = None
        self.repeats = 0
        # Set up tool bar
        self.set_up_tool_bar_log()

    def set_undocked(self, undocked):
        self.undocked = undocked
        self.reset_tool_bar_log_buttons()

    def reset_tool_bar_log_buttons(self):
        # Set icons in buttons
        self.toolButton_log_save.setIcon(
            gu.get_icon("save_as.svg", self.theme_colors))
        self.toolButton_log_save.setToolTip('Save to file')
        self.toolButton_log_clean.setIcon(
            gu.get_icon("delete_sweep.svg", self.theme_colors))
        self.toolButton_log_clean.setToolTip('Clear log')
        self.toolButton_log_config.setIcon(
            gu.get_icon("settings.svg", self.theme_colors))
        self.toolButton_log_config.setToolTip('Log settings')
        if self.undocked:
            self.toolButton_log_undock.setIcon(
                gu.get_icon("open_in_new_down.svg", self.theme_colors))
            self.toolButton_log_undock.setToolTip(
                'Redock in main window')
        else:
            self.toolButton_log_undock.setIcon(
                gu.get_icon("open_in_new.svg", self.theme_colors))
            self.toolButton_log_undock.setToolTip('Undock')

    def set_up_tool_bar_log(self):
        """This method creates the QAction buttons displayed in the toolbar
        """
        # Creates QIcons for the app tool bar
        self.reset_tool_bar_log_buttons()
        # Connect signals to functions
        self.toolButton_log_save.clicked.connect(self.log_save)
        self.toolButton_log_clean.clicked.connect(self.log_clean)
        self.toolButton_log_config.clicked.connect(self.log_config)

    def log_save(self):
        """ Opens a dialog to save a configuration file. """
        # Icon images cannot be saved as binary data, only their paths
        fdialog = QFileDialog()
        path = fdialog.getSaveFileName(
            fdialog, 'Save log file',
            gu.existing_folder(self.data_folder),
            'Text (*.txt);; HTML (*.html)')[0]
        if path:
            with open(path, 'w') as f:
                if path.split('.')[-1] == 'txt':
                    f.write(self.text_log.toPlainText())
                elif path.split('.')[-1] == 'html':
                    f.write(self.text_log.toHtml())
                else:
                    raise ValueError('Format not supported')

    def log_clean(self):
        self.text_log.clear()
        self.last_key = None

    def log_config(self):
        raise Exception('Not implemented')

    def add_line(self, text, level=logging.INFO, style=None, line=None):
        """Adds a line for the user (the main window's show_record()).

        Parameters
        ----------
        text: str
            The line, as plain text.
        level: int
            Its logging level, which gives its colour: warnings in yellow,
            errors in red.
        style: dict or None
            CSS properties that override that, e.g. {'color': ...,
            'font-style': 'italic'}.
        line: str or None
            Names a line that updates in place, such as progress: if the
            last line has the same name, this one replaces it. A line with
            no name replaces the last one if it says the same, and gets a
            counter, "... (x3)".
        """
        key = ('text', text) if line is None else ('line', line)
        same = key == self.last_key
        if line is None:
            self.repeats = self.repeats + 1 if same else 1
            if self.repeats > 1:
                text = '%s (x%i)' % (text, self.repeats)
        if same:
            self.remove_last_line()
        css = {'color': self.theme_colors['THEME_TEXT_LIGHT']}
        if level >= logging.ERROR:
            css['color'] = self.theme_colors['THEME_RED']
        elif level >= logging.WARNING:
            css['color'] = self.theme_colors['THEME_YELLOW']
        css.update(style or {})
        css = ''.join('%s: %s;' % item for item in css.items())
        self.text_log.append(
            '<p style="margin: 0; margin-top: 2px; font-size: 9pt; %s">'
            ' &gt;&gt; %s</p>' % (css, html.escape(text)))
        self.last_key = key

    def remove_last_line(self):
        """Removes the last paragraph, even if it wraps over several lines
        on screen."""
        cursor = self.text_log.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.select(QTextCursor.BlockUnderCursor)
        cursor.removeSelectedText()


class LogPanelWindow(QMainWindow):

    close_signal = Signal()

    def __init__(self, log_panel_widget, theme_colors,
                 width=400, height=650):
        super().__init__()
        # self.plots_panel_widget = plots_panel_widget
        self.theme_colors = theme_colors
        self.setCentralWidget(log_panel_widget)
        gu.set_css_and_theme(self, self.theme_colors)
        # Window title and icon
        self.setWindowIcon(QIcon(
            paths.resource('gui/images/medusa_task_icon.png')))
        self.setWindowTitle('Log panel')
        # Resize plots window
        self.resize(width, height)
        self.show()

    def closeEvent(self, event):
        self.close_signal.emit()
        event.accept()

    def get_plots_panel_widget(self):
        return self.centralWidget()
