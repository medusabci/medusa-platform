"""Key behaviours of paths.py (TODO.md P1, step 1)."""

import json

import pytest

from medusa_platform import constants
from medusa_platform import paths


@pytest.fixture
def program(tmp_path, monkeypatch):
    """A fake program folder, with MEDUSA_HOME unset and the user's folders
    redirected into tmp_path."""
    program = tmp_path / 'program'
    program.mkdir()
    monkeypatch.setattr(paths, '_PROGRAM_DIR', program)
    monkeypatch.delenv('MEDUSA_HOME')
    monkeypatch.setattr('platformdirs.user_data_dir',
                        lambda *args, **kwargs: str(tmp_path / 'local'))
    monkeypatch.setenv('USERPROFILE', str(tmp_path / 'user'))
    monkeypatch.setenv('HOME', str(tmp_path / 'user'))
    return program


def test_developer_mode_keeps_state_in_the_checkout(program, tmp_path):
    assert not paths.is_installed()
    assert paths.install_info() is None
    assert paths.state_dir() == program / '.runtime'
    # User data is the real folder in both modes
    assert paths.data_dir('alice') == \
        tmp_path / 'user' / 'MEDUSA' / 'Platform' / 'alice'


def test_installed_mode_keeps_state_in_the_user_profile(program, tmp_path):
    info = {'product': 'platform', 'version': 'v2027.1.0', 'scope': 'user'}
    (program / 'install.json').write_text(json.dumps(info), encoding='utf-8')
    assert paths.is_installed()
    assert paths.install_info() == info
    assert paths.state_dir() == tmp_path / 'local' / 'MEDUSA' / 'Platform' / \
        constants.PLATFORM_MAJOR
    assert paths.data_dir('alice') == \
        tmp_path / 'user' / 'MEDUSA' / 'Platform' / 'alice'


def test_medusa_home_redirects_state_and_user_data(medusa_home):
    major = constants.PLATFORM_MAJOR
    assert paths.state_dir() == medusa_home / 'state' / major
    assert paths.installed_apps_dir('alice') == \
        medusa_home / 'state' / major / 'accounts' / 'alice' / 'apps'
    assert paths.workspace_apps_dir('alice') == \
        medusa_home / 'data' / 'alice' / 'apps' / major


@pytest.mark.parametrize('name', ['', '..', 'a/b', 'a\\b', 'C:', 'con',
                                  'a b', None])
def test_unsafe_account_names_are_rejected(name):
    with pytest.raises(ValueError):
        paths.account_dir(name)
    with pytest.raises(ValueError):
        paths.data_dir(name)
