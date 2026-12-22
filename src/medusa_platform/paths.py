"""Every runtime location of MEDUSA Platform.

This module is the only code that knows where things live. The rest of
Platform asks it for a location instead of building path strings.

Platform runs in one of two modes:

- Installed: the MEDUSA installer wrote ``install.json`` into the program
  folder. Internal state lives in the user's application-data folder, e.g.
  ``%LOCALAPPDATA%\\MEDUSA\\Platform\\v2027`` on Windows.
- Developer mode: a checkout of the repository, without ``install.json``.
  Internal state lives in ``<repo>/.runtime``, so a development copy never
  touches the settings of an installed one.

User data (apps in development, recordings, studies) lives in
``~/MEDUSA/Platform/<account>`` in both modes. Internal state and user data
are kept per MEDUSA account, not per OS user.

The environment variable ``MEDUSA_HOME`` overrides both roots: state goes to
``$MEDUSA_HOME/state/<major>`` and user data to ``$MEDUSA_HOME/data``.

The functions only build paths and never create folders: whoever writes a
file creates its parent folders.
"""

import json
import os
import re
import importlib.resources
from pathlib import Path

import platformdirs

from medusa_platform import constants

INSTALL_FILE = 'install.json'
ENV_HOME = 'MEDUSA_HOME'

# The folder that holds src/: the repository root in developer mode, the
# program folder when installed (both have the same shape). This module is
# src/medusa_platform/paths.py
_PROGRAM_DIR = Path(__file__).resolve().parents[2]

# Names Windows does not allow for files or folders
_RESERVED_NAMES = {'CON', 'PRN', 'AUX', 'NUL',
                   *('COM%i' % i for i in range(1, 10)),
                   *('LPT%i' % i for i in range(1, 10))}


# ================================ PROGRAM =================================== #
def program_dir() -> Path:
    """Folder that holds ``src/``. Platform only reads from it."""
    return _PROGRAM_DIR


def install_info() -> dict | None:
    """Contents of ``install.json``, written by the installer (product,
    version, install date, scope, installer version). None in developer
    mode."""
    try:
        text = (program_dir() / INSTALL_FILE).read_text(encoding='utf-8')
    except FileNotFoundError:
        return None
    return json.loads(text)


def is_installed() -> bool:
    """True if the MEDUSA installer installed this copy, False in developer
    mode."""
    return (program_dir() / INSTALL_FILE).is_file()


def major() -> str:
    """Major version of the running code, e.g. 'v2027'."""
    return constants.PLATFORM_MAJOR


def resource(relative_path: str) -> str:
    """Absolute path of a file shipped with the code, given relative to the
    medusa_platform package: resource('gui/ui_files/main_window.ui').

    Returns a str because its callers are Qt functions (loadUiType, QIcon,
    QPixmap). The package always runs in place from src/ (editable install),
    so its files are real files."""
    package = importlib.resources.files('medusa_platform')
    return str(package.joinpath(relative_path))


# ============================ INTERNAL STATE ================================ #
def state_dir() -> Path:
    """Platform's internal state: settings, installed apps, logs, cache."""
    home = os.environ.get(ENV_HOME)
    if home:
        return Path(home) / 'state' / major()
    if is_installed():
        return Path(platformdirs.user_data_dir()) / 'MEDUSA' / 'Platform' / \
            major()
    return program_dir() / '.runtime'


def session_file() -> Path:
    """The signed-in account: user info and token."""
    return state_dir() / 'session.json'


def accounts_dir() -> Path:
    """Internal state of every MEDUSA account used on this computer."""
    return state_dir() / 'accounts'


def account_dir(account: str) -> Path:
    """Internal state of one MEDUSA account: account info and settings."""
    return accounts_dir() / _checked(account)


def installed_apps_dir(account: str) -> Path:
    """Apps installed from the market, licensed to this account."""
    return account_dir(account) / 'apps'


def logs_dir() -> Path:
    return state_dir() / 'logs'


def cache_dir() -> Path:
    return state_dir() / 'cache'


# =============================== USER DATA ================================== #
def data_root() -> Path:
    """Visible folder with the user data of every account."""
    home = os.environ.get(ENV_HOME)
    if home:
        return Path(home) / 'data'
    return Path.home() / 'MEDUSA' / 'Platform'


def data_dir(account: str) -> Path:
    """User data of one MEDUSA account."""
    return data_root() / _checked(account)


def workspace_apps_dir(account: str) -> Path:
    """The account's own apps (new, customized, Git clones) for this major."""
    return data_dir(account) / 'apps' / major()


def recordings_dir(account: str) -> Path:
    """Default recordings folder of the account, shared by all majors."""
    return data_dir(account) / 'recordings'


def studies_dir(account: str) -> Path:
    """Default studies folder of the account, shared by all majors."""
    return data_dir(account) / 'studies'


def settings_dir(account: str) -> Path:
    """Files the account exports: session plans, channel sets, custom labels,
    dashboards."""
    return data_dir(account) / 'settings'


def legacy_account_dir(account: str) -> Path:
    """src/accounts/<account>/, where the account's apps (apps/) and their
    registry (apps_config.json) still live, because apps are imported by a
    module name built from this folder.

    TODO P2: apps move to installed_apps_dir() and workspace_apps_dir(), and
    this function and src/accounts/ are deleted."""
    return _PROGRAM_DIR / 'src' / 'accounts' / _checked(account)


# ================================ HELPERS =================================== #
def _checked(account: str) -> str:
    """Returns the account name if it is safe as a folder name.

    Account names are medusabci.com aliases: letters, digits and '_' only.
    Anything else (separators, '..', drive letters, Windows reserved names)
    raises ValueError, so an account folder never points outside its parent.
    """
    if not isinstance(account, str) or \
            re.fullmatch(r'\w+', account) is None or \
            account.upper() in _RESERVED_NAMES:
        raise ValueError('Invalid account name: %r' % (account,))
    return account
