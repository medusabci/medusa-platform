"""Shared test setup.

Only key functions are tested: those whose bugs would be silent or would
destroy data (see TODO.md P6). Every test runs with MEDUSA_HOME pointing at a
temporary folder, so no test touches the real ~/MEDUSA or %LOCALAPPDATA%.
"""

import sys
from pathlib import Path

import pytest

# Until P10 turns Platform into the medusa_platform package, its modules are
# top-level modules in src/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


@pytest.fixture(autouse=True)
def medusa_home(tmp_path, monkeypatch):
    """Redirects every Platform root into a temporary folder."""
    home = tmp_path / 'medusa_home'
    monkeypatch.setenv('MEDUSA_HOME', str(home))
    return home
