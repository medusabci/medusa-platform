"""MEDUSA Platform: real-time biosignal acquisition, recording and experiment
apps for BCI and cognitive neuroscience.

Run it with ``python -m medusa_platform`` (the MEDUSA launcher does). It is
installed in editable mode only, running in place from ``src/`` (README.md).

The setup below runs in every process that imports any part of Platform: the
main process, and the apps' processes, which import it too. __main__.py only
runs in the main process, because multiprocessing doesn't re-import a
package's __main__ in its children.
"""

import sys
from pathlib import Path

import truststore

# Under the MEDUSA launcher (medusa-platform-exe), Python runs inside
# medusa_platform.exe. Inside an environment, multiprocessing would start
# child processes with the base python.exe (bpo-35797), which does not work
# there. Instead they start through the launcher too, nested under "MEDUSA
# Platform" in Task Manager.
# TODO P10 step 2: move to system.py.
if sys.platform == 'win32' and Path(sys.executable).name.lower() not in \
        ('python.exe', 'pythonw.exe'):
    import multiprocessing.popen_spawn_win32
    multiprocessing.popen_spawn_win32.WINENV = False

# TLS certificates are checked against the Windows certificate store instead
# of certifi's list, so proxies with their own certificate authority (common
# in hospitals and universities) validate. Before any request (api_client)
truststore.inject_into_ssl()
