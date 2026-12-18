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
├── src/                          ← code (conceptually read-only at runtime)
│   ├── main.py                   ← entry point
│   ├── constants.py
│   ├── exceptions.py
│   ├── utils.py
│   ├── resources.py
│   │
│   ├── accounts_manager.py       ← multi-account MEDUSA (login, profiles)
│   ├── user_session.py           ← active session
│   ├── updates_manager.py        ← Platform / app updates
│   ├── app_manager.py            ← discovery, load, package_app(),
│   │                               install_app_bundle()  (APP CONTRACT)
│   │
│   ├── acquisition/              ← LSL layer
│   │   ├── lsl_outlet.py
│   │   └── lsl_utils.py
│   ├── cont_rec/                 ← continuous recording
│   │   ├── continious_recording.py    [sic — typo in module name]
│   │   └── new_recording.py
│   ├── tcp/                      ← async bridge Platform ↔ child processes (Unity)
│   │   ├── async_tcp_server.py
│   │   └── async_tcp_client.py
│   │
│   ├── gui/                      ← presentation layer (PySide6)
│   │   ├── main_window.py
│   │   ├── apps_panel/           ← UI to manage apps (install, launch)
│   │   ├── plots_panel/          ← real-time charts
│   │   ├── log_panel/
│   │   ├── lsl_config/
│   │   ├── studies_panel/        ← studies (groups of recordings)
│   │   ├── settings/
│   │   ├── user_profile/
│   │   ├── create_app/           ← wizard to create a new app from a template
│   │   ├── ui_files/             ← Qt Designer .ui files
│   │   ├── qt_widgets/           ← reusable widgets
│   │   ├── images/, style.css, themes.py
│   │
│   ├── templates/                ← APP TEMPLATES (contract reference)
│   │   ├── empty_template/
│   │   ├── qt_template/
│   │   └── unity_template/
│   │
│   └── accounts/                 ← runtime: container in repo,
│                                   contents generated at login (gitignored)
│
├── art/                          ← assets (in repo)
├── apps/                         ← runtime: packaged zips (gitignored)
├── data/                         ← runtime: recordings (gitignored)
├── models/                       ← runtime: trained models (gitignored)
├── config/                       ← mix of example configs + local
├── requirements.txt              ← INPUT to the installer (today UTF-16, see TODO P5)
├── medusa.bat / medusa.exe       ← development launchers
└── README.md
```

### Non-obvious design decisions

- **Apps are NOT code in Platform's repo.** Each app is an independent Git repo, cloned under `src/accounts/<user>/apps/<app>/` at runtime. Platform discovers and orchestrates them but does not track them (`src/accounts/<user>/apps/*/` is gitignored).
- **MEDUSA accounts are logical, not OS-level.** `<user>` is the MEDUSA account username (Platform login), not the OS user. Multi-account within the same OS profile is supported.
- **GUI decoupled by panels.** Each panel (`apps_panel`, `plots_panel`, …) is independent; `main_window` composes them. Adding a new plot type does not touch apps.
- **TCP/IP is for local child processes only.** Not a network protocol; async IPC Platform↔Unity. The protocol is duplicated in Python (`src/tcp/`) and C# (in each `unity-src/` of Unity apps).

---

## 4. Dependencies and consumers

**Depends on:**
- `medusa-kernel` (signal processing core).
- PySide6 / Qt 6 (GUI).
- `pylsl` (LSL streams).
- `asyncio` (TCP bridge).
- `medusa-installer` to ship to end users; `medusa-platform-exe` to produce the launcher.

**Consumed by:**
- The non-programmer end user via the installed `.exe`.
- The apps in `src/accounts/<user>/apps/*/` (apps consume Platform's app contract and a subset of its services).
- `medusa-installer` (consumes `requirements.txt` and the folder structure).
- `medusa-web` (transports app `.zip` packages produced by `package_app()`).

---

## 4.bis. The app pattern (microkernel extensions)

This section is the extension contract that any app developer needs to know.

### Where apps live

Each app is an **independent Git repository** cloned under:
```
medusa-platform/src/accounts/<user>/apps/<app_name>/
```

This allows developing and testing apps directly integrated with Platform, without installing them as an end user. The folder `accounts/<user>/` is generated dynamically at login (not committed); each account has its own cloned apps and its own configuration files (`apps_config.json`, `gui_config.json`, `lsl_config.json`, `plots_config.json`, `studies_config.json`).

`.gitignore` ignores `src/accounts/<user>/apps/*/` — Platform does NOT track app code. Each app manages its own repo independently.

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

`package_app()` in `src/app_manager.py` produces a `.zip` that is uploaded to the market at https://medusabci.com/market. `install_app_bundle()` does the inverse on download. Packaged zips appear under `medusa-platform/apps/` (runtime, gitignored).

The `.zip` format is not versioned or documented (see TODO P3).

---

## 5. Code conventions

- **PySide6 (Qt 6)** for the entire GUI. Edit UIs in Qt Designer (`.ui`), never the generated `.py`.
- **`asyncio`** for TCP, Qt threads for anything that touches the UI. Do not mix event loops.
- **`pathlib`** for paths. Never concatenate strings with `\` or `/`. Never assume Windows outside of the points where Platform interacts with the OS (registry, launching exes). Any OS assumption must live isolated (see TODO P8).
- **Do not import from apps** in the core. The core only knows the contract (manifest + interface). Apps import from the core, never the other way around.
- **Standard `logging`** with a single formatter. No `print()` in production.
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

- **Today: no visible tests or CI workflows.**
- The component with the largest surface area in the ecosystem (GUI, IO, network, app management) and the least covered.
- Pending: unit tests for `app_manager.py`, `accounts_manager.py`, `cont_rec/`, `acquisition/`; integration tests of TCP locally with a mock client; round-trip tests of `package_app()` ↔ `install_app_bundle()`. See TODO P6.

---

## 8. Distribution and release

Platform is **NOT distributed as a pip package**. Release flow:

1. Bump version in `version` (calver: `vYYYY.M.P CODENAME YYYY-MM-DD`).
2. Verify `requirements.txt`.
3. `medusa-platform-exe` packages the launcher `.exe`.
4. `medusa-installer` produces the setup that installs Platform on disk with its isolated Python environment (see [`../AGENTS.md`](../AGENTS.md) §2).
5. Upload the setup to the website.

Any change in `requirements.txt`, folder layout, or entry points must be coordinated with `medusa-installer` or new-version installs break (see [`../TODO.md`](../TODO.md) E4).

---

## 10. Known pitfalls

- **`requirements.txt` in UTF-16 with BOM.** Breaks linters and dependabot. Pending recoding to UTF-8 + `pyproject.toml` (TODO P5).
- **Runtime mixed with code.** `data/`, `models/`, `apps/`, `config/`, `src/accounts/<user>/` live inside the repo tree. A fresh clone does not get them; long-time devs do. Name clash: `apps/` (zips) vs `src/accounts/<user>/apps/` (app code). See TODO P1 + `../TODO.md` E1.
- **Typo `cont_rec/continious_recording.py`** (should be *continuous*). Do not touch without coordination — imported in many places. Renaming candidate, see TODO P9.
- **`src/accounts/<user>/` mixes configs and cloned apps.** The layout should migrate to separate configs (per-version) from cloned apps (per-version) and from data (shared). See `../TODO.md` E1.
- **App loader without validation.** Any folder with `main.py` passes. A malformed app can break the loading of others if not isolated.
- **Apps without real `requirements.txt`** (empty or with a single orphan dep). Apps depend implicitly on whatever Platform's installer has installed. See TODO P2.
- **`app/` vs `app_dev/` convention by naming, no metadata.** Easy to mix changes by accident. See TODO P2.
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
2. **Does the task affect an app?** If it is app code, it is NOT committed here — commit in that app's repo (`src/accounts/<user>/apps/*/` are independent repos). If it is the contract / loader / template, yes commit here.
3. **Touching `app_manager.py` or `accounts_manager.py`?** They are the microkernel's entry points to apps. A change can break ALL apps simultaneously. Test with at least 2 real apps before pushing.
4. **Touching the TCP protocol (`src/tcp/`)?** Look at every app with `unity-src/`: the contract lives on both sides. Incompatible changes require recompiling builds.
5. **Touching `requirements.txt`, folder layout, or entry point?** Coordinate with `medusa-installer` before release.
6. **Touching a template (`src/templates/`)?** Affects future apps, not retroactively. Document in CHANGELOG.
7. **GUI:** edit `.ui` with Qt Designer, regenerate the `.py` with `pyside6-uic`. Never edit the `.py` by hand.
8. **Minimum smoke test before commit:** boot Platform from the repo (`python src/main.py` or the `.bat`), log in with a test account, launch a `qt_template` app and a `unity_template` one, verify LSL streams flow and that something gets recorded.
