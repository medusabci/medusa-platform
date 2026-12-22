"""Key behaviours of config_store.py (TODO.md P1, step 3)."""

import copy
import json
import logging

import pytest

from medusa_platform import config_store

DEFAULTS = {'theme': 'dark', 'splitter_ratio': [0.36, 0.64]}


def test_missing_file_gives_defaults(tmp_path):
    path = tmp_path / 'gui_config.json'
    config = config_store.load(path, DEFAULTS, 1)
    assert config == DEFAULTS
    # A copy: changing it never changes the defaults
    config['splitter_ratio'].append(0.0)
    assert DEFAULTS['splitter_ratio'] == [0.36, 0.64]


@pytest.mark.parametrize('text', [
    '{"config_version": 1, "theme": ',
    '[{"tab_name": "Time domain"}]',
    '{"theme": "light"}',
    '{"config_version": 2, "theme": "light"}',
], ids=['corrupt', 'not-an-object', 'unversioned', 'other-version'])
def test_unusable_file_is_backed_up_and_reset(tmp_path, text, caplog):
    path = tmp_path / 'gui_config.json'
    path.write_text(text, encoding='utf-8')
    with caplog.at_level(logging.WARNING, logger='medusa_platform'):
        config = config_store.load(path, DEFAULTS, 1)
    assert config == DEFAULTS
    assert not path.exists()
    assert (tmp_path / 'gui_config.json.bak').read_text(
        encoding='utf-8') == text
    # The user is told, in the log panel
    assert [record.show for record in caplog.records] == [True]


def test_read_never_modifies_a_file_the_user_picked(tmp_path):
    path = tmp_path / 'my_dashboard.json'
    path.write_text('[{"tab_name": "Time domain"}]', encoding='utf-8')
    with pytest.raises(ValueError):
        config_store.read(path, 1)
    assert path.read_text(encoding='utf-8') == '[{"tab_name": "Time domain"}]'
    assert not (tmp_path / 'my_dashboard.json.bak').exists()


def test_save_then_load_keeps_values_and_fills_missing_keys(tmp_path):
    path = tmp_path / 'new_folder' / 'gui_config.json'
    saved = {'theme': 'light'}
    config_store.save(path, copy.deepcopy(saved), 1)
    assert json.loads(path.read_text(encoding='utf-8')) == \
        {'config_version': 1, 'theme': 'light'}
    assert config_store.load(path, DEFAULTS, 1) == \
        {'theme': 'light', 'splitter_ratio': [0.36, 0.64]}
    # No temporary file left behind
    assert [p.name for p in path.parent.iterdir()] == ['gui_config.json']
