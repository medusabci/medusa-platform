# Built-in modules
import os, pathlib, re
# External imports
from PIL import Image, ImageQt
from PySide6.QtGui import *
from PySide6.QtCore import Qt
import numpy as np
# Medusa imports
from medusa_platform import constants
from medusa_platform import paths
from medusa_platform import exceptions
from medusa_platform.gui.themes import themes

# ------------------------------- QT UTILS ----------------------------------- #
def existing_folder(path):
    """Creates a folder of the user's data if it does not exist yet, and
    returns it as a str, e.g. as the start folder of a file dialog."""
    path = pathlib.Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def select_entry_combobox_with_text(combobox, entry_text, force_selection=False,
                                    throw_error=False, case_sensitive=True):
    """
    Selects an entry in a QComboBox based on its visible text.

    Parameters
    ----------
    combobox : QComboBox
        The combo box in which the entry will be selected.
    entry_text : str
        The visible text of the entry to be selected.
    force_selection : bool, optional
        If True and the entry is not found, selects the first entry by default. Default is False.
    throw_error : bool, optional
        If True and the entry is not found, raises a ValueError. Default is False.
    case_sensitive : bool, optional
        If True, the search is case-sensitive. Default is True.

    Raises
    ------
    ValueError
        If `throw_error` is True and the entry is not found.

    Returns
    -------
    None
    """
    index = combobox.findText(entry_text) if case_sensitive else \
        combobox.findText(entry_text, Qt.MatchFixedString)
    if index >= 0:
        combobox.setCurrentIndex(index)
    else:
        if force_selection:
            combobox.setCurrentIndex(0)
        else:
            if throw_error:
                raise ValueError('Entry text not valid')
            else:
                return


def select_entry_combobox_with_data(combobox, entry_data, force_selection=False,
                                    forced_selection=None, throw_error=False):
    """
    Selects an entry in a QComboBox based on its associated user data.

    Parameters
    ----------
    combobox : QComboBox
        The combo box in which the entry will be selected.
    entry_data : Any
        The user data of the entry to be selected.
    force_selection : bool, optional
        If True and the entry is not found, selects a fallback entry. Default is False.
    forced_selection : Any, optional
        User data to select if `entry_data` is not found and `force_selection` is True.
        If not found or None, selects the first entry. Default is None.
    throw_error : bool, optional
        If True and the entry is not found, raises a ValueError. Default is False.

    Raises
    ------
    ValueError
        If `throw_error` is True and the entry is not found.

    Returns
    -------
    None
    """
    index = combobox.findData(entry_data)
    if index >= 0:
        combobox.setCurrentIndex(index)
    else:
        if force_selection:
            if forced_selection is None:
                index = 0
            else:
                index = combobox.findData(forced_selection)
                index = index if index >= 0 else 0
            combobox.setCurrentIndex(index)
        else:
            if throw_error:
                raise ValueError('Entry text not valid')
            else:
                return



# --------------------------- COLOR CONVERSION ------------------------------- #
def hex_to_rgb(hex, scale=False):
    """ Converts an hexadecimal color string to a RGB tuple.

    Parameters
    ----------
    hex: string
        Hexadecimal RGB/RGBA string (e.g., '#AABBCC' or '#AABBCCFF').

    Returns
    ---------
    color : tuple
        RGB or RGBA values.
    """
    hex = hex.lstrip('#')
    lv = len(hex)
    rgb_tuple = tuple(int(hex[i:i + lv // 3], 16) for i in range(0, lv, lv // 3))
    if scale:
        rgb_tuple = [c/255 for c in rgb_tuple]
    return rgb_tuple


def rgb_to_hex(rgb_tuple, scaled=False):
    """ Converts a RGB/RGBA color into a hexadecimal string

        Parameters
        ----------
        color : tuple
            RGB or RGBA values.

        Returns
        ---------
        hex: string
            Hexadecimal RGB/RGBA string (e.g., '#AABBCC' or '#AABBCCFF').
    """
    if scaled:
        rgb_tuple = [c + 255 for c in rgb_tuple]
    return ('#' + ''.join(['%02x' for i in range(len(rgb_tuple))])) % rgb_tuple


def rgb_to_hsv(rgb):
    """ Converts RGB to HSV (Hue, Saturation, Value) colors.

    Parameters
    ----------
    rgb : tuple
        Tuple containing non-normalized RGB values (0-255, 0-255, 0-255).

    Returns
    ----------
    hsv : tuple
        Tuple containing non-normalized HSV values (0-360 º, 0-100 %, 0-100 %).
    """
    r = rgb[0] / 255.
    g = rgb[1] / 255.
    b = rgb[2] / 255.
    maxc = max(r, g, b)
    minc = min(r, g, b)
    rangec = (maxc - minc)
    v = maxc
    if minc == maxc:
        return 0.0, 0.0, v * 100
    s = rangec / maxc
    rc = (maxc - r) / rangec
    gc = (maxc - g) / rangec
    bc = (maxc - b) / rangec
    if r == maxc:
        h = bc - gc
    elif g == maxc:
        h = 2.0 + rc - bc
    else:
        h = 4.0 + gc - rc
    h = (h / 6.0) % 1.0
    return tuple([h * 360, s * 100, v * 100])


def hsv_to_rgb(hsv):
    """ Converts HSV to RGB colors.

        Parameters
        ----------
        hsv : tuple
            Tuple containing non-normalized HSV values
            (0-360 º, 0-100 %, 0-100 %).

        Returns
        ----------
        rgb : tuple
            Tuple containing non-normalized RGB values (0-255, 0-255, 0-255).
    """
    h = hsv[0] / 360.
    s = hsv[1] / 100.
    v = hsv[2] / 100.
    rgb = []
    if s == 0.0:
        rgb = [v, v, v]
    else:
        i = int(h * 6.0)  # XXX assume int() truncates!
        f = (h * 6.0) - i
        p = v * (1.0 - s)
        q = v * (1.0 - s * f)
        t = v * (1.0 - s * (1.0 - f))
        i = i % 6
        if i == 0:
            rgb = [v, t, p]
        if i == 1:
            rgb = [q, v, p]
        if i == 2:
            rgb = [p, v, t]
        if i == 3:
            rgb = [p, q, v]
        if i == 4:
            rgb = [t, p, v]
        if i == 5:
            rgb = [v, p, q]
    return tuple(np.array(rgb) * 255)


# ---------------------------- USEFUL METHODS -------------------------------- #
def set_point_size(element, size):
    font = element.font()
    font.setPointSize(size)
    element.setFont(font)
    return element


def img_to_icon(image):
    """ Converts a PIL Image into a QIcon

    :param image: PIL.Image
        Image to convert (RGBA).
    """
    qim = ImageQt.ImageQt(image)
    pix = QPixmap.fromImage(qim)
    qicon = QIcon(pix)
    return qicon


def img_to_pixmap(image):
    """ Converts a PIL image into a QPixmap

    :param image: PIL.Image
        Image to convert.
    """
    if image.mode == "RGB":
        r, g, b = image.split()
        im = Image.merge("RGB", (b, g, r))
    elif image.mode == "RGBA":
        r, g, b, a = image.split()
        im = Image.merge("RGBA", (b, g, r, a))
    elif image.mode == "L":
        im = image.convert("RGBA")
    im2 = im.convert("RGBA")
    data = im2.tobytes("raw", "RGBA")
    qim = QImage(data, im.size[0], im.size[1], QImage.Format_ARGB32)
    pixmap = QPixmap.fromImage(qim)
    return pixmap


def clear_layout(layout):
    """ Clears a given layout.

    :param layout: layout
        Layout to clear.
    """
    if layout is not None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            else:
                clear_layout(item.layout())


# --------------------------------------------------- CSS EDITING ---------------------------------------------------- #
def modify_properties(handle, dict_name_value):
    for name, value in dict_name_value.items():
        modify_property(handle, name, value)

def modify_property(handle, name, value):
    """ Modifies a CSS property of a given handle.

    :param handle: Qt object handle
        Handle that identifies the object to modify.
    :param name: basestring
        Name of the CSS property (e.g., 'color', 'font-size').
    :param value: basestring
        Value of the CSS property. Note that measurements must be specified, and ; is not required (e.g., '15px')
    """

    # Find if the property exists
    css_orig = handle.styleSheet()
    offset = 0
    css = css_orig
    while True:
        idx_1 = css.find(name + ":")
        if idx_1 == -1:
            # It does not exist, so append it
            prop = css_orig + name + ": " + value + ";"
            break

        idx_2 = css[idx_1:].find(";")
        if css.find("-" + name + ":") == -1:
            prop = css[idx_1:idx_1 + idx_2]
            idx_3 = prop.find(":")
            prop = css_orig[:offset + idx_1 + idx_3] + ": " + value + "; " + \
                   css_orig[offset + idx_1 + idx_2 + 1:]
            break
        else:
            # This was a property that contains the name but it is not the
            # desired one. For instance, 'background-color'
            # contains 'color'
            css = css[idx_1 + idx_2:]
            offset += idx_1 + idx_2

    # Update the CSS
    handle.setStyleSheet(prop)
    return prop


def get_property(handle, name):
    """ Gets the value of a given CSS property in a handle.

    :param handle: Qt object handle
        Handle that identifies the object.
    :param name: basestring
        Name of the CSS property (e.g., 'color', 'font-size').
    """
    # Find if the property exists
    css = handle.styleSheet()

    # Find the appropriate property, not just one that contains the given name
    while True:
        idx_1 = css.find(name + ":")
        if idx_1 == -1:
            # It does not exist
            print(handle.styleSheet())
            raise ValueError('Property "%s" is not specified in %s.' % (name, handle))

        idx_2 = css[idx_1:].find(";")
        if css.find("-" + name + ":") == -1:
            value = css[idx_1:idx_1+idx_2]
            value = value.replace(name + ": ", "")  # Delete its name
            break
        else:
            # This was a property that contains the name but it not the desired one. For instance, 'background-color'
            # contains 'color'
            css = css[idx_1 + idx_2:]
    return value


# ============================ THEME DEFINITIONS ============================ #
def set_css_and_theme(gui_handle, theme_colors, stylesheet_path=None):
    """Reads the stylesheet and sets a theme.

    :param gui_handle: object
        Instance of the GUI.
    :param theme_colors: basestring
        Theme to select:
           'dark': Dark theme (i.e., darcula).
    :return stylesheet: basestring
        Gui stylesheet.
    """
    if stylesheet_path is None:
        stylesheet_path = paths.resource('gui/style.css')
    stl = load_stylesheet(stylesheet_path)
    stl = set_theme(stl, theme_colors)
    gui_handle.setStyleSheet(stl)
    return stl


def load_stylesheet(path, charset='utf-8'):
    """ Loads and decodes a stylesheet in stylesheet parameter.

    :param path: basestring
        Absolute path of the CSS file.
    :param charset: basestring
        (Optional, default='utf-8') Decoding charset.

    :return stylesheet: basestring
        Decoded stylesheet
    """
    with open(path, "rb") as f:
        stl = f.read().decode(charset)
    return stl


def set_theme(stylesheet, theme_colors):
    """ Sets a theme by replacing key string in the stylesheet.

    :param stylesheet: basestring
        Stylesheet to modify
    :param theme_colors: basestring
        Theme selection:
            'dark': Dark theme (i.e., darcula).

    :return stylesheet: basestring
        Modified stylesheet
    """
    for key, color in theme_colors.items():
        stylesheet = stylesheet.replace('@' + key, color)
    return stylesheet


def get_theme_colors(theme='dark'):
    """ Returns the colors of the given theme.

    :return dictionary: theme colors
    """
    theme_colors = themes[theme]
    return theme_colors


def get_icon(icon_name, theme_colors=None, enabled=True, custom_color=None):
    if theme_colors is None:
        theme_colors = get_theme_colors('dark')

    # Does it exist?
    icon_path = paths.resource('gui/images/icons/svg/%s' % icon_name)
    if not os.path.isfile(icon_path):
        raise FileNotFoundError('Icon %s not found!' % icon_path)

    # Get the icon colors (gradient)
    if enabled:
        color_start = theme_colors['THEME_ICON_COLOR_START']
        color_end = theme_colors['THEME_ICON_COLOR_END']
    else:
        color_start = theme_colors['THEME_ICON_COLOR_DISABLED']
        color_end = theme_colors['THEME_ICON_COLOR_DISABLED']

    # Custom color?
    if custom_color is not None:
        color_start = custom_color
        color_end = custom_color

    # Read the SVG data
    fin = open(icon_path, "rt")
    data = fin.read()
    fin.close()

    # Detect if gradient is there
    gradient = '<linearGradient id="grad1" x1="0%%" y1="100%%" x2="100%%" ' \
               'y2="0%%"> <stop offset="0%%" ' \
               'style="stop-color:%s;stop-opacity:1"/> <stop ' \
               'offset="100%%" style="stop-color:%s;stop-opacity:1" />' \
               '</linearGradient>' % (color_start, color_end)
    if '"grad1"' not in data:
        # Not there, so create it
        idx = data.find('<path')
        data = data[:idx] + ('<defs>%s</defs>' % gradient) + data[idx:]
    else:
        # It's there, so we need to update it
        for match in re.findall('<defs>(.*?)</defs>', data):
            data = data.replace('<defs>%s</defs>' % match, '<defs>%s</defs>'
                                % gradient)

    # Modify the SVG data to insert the gradient
    fill_str = 'url(#grad1)'
    if data.count('fill=') > 0:
        for match in re.findall('fill="(.*?)\"', data):
            data = data.replace('fill="%s"' % match, 'fill="%s"' % fill_str)
    else:
        data = data.replace('<path ', '<path fill="%s" ' % fill_str)

    # Write it in the file
    fin = open(icon_path, "wt")
    fin.write(data)
    fin.close()

    # Return the icon
    return QIcon(icon_path)
