"""This file contains the constants and default paths used through Medusa

Attributes
----------
VERSION: str
    Version of the running code, from the package metadata (pyproject.toml),
    e.g. '2027.0.0.dev0'.
PLATFORM_MAJOR: str
    Its major, e.g. 'v2027'. It names the per-major folders (see paths.py).
CODENAME: str
    Name of the major, shown with the version.
LSL_CONFIG_FILE: str
    Name of the LSL config file to use on Medusa start
PLOTS_CONFIG_FILE: str
    Name of the plots dashboard config file to use on Medusa start

PLOT_STATE_OFF: int
    Plot not working at the moment
PLOT_STATE_ON: int
    Plot busy plotting signals

APP_STATE_OFF: int
    Application not launched
APP_STATE_POWERING_ON: int
    Transitory state while the user presses the power button and the app is
    running
APP_STATE_POWERING_OFF: int
    Transitory state while the user press paradigm power button and the
    paradigm is off.
APP_STATE_ON: int
    Application launched state

RUN_STATE_READY: int
    APP is ON and waiting to start the running
RUN_STATE_RUNNING: int
    App running
RUN_STATE_PAUSED: int
    App paused
RUN_STATE_STOP: int
    Transitory state while user press the stop button and medusa is ready to
    start a new run again.
RUN_STATE_FINISHED: int
    The run is still active, but finished.

MEDUSA_LSL_TYPES: dict
    Supported LSL types in MEDUSA Platform. The keys are descriptive names and
    the values are the class in MEDUSA Kernel that refer to.

"""

import importlib.metadata

# ================================== VERSION ================================= #
# The version in pyproject.toml, as installed (Platform's editable install)
VERSION = importlib.metadata.version('medusa-platform')
# Calver: the major is the year. It names the per-major folders (paths.py)
PLATFORM_MAJOR = 'v' + VERSION.split('.')[0]
# One per major: GAIA (v2023), KRONOS (v2024), RHEA (v2025)
CODENAME = 'POSEIDON'

# =============================== DEFAULT PATHS ============================== #
# Config files and the version of their format (see config_store.py). Bump a
# version when old files can no longer be used: they are then reset.
GUI_CONFIG_FILE = 'gui_config.json'
GUI_CONFIG_VERSION = 1
LSL_CONFIG_FILE = 'lsl_config.json'
LSL_CONFIG_VERSION = 1
PLOTS_CONFIG_FILE = 'plots_config.json'
PLOTS_CONFIG_VERSION = 1
STUDIES_CONFIG_FILE = 'studies_config.json'
STUDIES_CONFIG_VERSION = 1
# The apps' registry, not a settings file. TODO P2: replaced by discovery
APPS_CONFIG_FILE = 'apps_config.json'
# The signed-in account (paths.session_file()) and the info of each account
# (in paths.account_dir()), see accounts_manager.py
SESSION_VERSION = 1
ACCOUNT_FILE = 'account.json'
ACCOUNT_VERSION = 1

# ============================ CONTROL CONSTANTS ============================= #
# MEDUSA PLOT STATES
PLOT_STATE_OFF = 0
PLOT_STATE_ON = 1

# MEDUSA APP STATES
APP_STATE_OFF = 0
APP_STATE_POWERING_ON = 1
APP_STATE_POWERING_OFF = 2
APP_STATE_ON = 3

# MEDUSA RUN STATES
RUN_STATE_READY = 0
RUN_STATE_RUNNING = 1
RUN_STATE_PAUSED = 2
RUN_STATE_STOP = 3
RUN_STATE_FINISHED = 4

# ============================= MEDUSA LSL TYPES ============================= #
MEDUSA_LSL_TYPES = {
    'EEG': 'EEG',
    'MEG': 'MEG',
    'EMG': 'EMG',
    'ECG': 'ECG',
    'NIRS': 'NIRS',
    'Other': 'CustomBiosignalData'
}

