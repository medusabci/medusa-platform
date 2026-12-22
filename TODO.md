# TODO — medusa-platform

Plan for **Platform vNext**: one coordinated breaking release that moves Platform onto medusa-kernel 2.0 and medusa-style, followed by the continuous backlog. Statuses reflect this proposal. Nothing is `Agreed` yet.

> Component context: [`AGENTS.md`](AGENTS.md). Global conventions and the template for this document: [`../AGENTS.md`](../AGENTS.md) §5.
> Cross-cutting entries: [`../TODO.md`](../TODO.md). Kernel roadmap: [`../medusa-kernel/TODO.md`](../medusa-kernel/TODO.md).

---

## Release strategy and target architecture

**Why one breaking release.** medusa-kernel 2.0 is a clean break with no 1.x compatibility. Every kernel module Platform imports today is gone: `components`, `meeg`, `ecg`, `emg`, `nirs`, `settings_schema`, `transforms`, `local_activation`, `connectivity`, `plots.head_plots` and `utils` (see P12). Platform's app base class (`resources.AppSkeleton`) is built on those types, so **every app has to be ported anyway**. vNext uses that: all contract breaks land in this one release, and the plan drops everything that exists only to smooth a transition.

Guiding decisions. Each one simplifies the plan, so challenge these first:

1. **Clean break, side-by-side across majors.**
   - No back-compat shims, grace periods or chained migrations of manifests, bundles or configs.
   - Every format, API or structure that vNext touches is redesigned if it can be done better (e.g. the plots config being a bare JSON list), and **only the new version exists**:
     - no readers for old files;
     - no aliases or constants kept for apps that are not ported yet;
     - no "temporary" duplicates.

     Old configs are reset, and old apps are ported.
   - Today's apps are not kept running between entries. Each entry may break them, and they are ported at the end (P14, P2).
   - vNext installs as a new major next to the previous one, which keeps working until the user removes it.
   - User data (recordings, studies, the user's own apps) is never modified.
2. **Clear ownership.** The kernel owns algorithms, the data model, the recording format, plot engines and reusable widgets. medusa-style owns the whole visual identity: QSS, palette, fonts, icons and brand images. Platform owns orchestration only: LSL acquisition, app lifecycle, sessions and studies, the plots dashboard, and a small QSS addendum for Platform-only widgets. When Platform needs something reusable, it goes upstream instead of being written locally.
3. **Two ways to run Platform, and `pip install` is not one of them.**
   - Users run the installer. Developers clone the repo, create the environment they want, and run Platform from the checkout (*developer mode*).
   - Platform is a Python package (`medusa_platform`, src-layout, `pyproject.toml` + `uv.lock`, Python 3.13) only so it can be installed in editable mode, running in place from `src\`. It never depends on the current working directory.
   - A small build backend in the repo refuses every other kind of build, so `pip install` fails with a message pointing to the two supported routes (P5).
   - It is not published on PyPI, and no wheel is built. An install is the GitHub release's source tree plus an environment built from its `uv.lock` with `uv sync`, exactly as in developer mode.
   - A release stays what it is today: a tag + GitHub release.
4. **One public surface for apps, stable within a major:** `medusa_platform.sdk`, plus kernel and medusa-style. Creating and customizing experiments is MEDUSA's main purpose, so the SDK is treated as a product with a stability promise (P14). Everything else in Platform is internal and free to change.
5. **One locked environment per major, never modified by Platform itself.** Each major has its own Python and its own environment, built from its `uv.lock`. Nothing is shared between majors. Platform never runs `pip` on its own dependencies. The installer applies updates within a major from the release lockfile, with Platform closed (P15).
6. **Unchanged in vNext:** the Platform ↔ Unity TCP protocol (existing `unity/` builds keep working; only their Python side is ported) and the panel structure of the GUI.
7. **Once set up, Platform works without internet.** It is used in hospitals and labs with no internet access.
   - Internet is needed only to set things up:
     - installing or updating Platform;
     - the first sign-in of an account on a computer;
     - installing an app from the market, and the packages an app depends on.
   - Everything else works offline, signing in included (P16).
   - Every request is best effort: Platform never waits for the network, and a failed request it makes on its own shows nothing (P16).
   - Starting Platform never installs anything (P2, P15).

Target layout:

```
medusa-platform/
├── pyproject.toml, uv.lock          ← single source of truth for dependencies (P5)
├── build_backend/                   ← editable installs only; refuses `pip install` (P5, P10)
├── src/medusa_platform/
│   ├── __main__.py                  ← entry point: `python -m medusa_platform`, run by the MEDUSA launcher (P5, P10)
│   ├── paths.py                     ← every runtime location (P1)
│   ├── system.py                    ← the only OS-specific module (P10)
│   ├── sdk/                         ← PUBLIC app API (P14)
│   ├── apps/                        ← manifest, loader, packaging (P2)
│   ├── accounts/                    ← accounts, session, web API client (P1, P16)
│   ├── acquisition/                 ← LSL → kernel ChannelSet / Recorder (P12)
│   ├── tcp/                         ← protocol unchanged
│   ├── updates.py                   ← check + hand off to the installer (P15)
│   ├── templates/                   ← app templates written against the SDK (P14)
│   └── gui/                         ← panels; platform.qss addendum only (P11, P13)
├── tests/                           ← (P6)
└── .runtime/                        ← gitignored runtime state of a source checkout (P1)
```

Execution order:

| Phase | Entries, in order | Outcome |
|---|---|---|
| 0 — Foundations, apps still running | P1, P5, P6 (skeleton), P16 | State out of the tree, Platform independent of the CWD, a locked Python 3.13 environment for what runs today (kernel 1.x), tests and CI, a safe web client |
| 1 — Restructure and ecosystem alignment | P10, P18, P11, P12, P13 | The `medusa_platform` package on kernel 2.0, themed by medusa-style |
| 2 — Contracts | P14, P2, P17 | Public SDK, manifest v1, installed and workspace apps in their final folders, studies as BIDS datasets |
| 3 — Distribution | P15 (+ installer mirror), app ports | vNext installable; apps re-published on the market |
| After vNext | P4 | — |

Entries are ordered to avoid rework, not to keep today's apps running (principle 1):
- Phase 0 changed nothing that apps import, so its steps were smoke-tested with real apps.
- From P10 on, any step may break them: P10 renames the modules they import (`resources`, `constants`, `gui`, `tcp`), and P12 replaces the kernel types they build on. Code that a later entry replaces is deleted, not ported.
- They are ported once the SDK (P14) and the manifest (P2) exist. Until then, apps created from the templates are the test apps.

---

## Tracking table

| ID | Title | Impact | Effort | Status |
|----|-------|--------|--------|--------|
| P1 | Runtime state out of the source tree (`paths.py`, per-version configs, no pickle) | High | Medium | Done |
| P2 | App manifest v1, loader and packaging | High | Medium | Pending |
| P3 | Versioned `.zip` package format | — | — | Discarded (merged into P2) |
| P4 | Unity builds out of app repos | Medium | Medium | Pending (after vNext) |
| P5 | `pyproject.toml` + `uv.lock` on Python 3.13; drop UTF-16 `requirements.txt`; MEDUSA launcher | High | Medium | Done (signed launcher release: `medusa-platform-exe` X2) |
| P6 | Tests and CI | High | Medium | Done (more key tests arrive with P2, P12–P14, P16, P17) |
| P7 | Versioned account-config schema | — | — | Discarded (merged into P1) |
| P8 | Isolate Windows dependency behind an `os/` package | — | — | Discarded (merged into P10) |
| P9 | Rename `cont_rec/continious_recording.py` | — | — | Discarded (superseded by P12) |
| P10 | Restructure as the `medusa_platform` package (src-layout, CWD-independent) | High | Medium | Done |
| P11 | Adopt medusa-style as the single styling source | High | Medium | Pending |
| P12 | Port the core to medusa-kernel 2.0 (data model, recording, settings) | High | High | Pending |
| P13 | Rebuild real-time plots on kernel plot engines | High | High | Pending |
| P14 | Public app SDK (`medusa_platform.sdk`) and templates | High | Medium | Pending |
| P15 | One locked environment per major, updated in place by the installer | High | Medium | Pending |
| P16 | Harden the medusabci.com client (TLS, timeouts) and its error messages | High | Medium | Done |
| P17 | Studies as BIDS datasets, created by a study wizard | High | High | Pending |
| P18 | Errors and logging: one model, one log file, no silent failures | High | High | Done |

---

## P1 — Runtime state out of the source tree

**Problem**

- Code and state share the repo tree: `data/`, `models/`, `apps/`, `config/` (with personal files such as `asd.json`) and `src/accounts/<user>/` (configs, cloned apps, loose files). `apps/` vs `src/accounts/<user>/apps/` is ambiguous.
- Installs mix code, venv, configs and recordings in `~\MEDUSA\<vXXXX>\`, and the uninstaller deletes that folder recursively, recordings included.
- Paths are relative to the CWD (`'accounts'`, `'../version'`, …), so the launcher must `cd src`.
- Accounts and session are pickled, including a live `requests.Session`. The files are fragile across library versions, and `pickle.load` on a user-writable file runs arbitrary code. `on_login()` stores every account under the literal key `'alias'`.
- Account folders are named by alias, which can be changed on medusabci.com, so a renamed account loses its folder. "Delete account" (`on_delete_account()`) removes `accounts/<alias>/` recursively, including the apps in development cloned there.
- The config JSONs have no version, so a field change surfaces as a `KeyError`.

**Proposed solution**

Three locations, chosen by who owns the content, each with a single writer. Internal state and user data are kept **per MEDUSA account** (`<account>` = the account's alias on medusabci.com), not per Windows user. For a major `v2027`:

```
PROGRAM: one per major, managed by the installer. The install scope picks the root:
  per-user (default, no admin):  %LOCALAPPDATA%\Programs\MEDUSA\Platform\v2027\
  per-machine (admin):           C:\Program Files\MEDUSA\Platform\v2027\
  
  Tree
  ├── python\                                   CPython 3.13 for this major
  ├── src\medusa_platform\                      Platform's code, runs in place (editable install)
  ├── pyproject.toml, uv.lock, build_backend\   what env\ is built from
  ├── install.json                              "installed" marker: version, date, scope
  ├── env\                                      locked environment (`uv sync`)
  │   └── Scripts\medusa_platform.exe           MEDUSA launcher (medusa-platform-exe, P5 step 3)
  ├── medusa_installer.exe                      copy of the installer, for updates and uninstall
  └── install.log, uv-cache\                    installer log, uv's download cache

INTERNAL STATE: one per major and Windows user, written by Platform. Same in both scopes:
  %LOCALAPPDATA%\MEDUSA\Platform\v2027\
  ├── session.json                              the signed-in account: user info + token; deleted on sign-out
  ├── accounts\<account>\                       one per MEDUSA account used on this PC
  │   ├── account.json, *_config.json           server id, alias, name (no token); settings
  │   └── apps\<app_id>\                        installed market apps, licensed to this account (P2)
  └── logs\, cache\

USER DATA: owned by the user, visible, one folder per MEDUSA account. Same in both scopes:
  %USERPROFILE%\MEDUSA\Platform\<account>\
  ├── apps\v2027\                               this account's workspace for this major (P2)
  ├── recordings\                               shared by all majors; folder changeable in Settings
  └── studies\                                  shared by all majors; folder changeable in Settings
```

| Location | Written by | On uninstall |
|---|---|---|
| Program | the installer; Platform only adds app dependencies to `env\` (P2) | removed |
| Internal state | Platform | kept, unless the user ticks "also remove settings and installed apps" |
| User data | the user | never touched, not even by "remove account from this PC" |

**Install scope.** The installer asks; per-user is the default, per-machine is for IT-managed PCs (e.g. AppLocker rules that block executables in user folders). The scope changes only the program root, so Platform has no scope-specific logic. As with any `Program Files` app, a per-machine install needs administrator rights to change the program folder: updates (P15) and app-dependency installs (P2).

Why these places:
- **Program in `%LOCALAPPDATA%\Programs`:** Windows' standard per-user install folder (python.org, VS Code). No admin rights, never synced by OneDrive.
- **State apart from the program, in the same place in both scopes:** `Program Files` is read-only for standard users, and making it writable would let any user change code that administrators run, and would share session tokens between users. One location gives one `state_dir()`; one writer per folder lets updates replace the program freely, and resetting Platform is deleting the state folder. It is per major because configs and installed apps depend on the SDK version, and hidden because it is Platform's bookkeeping (session token included).
- **`Local`, never `Roaming`:** roaming profiles copy `Roaming` at every logon.
- **User data in the profile root, not `Documents`:** policies often redirect `Documents` to OneDrive, which would upload patient EEG without anyone deciding to. `~\MEDUSA\` is the ecosystem's folder (`Platform\`, later e.g. `Analyzer\`) and the same path on Linux and macOS (MNE does the same with `~/mne_data`). Backups are the lab's responsibility; the recordings folder can be moved in Settings.
- **Per MEDUSA account, not per Windows user:**
  - Lab PCs are often shared under one Windows user, and each member signs in to their own MEDUSA account with their own apps in development.
  - App access is granted per account on medusabci.com: public apps, and private apps for their owner and the users they authorize. Each download's licence only installs under the account it was issued to.
  - So installed apps, workspace apps, settings, recordings and studies are all per account. A member never sees another member's apps; sharing an app goes through Git or the market (a private app with authorized users).
  - This separation is organizational, not a security boundary. Anyone using that Windows user can open the folders. Labs that need isolation give each member their own Windows user, and the same layout then applies per Windows user.
- **Workspace apps per major; recordings and studies shared by all majors:**
  - An app is written against one major's SDK. Porting it to a new major must not break it in the previous one, which may be running a study.
  - Each copy's `.vscode/settings.json` points at its own major's interpreter (P14).
  - Recordings and studies are data, not code. They do not depend on Platform's version (the kernel versions the recording format inside each file), so every major sees all of them.

**`paths.py`** is the only code that knows a location; no path strings appear anywhere else:
- `program_dir()`: the folder that holds `src\`, found from the module's own location. That is the repo root in a checkout and the program folder when installed (same shape), regardless of where the virtual environment is. Never hardcoded; Platform only reads from it.
- `resource(*parts)`: files shipped with the code (`.ui`, images, CSS).
- `state_dir()`: `%LOCALAPPDATA%\MEDUSA\Platform\<major>\` (via `platformdirs`), with `session_file()`, `account_dir(account)`, `installed_apps_dir(account)`, `logs_dir()` and `cache_dir()`.
- `data_dir(account)`: `~/MEDUSA/Platform/<account>`, with `workspace_apps_dir(account)` (`apps\<major>\`), `recordings_dir(account)` and `studies_dir(account)`. The last two are changeable per account.
- `MEDUSA_HOME` overrides every root (tests, power users).
- Two modes, nothing else:
  - **Installed:** `install.json` exists in the program folder. A `pyproject.toml` cannot be the test, because installs have one too.
  - **Developer mode:** no `install.json`. State goes to `<repo>/.runtime/`, and user data is the real `~/MEDUSA/Platform`.
  - pip cannot create a third kind of copy (P5's build backend refuses). From P10 on, Platform also refuses to start, with an error, if its code is not in a `src\` folder next to a `pyproject.toml`.

**Accounts.**
- One account is signed in at a time (`session.json`). Restarting Platform keeps it signed in. Without internet, accounts already signed in on the computer can sign in again (P16 step 2).
- Signing out deletes the token, so switching to another member's account always asks for their password. The server cannot revoke a token; changing the password does (P16).
- Accounts are matched by their server id (`account.json`). If an alias changes on medusabci.com, Platform renames that account's folders at the next sign-in.
- "Remove account from this PC" deletes only its state folder (settings, installed apps). Its user-data folder, with apps in development and recordings, is never deleted by Platform.

**First sign-in of an account in a new major.**
- Platform offers to copy that account's previous-major workspace into `apps\<major>\` (P2). It copies, never moves, and does not import configs.
- Each app's `.vscode/settings.json` is repointed to the new interpreter.
- Copied apps are listed as incompatible until they are ported, because their `requires_platform` still names the old major (P2).

**Legacy installs** (`~\MEDUSA\v20xx\`) are left alone, and nothing is copied from them. Their recordings were test data (decided 2026-12-18).

**Content rules:**
- A `ConfigStore` reads every config with typed defaults and a `config_version`. An unknown version or invalid content is backed up as `<name>.bak`, logged and replaced by defaults. No migrations: a new major starts with fresh configs.
- Accounts and session are JSON (`account.json`, `session.json`) holding user info and a token, never pickled objects. Token hardening is P16.
- The repo drops `data/`, `models/`, `apps/` and `config/`. No example configs are kept: they were in the pre-vNext formats.

**Required changes**

In implementation order. Each step is one commit and leaves Platform runnable from the repo, smoke-tested with real apps (`AGENTS.md` §11).

Tests cover key functions only (P6), listed in the steps below.

*Step 1 — `paths.py`* (done)
- [x] `src/paths.py` with the functions above.
  - Pure functions: they only build paths, and whoever writes a file creates its folders.
  - Account names are checked against the web's alias rule (letters, digits, `_`), and Windows reserved names are rejected. A bad alias can never point outside its folder.
  - `major()` is the major of the running code, `constants.PLATFORM_MAJOR = 'v2027'`, in both modes. P5 replaces the constant with the project version.
- [x] `tests/conftest.py`: puts `src/` on the import path until P10, and points `MEDUSA_HOME` at a temporary folder for every test.
- [x] Tests in `tests/test_paths.py`:
  - installed vs developer mode;
  - `MEDUSA_HOME` redirects both roots;
  - unsafe account names are rejected.
- [x] Add `.runtime/` to `.gitignore`.

*Step 2 — packaged files without the CWD* (done)
- [x] `paths.resource(relative_path) -> str`, e.g. `resource('gui/ui_files/main_window.ui')`. It returns a `str` because its callers are Qt functions. P10 re-implements it with `importlib.resources`.
- [x] Use it for the 12 `loadUiType` calls, the 20 window icons, the splash image, `style.css`, `get_icon()` and the app templates.
  - `STYLE_FILE` is deleted, because nothing used it.
  - `IMG_FOLDER` was kept for unported apps. Step 3 deletes it (decision #1: no shims for old apps).
- [x] Read `version` and `requirements.txt` from `program_dir()` instead of `'../version'` / `'../requirements.txt'`. P10 and P15 delete both reads.
- [x] Checked that every GUI module imports, and every `.ui` file loads, with the working folder at the repo root.

*Step 3 — `ConfigStore`* (done)
- [x] `config_store.py`: `read(path, version)`, `load(path, defaults, version, on_reset)` and `save(path, content, version)`.
  - Every config is a JSON object with `config_version` at its top level.
  - Missing keys are filled in from the defaults.
  - A file is unusable if it is invalid JSON, not an object, or has any other version (including files without one).
    - `load()`, for Platform's own configs, backs an unusable file up to `<name>.bak` and resets it.
    - `read()`, for files the user picks, raises an error and never touches the file.
  - Writes are atomic.
- [x] Version 1 of each config, redesigned where it was wrong:
  - `gui_config`: the window's size, position, screen and maximized state become one `window_geometry` (Qt's `saveGeometry()`, which never restores a window off-screen). This replaces `width`, `height`, `position`, `maximized` and `screen_idx`, which stored the number of screens instead of an index.
  - `plots_config`: an object `{"tabs": […]}` instead of a bare list. The dashboard dialog's "Save/Load settings" files use the same format, so there is one dashboard format.
  - `lsl_config` and `studies_config` keep their fields (P12 redesigns the streams).
- [x] Port the `gui`, `lsl`, `plots` and `studies` readers and writers. The files stay where they are until step 4.
  - `apps_config.json` is the apps' registry, not a settings file. P2 replaces it with discovery by folder and manifest.
  - Also removed: the dead splash-screen code that read `screen_idx`.
- [x] Delete `constants.IMG_FOLDER` and the unused `LOG_CONFIG_FILE`.
  - The window icons in `qt_template` and `unity_template` now use `paths.resource()`. Two of them pointed outside `src/`.
  - The unported `dream` app still uses `IMG_FOLDER` (P14).
- [x] Tests:
  - a missing file gives defaults;
  - a corrupt file, an unversioned file or an unknown version is backed up to `.bak` and reset;
  - missing keys are filled in;
  - save then load returns the same values;
  - `read()` never modifies a file the user picked.

*Step 4 — accounts and session on JSON, signing in first* (done)
- [x] Rewrite `accounts_manager.py` on JSON, with no Qt and no pickle:
  - `session.json` holds the signed-in account: user info and the session cookie (`UserSession.to_dict()` / `from_dict()`).
  - `account.json` per account holds id, alias, name and email.
  - Accounts are matched by server id, and their folders (state, user data, and the old apps folder) are renamed when the alias changes.
  - This removes the `'alias'` key bug.
- [x] Sign in first. `main.py` shows the login dialog before the main window when nobody is signed in.
  - Every main window belongs to one account. "Sign out" and "Remove this account from this computer" close it, and another account can sign in.
  - This fixes the step 3 regression, where configs loaded before sign-in. It also stops the previous account's layout from surviving an account switch.
- [x] "Remove this account from this computer" (it was "Delete my account") deletes only `account_dir(account)`: settings and installed apps. It never deletes user data or apps in development.
- [x] Configs move to `account_dir(account)` through `config_file()`, and `wrap_path()` and `ACCOUNTS_DIR` are deleted.
- [x] Apps stay in `src/accounts/<alias>/` until P2:
  - `paths.legacy_account_dir(account)` holds `apps/` and `apps_config.json` (absolute paths);
  - `AppManager.apps_package` gives the module prefix `accounts.<alias>.apps`.
- [x] Platform starts from any folder: `python src/main.py` from the repo root reaches the login dialog.
- [x] Tests:
  - removing an account keeps user data and apps;
  - an alias changed on the web renames the account's folders;
  - signing out deletes the session, which otherwise survives a restart with its cookie.

*Step 5 — user data per account* (done)
- [x] `paths.settings_dir(account)`: `<alias>\settings\`, for files the user exports (session plans, channel sets, custom labels, dashboards).
- [x] Recordings default to the account's `recordings_folder` (a new `gui_config` key; default `recordings_dir(account)`). Choosing another folder in the recording dialog, outside study mode, updates it.
- [x] Studies default to `studies_dir(account)`, created when needed.
- [x] Dialogs that open in `../data`, `../config`, `../apps/`, `../` or `../../channelset/` open in the account's folders instead (`gui_utils.existing_folder()` creates them when needed):
  - `settings\`: session plans, channel sets, custom labels, dashboards;
  - the data folder: logs and packaged apps;
  - Downloads: installing an `.app`.
  - The folders are passed into each panel explicitly.
  - Affected: `apps_panel.py`, `resources.py` (`SaveFileDialog` creates a missing folder), `studies_panel.py`, `log_panel.py`, `lsl_config.py`, `channel_selection_dialogs.py`, `plots_panel_config.py`.
- [x] Preferences → "Open data folder" (`QDesktopServices`, in `main_window.ui`). "Open logs folder" comes with logging in P10. `gui/settings/` is dead PyQt5 code (step 6).
- [x] Checked offscreen: the main window builds every panel for a test account with no errors, the default folders are right, and a changed recordings folder is saved on close.
- Also removed: a debug `print()` in the EEG channel selection, and dead commented-out code that wrote to `../config/`.
- Not here: app settings Save/Load (`resources.BasicConfigWindow`) is constructed by the apps themselves, so it changes with the SDK (P14).

*Step 6 — repo cleanup and docs* (done)
- [x] Remove `data/`, `models/`, `apps/` and `config/` from the repo: the `config/` and `models/` placeholder `.gitignore` files, and the `apps/*` ignore rule.
  - `src/.gitignore` keeps only `accounts/`. Its generic `apps/` rule would have hidden P2's `apps/` package.
  - No `examples/`, because the old configs were in pre-vNext formats.
- [x] Delete the dead `src/gui/settings/` (PyQt5, never imported).
- [x] Update `AGENTS.md`:
  - §2: the tree, plus a new *Where things live* section with the locations, the two modes and `MEDUSA_HOME`;
  - §4.bis: where apps live until P2, and where packaged apps go;
  - §5: locations only through `paths.py`, configs only through `config_store`;
  - §7: the tests;
  - §10: the pitfalls that are still true;
  - §11: the smoke test from any folder, isolated runs, tests.
- [x] Update `../TODO.md` E1 to the settled layout.
- [x] The layout is documented in `medusa-docs` with the vNext release (mirror row).

Moved to P2, because the current loader imports apps by a module name built from their folder: relocating installed and workspace apps, and copying the workspace on a new major.

**Dependencies**

- None inside Platform.
  - P1 goes first, before P5 and P10, so every step can still be checked with real apps (see *Execution order*).
  - Step 2 makes packaged files CWD-independent without the package restructure.
- `../TODO.md` E1 (this entry settles the locations, so E1 must be updated to match) and E4 (the installer must stop creating the old folders).

**Decided**

- Install scope: the installer asks; per-user by default, per-machine on request. It changes only the program root.
- Internal state is always in `%LOCALAPPDATA%\MEDUSA\Platform\<major>\`, separate from the program.
- User data is in `~/MEDUSA/Platform`, also for source checkouts (only their state goes to `.runtime/`).
- Internal state and user data are per MEDUSA account, not per Windows user (shared lab PCs).
- Workspace apps are per account and major (`<account>\apps\<major>\`); recordings and studies are per account and shared by all majors.

---

## P2 — App manifest v1, loader and packaging

**Problem**

- The manifest (`info`) has no schema or version, and nothing validates it. In this workspace `cvep_keyboard/`, `cvep_speller/` and `ssvep_speller_dev/` all declare `"id": "cvep_speller"`, and `oddball/` declares `"id": "gonogo"`. The folder name ends up as the key, not the id.
- Compatibility is an exact string match (`info['target'] != release_info['version']`), so an app cannot say "works on v2025 and later".
- Apps are imported as `accounts.<user>.apps.<app>.main` (`apps_panel.get_app_module()`). This only works while the CWD is `src/` and the apps live inside the source tree.
- Stable and dev versions of an app are separate folders (`rcp/` vs `rcp_dev/`) that the loader cannot relate to each other.
- Users customize an app by editing its installed copy in place. Getting a newer version from the market means uninstalling and reinstalling (`install_app_bundle()` refuses an id that is already installed), which discards those edits.
- `install_app_dependencies()` writes a `.bat` that activates `venv\Scripts\activate` and runs `pip install -r` with no constraints. A conflicting version only logs a warning. Most apps ship an empty `requirements.txt`.
- The package format has two undocumented layers. `package_app()` writes a plain zip of the selected files, which is uploaded to the market. `install_app_bundle()` reads a different container from the market: a `token` plus a Fernet-encrypted `app` zip whose key comes from `/get-license-key/`. Neither layer is versioned or tested.

**Proposed solution**

One small contract, validated in one place, replaces `info`, `target`, the `_dev` folders and the separate package-format version (old P3).

`manifest.json` at the app root:

| Field | Meaning |
|---|---|
| `manifest_version` | `1` |
| `id` | `[a-z0-9_]+`, unique; used as the import name |
| `name`, `description`, `authors` | display metadata |
| `version` | semver of the app |
| `type` | `empty` \| `qt` \| `unity` |
| `extension` | recording file extension (as today) |
| `requires_platform` | PEP 440 specifier on the calver, e.g. `">=2027,<2028"` |
| `dependencies` | PEP 508 list of packages beyond what Platform ships |
| `repository` | optional URL of the source repo, for sources the bundle omits (e.g. `unity-src/`) |

Dropped, relative to today and to the previous plan:
- `requires_kernel`: each Platform release pins the kernel in its lock, so `requires_platform` already implies the kernel version.
- `channel`: "dev" is not a property of the app but of how it is installed (see below).
- `target`, `compilation-date`, `installation-date`, `update`, `update-version`: install bookkeeping moves to Platform's `apps_config.json`.
- A separate `package_format_version`: a package is "an app folder zipped, with `manifest.json` at its root", so `manifest_version` versions both.

Apps come in two kinds, in two places (P1). Both are per MEDUSA account: Platform shows only the signed-in account's apps.

| Kind | Where | Editable | Updated by |
|---|---|---|---|
| **Installed** | `installed_apps_dir(account)` (hidden, per account and major) | no, kept pristine | the market |
| **Workspace** | `~\MEDUSA\Platform\<account>\apps\<major>\<folder>\` (visible, per account and major) | yes | the user (Git, if it is a clone) |

- Installed apps are per account because medusabci.com grants access per account (public apps, and private apps for their owner and authorized users) and issues each download's licence to one account. Installing a bundle requires being signed in as that account (`/get-license-key/` checks the session). Another member on the same PC never sees them.
- Workspace apps are the account's own: new apps from the create-app wizard, customized copies, and Git clones (maintainers, collaborators). Platform scans the signed-in account's workspace for the running major at startup, so there is no link step. A new major offers to copy the previous major's workspace (P1), so porting an app never breaks it in the previous major. Stable vs dev is a Git branch of one checkout, not a second folder.
- **"Customize"** on an installed app copies it into the workspace under a new `id`. Both copies coexist, and market updates never touch the user's copy. When the bundle omits sources (e.g. `unity-src/`), Customize points to the manifest's `repository`.
- If a workspace app and an installed app share an `id` (e.g. a clone of a market app), the workspace one wins and shows a "workspace" badge.
- A workspace app whose `requires_platform` does not match the running major (e.g. a copy from the previous major not yet ported) is listed as incompatible, with a link to the porting guide, not hidden.

Loader: apps are imported under a private namespace (`medusa_apps.<id>`) with `importlib.util.spec_from_file_location`, independent of the CWD and of the account folder. Validation is hand-written, with no JSON Schema dependency (the same approach as the kernel's recording schema). It checks required fields and types, the `id` pattern and uniqueness, that `requires_platform` is satisfied (`packaging.specifiers`), and that the entry modules for the `type` exist. An invalid app is listed as broken with the reason and is never imported, so it cannot break the loading of other apps.

Dependencies go into the running major's environment (P15). Apps run as `multiprocessing` children of the Platform interpreter, so per-app virtual environments are out of scope. On install, the manifest `dependencies` are installed with `uv pip install --constraint <every package already in the environment, at its installed version>`: Platform's lock plus what other apps installed.
- uv resolves the whole set before touching the environment. An app can add packages, but anything that would change an installed version fails with a clear error naming the app and the conflicting package, and nothing is installed.
- So an app can never break Platform or another app.
- Installing packages needs internet, and in a per-machine install, administrator rights (the environment is read-only for users). It is a setup step, done when the app is installed or created.
- A Platform update syncs `env\` exactly, then reinstalls the dependencies of every app on the computer, read from their manifests (P15). The manifests are the only record of what the apps need, so nothing can drift: an uninstalled app's packages go away at the next update.

**Starting Platform never installs anything** (principle 7). At every startup Platform only **checks**, offline, that each app's dependencies are installed and fit (installed package metadata, `packaging`):
- An app whose dependencies are missing (e.g. a workspace app copied from the previous major) is listed as "needs setup", with the missing packages and an "Install dependencies" action.
- An app whose dependencies no longer fit, because a Platform update couldn't reinstall them (P15), is listed as incompatible, with the conflict, instead of breaking at run time.
- Neither is ever imported, and the other apps load normally.

PyTorch is the exception, because the kernel never depends on it: a single "Install deep-learning support (CPU / CUDA)" action in Platform, not a per-app dependency.

Packaging: `package_app()` validates the manifest, then zips the app folder without `.git/`, `__pycache__/` or `unity-src/`. The market bundle (token + encrypted payload) is documented as it is. `install_app_bundle()` rejects an unsupported `manifest_version` with a clear message instead of migrating it.

**Required changes**

- [ ] `apps/manifest.py`: a `Manifest` dataclass with `validate()`, including the `requires_platform` check via `packaging`.
- [ ] `apps/loader.py`: discover installed and workspace apps, resolve `id` clashes (workspace wins), validate them, and import them under `medusa_apps.<id>`. Replace `apps_panel.get_app_module()` and the raw `importlib` calls in `apps_panel.py`.
- [ ] Move apps out of `src/accounts/<alias>/apps/` (deferred from P1): installed apps to `installed_apps_dir(account)`, apps in development to `workspace_apps_dir(account)`. Delete `paths.legacy_apps_dir()` and `src/accounts/`.
- [ ] First sign-in of an account in a new major: offer to copy its previous-major workspace, rewriting `.vscode/settings.json` (P1).
- [ ] "Customize" action: copy an installed app into the workspace under a new `id`, rewriting its `manifest.json`.
- [ ] The create-app wizard writes new apps into `workspace_apps_dir(account)` (with `git init`).
- [ ] `apps/packaging.py`: move `package_app()` and `install_app_bundle()` out of `app_manager.py`, validate before packing, apply the exclusion list. Fix the progress value (`5 + file_counter//n_files*85` stays at 5 until the last file).
- [ ] Install dependencies with `uv pip install --constraint`, pinning every installed package (`uv pip freeze`), when an app is installed or created and from the "Install dependencies" action, with uv's cache in the program folder. The same function backs the command the installer runs after an update (P15), which reinstalls the dependencies of every app of every account on the computer. The old `.bat` install is already gone (P10 step 2).
- [ ] Offline dependency check at startup (installed metadata, no `uv`, no network): "needs setup" and "incompatible" states in the apps panel, with the reason. Nothing is installed at startup.
- [ ] Test (key function): installing an app whose dependency conflicts with an installed package fails with an error, and leaves the environment unchanged.
- [ ] "Install deep-learning support" action (PyTorch CPU or CUDA).
- [ ] Round-trip test: template app → `package_app()` → bundle → `install_app_bundle()` → identical tree. Add tests for invalid manifests.
- [ ] Clear messages for bundle errors, through P16's error dialog, saying what to do:
  - not a market download (no `token` inside; today a bare `KeyError`);
  - a damaged file;
  - built for another Platform major (name both);
  - already installed.
- [ ] The create-app wizard renders a valid `manifest.json` from the templates (P14).
- [ ] Document manifest v1 and both package layers in `medusa-docs`. Open a mirror in `medusa-web/TODO.md`: validate manifest v1 on upload, and use `requires_platform` instead of `target` in the versions API.

**Dependencies**

- P1 (`installed_apps_dir(account)`, `workspace_apps_dir(account)`), P10 (package), P14 (the manifest's entry points are SDK classes), P15 (dependencies go into the major's environment).
- `../TODO.md` E2, E4.b and E5 need updating to this simpler contract: no `channel`, no `requires_kernel`, no transition period.

**Open questions**

- Enforce `folder name == id` for workspace apps? (Proposed: no. Clones can have any folder name; only enforce `id` uniqueness, since imports use `medusa_apps.<id>`.)
- Keep market licensing (token + Fernet) unchanged in vNext? (Proposed: yes, just document it.)

---

## P4 — Unity builds out of app repos *(after vNext)*

**Problem**

Every `unity_template` app commits `unity/`: the full compiled build (`.exe`, `UnityPlayer.dll`, `_Data/`). Unity sources are stored inconsistently: expanded `unity-src/` (`itaca_nf`), `unity-src.zip` (`rcp`, and the template itself), or missing. Repos are bloated, diffs are unreadable after every recompile, and nobody can tell which commit or Unity version produced a build.

**Proposed s olution**

Simplified fromthe previous plan: no Unity CI and no download step for now.
- `unity/` goes into `.gitignore`. Each build is attached to the app's GitHub release (uploaded by hand or by a script; Unity CI can come later).
- `unity-src/` is always expanded, never zipped. Apps without Unity sources say so in their README.
- `package_app()` (P2) takes `unity/` from the developer's working folder: you build, then you package.

**Required changes**

- [ ] Template: expand `src/templates/unity_template/unity-src.zip` → `unity-src/`; gitignore `unity/`.
- [ ] Mirror entry in each Unity app repo: gitignore `unity/`, attach the latest build to a release, expand `unity-src.zip`.
- [ ] Document the build → package flow in the template README and in `medusa-docs`.

**Dependencies**

- P2 (packaging). `../TODO.md` E8. vNext does not need this entry, because the protocol and the builds are unchanged.

**Open questions**

- Unity CI (GameCI, licence custody): when, and is it worth it?

---

## P5 — `pyproject.toml` + `uv.lock` on Python 3.13, and the MEDUSA launcher

**Problem**

- `requirements.txt` is UTF-16 LE with BOM and CRLF. Standard tools cannot read it, and neither can Platform: `check_for_medusa_kernel_updates()` opens it with the default encoding, so it never finds the `medusa-kernel` line.
- It is a `pip freeze` dump of 42 pins, most of them transitive (`contourpy`, `kiwisolver`, `six`, …), next to a second, unrelated `dependencies.txt`. What Platform imports directly is not recorded anywhere.
  - It says `medusa-kernel>=2.0,<2.1`, but the code and `.venv` still run kernel 1.4.3 (until P12).
- There is no lockfile shared by developers, CI and the installer. Kernel 2.0 and medusa-style require Python ≥ 3.13, and nothing in Platform says so.
- **The launcher (`medusa-platform-exe`) is a C++ program that runs `system("medusa.bat")`.** The `.bat` activates `venv`, runs `cd src` and starts `python main.py`.
  - A console window opens.
  - It only works if the shortcut's "Start in" folder is right.
  - The running process is `python.exe`, so Task Manager, the Windows Firewall prompt (LSL opens network ports) and the volume mixer show **"Python – Python Software Foundation"**, not MEDUSA. The apps' processes are listed as more "Python" processes.
  - The repo tracks 57 build outputs (`Debug/`, `Release/`, `.pdb`, `.tlog`, both `medusa.exe`) and an unused IExpress recipe (`medusa.sed`). It has no `AGENTS.md` or `TODO.md`.
  - The generated `[project.gui-scripts]` launcher planned before would not fix this: it only starts `pythonw.exe` as a second process.

**Proposed solution**

Use the same toolchain as the kernel: `pyproject.toml` (PEP 621, src-layout), a committed `uv.lock`, and `requires-python = "==3.13.*"`, since the Python minor version is fixed per major (P15).

P5 lands before P10, as a non-package project (`[tool.uv] package = false`) that locks the environment that runs today. P10 turns it into the `medusa_platform` package (editable install).
- **`pip install` fails on purpose.** `[build-system]` points at a small backend inside the repo (`build_backend/`, through `backend-path`) instead of directly at hatchling.
  - It refuses wheel and sdist builds with: *"MEDUSA Platform cannot be installed with pip. Users: use the MEDUSA installer. Developers: clone the repository and follow the developer setup in README.md."*
  - From P10 on, it passes editable builds through to hatchling; until then it refuses those too.
  - So `pip install git+…`, `pip install .` and `uv build` fail before anything is installed. Developer mode and the installer's `uv sync` keep working, because both use editable installs.
- **Developer mode:** clone the repo into any folder, create the environment you prefer, and run from the checkout.
  - Recommended: `uv sync`, which installs the locked versions into `<repo>\.venv`. Then `uv run src/main.py`, or `uv run -m medusa_platform` from P10 on.
  - Until P2 installs app dependencies, use `uv sync --inexact`. A plain sync removes the packages only the apps use (mne, pyriemann, pyqtgraph…).
  - Your own environment (venv, conda; Python 3.13): activate it and run `uv pip install -r pyproject.toml`, or `pip install -e .` from P10 on. Then start `python src/main.py`, or `python -m medusa_platform` from P10 on. The versions then come from the ranges in `pyproject.toml`, not from the lock.
- `[project.dependencies]` lists only what Platform imports directly; transitive pins live only in the lock.
  - Target list after vNext: `medusa-kernel>=2,<3`, `medusa-style`, `PySide6`, `numpy`, `scipy`, `matplotlib`, `pylsl`, `requests`, `truststore`, `cryptography`, `jinja2`, `platformdirs`, `packaging`, `uv`.
  - P5 starts with what Platform's own code imports today: PySide6, numpy, scipy, matplotlib, pylsl, requests, cryptography, jinja2, Pillow, platformdirs, and `medusa-kernel>=1.4,<2` (what `.venv` runs).
  - Each later entry adds its own: `truststore` (P16), `medusa-style` (P11), `packaging` and `uv` (P2). P12 moves the kernel to `>=2,<3`.
- `[dependency-groups] dev`: `pytest` now. `pytest-qt` and `ruff` come with P6, when something uses them.
- The installer runs `uv sync --frozen --no-dev` on the release's source, the same command developers use (P15).
- **The MEDUSA launcher becomes a Python host** (`medusa-platform-exe`, step 3). `medusa_platform.exe` is a small Windows program (GUI subsystem, about 80 lines of C, like the stub BeeWare's Briefcase builds Windows apps with).
  - It finds this major's Python through the environment it sits in (`env\Scripts\`, `pyvenv.cfg`) and loads it with the version-independent `python3.dll`.
  - It runs Platform **inside its own process**, instead of starting `python.exe`.
  - **No console window:** there is no `cmd`, no `.bat`, and no working folder to set.
  - **Task Manager shows one "MEDUSA" entry** with MEDUSA's icon (from its version information and icon resources). Platform's child processes are nested inside it: each app runs as another `medusa_platform.exe` (multiprocessing), and so do the Unity builds the apps start.
  - The launcher's properties, the Windows Firewall prompt and the volume mixer show MEDUSA. Once the launcher is signed, the publisher is Universidad de Valladolid.
  - The same `.exe` serves every major, because `python3.dll` keeps its interface across Python versions.
  - It works in developer mode too, copied into `.venv\Scripts\`.
  - It replaces the `[project.gui-scripts]` launcher, which would have collided with it in `env\Scripts\`. Shortcuts and the uninstall entry point to it (installer I2–I3).
- `requirements.txt`, `dependencies.txt` and the repo's dev launchers (`medusa.bat`, the committed `medusa.exe`) are deleted. Developer mode works without `cd src` after P1, and installs get the new launcher.

**Required changes**

In implementation order. Each step is one commit per repo and leaves Platform runnable from the repo, smoke-tested with real apps.

*Step 1 — `pyproject.toml` + `uv.lock`* (done)
- [x] `pyproject.toml` as a non-package project (`[tool.uv] package = false`):
  - `name = "medusa-platform"`, `version = "2027.0.0.dev0"`, `requires-python = "==3.13.*"`;
  - the 11 direct dependencies above, with minimum versions taken from the working `.venv`;
  - `[dependency-groups] dev = ["pytest"]`.
- [x] `uv python pin 3.13` and commit `.python-version` (the installer reads it, P15). Remove `.python-version` from `.gitignore`, which ignores it today.
- [x] `uv lock` and commit `uv.lock`: 48 packages, locked at exactly the versions of the working `.venv`.
  - The first lock used the venv's versions as temporary constraints. uv keeps locked versions until `uv lock --upgrade`.
- [x] Rebuild `.venv` with `uv sync --inexact` (see *Developer mode*): nothing had to change. `uv run` never removes extra packages unless given `--exact`.
- [x] Remove the dead `from pandas.io.pytables import Table` in `plots_panel_config.py`, so pandas is not a direct dependency.
- [x] `constants.PLATFORM_MAJOR` stays until P10 reads the version from the package metadata, rather than being parsed out of `pyproject.toml` in between.

*Step 2 — `pip install` fails on purpose* (done)
- [x] `build_backend/guard.py` and `[build-system]` (`requires = []`, `build-backend = "guard"`, `backend-path = ["build_backend"]`). It refuses every PEP 517 and PEP 660 build until P10.
  - Nothing is downloaded before refusing; P10 adds `hatchling` to `requires` for editable builds.
- [x] Checked by hand:
  - `pip install <repo>` from a fresh environment fails with the message and installs nothing;
  - `uv build` fails with the message and builds nothing;
  - `uv lock` and `uv sync` are unchanged.

*Step 3 — the MEDUSA launcher (`medusa-platform-exe` repo, mirror X1–X2)* (done, except the first signed release)
- [x] **Spike**, which confirmed that:
  - a renamed host `.exe` in an environment's `Scripts\` runs Python with the environment's packages;
  - `Py_Main` is available through `python3.dll`;
  - children run as the launcher, nested under it.

  On Windows, `multiprocessing` inside an environment normally starts children with the base `python.exe` (bpo-35797). Under the launcher such a child does not start at all, so Platform's fix is required.
- [x] `launcher.c`:
  - finds `pyvenv.cfg` one level up and reads its `home`;
  - loads `python3.dll` from there;
  - with no arguments, runs `src\main.py` of the program folder (`-m medusa_platform` with P10, X3);
  - with arguments, passes them through;
  - errors appear as message boxes;
  - static C runtime, `/W4 /WX`.
- [x] `launcher.rc`: the MEDUSA icon, and version information: `FileDescription` **"MEDUSA Platform"** (Analyzer will have its own `.exe`), `CompanyName` "Grupo de Ingeniería Biomédica, Universidad de Valladolid", launcher version 1.0.0.
- [x] `build.ps1` (MSVC via `vswhere`; `-Sign` for releases), `tests/smoke.ps1`, and the CI workflow (build + smoke test on a Windows runner).
- [ ] First signed release with the YubiKey, published as a `medusa-platform-exe` release asset (X2).
- [x] Platform side (this repo):
  - `src/main.py`, at module level so it also runs in children: under the launcher, `multiprocessing.popen_spawn_win32.WINENV = False`, so children start through the launcher;
  - "Open in Explorer" (studies panel) uses `QDesktopServices` instead of `explorer` with `shell=True`, which would open a console. This also removes its Linux and macOS branches;
  - `utils.execute_shell_commands()` uses `CREATE_NO_WINDOW` until P10 step 2 deletes it.
- [x] Cleaned the `medusa-platform-exe` repo:
  - removed the 72 files of the old Visual Studio project (solution, C++ source, build outputs, both `medusa.exe`), `medusa.bat` and `medusa.sed`;
  - added a `.gitignore`;
  - wrote `README.md`, `AGENTS.md` and `TODO.md`.
- [x] Checked: the real Platform runs inside the launcher from `.venv\Scripts\`, started from an unrelated folder, as one "MEDUSA Platform" process.
- [ ] Installer (I2–I3): put the launcher in `env\Scripts\medusa_platform.exe`. Shortcuts and the uninstall entry point to it. This is done when the installer is rewritten.

*Step 4 — retire the old files* (done)
- [x] Delete `requirements.txt`, `dependencies.txt`, `medusa.bat`, `medusa.exe` and `desktop.ini`.
- [x] With `requirements.txt` gone, remove the kernel's separate update path, already planned in P15 ("kernel updates arrive only inside Platform releases"):
  - `check_for_medusa_kernel_updates()` and `update_kernel()` (`pip install` through a `.bat`);
  - the kernel half of `check_updates()`;
  - `get_kernel_release_info()`;
  - the kernel's GitHub releases request at every start.

  Platform updates stay until P15.
- [x] README: the two supported routes (installer, developer mode) and the developer setup (`uv sync --inexact`, `uv run src/main.py`, `uv run pytest tests`, the launcher in `.venv\Scripts\`).
- [x] `medusa-installer` already reads `pyproject.toml`, `uv.lock`, `.python-version` and `build_backend\` in its plan (I2).
- [x] Update `AGENTS.md` §2 (tree, the two ways Platform runs, the launcher), §4, §8 (release with `uv.lock`), §10 and §11, and the root `../AGENTS.md` (launcher, `pyproject.toml` / `uv.lock` as installer inputs).

**Dependencies**

- P1: Platform no longer needs `cd src`, so `medusa.bat` can go.
- P10 later turns this project into the package, and the launcher then runs `-m medusa_platform`.
- `medusa-platform-exe/TODO.md` X1–X2 (mirror of step 3); `medusa-installer/TODO.md` I2–I3.
- `../TODO.md` E4.

**Decided**

- Keep `medusa-platform-exe`, rewritten as a Python host launcher. Task Manager shows "MEDUSA" with the apps nested inside, and no console window opens.

---

## P6 — Tests and CI

**Problem**

- The key tests that P1 added (`paths`, `config_store`, accounts) run only when someone remembers to run them.
- Nothing checks that Platform still starts. A change that breaks building the main window is noticed only in the manual smoke test.
- Code that cannot run (a misspelled name, a syntax error) in a rarely used path, such as an error handler, reaches users, because neither the tests nor the smoke test reach it.

**Proposed solution**

Platform is a desktop application, not a public API, so it gets **tests for key functions only**: those whose bugs would be silent, would destroy data, or would break every app at once.
- Anything that fails visibly the moment Platform starts is left to the manual smoke test (`AGENTS.md` §11). That covers GUI layout, dialog defaults and resource paths.
- There is no coverage gate.
- Use pytest, and Qt offscreen (`QT_QPA_PLATFORM=offscreen`) only where Qt is unavoidable. Every test runs with `MEDUSA_HOME` in a temporary folder. After P10, `tests/` mirrors `src/medusa_platform/`.
- **CI:** GitHub Actions on every push to `developers` and `master` and on every pull request.
  - Windows only, the platform MEDUSA supports.
  - Python from `.python-version`; `uv sync --locked`, which fails if `uv.lock` is out of date with `pyproject.toml`.
  - ruff, then pytest.
- **Lint:** ruff with only the rules for code that cannot run (`E9`, `F63`, `F7`, `F82`: syntax errors, undefined names, misplaced `return` / `break`, invalid comparisons).
  - Today's code has 0 of those findings and 678 under ruff's wider default rules, mostly style (`%` formatting, broad `except`, unused imports).
  - Style rules are added as P10–P14 rewrite the code, never by fixing style in code about to be replaced.
  - Ruff cannot check names in files with `import *` (15 of 52 today); P10–P14 remove those imports.
- This step adds only the skeleton. The other key tests arrive with the entries that create the code they test, in each entry's **Required changes**:

  | Test | Entry |
  |---|---|
  | Manifest validation, the loader, the package round trip; app dependencies refuse conflicts | P2 |
  | LSL acquisition → `Recorder`, fed by simulated LSL streams | P12 |
  | Plot data layers without Qt | P13 |
  | A generated `qt_template` app's whole lifecycle, headless; the TCP round trip | P14 |
  | The medusabci.com client against a mocked server | P16 |
  | Errors and logs reach the right place: the log file, the log panel or a dialog; a dead app process is noticed | P18 |
  | Studies: BIDS validity, run numbering | P17 |

**Required changes**

In implementation order; one commit per step.

*Step 1 — CI* (done)
- [x] `.github/workflows/tests.yml`: one Windows job running `uv sync --locked`, `ruff check` and `pytest tests`. The tests run even when the lint fails, so one run reports both.
- [x] `pyproject.toml`: `ruff` in the `dev` group (locked in `uv.lock`); `[tool.ruff]` excludes `src/accounts` (apps are separate repos) and selects the rules above.
- [x] `AGENTS.md` §7 and §11, README: CI and `uv run ruff check`.

*Step 2 — "Platform starts" test* (done)
- [x] `tests/test_main_window.py`: signs in a test account, builds the main window with every panel (study mode on, so the studies panel too), waits for the panels' error queue to drain, closes the window, and checks that the config was saved.
  - It fails on any error the window reports, and on any modal dialog, which it intercepts so the test can't block.
  - It replaces the offscreen check run by hand in P1 and P5.
  - Checked by breaking things on purpose: a panel that fails to build and an error sent through the queue both make it fail.
- [x] `conftest.py`:
  - Qt offscreen and one `QApplication` for the session (`qapp`);
  - **no internet** in every test: host names don't resolve, so `requests` and `urllib` fail as on an offline PC while local sockets work. The main window is tested as an offline lab PC would start it, with nothing stubbed in Platform's code.
- [x] `pyproject.toml`: `faulthandler_timeout = 60`, so a stuck test prints every thread's traceback.

**Dependencies**

- P5 (done): CI uses `uv.lock`.
- P10 later changes how the tests import Platform.
- `../TODO.md` E6 (ecosystem CI). Platform differs from the kernel on purpose: Windows only and no coverage gate.

---

## P10 — Restructure as the `medusa_platform` package

**Problem**

- `src/` is a flat set of top-level modules (`constants`, `utils`, `resources`, `exceptions`, `gui`, …) that are importable only because the launcher `cd`s into `src/`. The generic names collide with anything else on `sys.path`, such as an app's own `utils.py`.
- Packaged files are loaded through CWD-relative paths: `loadUiType("gui/ui_files/main_window.ui")`, `os.getcwd() + '/gui/images/…'`. P1 step 2 routes them all through `paths.resource()` first.
- The version comes from a `../version` JSON written by the updater. In a checkout it is always `'Dev'`.
- `resources.py` (1 072 lines) mixes the app base class, the LSL workers, the GUI interface and two dialogs, and it is also what apps import.
- Windows assumptions are scattered: `ctypes.windll` in `main_window.py`, `'\\'.join(...)` path building and `venv\\Scripts\\activate` in `app_manager.py`, `.bat` generation in `utils.execute_shell_commands()`, and `setStyle("WindowsVista")` in `main.py`.
- Diagnostics go through 129 `print()` calls, and there is no log file a user could send (P18).

**Proposed solution**

- Move everything to `src/medusa_platform/` (layout above) and use absolute imports (`from medusa_platform.x import y`). Each level has a job:
  - `medusa_platform` is the import name apps use (`from medusa_platform.sdk import App`). It replaces today's generic top-level names (`constants`, `utils`, `resources`, `gui`), which only import because the launcher `cd`s into `src/`.
  - `src/` keeps only that package on `sys.path`. With a flat layout, the editable install would put the whole program folder on `sys.path`, so `env\`, `python\` and `uv-cache\` would become importable (P1, P15).
- Load packaged files (`.ui`, the QSS addendum, templates) with `importlib.resources.files("medusa_platform")`. Keep loading `.ui` files at runtime with `loadUiType`, as today, so there are no generated `.py` files to keep in sync. Fix `AGENTS.md` §5 and §11, which describe a `pyside6-uic` workflow the code does not use.
- Read the version with `importlib.metadata.version("medusa-platform")`. The `version` file disappears, and the codename becomes a constant in the package.
- `system.py` becomes the only module allowed to call OS-specific APIs: the AppUserModelID, opening folders (`QDesktopServices`) and launching child executables (Unity) with `subprocess` + `Path`. After P11 and P15 these are the only OS calls left, so the separate `os/` package from old P8 is not needed.
- Logging and the `print()` calls are P18's.

**Required changes**

*Step 1 — The package. Only moves and mechanical edits, so Git keeps each file's history.*
- [x] `pyproject.toml`: `[build-system] requires = ["hatchling==1.33.0"]`, pinned so the editable install is reproducible; `[tool.hatch.build.targets.wheel] packages = ["src/medusa_platform"]`; delete `tool.uv.package = false`.
- [x] `build_backend/guard.py` passes the three editable hooks (`build_editable`, `get_requires_for_build_editable`, `prepare_metadata_for_build_editable`) to hatchling. Wheel and sdist builds stay refused. `pip install -e .` then works too: a build backend can't tell pip from uv, and only developers type it.
- [x] `git mv` every module, the templates, the `.ui` files and the images into `src/medusa_platform/`, and rewrite the imports as absolute ones (`from medusa_platform.x import y`), the templates' included. Add `__main__.py` with `main()`, and delete `src/main.py`.
- [x] Re-implement `paths.resource()` with `importlib.resources.files("medusa_platform")`. P1 step 2 already routes every `.ui`, image and CSS path through it.
- [x] The MEDUSA launcher runs `-m medusa_platform` (`medusa-platform-exe` X3, its own commit and release).
- [x] Process-wide setup (the `multiprocessing` launcher fix, the Windows certificate store) runs in `__init__.py`, not `__main__.py`: `multiprocessing` doesn't re-import a package's `__main__` in its children, so the apps' processes would miss it.
- [x] Tests import `medusa_platform.*`, with no `sys.path` insert in `conftest.py`.
- [x] Check: `uv lock`, `uv sync --inexact` and the tests; the installer's way, in a throwaway program folder (`UV_PROJECT_ENVIRONMENT=env uv sync --frozen --no-dev`), with only `<program>\src` added to the import path; `pip install .` and `uv build` still refused; Platform starts from the launcher.
- [x] Smoke test: an app created from each template runs (2026-12-22).
- [x] `AGENTS.md` §2, §5, §8, §10 and §11, including the `pyside6-uic` workflow that the code doesn't use; README.

*Step 2 — Delete what vNext replaces; `system.py`; the version*
- [x] Delete the in-place updater: `update_platform()`, `utils.restart()` and `utils.execute_shell_commands()`. It extracts GitHub's zip over the install, and P15 replaces it with the installer. Until then, "Update" opens the release page.
- [x] Delete the `.bat` dependency install (`check_app_dependencies()`, `install_app_dependencies()`). It targets a `venv\` that vNext doesn't have, and P2 replaces it with uv.
- [x] Take the version from package metadata (`importlib.metadata.version("medusa-platform")`) and the codename from a constant. Delete the `version` file read in `get_platform_release_info()`, and replace the `'Dev'` version checks with `paths.is_installed()`. The release-info dict that five classes passed around is gone: they read `constants.VERSION`, `PLATFORM_MAJOR` and `CODENAME`.
- [x] Add `system.py`: the AppUserModelID (`GIB.MEDUSA.Platform.<major>`, one per major, matching the installer's shortcuts, I3), opening folders, and the `multiprocessing` launcher setting, which `__init__.py` calls. No `ctypes` and no `'\\'` path joins anywhere else. Launching child executables stays in the Unity template's code until P14's SDK offers it: nothing in Platform's core launches one.
- [x] At startup, refuse to run, with an error dialog, unless the code is in `src\` next to `pyproject.toml` (P1).
- [x] Add the rules to `AGENTS.md` §5: OS-specific code only in `system.py`; no CWD-relative paths.
- [x] Smoke test: the title and About show the version and codename (POSEIDON), Check for updates in developer mode, opening folders, one taskbar button (2026-12-22).

Logging, planned here as a third step, is step 1 of P18, which reviews errors and logging together.

`resources.py` is split by P14, which turns its app-facing parts into the SDK and moves the rest (the IPC queue, dialogs) into internal modules.

**Dependencies**

- P1, P5. Blocks P2 and P14.
- It opens phase 1. Today's apps stop running at step 1, and are ported after P14 and P2 (principle 1).

---

## P11 — Adopt medusa-style as the single styling source

**Problem**

- Platform carries its own styling stack:
  - `gui/themes.py`: two hand-picked palettes with 25 `THEME_*` keys.
  - `gui/style.css`: 833 lines with `@THEME_*` placeholders filled in by string replacement.
  - `gui/images/`: brand images, PNG arrows and 39 SVG icons.
  - `gui_utils.get_icon()` (71 calls), which recolors an SVG by **rewriting the file on disk** on every call. That dirties tracked files in a checkout and fails in a read-only install.
- `theme_colors` dicts are threaded through constructors and dialogs: 415 references across 19 core files, plus 297 `theme_colors` / `get_icon` uses in the workspace apps.
- 4 of the 12 `.ui` files carry inline `styleSheet`s, and `main.py` forces the Windows-only `WindowsVista` style.
- Embedded matplotlib plots are styled separately from the Qt shell, so the same signal gets different colors in Platform, Analyzer and the kernel widgets.
- medusa-style already bundles **every** icon Platform uses and the same brand images, and the kernel 2.0 widgets are themed through it.

**Proposed solution**

- In `__main__`, `app = medusa_style.qt.application(sys.argv)` handles Hi-DPI, fonts, the app icon, Fusion and the themed QSS. `ms.apply()` then themes matplotlib. Theme and style are saved in `gui_config` and switched live with `ms.use_theme()` / `ms.use_style()` from pickers in settings (`ms.themes()`, `ms.styles()`).
- Icons come from `medusa_style.qt.icon(name, color=role)`, which handles the disabled state and theme switches. Brand images come from `qt.pixmap("medusa_splash")` and `qt.app_icon()`.
- Colors in code use palette roles (`ms.current_theme().error`, `.plot_bg`, `.data`, `.grid`, `.cursor`, …) and `ms.categorical_color(i)` for channels. The old keys map as follows: `THEME_SIGNAL_CURVE` → `data`, `THEME_SIGNAL_GRID` → `grid`, `THEME_SIGNAL_MARKER` → `cursor`, `THEME_RED` / `GREEN` / `YELLOW` → `error` / `success` / `warning`.
- Plots are embedded with `medusa_style.qt.PlotPanel` / `embed_figure`, which gives a seamless background and follows theme switches.
- **Platform-only QSS addendum** (`gui/platform.qss`, target under 150 lines): selectors only for widgets that exist nowhere else (main power/play toolbar, app grid tiles, log-panel message styles, plot dashboard cells). It uses tokens only (`$accent_primary`, …), never literals. Anything reusable (buttons, inputs, tables, dialogs, tabs) belongs in medusa-style's `base.qss` and is proposed upstream.
- Qt apps run in a child process with their own `QApplication`. The SDK (P14) gives them `sdk.gui.application()`, which applies the theme and style Platform passes at launch.
- Upstream gap: medusa-style has no public way to add a tokenized QSS fragment that is re-rendered on theme or style switches (`_qss_tokens` is private). That needs a small medusa-style addition, for example `medusa_style.qt.add_stylesheet(template)`.

**Required changes**

- [ ] Mirror entry in medusa-style: a public QSS-addendum hook, plus any reusable selectors from `style.css` that `base.qss` lacks.
- [ ] Make `__main__` use `medusa_style.qt.application()`, and remove `setStyle("WindowsVista")`.
- [ ] Replace the 71 `get_icon()` calls with `medusa_style.qt.icon()`, and switch the brand-image loads to `qt.pixmap()` / `qt.app_icon()`.
- [ ] Remove the `theme_colors` parameters and attributes in favor of palette roles.
- [ ] Write `gui/platform.qss`. Delete `gui/style.css`, `gui/themes.py`, `gui/images/` and the theme helpers in `gui_utils.py` (`set_css_and_theme`, `load_stylesheet`, `set_theme`, `get_theme_colors`, `get_icon`).
- [ ] Strip the inline `styleSheet`s from the 4 `.ui` files.
- [ ] Add theme and style pickers to `gui/settings/`, saved in `gui_config`.
- [ ] Do a visual check across dark/light × modern/presentation with offscreen screenshots, the same check medusa-style runs on itself.
- [ ] Mirror in `medusa-installer` (I1): the wizard moves to medusa-style too, for visual consistency with Platform.

**Dependencies**

- P5, P10. P13 and P14 build on it. medusa-style mirror (QSS hook).

**Open questions**

- Platform's default theme: dark (medusa-style's default, meant for dim labs)?
- Is the addendum enough, or does any Platform-only widget justify its own *style* in medusa-style? (Proposed: the addendum is enough.)

---

## P12 — Port the core to medusa-kernel 2.0

**Problem**

Kernel 2.0 removes every module Platform imports. The inventory below covers the core and templates; apps are covered by P14.

| Platform today (kernel 1.x) | Used in | Kernel 2.0 |
|---|---|---|
| `components.SerializableComponent` | `lsl_utils`, `eeg_channel_selection`, `plots_panel_config`, templates | `medusa.core.SerializableComponent` |
| `meeg.EEGChannelSet`, `meeg.UnlocatedChannel`, `ecg.ECGChannelSet` | `lsl_utils`, `lsl_config`, `channel_selection_dialogs`, `eeg_channel_selection`, `resources` | `medusa.core.ChannelSet` / `Channel` / `Sensor` (BIDS channel types) |
| `meeg.EEG`, `ecg.ECG`, `emg.EMG`, `nirs.NIRS`, `components.CustomBiosignalData` | `resources.LSLStreamAppWorker.get_data_class()` | a single `medusa.core.Signal` (modality = channel type) |
| `components.Recording`, `components.CustomExperimentData` | templates (→ every app) | `medusa.core.Recording` (+ `BidsInfo`, `Events`, `experiment`) |
| own HDF5 prototypes in `cont_rec/` (not wired) | — | `medusa.core.Recorder` (ring buffer + crash-safe HDF5) |
| `meeg.meeg_montages.get_standard_montage` | `lsl_config` | `medusa.core.data.eeg.montages.get_standard_montage` |
| `settings_schema` (`SettingsTree`, `SettingsTreeWidget`) | plots panel | `medusa.core.SettingsTree` / `Configurable` + `medusa.widgets.TreeViewer` / `SettingsTreeBuilder` |
| `transforms.{power_spectral_density, fourier_spectrogram, normalize_psd}`, `medusa.IIRFilter`, `medusa.car` | `real_time_plots` | `medusa.signal.*` |
| `local_activation.spectral_parameteres.band_power` | `real_time_plots` | `medusa.signal.metrics.spectral.band_power` |
| `connectivity.amplitude_connectivity.aec`, `phase_connectivity` | `real_time_plots` | `medusa.signal.metrics.connectivity.{aec, iac, pli, plv, wpli}` |
| `plots.head_plots.{TopographicPlot, ConnectivityPlot, plot_head}` | `real_time_plots`, `eeg_channel_selection` | `medusa.plots.{TopographicPlot, ConnectivityPlot, plot_scalp}` |
| `utils.check_dimensions` | `real_time_plots` | `medusa.core.check_data_dims` (channels-last `(n_segments, n_samples, n_channels)`) |
| `analysis.time_plot.time_plot.curr_dir` | `plots_panel_config` | dead import, delete |

**Proposed solution**

- **Acquisition → kernel data model.** `acquisition/` converts LSL stream metadata into a `ChannelSet`: LSL `type` → BIDS channel type, with EEG labels resolved against the kernel montages. It is the only code that knows about LSL; LSL stays in Platform because the kernel declares acquisition transports out of scope. `MEDUSA_LSL_TYPES` becomes an LSL type → BIDS channel type mapping.
- **Buffers and recording go through `Recorder`.** Each stream feeds `Recorder.append_data(key, chunk, times)`. Its in-RAM ring buffer serves apps and plots, and passing a file adds crash-safe continuous HDF5 recording. This replaces the per-worker `np.vstack` accumulation in `LSLStreamAppWorker` and the two prototypes in `cont_rec/`, which are deleted (old P9).
- **Recording format.** Apps save a `medusa.core.Recording`: HDF5 by default, with `bson` / `json` / `mat` still available through kernel serialization. Platform does not read 1.x recordings; converting them is the job of the kernel's `core.legacy` (from Analyzer or scripts).
- **Settings.** Plot and app settings use `SettingsTree` / `Configurable` and the kernel's `TreeViewer` editor. Platform settings widgets that duplicate it are deleted.
- Configs that embed serialized 1.x objects (channel sets in `lsl_config.json`, plot settings) are not migrated; they start fresh per P1.

**Required changes**

- [ ] `acquisition/`: LSL → `ChannelSet` conversion, with tests against synthetic LSL outlets. Turn `MEDUSA_LSL_TYPES` into the BIDS mapping.
- [ ] Replace the worker buffers in `resources.py` with `Recorder`, with the buffer length configurable per stream.
- [ ] Make `get_data_class()` return a `Signal`, with one code path for every modality.
- [ ] Recording save path in the SDK: `Recording` + `Recorder`, add `h5` to `allowed_formats` and make it the default.
- [ ] Port `lsl_config`, `channel_selection_dialogs` and `eeg_channel_selection` to `ChannelSet` + `plot_scalp`.
- [ ] Move the plots panel settings to `SettingsTree` + `medusa.widgets.TreeViewer`.
- [ ] Delete `src/cont_rec/`, including the untracked `eeg_recording.h5`.
- [ ] Move the kernel pin from `>=1.4,<2` to `>=2,<3` and re-lock (P5).

**Dependencies**

- P5, P10. Nothing in the kernel blocks the Platform core: `core`, `signal`, `plots` and `widgets` are done in 2.0.
- Apps built on `medusa.pipelines.bci` (RCP, c-VEP, MI, NFT) **are** blocked until the kernel's `pipelines` work is unblocked (`../medusa-kernel/TODO.md` → `pipelines`).

**Open questions**

- One `Recording`/`Recorder` per app run with one key per stream (proposed; it matches the multi-stream HDF5 layout), or one per stream?
- Keep `bson` / `json` / `mat` in the save dialog, or offer HDF5 only? (Proposed: HDF5 default, the others still available.)

---

## P13 — Rebuild real-time plots on kernel plot engines

**Problem**

- `gui/plots_panel/real_time_plots.py` (3 374 lines) and `plots_panel_config.py` (1 441 lines) implement 8 plot types: time (multi/single channel), PSD (multi/single), spectrogram, power distribution, topography and connectivity. Each class mixes LSL buffering, signal processing (filters, PSD, band power, connectivity, CAR), matplotlib drawing and Qt menus.
- All of its kernel imports disappear in 2.0 (P12 table), and its colors come from `theme_colors` (P11).
- Processing is partly re-implemented locally (`scipy.signal.ShortTimeFFT`, `gaussian_filter1d`, a private `PlotsRealTimePreprocessor`) instead of using kernel functions.

**Proposed solution**

Each plot type is split into three layers:
1. **Data** (Qt-free, unit-testable): read the `Recorder` buffer, process it with kernel `signal` functions, and return arrays. One small class per plot type.
2. **Render:** kernel `plots` engines (`TimeLinePlot`, `TimeHeatmapPlot`, `TopographicPlot`, `ConnectivityPlot`) updated through `set_data()`, styled by medusa-style.
3. **Shell:** a medusa-style `PlotPanel` in the dashboard grid, settings through `SettingsTree` (P12), and the context menus.

Generic live-update needs go upstream. That means a kernel mirror for incremental `append()` / `set_window()` and blitting, which the kernel roadmap already lists under `plots` → Future. Platform keeps the dashboard, the worker thread and the LSL wiring. Plot types are ported one at a time behind the same dashboard: time series first (most used), head plots last.

**Required changes**

- [ ] Kernel mirror entry: live mode for `TimeLinePlot` / `TimeHeatmapPlot` (append, window, blitting), with a benchmark target (e.g. 64 ch @ 1 kHz, 20 fps on a lab laptop).
- [ ] A data layer per plot type, with Qt-free unit tests.
- [ ] Port each plot type to the kernel engines and delete the local drawing code.
- [ ] Move the settings dialogs to `TreeViewer`.
- [ ] Replace `PlotsRealTimePreprocessor` with kernel filters.
- [ ] Compare performance against the current implementation before deleting it.

**Dependencies**

- P11, P12. Kernel live-mode mirror.

**Open questions**

- Matplotlib is the kernel's only renderer. If the live-mode benchmark fails, do we accept a Platform-only fast renderer (e.g. pyqtgraph) for time series, or invest in kernel blitting? (Proposed: try kernel blitting first and decide on benchmark data.)

---

## P14 — Public app SDK (`medusa_platform.sdk`) and templates

**Problem**

- Apps import internal Platform modules directly. Across the 18 apps in this workspace: `gui.gui_utils` ≈ 48×, `constants` 42×, `gui.qt_widgets.dialogs` ≈ 26×, `resources` 20×, `tcp.async_tcp_server` 11×, `gui.qt_widgets.notifications` 10×, plus `acquisition.lsl_utils`, `gui.plots_panel.real_time_plots` and `gui.qt_widgets.channel_selection`, which no longer exists. Any internal refactor (P10–P13) breaks apps, and nothing says which of these imports are supported.
- The base class (`resources.AppSkeleton`) is built on kernel 1.x types, and its contract is documented only in docstrings.

**Proposed solution**

`medusa_platform.sdk` is the only Platform namespace apps may import, with an explicit `__all__`:
- `App` (today `AppSkeleton`): the lifecycle (`main`, `process_event`, `stop_on_error`, …), app and run states, data access as kernel `Signal`s from the `Recorder` buffers, and `save_recording()` building a `medusa.core.Recording`.
- `MedusaInterface`: the app's state changes sent back to Platform. Since P18, messages and errors are log records (`show=True`, `errors.py`), which reach Platform from any process. One option: the app writes its state to the shared memory it already has, and the window watches it, so `MedusaInterface` goes.
- `AppState` / `RunState` enums, replacing the int constants in `constants.py`.
- `TCPServer` / `TCPClient`, with the protocol unchanged.
- GUI helpers for apps: `application()` (themed child `QApplication`, P11), `dialogs` (info / warning / error / confirm), `NotificationStack`, and the channel-selection widget.

App settings use kernel `Configurable` / `SettingsTree` directly. Everything else in Platform is internal. The templates (`empty`, `qt`, `unity`) are rewritten against the SDK, kernel 2.0 and medusa-style only, and ship a `manifest.json` (P2). There are no compatibility shims for the old imports: the kernel break already forces every app to be ported.

**Developer experience.** Creating and customizing experiments is MEDUSA's main purpose, so these are requirements, not extras:
- **Stability promise:** no breaking SDK changes within a major (`v2027.x`). Breaking changes come only with a new major, each with a porting guide. User apps survive every update within a major.
- **Coverage:** everything apps take from Platform internals today (in-app real-time plots, channel selection, notifications, dialogs, TCP) is available through the SDK or as a kernel widget, so no app needs internals.
- **IDE integration:** the create-app wizard and "Customize" (P2) write a `.vscode/settings.json` that points at the major's interpreter. That path is stable within a major (P15), so autocomplete for the SDK and kernel works out of the box. Add an "Open in editor" action, and show the interpreter path in a developer panel for other IDEs.
- **Develop without hardware:** built-in simulated LSL streams (kernel signal generators → LSL outlet), started from the LSL config panel. They replace the standalone `acquisition/lsl_outlet.py` script, and the tests use the same simulator (P6).
- **Fast iteration:** keep dev mode's module reload on every launch (already in `apps_panel.py`) for workspace apps.

**Required changes**

- [ ] Create `sdk/` with `__all__`. Move and rewrite `AppSkeleton`, `LSLStreamAppWorker` and `MedusaInterface` from `resources.py`. Move the rest (the IPC queue, dialogs) into internal modules, and delete `resources.py`.
- [ ] Expose P18's contract for apps: an app raises exceptions and uses standard `logging`, and the SDK's base class reports whatever leaves the app's code.
- [ ] Add the `AppState` / `RunState` enums (the shared `mp.Value` stays an int internally).
- [ ] Rewrite the three templates and have the create-app wizard generate `manifest.json` and `.vscode/settings.json`.
- [ ] Before writing the SDK, list every internal Platform import used by the workspace apps, and give each one a home: SDK, kernel widget, or dropped.
- [ ] Simulated LSL streams in the LSL config panel; delete `acquisition/lsl_outlet.py`.
- [ ] "Open in editor" action and a developer panel (interpreter path, workspace folder, docs links).
- [ ] Write the stability promise into `AGENTS.md` §6 (public contracts).
- [ ] Test that a generated `qt_template` app runs its whole lifecycle headless (P6).
- [ ] Test the `TCPServer` ↔ `TCPClient` round trip in one process, since the protocol is now SDK API that existing `unity/` builds rely on (P6).
- [ ] Write an SDK reference and a porting guide (1.x app → vNext: the P12 import table plus this entry) in `medusa-docs`.
- [ ] Open a mirror entry in each app repo: port to SDK + kernel 2.0, and collapse the `_dev` folders into branches (P2).
- [ ] `resources.SaveFileDialog` shows its file-name hints in dialogs of its own: it runs in the app's process, where a dialog of the main window could open behind it. Decide where an app's hints show, and make it raise them like the rest (P18).
- [ ] The create-app wizard: the "Empty project" template has never had code, only `icon.png` (since `dbac31f`), so an app created from it can't start ("No module named 'accounts.<alias>.apps.<app>.main'", found in P18's smoke test). Give it a minimal runnable app on the SDK, or remove the option. Also select a template by default: with none selected, OK fails.

**Dependencies**

- P10, P11, P12. P2 builds on it.

**Open questions**

- Should the SDK become a separately installable package (`medusa-platform-sdk`) so app developers get autocomplete and tests without Platform? (Proposed: not for vNext; revisit if external developers ask.)

---

## P15 — One locked environment per major, updated in place by the installer

**Problem**

- `UpdatesManager.update_platform()` downloads the GitHub zipball and extracts it over the running installation. Files it cannot replace are skipped silently (`except PermissionError: continue`), which can leave a mixed-version install.
- `update_kernel()` runs `pip install` inside the installer-managed environment through a generated `.bat`, so the environment drifts away from what was tested. Its version check reads the UTF-16 `requirements.txt` with the wrong encoding (P5), so it cannot work anyway.
- `UpdatesManager.__init__` makes two GitHub API calls with no timeout, synchronously, while the splash screen is up.
- The installer needs a Python that is already installed, creates a `venv` and runs `pip install -r requirements.txt`. The launcher (`medusa-platform-exe`) runs a `.bat` that activates the venv and `cd`s into `src` (rewritten in P5 step 3).

**Proposed solution**

- **One self-contained program folder per major** (`%LOCALAPPDATA%\Programs\MEDUSA\Platform\v2027\`, or `C:\Program Files\MEDUSA\Platform\v2027\` per machine; layout in P1). It holds:
  - the major's own CPython (`python\`);
  - the release's source (`src\`, `pyproject.toml`, `uv.lock`);
  - one environment (`env\`), built from that source with `uv sync --frozen --no-dev`, exactly as a developer builds `.venv` from the repo.

  Platform is installed in editable mode, so its code runs in place from `src\`; never `--no-editable`, which would leave a second, unused copy and fails anyway, because the build backend refuses wheel builds (P5). Platform's internal state lives in its own folder (P1), which the installer never writes to. Nothing is shared between majors, so v2028 can move to another Python version, and uninstalling one major never affects another. The Python minor version is fixed for a major's lifetime (3.13 for v2027). The path is stable within the major, so shortcuts and IDE settings (P14) never need updating.
- **Updates within a major are applied in place.** Platform's `updates` module only **checks** (in a background thread, with a timeout, at most once a day) and **notifies**. The check reads the GitHub releases API, as today. "Update" runs the latest `medusa-installer` release: the copy in the program folder (`medusa_installer.exe`) if it is current (`install.json` records its version), otherwise a fresh download into `cache_dir()`, so Platform itself never writes the program folder. It runs the installer with `--update <tag> --path <program_dir()>`, and Platform exits. The installer then:
  1. Downloads the tag's source archive from GitHub, extracts it to a staging folder, swaps it in for `src\`, `pyproject.toml`, `uv.lock` and `build_backend\` by renaming, and runs `uv sync --frozen --no-dev` (`UV_PROJECT_ENVIRONMENT=env`) to bring `env\` exactly to the new lock.
  2. Reinstalls the apps' packages, which the exact sync removed (below).
  3. Replaces its own copy in the program folder if it ran from a newer download, and relaunches Platform.

  The sync is exact, so `env\` is always the release's lock plus what the apps need, with nothing left over from earlier releases.
  - The update already has internet and, in a per-machine install, administrator rights, so it reinstalls the apps' packages itself. Platform never has to install anything after an update, so it works offline right away (principle 7).
  - The installer runs a Platform command for this, so it knows nothing about apps. The command finds every account on the computer and its apps (installed and workspace), as the apps panel does for one account, and installs each app's manifest `dependencies` with P2's own function (`uv pip install --constraint`, against everything already installed). uv's cache is in the program folder (installer I2), so this downloads only what the new lock changed.
  - In a per-machine install, the environment is shared by every Windows user, and each one keeps their accounts and apps in their own profile (P1). The command runs elevated there, and reads each profile Windows lists (`ProfileList` in the registry); administrators can read them by default. It reads only the apps' manifests.
  - An app whose packages don't fit the new lock is named in the update's summary, and Platform lists it as incompatible (P2). The other apps are reinstalled normally.

  uv downloads and prepares every package before it touches the environment, so a network failure during the sync leaves the current version intact. If the network fails while the apps' packages are being reinstalled, the update says so, Platform lists those apps as "needs setup", and running the update again finishes it. There is no rollback copy: a broken release is fixed by the next patch, or the installer reinstalls a given version. Kernel updates arrive only inside Platform releases. In a per-machine install, the update asks for administrator rights (UAC). Without them, Platform tells the user to contact their administrator.
- **A new major is a new program folder.** The installer asks whether to keep the previous major, which is useful for a study in progress or for apps not yet ported. The previous major stays in *Apps & features* until the user removes it.
- **Launcher: `env\Scripts\medusa_platform.exe`**, the MEDUSA launcher from `medusa-platform-exe` (P5 step 3). It replaces today's `medusa.exe` with a product-specific name, since other MEDUSA components may ship launchers later.
  - It is a Python host: it runs Platform inside its own process, with no console window. Task Manager, the firewall prompt and the volume mixer show "MEDUSA", with the apps' processes nested inside.
  - It lives in `env\Scripts\` because it finds Python through the environment's `pyvenv.cfg`. The installer copies it there after `uv sync`, which leaves it alone.
  - Shortcuts and the uninstall entry point to it.
  - It is signed with the UVa certificate when it changes, like the setup (`medusa-installer/TODO.md` I7).
- **Installer side** (full plan in [`../medusa-installer/TODO.md`](../medusa-installer/TODO.md)). `medusa-installer` stays, as the custom MEDUSA-styled wizard (PySide6 + medusa-style, for visual consistency). It is the signed, double-click entry point, and the only component that can provision Python, register Platform in Windows and uninstall it. It is the ecosystem's single installer: Platform is its first product, and later products (e.g. medusa-analyzer) are added to it. As today, it is generic and GitHub-release based:
  - It lists Platform releases (vNext and later) and downloads the chosen tag's source archive.
  - There is no wheel and no per-release installer build. The installer is rebuilt and signed only when it changes.
  - The "point to your python.exe" page goes away: uv installs the Python named in the source's `.python-version`. It installs per-user with no admin rights by default (per-machine on request, P1 *Install scope*) and supports a silent mode, used for updates and by IT departments. It:
  - Bundles `uv`.
  - Sets `UV_PYTHON_INSTALL_DIR` to the major's `python\`. uv's default is the roaming `%APPDATA%\uv`, which the uninstaller would not clean.
  - Runs `uv python install 3.13`, so no pre-installed Python is needed.
  - Stops at the first failed step. Today's installer never checks exit codes, so a failed `pip install` still ends in "Done!" and gets registered.
  - Registers each major (one *Apps & features* entry per major, under `HKCU` per-user or `HKLM` per-machine) and creates Start-menu shortcuts with the MEDUSA icon and AppUserModelID. Today it always writes `HKLM`, so it always needs admin rights.
  - On uninstall, deletes the program folder (by explicit list) and the shortcuts, and asks before deleting the state folder (settings, installed apps, logs). It never touches `~\MEDUSA\`.

**Required changes**

- [ ] Reduce `updates_manager.py` to `updates.py`: check the latest release (background, timeout), show a dialog with the release notes, make sure the local installer is the latest `medusa-installer` release, and launch it with `--update <tag> --path <program_dir()>`. The in-place updater is already gone (P10 step 2), and so is the kernel's update path (P5 step 4).
- [x] Set the AppUserModelID in `system.py` (P10 step 2): `GIB.MEDUSA.Platform.<major>`. It must match the shortcuts' (installer I3) so the taskbar groups MEDUSA's windows under one button.
- [ ] Release process stays a tag + GitHub release, with nothing to build or upload. Release-notes parameters (`@@VERSION_PARAMETERS`) are kept only where something still reads them (e.g. the "what's new" text); `PYTHON_VERSIONS` is replaced by `.python-version` (P5).
- [ ] Updates sync `env\` exactly, then run Platform's command that reinstalls the dependencies of every app on the computer (P2), naming any app that no longer fits. In a per-machine install it covers every Windows user's profile (`paths` gains the per-profile locations; the registry lookup goes in `system.py`, P10). Mirror in `medusa-installer/TODO.md` (I4 update mode).
- [x] Mirror in `medusa-installer/TODO.md`: I1–I7 (written; the repo still needs its `AGENTS.md`).
- [x] Installer: on a new major, a "keep previous major?" prompt (`medusa-installer/TODO.md` I4).
- [x] Mirror in `medusa-platform-exe/TODO.md`: X1–X2, the Python host launcher (P5 step 3).
- [ ] Once agreed, update `../TODO.md` E4 and the installation model in `../AGENTS.md` §2.

**Dependencies**

- P5 (including the launcher, step 3), P10. `../TODO.md` E1, E4.

**Decided**

- `medusa-platform-exe` stays, rewritten as the MEDUSA launcher (Python host, P5 step 3). Shortcuts target `env\Scripts\medusa_platform.exe`.

---

## P16 — Harden the medusabci.com client and its error messages

**Problem**

- Every request in `user_session.py` catches `SSLError` and **retries with `verify=False`**. That includes `/login/`, which posts the user's password, so any TLS interception (corporate proxy, captive portal, attacker) gets a silent downgrade instead of an error.
- No request in Platform sets a timeout, so a dead network can freeze the GUI. At start, the GitHub releases and app-versions requests run before the main window shows.
- The server URL is duplicated in `user_session.py` and `updates_manager.py`, and each method handles errors differently (the file's own `TODO`s say so).
- **Platform can't always be used without internet** (checked 2026-12-22):
  - Signing in always needs the server. With no saved session (a new computer, or after signing out), Platform can't be used offline at all.
  - On a network that drops outside traffic without answering, as hospital firewalls do, the main window took 11 s to build. Two requests at start (GitHub releases, app versions) each wait for the 5 s connection timeout before the window shows. Before step 1 they had no timeout at all.
- **Server answers reach the user badly** (reviewed against medusa-web on 2026-12-22):
  - Installing a market download with an expired session says "You do not have permission to install this app", whoever the licence belongs to. The server checks the session before the licence owner, and Platform reads every 401 as a permission problem.
  - "The licence was issued for another user" (400) appears only in the log panel, as `AuthenticationError: …` followed by `[Process: …] [Thread: …]`. The install dialog shows `ERROR: …`.
  - 429 (too many sign-ins), 5xx and maintenance pages reach the user as raw HTML or JSON. At start, the app-versions request logs them as errors.
  - Offline, Help → Check for updates says "There are no available updates", then opens the website.

**Proposed solution**

One `src/api_client.py` (P10 moves it to `accounts/`; `src/accounts/` holds the apps until P2), with a single `requests.Session`:
- TLS verification is always on. `truststore` makes Python use the Windows certificate store, which fixes the institutional-proxy SSL errors that the `verify=False` fallback was probably working around.
- Every request has an explicit timeout: 5 s to connect, 20 s for the answer.
- The base URL lives in one constant.
- Errors are exception classes that carry a **message for the user** (what happened and what to do) and, apart, **technical details** (method, URL, status, server reference).

How errors are shown depends on who started the request:
- **The user** (sign in, install an app, Help → Check for updates): a dialog with the message, and the technical details under "Show details".
- **Platform, on its own** (the Platform and app update checks at start): in the background, so nothing waits for them. Nothing is shown when offline or when the server doesn't answer, which is the normal state in many hospitals; any other failure logs one warning line; never a dialog.

Every answer and its message:

| Answer | Where | Today | Message |
|---|---|---|---|
| No internet (name lookup or connection fails) | every request | sign in: "Host unreachable"; install: "Failed to connect to https://www.medusabci.com/api…" | "Can't connect to medusabci.com. Check your internet connection." |
| No answer within the timeout | every request | waits forever, window frozen | "medusabci.com didn't answer. Try again in a few minutes." |
| Certificate check fails | every request | retries without verification, sending the password | "Couldn't make a secure connection to medusabci.com. A proxy or a Wi-Fi sign-in page may be intercepting it: open a web page to sign in to the network, or ask your IT department." |
| 500 (JSON with `ref`) | every request | raw server text | "medusabci.com had an internal error. Try again later. If it keeps happening, tell us reference `<ref>`." |
| 502, 503, 504 (maintenance, proxy) | every request | raw HTML | "medusabci.com isn't available right now. Try again later." |
| Other status | every request | raw server text | "medusabci.com gave an unexpected answer (HTTP `<code>`)." |
| No internet, account already signed in on this computer | sign in | "Host unreachable" | signs in without internet, with the password last used on this computer (step 2); a market install then asks to sign in again |
| No internet, wrong password for a known account | sign in | "Host unreachable" | "Incorrect email or password. Without internet, use the password you last signed in with on this computer." |
| No internet, account never signed in on this computer | sign in | "Host unreachable" | "Can't connect to medusabci.com. The first sign-in on a computer needs internet." |
| 401 `Incorrect user or password` | sign in | "Incorrect email or password" | unchanged |
| 401 `Account not confirmed…` | sign in | the server's text | "Your account isn't confirmed yet. We've sent you a new confirmation email: open its link, then sign in." |
| 429 (10 per minute) | sign in | raw HTML in an error dialog | "Too many sign-in attempts. Wait a minute and try again." |
| 400 | install | the 400 text, only in the log | "This file was downloaded by another MEDUSA account. Market downloads are personal: download the app again signed in as `<alias>`, and install that file." |
| 401, session signed in online | install | "Access denied. You do not have permission to install this app…" | "Your sign-in has expired (a password change or a year after signing in ends it). Sign in again to install apps." |
| 401, session signed in offline (no cookie) | install | the same | "You signed in without internet, so this computer has no medusabci.com session yet. Sign in again to install apps." |
| 404 | install | "This download is not licensed by MEDUSA…" | "This file isn't a MEDUSA market download, or its app has been removed from the market." |
| App id not in the market | app versions at start | an error in the log | one warning: "`<app>` is no longer in the market. It keeps working, without updates." |
| Update check fails | Help → Check for updates | "There are no available updates", then opens the website | "Couldn't check for updates: `<reason>`" |

Server contract the client relies on (medusa-web, reviewed 2026-12-18 and 2026-12-22):
- **Token:** the Flask session cookie set by `/api/login/` (signed, not encrypted). It is marked as a Platform session, which keeps it valid for 365 days instead of the web's 30. It closes when the account's password changes.
  - There is no logout endpoint, so signing out in Platform only deletes the local copy. A copy taken before sign-out stays valid until the password changes.
  - It lasts 365 days from the sign-in (Platform never refreshes it), and also ends when the account is deleted or the server's signing key changes. Platform never checks it on the computer, so its age never matters offline.
- **`/api/login/`:** limited to 10 attempts per minute. A 401 with exactly `Account not confirmed. Check your email.` means the password was right but the account is unconfirmed (the server re-sends the email). Both sides compare this text, so it must not change.
- **`/get-license-key/`** (installing a market download). The server checks, in this order:
  - 404: the bundle's token is not a licence from this site. That includes an app removed from the market, whose licences are deleted.
  - 401: the request carries no valid session. The route also answers 401 for a used licence, but nothing ever marks a licence as used, so a download installs on any PC of the same account.
  - 400: the licence was issued to another account. A malformed request (missing parameter) is a 400 too, but only a Platform bug causes one.
- **Error bodies:** in the API, 401 and 500 are JSON (`{"msg"}`, `{"error", "ref"}`); 400, 404 and 429 are HTML pages. Platform reads only status codes, `msg` on the sign-in 401, and `ref` on a 500.
- **No medusa-web change is needed:** every case above is told apart by endpoint and status code, which released Platforms rely on too.
- **`/get-medusa-apps-versions/`:** besides returning versions, the server counts each call as a Platform start in its usage statistics. When update checks move to once a day (P15), keep one call per start, or agree a dedicated endpoint with medusa-web.

**Required changes**

In implementation order; one commit per step.

*Step 1 — one client: TLS always verified, timeouts* (done)
- [x] `src/api_client.py`: `ApiClient`, a `requests.Session` with the base URL, timeouts and verification always on. Passing `verify=` or `timeout=None` raises. Transport failures and 5xx become `Offline`, `TimedOut`, `InsecureConnection` and `ServerUnavailable`, with the transport messages of the table above.
- [x] `main.py`: `truststore.inject_into_ssl()` before any request; `truststore` in `pyproject.toml`.
- [x] `user_session.py`: sign-in, licence key and app versions through the client. The four `verify=False` retries, the unused `ping()` and the duplicated server URL are gone.
- [x] The GitHub releases request (`utils`) and the update download (`updates_manager`) go through the client.
- [x] The app documentation action (`apps_panel`) opens the market page without checking it first. The market redirects anonymous requests to its login page (200), so the check never detected a missing app.
- [x] `AppManager.check_updates()` no longer stops the apps panel from being built when the request fails: silent when offline or when the server doesn't answer, one warning in the log otherwise. The sign-in dialog shows the client's message instead of "Host unreachable".
- [x] Tests (key functions): a certificate error raises `InsecureConnection` and is never retried; every request carries a timeout and verifies certificates.
- [x] Checked live with `truststore`: medusabci.com and GitHub answer; a certificate that doesn't match raises `InsecureConnection`; an address that never answers raises `TimedOut` after 5 s; an unknown host raises `Offline`.
- [x] Smoke test, online and with the network off: sign-in, wrong password, start, install from the market, Help → Check for updates (2026-12-22).

*Step 2 — Platform works without internet*
- [x] **Sign-in moves to `accounts_manager.sign_in(email, password)`**, with no Qt, so it can be tested. It tries the server first.
  - It falls back to the offline check only when no usable answer comes back: `Offline`, `TimedOut`, `InsecureConnection` or `ServerUnavailable`.
  - A server answer is final and never falls back: a wrong password (it was probably changed on the web), an unconfirmed account, too many attempts.
- [x] **Each online sign-in saves a password check in `account.json`**: `hashlib.scrypt` with a random salt (n=2¹⁵, r=8, p=1, about 0.1 s), compared with `hmac.compare_digest`. Never the password.
- [x] **Offline sign-in** finds the account by its email (ignoring case) among the accounts on this computer and checks the password. Switching accounts on a shared lab computer always needs the password, online or offline.
  - The session has the account's info and no server cookie, which only an online sign-in gets. Everything on the computer works. A market install, which needs internet anyway, gets a 401 and asks to sign in again (step 3), as for any expired session.
  - The first sign-in of an account on a computer needs internet. An `account.json` without a saved check counts as never signed in.
  - It never expires: a computer can stay offline indefinitely.
  - A password changed on medusabci.com: the old password keeps working offline on that computer until the next online sign-in, which replaces the check.
  - The log says "Signed in without internet. Installing apps from the market will ask you to sign in again."
- [x] **The sign-in dialog** runs the request in the background and shows "Signing in…", so switching accounts doesn't freeze it while a network that never answers runs out the 5 s connection timeout. New messages:
  - account never signed in on this computer: "Can't connect to medusabci.com. The first sign-in on a computer needs internet.";
  - wrong password offline: "Incorrect email or password. Without internet, use the password you last signed in with on this computer."
- [x] **"Remove account"** deletes the check with the account's state. Its confirmation says that signing in again on this computer will need internet.
- [x] **Requests Platform makes on its own run in the background**: the GitHub releases check (`UpdatesManager.__init__`) and the app-versions check (`AppManager.__init__`).
  - The window opens at once. The answers arrive through a Qt signal and are applied on the GUI thread: the apps panel refreshes its update badges, and the Platform update prompt appears.
  - No answer means no badges and no prompt. P15 later reduces these checks to once a day.
- [x] Tests (key functions):
  - offline sign-in: the right password signs in; a wrong password, an unknown account and an account without a saved check are refused; `account.json` doesn't contain the password; a wrong-password answer from the server never falls back to the offline check;
  - the main window is built at once while both requests at start are still waiting on a network that never answers.
- [x] `AGENTS.md`: offline sign-in (§2, accounts) and requests at start run in the background (§5, HTTP).
- [x] Checked on a real network that never answers (every host resolving to an address that drops packets): the window builds in 1.1 s, both checks give up silently after the 5 s timeout, and offline sign-in succeeds after it.
- [x] Smoke test, online and with the network off: two accounts signed in online, then switching between them offline; a wrong password and an unknown account offline; a start offline; update badges after a start online (2026-12-22).

*Step 3 — every server answer gives a clear message*
- [x] **One error family.** Every failed request raises an `api_client.WebError` subclass, with a message for the user and details for the log (method, URL, status, server reference). Besides the transport failures and 5xx of step 1: `WrongPassword`, `AccountNotConfirmed`, `TooManyAttempts`, `SessionExpired`, `LicensedToAnotherAccount`, `NotAMarketDownload` and `UnexpectedAnswer` (any other status). `exceptions.AuthenticationError` and `NotFoundError` are deleted.
- [x] `user_session.py`: each endpoint maps its status codes to these errors, as in the table above. The GitHub releases request (`utils`) raises `UnexpectedAnswer` instead of a bare `ConnectionError`.
- [x] A 401 at install has two messages, because Platform knows which case it is: a session signed in offline has no cookie, any other has expired.
- [x] `dialogs.error_dialog` takes the details, shown under Qt's own "Show Details…" button, and an optional action button.
- [x] Install (`app_manager.install_app_bundle`, `apps_panel`): the error reaches the window, which shows the error dialog; the progress window says that the installation failed. No traceback noise in the log. Errors in the `.app` file itself (not a market file, damaged, another major, already installed) stay in P2's install rewrite.
- [x] An install 401 offers **Sign in again**: the sign-in dialog for the same account, its email filled in and fixed. The user then installs the file again.
- [x] Help → Check for updates asks GitHub again, in the background, and says "Couldn't check for updates: <reason>" when it can't.
- [x] Checks at start: an app no longer in the market is one warning, not an error.
- [x] Tests against a mocked server (the fake transport of `test_api_client.py`, no new dependency): each row of the table gives its error, and no message contains the server's HTML.
- [x] Checked offscreen: the error dialog shows "Show Details…" and the action button, and the sign-in dialog for the same account has its email fixed.
- [x] Tried the real cases against medusabci.com: wrong password, a download from another account, an expired session (password changed on the web), and offline (2026-12-22).

*Done earlier*
- [x] The session is saved as JSON, with only the user info and the cookie (P1 step 3).

**Dependencies**

- P1 (done).
- P15 moves the update checks to a background thread and keeps these messages.
- P2's install rewrite shows bundle errors through the same dialog.

**Open questions**

- Token in the OS keyring, or in `session.json` in the state folder? (Proposed: JSON for vNext. A keyring is per Windows user too, so it adds nothing on a shared lab PC. There, signing out is what protects an account: afterwards only its password opens it, online or offline. P1, step 2.)

**Decided** (2026-12-22)

- Switching accounts always needs the password: lab computers are often shared under one Windows user. Offline sign-in checks it against the saved check, for accounts already signed in on the computer. A new account needs internet for its first sign-in there.
  - The session after an offline sign-in has no server cookie. A market install, which needs internet anyway, asks to sign in again once.
  - Rejected: accounts that stay signed in and switch without a password (no protection between accounts on a shared lab computer).
  - Rejected: keeping the cookie encrypted with the password, to restore it offline. It only saves that one extra sign-in, for more code.
  - Rejected: keeping the typed password in memory and signing in online in the background once the network returns. It lasts only one run of Platform, needs a retry loop and a sign-out that waits for running apps, and keeps the plain password in memory.
  - Platform sessions keep their 365 days (medusa-web). Making them last until the password changes would only save one sign-in a year, at a market install.
- No local accounts without medusabci.com, and no offline installer in vNext (`medusa-installer` I7). Internet is needed to set a computer up; once it is set up, Platform works offline (principle 7).

---

## P17 — Studies as BIDS datasets, created by a study wizard

**Problem**

- **A study is a free-form folder tree.** It goes study → subject → session, built one element at a time with `CreateElementDialog`, and each element keeps a `data` JSON file. A study with 20 subjects × 3 sessions means 80 dialogs.
- **Names are free text.** Nothing records which subject, session, task or run a recording belongs to, except where the file happens to be.
- **File names don't follow the study.** They come from the app's `rec_id` and extension, not from the recording's position in the study. Two runs of the same task can overwrite each other if the user reuses an id.
- **No BIDS.** Recordings cannot be opened by BIDS tools (MNE-BIDS, EEGLAB, the BIDS validator) or shared as a dataset without renaming everything by hand. Participant data (age, sex, group…) has no table.
- **The kernel is ready for this, but has no way to write it out.** Kernel 2.0's `Recording` carries a BIDS identity (`BidsInfo`: subject, session, task, acquisition, run, plus participant and scan metadata) and produces the BIDS tables (`channels.tsv`, `electrodes.tsv`, `events.tsv`, sidecar templates). But by design the kernel "does not read or write BIDS dataset trees" (`../medusa-kernel/AGENTS.md` §3). Nothing writes the dataset around the recordings.

**Proposed solution**

A study **is** a BIDS dataset. It follows the kernel 2.0 philosophy:
- the kernel's BIDS-aligned model is the single source of the BIDS identity and metadata;
- BIDS names and labels follow the kernel's rules (`BidsInfo.basename()`, labels `[0-9a-zA-Z+]+`, its `bids_schema.json`);
- nothing MEDUSA-specific is invented where BIDS already has a place for it.

```
<studies folder>\<study>\                 BIDS dataset root
├── dataset_description.json              name, authors, BIDSVersion, DatasetType "raw"
├── participants.tsv + participants.json  one row per subject; columns described in the JSON
├── README, CHANGES
├── sub-01\
│   ├── sub-01_sessions.tsv               per-session metadata (date, notes…)
│   └── ses-01\
│       ├── sub-01_ses-01_scans.tsv       one row per run (acq_time…)
│       └── eeg\ (nirs\, emg\…)           BIDS raw files, written from each Recording
├── sourcedata\sub-01\ses-01\             MEDUSA's native recording files (any format is allowed here)
├── code\medusa\                          the study's session plans (task list, app and settings per task)
└── .bidsignore
```

- **The study wizard** creates a study from scratch:
  - name, description and authors (`dataset_description.json`);
  - the number of subjects and their label scheme (`01…N` zero-padded, or a pasted list);
  - the number of sessions, or none;
  - the tasks: each has a BIDS `task` label and the app (and settings) that records it, saved as the study's session plan;
  - the participant columns (`age`, `sex`, `handedness`, `group`, plus custom ones, described in `participants.json`).

  It writes the whole tree in one go and validates every label with the kernel's rules before creating anything. The wizard can later **add** subjects and sessions to an existing study.
- **The studies panel** reads the dataset, not a folder convention.
  - The tree is study → `sub-` → `ses-` → runs. Task, acquisition and run are file-level entities, not folders.
  - Participant and session metadata are edited in tables that write `participants.tsv` and `sessions.tsv`.
  - The `data` JSON files and `CreateElementDialog` go away. Folders without `dataset_description.json` are not shown as studies, and are never modified.
- **Recording in study mode.**
  - Selecting a session (and a task from its plan) gives the app a complete `BidsInfo`: subject, session, task, the participant's row, and the next free `run`.
  - The recording is named by `Recording.bids_basename()`. The run index is computed from the files already there, so a run never overwrites another.
  - Each run is saved natively in `sourcedata\` and as BIDS raw files in `sub-XX\ses-YY\<datatype>\`. Its row is added to `scans.tsv`.
- **The BIDS raw writer lives in Platform's study layer.** The kernel keeps its scope: BIDS-aligned model and projections, no dataset trees.
  - It writes a run's data in a BIDS-accepted format (BrainVision or EDF, see open questions), plus the sidecar JSON, `channels.tsv`, `electrodes.tsv`, `coordsystem.json` and `events.tsv`.
  - All of these come from the kernel's projections (`ChannelSet` tables, `Events`, `sidecar_template()`), never from code that duplicates them.
- **No migration** (decision #1). Old free-form studies stay on disk untouched; they are simply not BIDS studies.

**Required changes**

- [ ] Decide the open questions below.
- [ ] Study layer (`studies/` in the package):
  - create a dataset (tree, `dataset_description.json`, `participants.tsv/.json`, `README`, `.bidsignore`);
  - add subjects and sessions;
  - read the tree back;
  - compute the next run.
- [ ] BIDS raw writer for one run in the study layer: data file, sidecar JSON, `channels.tsv`, `electrodes.tsv`, `coordsystem.json`, `events.tsv`, and the `scans.tsv` row, all from the kernel's projections.
- [ ] Study wizard dialog (`.ui` in Qt Designer).
- [ ] Rewrite the studies panel on the study layer: tree from the dataset, and participant and session tables. Delete `CreateElementDialog` and the `data` files.
- [ ] Study mode passes a `BidsInfo` to the app through the SDK (P14). The app's recording is named and saved by Platform (native in `sourcedata\`, BIDS raw beside it), and `scans.tsv` is updated.
- [ ] Session plans become the study's task plan (`code\medusa\`). The `*.session` lookup in `set_rec_info()` goes away.
- [ ] Tests (key functions):
  - a created study passes the BIDS validator, or the kernel schema checks if the validator is not available;
  - the next run never reuses an existing run's name;
  - adding subjects never touches existing ones.
- [ ] Document studies in `medusa-docs`. Open a mirror in `medusa-analyzer` to open BIDS studies.

**Dependencies**

- P12: recordings are kernel `Recording`s with a `BidsInfo`.
- P14: the SDK passes the study context to apps and lets Platform save their recordings.
- P1 step 5: per-account `studies\` folder.

**Decided**

- The BIDS writing (run files and dataset files) lives in Platform, not in the kernel. The kernel keeps its scope: model and projections only.

**Open questions**

- Which BIDS raw format for EEG/EMG: BrainVision (`pybv`, a small MNE-ecosystem writer) or EDF/BDF? BIDS accepts both for EEG. NIRS needs SNIRF.
- Should BIDS raw files be written at every recording, or exported on demand ("Export study to BIDS")? Proposed: at every recording, so the study is always a valid dataset; the native file in `sourcedata\` keeps everything MEDUSA-specific.
- Run the official BIDS validator (a Deno/JS tool) from Platform, or only the kernel's schema checks? (Proposed: the kernel's checks. They use the BIDS schema the kernel ships, so they work offline (principle 7). The official validator downloads itself through Deno on first use, so it could only be an optional extra, when there is internet.)

---

## P18 — Errors and logging: one model, one log file, no silent failures

**Problem** (reviewed 2026-12-22)

- **Errors are lost.** Under the MEDUSA launcher there is no console, so everything written to it disappears:
  - the full report of every handled error: `GuiMainClass.handle_exception` prints it, traceback included, to `stderr`;
  - 109 `print()` calls (42 in the TCP bridge, 39 in the plots, 9 app and run state changes);
  - uncaught exceptions in Qt slots and threads, Qt's own warnings, Python `warnings`, and hard crashes inside Qt.

  There is no log file, and what the log panel shows is saved only if the user saves it.
- **There are five ways to report an error**, depending on the module:
  - the interface queue (`medusa_interface.error`);
  - a Qt signal (`error_signal`);
  - a dialog opened in place (`traceback.print_exc()` + `error_dialog`);
  - `print('Exception: …')`, 30 times in `plots_panel_config.py`;
  - `GuiMainClass.handle_exception`.

  17 classes define their own `handle_exception`.
- **`@exceptions.error_handler` hides failures.** 131 methods are decorated. The decorator reports the exception and returns `None`, so the caller carries on with a half-done operation, and a second error (`'NoneType' object has no attribute …`) often follows the real one. The main window can also finish building with a panel missing.
- **The severity model is not used.** `MedusaException` has an importance (critical, important, mild, unknown), a scope, a uid, an origin and a "handled" flag. Only 4 of the 131 decorators set an importance, so almost every error is "unknown". The app base class tells app developers to use `error_handler(importance=exceptions.EXCEPTION_CRITICAL)`, which doesn't exist.
- **The user sees every problem the same way:** a red line in the log panel, such as `ValueError: Select an app to start! [Scope: app] [Origin: AppsPanelWidget.app_power] [Process: MainProcess] [Thread: MainThread]`.
  - A hint ("select an app first") looks like a crash, and a crash looks like a hint. Expected problems are raised as bare `ValueError`s.
  - An app that dies with a critical error is closed, and the only notice is one more red line.
- **An app process that dies without reporting is never noticed.** Nothing watches it (`is_alive()` appears only in an unused helper), so Platform keeps showing the app as running.
- **Exceptions cross processes as objects.** `MedusaException` carries the original exception through a `multiprocessing` queue. One that can't be pickled is lost in the queue's feeder thread, which the code's own `TODO`s describe as "strange behaviour".

**Proposed solution**

*Three channels, each for one reader*

| Channel | Reader | Gets |
|---|---|---|
| Log file | support and developers | everything: every message, warning and error of every process, with tracebacks |
| Log panel | the user, as a running commentary | what Platform and the app are doing, and problems that stopped nothing |
| Dialog | the user, now | the answer to something they did, or the news that something stopped |

In developer mode, when there is a console, the log also goes to it. No code calls `print()`.

*Two kinds of error*

- **Expected:** `errors.PlatformError`. Platform knows what happened, and `str()` is a message for the user: what happened and what to do. It can carry technical details. `api_client.WebError` (P16) and the LSL and settings errors become subclasses, and so do the hints now raised as `ValueError`.
- **Unexpected:** any other exception, a bug or a failure nobody foresaw. The user reads "Something went wrong while <doing>", with the exception under "Show details" and a button to open the log folder.

*Where the user sees an error depends on the thread where it happened, not on a level chosen where it was raised*

The GUI thread runs what the user does: buttons, menus, keys, dialogs. Platform's own work runs elsewhere: worker threads (LSL, plots, requests) and the app's process. `errors.py` knows the thread exactly, with no marks in the code and no timing. This is the usual split in desktop applications (a modal dialog for what the user is waiting for, a notification for what happens on its own; Microsoft's Windows UX guide on error messages), and it holds even though PySide 6.8+ may call `sys.excepthook` late (PYSIDE-2900): the hook still runs in the thread of the error.

| Where the error happened | User sees |
|---|---|
| The GUI thread: the user clicked, typed or confirmed a dialog | a dialog, also during a run (the experimenter is looking at Platform) |
| A worker thread, or the app's process | a line in the log panel |
| Something stopped: the app | a dialog that names it |
| Something stopped: the plots | a dialog that names them, except during a run, which goes on without them |
| The same error again (same type, message and line) | its log panel line is updated, "… (x57)"; an unexpected error opens its dialog only the first time; a hint the user causes again is shown again |

Every error also gets a log panel line, and goes to the log file: the 1st, 10th, 100th… time it happens. Work the user waits for that runs in a worker thread goes through `gui/background.run`, so that its error comes back to the GUI thread. Importance, scope, uid, origin and "handled" disappear: the place that catches the error knows what it stopped, and does its own clean-up.

Every case also goes to the log file, in full. Importance, scope, uid, origin and "handled" disappear: the place that catches the error knows what it stopped, and does its own clean-up.

*Errors propagate to a boundary*

No decorator swallows an exception. It travels up to one of a few explicit boundaries, which report it once:
- the global hooks (`sys.excepthook`, `threading.excepthook`), for anything raised in a Qt slot or a thread. Checked: PySide6 calls `sys.excepthook` for exceptions in slots, timers and `QThread.run`, and the event loop continues;
- `with errors.boundary('loading the studies panel'):`, where carrying on is right: each panel when the main window is built, and every call into an app's code, so a broken panel or app never takes Platform down;
- the entry point of each thread and process, including the app's process;
- a watcher for the app's process, which notices when it ends without saying so.

Catching `Exception` anywhere else is a lint error.

*One log file for every process*

- `platform.log` in `paths.logs_dir()`, rotating (1 MB × 5 files), with one format: time, level, process, thread, module, message.
- The apps' processes send their records to the main process through the interface queue, so one process writes the file.
- Each run starts with the version, codename, Python, Windows version, installed or developer mode, and the program folder.
- Never in the log: passwords, emails or session cookies. HTTP libraries log at warning level only.
- `MEDUSA_LOG_LEVEL=DEBUG` turns on debug records, such as every TCP message.

*Less code, and code that reads top to bottom* (measured 2026-12-22, in 18 249 lines)

| Goes away | Size |
|---|---|
| The `error_handler` decorator and `MedusaException` | 229 lines |
| `@exceptions.error_handler(...)` lines | 130 |
| `handle_exception` / `exception_handler` methods | 20 methods, 171 lines |
| `try: … except Exception as e: self.handle_exception(e)` blocks that only forward the error | 102 blocks, about 300 lines, and each body loses a level of indentation |

About 830 lines go, and `errors.py`, `logs.py`, the boundaries and the watcher add about 300. What a developer has to know shrinks to four things:
- raise a `PlatformError` with a clear message for a problem the user can fix; let anything else raise;
- `errors.report()` where an error is caught on purpose;
- `with errors.boundary('…'):` where carrying on is right;
- `logger = logs.get_logger(__name__)` to log, with `show=True` for what the user must read (step 4).

Both modules stay small enough to read in one sitting (`errors.py` has 220 lines with its comments, `logs.py` 140), with the whole rule for dialogs and the log panel in one function, `errors.opens_dialog()`. A traceback then points at the line that failed, once, and a debugger stops there: no wrapper reports the error somewhere else and continues.

*The contract for apps*, which the SDK exposes (P14): an app raises exceptions and uses standard `logging`. An exception that leaves the app's code stops the app, and Platform reports it. Nothing has to be decorated or wrapped.

**Required changes**

*Step 1 — Nothing is lost: the log file* (this was P10 step 3)
- [x] `logs.py`: `configure()`, called first in `__main__`. The rotating `platform.log`, the console in developer mode, the run's header, and `MEDUSA_LOG_LEVEL`. `__main__` also logs who signs in, and when the main window opens and closes.
- [x] Everything that went nowhere goes to the file: uncaught exceptions (`sys.excepthook`, `threading.excepthook`), Qt's messages (`qInstallMessageHandler`), Python `warnings` (`logging.captureWarnings`), and hard crashes (`faulthandler`, to `crash.log`).
- [x] The apps' processes log through the interface queue into the same file.
- [x] Every line of the log panel is also written to the file, and so is the report `handle_exception` printed to `stderr`.
- [x] Replace the `print()` calls with per-module loggers (`logging.getLogger(__name__)`), and add ruff's `T20`. Of the 109, 41 in the TCP bridge became records (info for connections, debug for each message), 30 in the plots configuration were deleted because each is followed by `raise`, and 9 in the plots are commented out. The 10 `traceback.print_exc()` calls log their traceback. Move `acquisition/lsl_outlet.py`, a script that streams a test signal when imported, to `tools/lsl_test_stream.py`, until P14's simulated streams replace it.
- [x] Help → Open log folder.
- [x] Tests (key functions): a record from the main process and one from a child process reach the file; an exception in a thread is logged. They run in a process of their own (`tests/logging_run.py`), because setting up the log changes the whole process.
- [x] Smoke test (2026-12-22).

One gap stays open until step 3's boundary for the app's process: an exception that leaves that process's `run()` is printed by `multiprocessing` itself, and never reaches the hooks. Today the `error_handler` decorator on `AppSkeleton.run` catches it first.

*Step 2 — One error model and one way to report*
- [x] `errors.py`: `PlatformError`, `report(error, doing=…, stopped=…)` and the table above, decided by the thread of the error, which is the function `opens_dialog()`. Repeats are counted. `api_client.WebError` and the LSL and settings errors become `PlatformError`s. The hooks for uncaught exceptions move here from `logs.py` (`catch_uncaught()`), so they are shown as well as logged.
- [x] The error dialog (`dialogs.ErrorDialog`): the message, the details in a box that "Show details" opens, "Copy", and "Open log folder" for unexpected errors. It can be resized to read a long traceback, which Qt's message box can't. An expected error has a warning icon; an unexpected one, an error icon.
- [x] One dialog per error. Seven catch-all handlers opened a dialog of their own (create app, LSL configuration, plots configuration, studies), and the studies one also forwarded the error, so it showed twice. They all report through `errors.report()` now. The other 15 `error_dialog` calls are specific messages with no second route.
- [x] The hints those dialogs showed are `PlatformError`s with a clear message: creating an app, the studies tree, saving the plots, starting an app, loading a session plan.
- [x] Errors cross processes as plain data (kind, message, details, what stopped), never as exception objects.
- [x] `GuiMainClass.show_error` shows every report. `handle_exception` only passes on to `errors.py` what the decorator still catches, until step 3 removes both. Log panel lines lose the `[Scope] [Origin] [Process] [Thread]` suffix, which goes to the file.
- [x] `__main__`: if the main window can't be built, a dialog says so and Platform exits, instead of showing a half-built window.
- [x] When a run ends, one more log panel line summarises the problems it showed during the run.
- [x] The apps panel watches the app's process: one that ends without reporting gives "The app stopped unexpectedly", with its exit code, and the panel resets.
- [x] Tests (key functions): an expected and an unexpected error give their text; a report from a thread and from a child process reaches the GUI thread; a worker thread's error gets a log panel line and a GUI thread's a dialog; the same error again updates its line, and a hint the user causes again is shown again; the log file records the 1st, 10th, 100th… time; during a run only the experimenter's errors and the app stopping open a dialog, and its problems are summarised when it ends; a dead app process is noticed; a panel's error is shown once, every time.
- [x] Checked with the real dialogs: an exception in a button's slot gives "Unexpected error" with the traceback under "Show Details…" and "Open log folder"; an expected error that stops the plots gives a warning that names them.
- [x] Smoke test (2026-12-22).

The `ValueError`s left in the code are checks of the code itself (an unknown state, a wrong parameter type), which are unexpected errors.

*Step 3 — Boundaries instead of decorators; clear messages.* Everywhere at once, in two commits: the removal, which a script does, and then the boundaries and messages.
- [x] Delete `exceptions.error_handler` and its uses (134, with the templates'), `MedusaException`, the `handle_exception` methods (20), the `error_signal`s, `MedusaInterface.error` and the `mode='log'|'dialog'` argument. 96 `try/except` blocks that only forwarded the error went too. A script did the mechanical part from the syntax tree, and no string in the code changed besides the decorators' own arguments. `exceptions.py` keeps only the expected errors (LSL, settings).
- [x] Add the boundaries (catch points): each panel as the main window is built, each plot, the app's process and its manager thread, the session runner. A call into an app's code from a button needs none: it runs in the GUI thread, and the hooks report its error. `resources.py` and the templates follow the contract for apps, with `stop_on_error()` for what an app must close (the Unity template closes Unity). The LSL workers of apps and plots report that the app or the plots stopped when the signal is lost; before, they ended silently.
- [x] Packaging an app goes through `gui/background.run`, like installing one: it ran in a plain thread, so its error would only have reached the log panel while the user watched its progress.
- [x] Hints become `PlatformError`s with a clear message (e.g. "Select an app first."), and `print('Exception: …')` blocks let the exception through (step 2, and here: a session plan's missing app, a dashboard file of another version, invalid JSON in a study element).
- [x] Review the messages of the modules that no later entry rewrites. LSL configuration: a duplicated MEDUSA UID and a field that doesn't list the channels are hints. Apps panel: "Select an app first." for the settings too (it crashed after its dialog), "X is up to date.", a session plan's run without an app, and an uninstall blocked by open files (it advised running as administrator, which doesn't help in a per-user install). The internal checks of the channel tables say which row failed. The plots, the studies and the app install follow the rule when P13, P17 and P2 rewrite them.
- [x] Lint: no bare `except`, no swallowed exception, and no `except Exception` except at the catch points, marked `# noqa: BLE001` (ruff `E722`, `S110`, `BLE001`). A handler that logs the traceback or re-raises is allowed: the recoveries that replace a damaged file with defaults do.
- [x] `AGENTS.md` §5: the three channels, the two kinds of error, the catch points, the contract for apps, and how to log. §10: `processEvents()` called from Python hands a slot's exception back to the caller (PySide 6.8+), so Platform doesn't call it.
- [x] Test (key function): an exception that leaves an app's code stops the app, reaches the main window as "The app has stopped", and calls `stop_on_error()`.
- [x] Smoke test: an app that raises, an app killed from Task Manager, a broken panel, a hint, and an error repeated by a timer (2026-12-22).

*Step 4 — Logging is the only way to say anything.* `MedusaInterface` was a fourth way to tell the user something (with `print_log`, `logs.panel_line` and the error reports), with its own messages in the queue the log records and the reports already used, and it was passed through about 15 constructors almost only to write a line.
- [x] One logger per module, in Platform and in apps: `logger = logs.get_logger(__name__)`, a standard logger (a `logging.LoggerAdapter`) whose calls also take `show=True` for what the user must read. The level says how serious it is, and `show`, who reads it. `line='…'` names a shown line that updates in place, and `style={…}` gives it its own CSS (the Unity template's italics). Ruff's `TID251` bans `logging.getLogger` outside `logs.py`, so there is one way to get a logger. The main window shows the shown records and the errors in its own thread (`logs.show_in`, a queued Qt signal), from any thread of the main process or an app's. What is logged while the window is built shows once it is open. `MEDUSA_LOG_LEVEL` can only add detail (`DEBUG`), so it never hides a shown line.
- [x] `config_store.load()` tells the user itself when it resets a damaged file, and its `on_reset` callback is gone. A damaged GUI config no longer stops Platform from starting: `load_gui_config` turned the reset into an exception, outside any catch point, because the log panel didn't exist yet.
- [x] The log panel has one rule: the level gives the colour, and the same line again updates the last one ("… (x3)"), for every line. It replaces `mode='replace'` and the collapse that only errors had. A replaced line that wrapped on screen is now removed whole, and a message's text is escaped, so a `<…>` in it shows.
- [x] Errors are log records that carry their `Report`. A filter gives the file and the console the 1st, 10th, 100th… repeat, and the window gets every one, to count them. `errors.use_queue()`, `INFO_REPORT` and `logs.panel_line()` are gone.
- [x] `MedusaInterface` keeps only the app's state (`app_state_changed`, `run_state_changed`). `log` is gone, and so are `plot_state_changed`, which nothing called and which shared its message type with `run_state_changed`, and `undocked_plots_window_closed`. The listener handles three message types instead of six. `GuiMainClass.print_log` and `print_in_panel` are gone.
- [x] `medusa_interface` is no longer passed to what only used it to log: the app manager, the updates manager, the log, plots and studies panels, the 13 plot classes and their worker, the session runner, the app's LSL worker, and the apps' settings windows (`BasicConfigWindow`, the Unity template's `Config`). The 23 calls (15 `medusa_interface.log`, 8 `print_log`) and the templates' 3 use `show=True` now, and the obsolete notes in `exceptions.py` about exceptions crossing processes are gone.
- [x] Test (key function): what an app's process logs for the user reaches the log panel through the queue, with its own style, a repeat counted and a named line updated in place. The test of an app's error reads it as a log record.
- [x] Audit of everything that tells the user something, after the change:
  - Every error the user sees goes through `errors`, so it is also in the file and the panel. Ten dialogs opened directly, and none was logged: the failed install and update check (which now say what failed, "Couldn't install the app. …"), a session plan's missing app, the channel-selection files (6), the plots without an LSL stream, an account whose files can't be removed, and closing Platform or a progress dialog too early. They raise a `PlatformError` now. An expired session while installing keeps its own dialog, for its "Sign in again" button, and logs its line.
  - Bug from step 2: a hint raised in a dialog's `accept()` read "Error calling Python override of QDialog::accept(): Enter the app's id." when the OK button of its `.ui` file or the Enter key called it, because PySide changes the text. `errors.describe()` uses the message as raised (`PlatformError.message`). Test (key function), against PySide itself.
  - Recoveries the user didn't know about tell them, in one record with the traceback (`logger.warning(…, exc_info=True, show=True)`): an app's settings that don't fit its reloaded code, and a tab of the saved plots that can't be loaded (which showed a dialog instead).
  - The TCP server's loops logged their errors and ended silently, also an app's own error in `on_data_received`. They rise to the hooks now, which report them. The server stops cleanly (it joins its loops before closing), so this doesn't fire on a normal stop. The Python client, which Platform doesn't use, keeps its logging: its `stop()` closes the selector while its loop may still run.
  - The listener of the apps' messages reports its failures. It only logged them, because reports went through its own queue.
  - Packaging an app used a logger as a progress channel: each packaging added another handler to the logger "package_app", and a thread waited for exactly one record per file, so a different count hung it. A handler now passes shutil's records to the progress dialog only while the archive is written.
  - The Unity template logs instead of `print()` (14 calls), and the templates are linted with the rest (`T20`). Two unused module loggers went.
- [x] Smoke test (2026-12-22).

**Dependencies**

- P10 (the package). It comes before P11–P17, so everything they rewrite follows these rules.
- P14 exposes the contract for apps in the SDK. P16's `WebError` handling becomes the general rule.

**Decided** (2026-12-22)

- During a run, a dialog opens only for what the experimenter does in Platform (an error in the GUI thread) and for the app stopping. Platform's own problems go to the log panel as they happen, and are summed up when the run ends.
- Where an error shows is decided by the thread where it happened, not by marking the methods the user triggers (2026-12-22). Two alternatives were rejected: detecting user input in the application object (PySide reports some slot errors after the event's delivery, PYSIDE-2900, so it can't tell; and it costs about 1.3 µs per event), and a `@user_action` decorator on each such method (a marker on 60–80 methods, close to the decorator this entry removes). Repeats are counted, not timed: a time gap can't tell a timer from a person.
- The old error handling is removed everywhere in this entry, also in the plots, the studies and the app base class, which P13, P17 and P14 rewrite (102 of its 232 uses). There, only the removal is done now, and the messages wait for the rewrite. Keeping the decorator until then would mean two systems for months.
- A dialog shows an error only through `errors` (step 4), so that every error the user sees is also in the log file and the panel. Questions (confirmations) and results ("X is up to date") are not errors and stay direct.
- Logging is the only way to say anything (step 4), instead of a messenger object passed to each component. It is standard Python, which app developers already know, and it works in any module, thread or process. Keeping `medusa_interface.log` as a thin wrapper over the same records was rejected: a second name for one thing, and the object still passed through every constructor.
- One logger per module, and the audience is a keyword (`show=True`), because how serious a message is and who reads it are independent (step 4). Rejected: the level deciding the audience (support needs `info` in the file without filling the panel, and developer warnings would reach the user), a second logger for the user (`logs.user`, then `logger.user`: two forms to remember, and the file lost which module wrote a shown line), `logging.setLoggerClass` (a standard call accepting a keyword it doesn't have surprises readers, and it depends on import order), and module functions that find their caller on the stack (hidden magic).
- During a run, every problem appears in the log panel as it happens. When the run ends, one more line summarises them ("3 problems during this run, see above"), because the experimenter watches the participant, not the panel, and the lines scroll away among the normal ones. The summary is a log panel line, not a dialog, so a session plan that starts the next run by itself is not held up.

---

## Discarded entries

- **P3: Versioned `.zip` package format.** Merged into P2. A package is an app folder with `manifest.json` at its root, so `manifest_version` versions both. vNext rejects unsupported versions instead of keeping an `n-2` chain of migrations.
- **P7: Versioned account-config schema.** Merged into P1. Configs are per-version (a new major starts fresh), so a `config_version` with backup-and-reset is enough. JSON Schema files and a migration registry are not needed.
- **P8: Isolate Windows dependency behind an `os/` package.** Merged into P10. After P11 (no `WindowsVista` style), P15 (no `.bat` / `pip` calls) and P1/P10 (no path strings), only two or three OS calls remain, and they fit in one `system.py` module.
- **P9: Rename `cont_rec/continious_recording.py`.** Superseded by P12. The module is an unwired prototype; continuous recording moves to `medusa.core.Recorder`, and `cont_rec/` is deleted.

---

## Mirror entries to open once this plan is agreed

| Where | What | From |
|---|---|---|
| `../TODO.md` | E1 (locations settled in P1: program per major in `%LOCALAPPDATA%\Programs\MEDUSA\Platform\`, or `Program Files` per machine on request; internal state per major in `%LOCALAPPDATA%\MEDUSA\Platform\` in both scopes; user data in `~\MEDUSA\Platform\<account>\`; state and user data per MEDUSA account, workspace apps also per major, recordings and studies shared by all majors), E2 (no `channel` / `requires_kernel`, workspace apps, no transition), E4 (uv install, lock as input, launcher), E5 (`requires_platform` only), E6 (reuse the kernel CI) | P1, P2, P15, P6 |
| `medusa-kernel` | Live mode for plot engines (append / window / blitting) | P13 |
| `medusa-analyzer` | Open BIDS studies created by Platform | P17 |
| `medusa-style` | Public QSS-addendum hook; upstream reusable selectors from `style.css` | P11 |
| `medusa-installer` | **Written:** [`../medusa-installer/TODO.md`](../medusa-installer/TODO.md) I1–I7 (custom wizard on PySide6 + medusa-style, uv, per-user, three modes, safe uninstall, reproducible build). Pending: its `AGENTS.md` | P15, P11 |
| `medusa-platform-exe` | **Written:** [`../medusa-platform-exe/TODO.md`](../medusa-platform-exe/TODO.md) X1 (Python host launcher: "MEDUSA" in Task Manager with the apps nested, no console), X2 (repo cleanup, CI build, signing, `AGENTS.md`) | P5, P15 |
| `medusa-web` | Manifest v1 validation on upload; `requires_platform` in the versions API. Found in the 2026-12-18 review: `/get-medusa-apps-versions/` returns private apps' versions to anyone who knows their id (filter by the session's access); licences carry `used` and `expiration_date`, but `used` is never set and `expiration_date` is never checked; keep counting Platform starts when update checks become daily | P2, P16 |
| `medusa-docs` | SDK reference, manifest v1, package layers, 1.x → vNext porting guide, BIDS studies, where Platform keeps its files and accounts (P1 *Where things live* in `AGENTS.md` §2) | P1, P2, P14, P17 |
| Each app repo | Port to SDK + kernel 2.0; `_dev` folders → Git branches; Unity builds out of Git | P14, P2, P4 |
