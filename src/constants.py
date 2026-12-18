"""This file contains the constants and default paths used through Medusa

Attributes
----------
PLATFORM_MAJOR: str
    Major version of the running code, e.g. 'v2027'. It names the per-major
    folders (see paths.py).
LSL_CONFIG_FILE: str
    Default path for the LSL config file to use on Medusa start
PLOTS_CONFIG_FILE
    Default path for the plots dashboard config file to use on Medusa start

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

# ================================== VERSION ================================= #
# Major version of the running code. It names the per-major folders (paths.py).
# TODO P5: take it from the version in pyproject.toml.
PLATFORM_MAJOR = 'v2027'

# =============================== DEFAULT PATHS ============================== #
# Config files
LSL_CONFIG_FILE = 'lsl_config.json'
PLOTS_CONFIG_FILE = 'plots_config.json'
LOG_CONFIG_FILE = 'log_config.json'
APPS_CONFIG_FILE = 'apps_config.json'
GUI_CONFIG_FILE = 'gui_config.json'
STUDIES_CONFIG_FILE = 'studies_config.json'
ACCOUNTS_DIR = 'accounts'

# Images folder, relative to src/. Platform's code uses paths.resource();
# only apps that have not been ported yet use this (e.g. dream).
# TODO P14: remove once the apps are ported.
IMG_FOLDER = 'gui/images'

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

