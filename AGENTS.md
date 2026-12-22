# medusa-platform

Desktop application of the MEDUSA© ecosystem. **Microkernel**: provides common services for biosignal acquisition, real-time visualization and recording, and an extension layer where **apps** (plugins) implement concrete experiments. Consumed by the non-programmer end user via `medusa-installer`.

> Workspace context: [`../AGENTS.md`](../AGENTS.md). Component-specific improvements: [`TODO.md`](TODO.md). Cross-cutting ecosystem improvements: [`../TODO.md`](../TODO.md).

---

## 1. Purpose and scope

**Is:**
- A real-time microkernel: management of LSL streams (in/out), continuous recording, live plots, GUI, login, TCP/IP communication with auxiliary processes (Unity).
- Loader and orchestrator of **apps** (plugins): discovery, instantiation, lifecycle, data flow.
- Presentation layer (PySide6) with swappable panels.
- Definition and owner of the **app contract** (what an app is and how Platform consumes it).
- Producer and consumer of the app `.zip` package format (`package_app()` / `install_app_bundle()` in `app_manager.py`).

**Is not:**
- A signal-processing library — that is `medusa-kernel`. Platform imports Kernel; it does not duplicate algorithms.
- An offline analysis tool — that is `medusa-analyzer`.
- A pip package — distributed solely via `medusa-installer` (see [`../AGENTS.md`](../AGENTS.md) §2).
- The launcher `.exe` — that is produced by `medusa-platform-exe`.
- The installer — that is `medusa-installer`.

---

## 2. Architecture

### Microkernel model

```
┌──────────────────────── medusa-platform ────────────────────────┐
│                                                                 │
│  CORE (microkernel)                  EXTENSIONS                 │
│  ────────────────                    ────────────               │
│  · Acquisition (LSL)                 · App 1  (plugin)          │
│  · Continuous recording      ◄──────►· App 2  (plugin)          │
│  · Real-time plots                   · App 3  (plugin)          │
│  · GUI / accounts / login            · …                        │
│  · TCP/IP server (Unity bridge)                                 │
│                                                                 │
│  Services exposed to apps:                                      │
│    - access to live LSL streams                                 │
│    - event / segment recording                                  │
│    - launch and supervise child processes (Unity exe)           │
│    - persistent configuration APIs                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                                ▲
                                │ imports
                                │
                          medusa-kernel
```

The **core** defines what an app is, how it is loaded, what interface it must implement, and what services it consumes. The **apps** are external code (each in its own Git repo) that connect to the core through that interface. The core does not know the code of any concrete app, and apps do not know the core's code beyond the contract.

### Repo tree

```
medusa-platform/
├── src/                          ← only the package is on the import path
│   ├── medusa_platform/          ← the package (read-only at runtime)
│   │   ├── __main__.py           ← entry point (python -m medusa_platform): signs
│   │   │                           in, then opens the main window
│   │   ├── paths.py              ← every runtime location (see "Where things live")
│   │   ├── system.py             ← the only OS-specific code (AppUserModelID,
│   │   │                           child processes, opening folders)
│   │   ├── logs.py               ← the log of every process: the file, and what
│   │   │                           the user reads (show=True) (TODO P18)
│   │   ├── errors.py             ← how errors are reported: PlatformError,
│   │   │                           report(), when a dialog opens (TODO P18)
│   │   ├── config_store.py       ← versioned config files (read / load / save)
│   │   ├── constants.py
│   │   ├── exceptions.py         ← expected errors (PlatformError) of LSL, settings
│   │   ├── utils.py
│   │   ├── resources.py          ← what apps build on today; TODO P14 splits it
│   │   │                           into the SDK
│   │   │
│   │   ├── accounts_manager.py   ← MEDUSA accounts on this PC, signed-in session
│   │   ├── user_session.py       ← medusabci.com session (login, licences)
│   │   ├── api_client.py         ← the only HTTP client: TLS always verified,
│   │   │                           timeouts, WebError (TODO P16)
│   │   ├── updates_manager.py    ← Platform / app updates
│   │   ├── app_manager.py        ← discovery, load, package_app(),
│   │   │                           install_app_bundle()  (APP CONTRACT)
│   │   │
│   │   ├── acquisition/          ← LSL layer
│   │   │   └── lsl_utils.py
│   │   ├── tcp/                  ← async bridge Platform ↔ child processes (Unity)
│   │   │   ├── async_tcp_server.py
│   │   │   └── async_tcp_client.py
│   │   │
│   │   ├── gui/                  ← presentation layer (PySide6)
│   │   │   ├── main_window.py
│   │   │   ├── background.py     ← work off the GUI thread: requests at start,
│   │   │   │                       sign-in
│   │   │   ├── apps_panel/       ← UI to manage apps (install, launch)
│   │   │   ├── plots_panel/      ← real-time charts
│   │   │   ├── log_panel/
│   │   │   ├── lsl_config/
│   │   │   ├── studies_panel/    ← studies (groups of recordings)
│   │   │   ├── user_profile/
│   │   │   ├── create_app/       ← wizard to create a new app from a template
│   │   │   ├── ui_files/         ← Qt Designer .ui files, loaded at run time
│   │   │   ├── qt_widgets/       ← reusable widgets
│   │   │   ├── images/, style.css, themes.py
│   │   │
│   │   └── templates/            ← APP TEMPLATES (contract reference)
│   │       ├── empty_template/
│   │       ├── qt_template/
│   │       └── unity_template/
│   │
│   └── accounts/<alias>/         ← the account's apps (independent Git repos) and their
│                                   registry, apps_config.json (gitignored). Moves out
│                                   of src/ in TODO P2
│
├── tests/                        ← pytest, key functions only (§7)
├── tools/                        ← scripts for developers (a test LSL stream)
├── .github/workflows/tests.yml   ← CI: ruff + pytest on Windows (§7)
├── art/                          ← assets (in repo)
├── pyproject.toml                ← direct dependencies, Python ==3.13.*; the package,
│                                   built only in editable mode (hatchling)
├── uv.lock, .python-version      ← exact versions and Python: INPUT to the installer
├── build_backend/guard.py        ← passes editable installs to hatchling; any other
│                                   build (`pip install`) fails with a clear message
├── README.md                     ← install and developer setup
└── .runtime/                     ← developer mode: internal state (gitignored)
```

Platform runs in two ways only:
- **Installed** by `medusa-installer`, which builds the environment from `uv.lock` and starts Platform through the MEDUSA launcher (`medusa-platform-exe`).
- **Developer mode** (README): `uv sync --inexact`, then `uv run -m medusa_platform`.

In both, `uv sync` installs Platform in editable mode: nothing is copied, the environment's import path gets `src/`, and the code runs in place. So Platform, apps, their child processes, the tests and IDEs all import `medusa_platform.…` the same way, from any folder.

The launcher, `medusa_platform.exe` in the environment's `Scripts\`, runs `python -P -m medusa_platform` inside its own process, so Task Manager shows "MEDUSA Platform" with the apps' processes nested under it. `system.set_up_process()`, called from the package's `__init__.py`, makes `multiprocessing` start children through it, in every process that imports Platform (`multiprocessing` doesn't re-import `__main__.py` in children). `-P` keeps the folder it starts from off the import path.

### Where things live

`src/paths.py` is the only code that knows a location; nothing else builds a path. Platform runs in one of two modes:
- **Installed:** the installer wrote `install.json` into the program folder.
- **Developer mode:** a checkout of the repo, without `install.json`.

| Location | Installed | Developer mode | Contents |
|---|---|---|---|
| Program | `%LOCALAPPDATA%\Programs\MEDUSA\Platform\<major>\` (or `Program Files` per machine) | the repo | code and environment; Platform only reads it |
| Internal state | `%LOCALAPPDATA%\MEDUSA\Platform\<major>\` | `<repo>\.runtime\` | `session.json` (signed-in account); `accounts\<alias>\` (`account.json`, `*_config.json`, installed apps from TODO P2) |
| User data | `~\MEDUSA\Platform\<alias>\` | the same | `recordings\`, `studies\`, `settings\` (exported files), `apps\<major>\` (TODO P2) |

- `<major>` is `constants.PLATFORM_MAJOR` (`v2027`).
- State and user data are **per MEDUSA account**, not per OS user.
- `MEDUSA_HOME` redirects state to `$MEDUSA_HOME\state\<major>\` and user data to `$MEDUSA_HOME\data\`.
- Rationale and decisions: TODO P1.

### Non-obvious design decisions

- **Apps are NOT code in Platform's repo.** Each app is an independent Git repo, cloned under `src/accounts/<alias>/apps/<app>/` until TODO P2 moves them. Platform discovers and orchestrates them but does not track them (`src/accounts/` is gitignored).
- **MEDUSA accounts are logical, not OS-level.** `<alias>` is the medusabci.com account (Platform login), not the OS user. Lab members can share one OS user, each with their own settings, apps and data.
  - Platform signs in before building the main window, and each main window belongs to one account.
  - Signing out or removing the account closes the window, and `__main__.py` asks for an account again. Switching accounts always needs the password.
  - Signing in tries medusabci.com first. Without an answer, an account already used on this computer signs in with a check of the password it last signed in with online (scrypt, in `account.json`), and gets no server cookie. Its first sign-in on a computer needs internet (TODO P16).
  - Accounts are matched by their server id, so an alias changed on the web renames the account's folders.
- **GUI decoupled by panels.** Each panel (`apps_panel`, `plots_panel`, …) is independent; `main_window` composes them. Adding a new plot type does not touch apps.
- **TCP/IP is for local child processes only.** Not a network protocol; async IPC Platform↔Unity. The protocol is duplicated in Python (`src/tcp/`) and C# (in each `unity-src/` of Unity apps).

---

## 4. Dependencies and consumers

**Depends on:**
- `medusa-kernel` (signal processing core).
- PySide6 / Qt 6 (GUI).
- `pylsl` (LSL streams).
- `asyncio` (TCP bridge).
- `requests` + `truststore` (medusabci.com and GitHub, through `api_client`; `truststore` makes TLS use the Windows certificate store).
- `medusa-installer` to ship to end users; `medusa-platform-exe` for the launcher (`medusa_platform.exe`, a Python host).
- uv, for developers (`uv sync`, `uv run`) and inside the installer.

**Consumed by:**
- The non-programmer end user via the launcher.
- The apps in `src/accounts/<alias>/apps/*/` (apps consume Platform's app contract and a subset of its services).
- `medusa-installer`, which consumes `src/`, `pyproject.toml`, `uv.lock`, `.python-version` and `build_backend/` from the release's source, and the folder layout.
- `medusa-web` (transports app `.zip` packages produced by `package_app()`).

---

## 4.bis. The app pattern (microkernel extensions)

This section is the extension contract that any app developer needs to know.

### Where apps live

Each app is an **independent Git repository** cloned under:
```
medusa-platform/src/accounts/<alias>/apps/<app_name>/
```

This allows developing and testing apps directly integrated with Platform, without installing them as an end user. Apps are imported by module name, `accounts.<alias>.apps.<app>` (`AppManager.apps_package`), from this folder.
- `src/accounts/<alias>/` holds only the account's apps and their registry, `apps_config.json`.
- The account's settings live in the internal state folder (§2 *Where things live*).
- TODO P2 moves the apps out of `src/`, into installed apps (state) and apps in development (user data), with a new loader.

`src/.gitignore` ignores `accounts/`, so Platform does NOT track app code. Each app manages its own repo independently.

### Internal structure of an app

Apps follow a convention aligned with the templates in `src/templates/`:

```
<app_name>/
├── main.py               ← entry point
├── app_controller.py     ← experiment logic, communication with Platform
├── app_constants.py      ← constants
├── config.py             ← configuration management
├── settings.py           ← persistent settings
├── config*.ui            ← Qt Designer interfaces (where applicable)
├── requirements.txt
├── LICENSE
├── README.md
├── icon.png
├── info                  ← app metadata (manifest) — JSON
├── __init__.py
├── unity/                ← Unity COMPILED BUILD (.exe + DLLs) — only unity_template
└── unity-src/            ← (optional) Unity SOURCE PROJECT in C#
```

The `info` file is the app's **manifest**: today it contains `id, name, description, extension, version, target, compilation-date`. It has no versioned schema and is not validated — critical debt (see TODO P2).

### Three app types

- **`empty_template`** — minimal base for very simple apps.
- **`qt_template`** — app with Qt GUI. No Unity. Sufficient when precise refresh-rate control is not required (neuropsychological apps, recorder).
- **`unity_template`** — visual presentation in Unity. Required for BCI with critical timing (c-VEP, SSVEP, MI with complex feedback).

### `unity/` vs `unity-src/`

- **`unity/`** — the compiled build that runs at runtime (`.exe`, `UnityPlayer.dll`, `_Data/`). Platform launches it as a child process and communicates over TCP/IP. Today it is committed in each app repo: it is the distributable product. This practice is problematic (see TODO P4).
- **`unity-src/`** — the Unity source project in C#. Only present in some apps (`itaca_nf`, `oddball`, `ssvep_speller_dev`, …). Scenes and scripts are edited here before compiling to `unity/`.

Editing `unity/` directly is almost always a mistake.

### Stable vs development

It is common to have two versions of the same app coexisting:
- **Stable** (e.g. `rcp/`, `rec/`, `neurobot/`) — validated and in use.
- **Development** (e.g. `rcp_dev/`, `rec_dev/`, `neurobot_dev/`, `ssvep_speller_dev/`) — version under work.

**Rule:** changes go to the `_dev` version. Stable is touched only for hotfixes. This folder-name convention is fragile; it should be replaced by a `channel` field in the manifest (see TODO P2).

### Packaging and distribution

`package_app()` in `src/app_manager.py` produces a `.zip` that is uploaded to the market at https://medusabci.com/market. `install_app_bundle()` does the inverse on download. Packaged zips are saved by default in the account's data folder (`~\MEDUSA\Platform\<alias>\`).

The `.zip` format is not versioned or documented (see TODO P3).

---

## 5. Code conventions

- **PySide6 (Qt 6)** for the entire GUI. Edit UIs in Qt Designer (`.ui`). Platform loads them at run time (`loadUiType`), so there is no generated `.py`.
- **Absolute imports from the package:** `from medusa_platform.x import y` or `from medusa_platform import x`. Never rely on the working folder or on `sys.path` changes.
- **`asyncio`** for TCP, Qt threads for anything that touches the UI. Do not mix event loops.
- **Locations only through `paths.py`.** No path strings and nothing relative to the working folder.
  - Files shipped with the code: `paths.resource('gui/ui_files/x.ui')`.
  - Everything else: the semantic functions (`account_dir()`, `recordings_dir()`, `settings_dir()`…).
  - Use `pathlib`; never concatenate strings with `\` or `/`.
  - Never assume Windows. Only `system.py` calls OS-specific APIs (`ctypes`, the AppUserModelID, `multiprocessing`'s launcher setting, opening folders); add new ones there.
- **HTTP only through `api_client`**, never `requests` or `urllib` directly.
  - Certificate verification can't be turned off, and every request has a timeout. Passing `verify=` or `timeout=None` raises.
  - Every failed request raises an `api_client.WebError` subclass, whose `str()` is a message for the user (what happened and what to do) and whose `details` are for the log.
    - No usable answer: `Offline`, `TimedOut`, `InsecureConnection`, `ServerUnavailable` (5xx).
    - A refusal: `user_session` maps each endpoint's status codes to `WrongPassword`, `AccountNotConfirmed`, `TooManyAttempts`, `SessionExpired`, `LicensedToAnotherAccount`, `NotAMarketDownload`, and `UnexpectedAnswer` for any other status. Never show the server's text.
    - An action the user started raises it, saying what failed: `raise errors.PlatformError("Couldn't install the app. %s" % e, details=e.details) from e`. It is then shown and logged like any other error (below). The one exception is an expired session while installing an app: its dialog offers to sign in again.
  - **Platform works without internet; every request is best effort.** Hospitals and labs often have no internet access. A request Platform makes on its own (update checks) must never stop or delay anything: it runs in the background (`gui/background.py`), stays silent on `Offline` and `TimedOut`, and logs one warning on any other `WebError`. Only actions that need the server by nature (installing from the market, updates) report the error.
- **Configs only through `config_store`.** Every config file is a JSON object with `config_version`.
  - `load()` backs an unusable file up to `.bak` and resets it to defaults.
  - `read()` is for files the user picks, and never modifies them.
  - Bump a config's version when old files can no longer be used. There is no migration code.
- **File dialogs start in the account's folders**, created with `gui_utils.existing_folder()`; each panel receives the folders it needs.
- **Do not import from apps** in the core. The core only knows the contract (manifest + interface). Apps import from the core, never the other way around.
- **Log; never `print()`** (lint rule `T20`). Logging is the only way to say anything, from any module, thread or app's process, with no object to pass around. Each module, in Platform and in apps, has one logger: `logger = logs.get_logger(__name__)` (lint rule `TID251` bans `logging.getLogger` outside `logs.py`).
  ```python
  logger.debug('Message from Unity: %s', message)  # the file, with MEDUSA_LOG_LEVEL=DEBUG
  logger.info('Connected to %s', address)          # the file
  logger.info('Run started', show=True)            # the log panel too
  logger.info('Saving: %i%%', pct, show=True, line='saving')   # updates in place
  ```
  - The level says how serious it is; `show=True`, that the user reads it too. In the log panel, the level gives the colour, `style={…}` gives a shown line its own CSS (the Unity template's italics), `line='…'` names a line that updates in place, and the same line again updates the last one: "… (x3)".
  - A recovery the user must know about (a damaged file replaced by defaults) is one record: `logger.warning('…', exc_info=True, show=True)`, the line for the panel and the traceback for the file. `config_store.load()` does it for the files it resets.
  - Errors: raise them (next rule). A dialog shows an error only through `errors`, so every error the user sees is also in the file and the panel.
  - The main window shows what the user must see in its own thread (`logs.show_in`, through a queued Qt signal). An app's process sends its records through the queue it shares with the window (`logs.configure_child`).
  - `resources.MedusaInterface` only tells the window an app's state (`app_state_changed`, `run_state_changed`), until TODO P14 redesigns it.
  - `logs.py` sends every record of every process to one file, `platform.log` in `paths.logs_dir()`, and also to the console when there is one. Uncaught exceptions, Qt's messages, Python warnings and hard crashes (`crash.log`) end up there too. Under the MEDUSA launcher there is no console, so the file is the only place to find an error afterwards.
  - Levels: `info` for what Platform does (a connection opened, a run started), `debug` for detail someone asks for (each TCP message), `warning` and `error` for problems, and `logger.exception(…)` inside an `except` to keep the traceback. `MEDUSA_LOG_LEVEL` only adds detail (`DEBUG`): `info` and up are always recorded, so a shown line is never left out.
  - Never log passwords, emails or session cookies.
  - `MEDUSA_LOG_LEVEL=DEBUG` shows the debug records.
  - Everything the log panel shows is also in the file.
- **Errors: raise them, and report them in one way** (`errors.py`, TODO P18).
  - For a problem the user can fix, raise an `errors.PlatformError` whose message says what happened and what to do ("Select an app first."). `api_client.WebError` and the LSL and settings errors are `PlatformError`s. Anything else is an unexpected error: let it rise.
  - Don't catch exceptions to report them: catch only to recover or clean up. Where an error is caught on purpose, call `errors.report(error, doing='starting the app', stopped=errors.APP)`.
  - `report()` logs the error, in a record that carries an `errors.Report`, and the main window shows it **depending on the thread where it happened**: the GUI thread runs what the user does, so its errors open a dialog; errors in a worker thread or the app's process get a line in the log panel. An error that stopped the app opens a dialog, and one that stopped the plots too, except during a run. Every error also gets a log panel line.
  - The same error again updates its log panel line ("… (x57)") instead of adding one. An unexpected error opens its dialog only the first time; a hint the user causes again is shown again. The log file records the 1st, 10th, 100th… time.
  - **Work the user waits for that runs in a worker thread goes through `gui/background.run`**, so that its error comes back to the GUI thread and gets its dialog.
  - Exceptions nobody catches, in a Qt slot, a timer or a thread, are reported too (`errors.catch_uncaught()`), and Platform goes on.
  - Errors cross processes as log records that carry an `errors.Report`, plain text, never as exception objects. The main window shows the reports of every process (`GuiMainClass.show_error`), and notices an app process that dies without one (`watch_app`).
  - **Catch points:** the few places where an error is caught on purpose and reported, so that something can go on. Each is marked `# noqa: BLE001`, which the lint rule requires: the app's process and its manager thread (`resources.py`), each panel as the main window is built, each plot, the session runner, the main window's listener of the apps' messages, `gui/background.run`, and Platform's start (`__main__.py`). Anywhere else, `except Exception` is a lint error, unless the handler logs the traceback (`logger.exception`) or re-raises.
  - **Apps:** an exception that leaves an app's code stops the app, and Platform tells the user. The app doesn't catch it to report it. To close what it opened when that happens (a Unity window), it overrides `stop_on_error()`.
- **Docstrings** in NumPy style.

---

## 6. Public contracts

Platform exposes three contracts to other ecosystem components:

1. **App contract (interface + manifest).** What an app is, what it must contain, what Python interface it must implement. Today: implicit (defined by `app_manager.py` + the templates). Pending formalization (TODO P2). Consumed by: the apps, `medusa-web` (validation on market upload).
2. **App `.zip` package format.** Produced by `package_app()`, consumed by `install_app_bundle()` and `medusa-web` (transport). No versioned schema (TODO P3).
3. **TCP/IP protocol Platform ↔ Unity.** Lives in `src/tcp/async_tcp_server.py` and in each `unity-src/`. No shared schema. Incompatible changes require recompiling all affected `unity/` builds. See `../TODO.md` E3.

Platform consumes from Kernel:
- Processing algorithms (`medusa.frequency_filtering`, `medusa.spatial_filtering`, …).
- Recording format (`medusa.dataio`).
- Domain definitions (`medusa.meeg`, biosignals).

Platform must NOT duplicate Kernel functionality; if something is missing, add it to Kernel.

---

## 7. Tests and CI

- **`tests/` (pytest) covers key functions only**: those whose bugs would be silent, would destroy data, or would break every app at once.
  - Today that is `paths`, `config_store`, `accounts_manager`, `api_client`, and Platform starting: `test_main_window.py` builds the main window with every panel for a test account, closes it, and fails on any error a panel reports. It also builds the window while the requests at start get no answer.
  - GUI layout, dialog defaults and resource paths are left to the manual smoke test (§11).
  - Policy and planned targets: TODO P6.
- Run: `uv run pytest tests`. `tests/conftest.py` makes every test run:
  - with `MEDUSA_HOME` in a temporary folder, so nothing touches your real state or data;
  - as on a PC with no internet: host names don't resolve, so `requests` and `urllib` raise their usual connection errors, while local sockets still work;
  - with Qt offscreen, sharing one `QApplication` (the `qapp` fixture).

  The `medusabci` fixture stands in for medusabci.com's sign-in, online or offline.
- A modal dialog would block a test forever. `test_main_window.py` intercepts `QDialog.exec` / `exec_`; Qt's static dialogs (`QMessageBox.question()`, `QFileDialog.getOpenFileName()`…) can't be intercepted, and pytest prints every thread's traceback after 60 s.
- **Lint:** `uv run ruff check`, with the rules for code that cannot run (syntax errors, undefined names), no `print()` (`T20`), and no swallowed errors (`E722`, `S110`, `BLE001`; §5). Style rules come as TODO P10–P14 rewrite the code. Ruff cannot check names in files with `import *`.
- **CI:** `.github/workflows/tests.yml`, on Windows, on every push to `developers` and `master` and every pull request.
  - It runs `uv sync --locked`, which fails if `uv.lock` is out of date with `pyproject.toml`, then ruff, then pytest.
  - There is no coverage gate.

---

## 8. Distribution and release

Platform is a package only so that `uv sync` can install it in editable mode (§2). It is **not a pip package**: every other build fails on purpose (`build_backend/guard.py`), so `pip install .`, `pip install medusa-platform` and `uv build` stop with a message pointing to the installer and developer mode. `pip install -e .` works, because a build backend can't tell which tool asks. A release is a tag plus a GitHub release, and the installer downloads that tag's source.

1. **Dependencies:** change `pyproject.toml` (direct imports only), run `uv lock`, and commit both. `uv lock --upgrade` moves to newer versions; nothing changes them otherwise.
2. **Version:** calver, `vYYYY.M.P`, in `pyproject.toml` only (`2027.0.0.dev0` today). Platform reads it from the package metadata: `constants.VERSION`, its year `constants.PLATFORM_MAJOR` (`v2027`, which names the per-major folders), and `constants.CODENAME`, the major's name. TODO P15 changes the release flow.
3. **Tag and GitHub release.**
4. **Launcher and installer:** they are released separately, only when they change (`medusa-platform-exe`, `medusa-installer`, signed with the UVa certificate).

Any change in `pyproject.toml`, `uv.lock`, the folder layout or the entry point must be coordinated with `medusa-installer` (and the launcher for the entry point), or new installs break (see [`../TODO.md`](../TODO.md) E4).

---

## 10. Known pitfalls

- **A plain `uv sync` removes the packages only apps use** (mne, pyriemann…), because apps don't declare dependencies yet. Use `uv sync --inexact` until TODO P2; `uv run` never removes packages.
- **The kernel is pinned to 1.x** (`medusa-kernel>=1.4,<2`) because the code still uses its 1.x API. TODO P12 moves to 2.x.
- **Apps still live in `src/accounts/<alias>/apps/`** and are imported by module name (`accounts.<alias>.apps.<app>`), also in their child processes. Do not move them until TODO P2's loader exists.
- **Platform doesn't update itself until TODO P15.** When a newer release of the major exists, "Update" opens its release page. Developer mode never offers updates: update with `git pull`.
- **Installing an app doesn't install its dependencies until TODO P2**, which does it with uv.
- **Apps from previous versions don't run in vNext until they are ported** (TODO principle 1, P14, P2). They import Platform's old top-level modules (`resources`, `constants`, `gui`…), which are now `medusa_platform.…`, and some assume the working folder is `src/`. Apps created from the templates are the test apps meanwhile.
- **`gui_utils.get_icon()` rewrites SVG files in `src/medusa_platform/gui/images/icons/svg/`** to recolor them, so they show up as modified in Git. Restore them with `git checkout`; TODO P11 replaces it with medusa-style.
- **App loader without validation.** Any folder with `main.py` passes. A malformed app can break the loading of others if not isolated.
- **Apps without real `requirements.txt`** (empty or with a single orphan dep). Apps depend implicitly on whatever Platform's installer has installed. See TODO P2.
- **`app/` vs `app_dev/` convention by naming, no metadata.** Easy to mix changes by accident. See TODO P2.
- **A Qt call made from Python hands back the exception of the Python code it runs** (PySide 6.8+): `processEvents()`, `close()` (its `closeEvent`), a button's `click()`. The hooks never see it, so the user doesn't either. Platform doesn't call `processEvents()`: to wait, run a short `QEventLoop` (as `tests/test_main_window.py` does). Tests that need the hooks call from the event loop (`QTimer.singleShot`). `app.exec()`, a dialog's `exec()` and `QEventLoop` send it to the hooks.
- **PySide puts "Error calling Python override of QDialog::accept(): " before the text of an exception raised in a Qt override that Qt calls** (a `.ui` file's OK button, the Enter key, `closeEvent`). `errors.describe()` reads a `PlatformError`'s message as raised (`error.message`), so a hint can be raised there too.
- **Unity builds (`unity/`) committed** in app repos; some `unity-src` as `.zip`, others expanded. See TODO P4.
- **Platform↔Unity TCP without schema.** Any message change forces manual recompilation of every build. See `../TODO.md` E3.

---

## 11. How to work here

Before touching code:

1. **Branch / state:**
   ```powershell
   git -C medusa-platform status
   git -C medusa-platform branch --show-current
   ```
2. **Does the task affect an app?** If it is app code, it is NOT committed here — commit in that app's repo (`src/accounts/<alias>/apps/*/` are independent repos). If it is the contract / loader / template, yes commit here.
3. **Touching `app_manager.py` or `accounts_manager.py`?** They are the microkernel's entry points to apps. A change can break ALL apps simultaneously. Test with apps created from at least 2 templates before pushing.
4. **Touching the TCP protocol (`src/medusa_platform/tcp/`)?** Look at every app with `unity-src/`: the contract lives on both sides. Incompatible changes require recompiling builds.
5. **Touching `pyproject.toml` / `uv.lock`, folder layout, or entry point?** Coordinate with `medusa-installer` (and `medusa-platform-exe` for the entry point) before release.
6. **Touching a template (`src/medusa_platform/templates/`)?** Affects future apps, not retroactively. Document in CHANGELOG.
7. **GUI:** edit `.ui` files with Qt Designer. Platform loads them at run time, so there is nothing to regenerate.
8. **Environment:** `uv sync --inexact` after pulling (README, *Developer setup*).
9. **Minimum smoke test before commit:**
   - Boot Platform with `uv run -m medusa_platform`, from any folder.
   - Or run it as installed: `.venv\Scripts\medusa_platform.exe`, the launcher built in `medusa-platform-exe`.
   - Sign in with a test account.
   - Launch an app created from the Qt template and one from the Unity template (apps from previous versions don't run until ported, §10).
   - Verify that LSL streams flow and that something gets recorded in `~\MEDUSA\Platform\<alias>\recordings\`.
   - If the change touches start-up, sign-in, apps or anything that talks to a server, repeat it with the network off. Platform must start at once, with no errors, and an app must run and record (TODO principle 7).
   - With the launcher, Task Manager shows one "MEDUSA Platform" entry with the app nested, and no console appears.
10. **Isolated runs:** set `MEDUSA_HOME` to an empty folder to start with no account and fresh settings, without touching `.runtime\` or your user data.
    - **When something fails, read the log:** Help → Open log folder (`.runtime\logs\platform.log` in developer mode). Started from a console, Platform prints the same there. `tools/lsl_test_stream.py` streams a test signal when there is no amplifier.
11. **Tests and lint:** `uv run pytest tests` and `uv run ruff check` (§7). CI runs both when you push; check its result on GitHub.
