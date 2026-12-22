"""MEDUSA Platform: real-time biosignal acquisition, recording and experiment
apps for BCI and cognitive neuroscience.

Run it with ``python -m medusa_platform`` (the MEDUSA launcher does). It is
installed in editable mode only, running in place from ``src/`` (README.md).

The setup below runs in every process that imports any part of Platform: the
main process, and the apps' processes, which import it too. __main__.py only
runs in the main process, because multiprocessing doesn't re-import a
package's __main__ in its children.
"""

import truststore

from medusa_platform import system

# Child processes start through the MEDUSA launcher (system.py)
system.set_up_process()

# TLS certificates are checked against the Windows certificate store instead
# of certifi's list, so proxies with their own certificate authority (common
# in hospitals and universities) validate. Before any request (api_client)
truststore.inject_into_ssl()
