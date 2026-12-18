"""Versioned config files.

Every config is a JSON object with the version of its format at the top
level::

    {"config_version": 1, "theme": "dark", ...}

A file is unusable if it cannot be parsed, is not a JSON object, or has
another version (including none).

- read() is for files the user picks (e.g. an exported dashboard): it raises
  ValueError for an unusable file and never modifies it.
- load() is for Platform's own config files and never fails because of their
  content: an unusable file is renamed to <name>.bak and replaced by the
  defaults. Keys missing from a file are taken from the defaults, so adding a
  setting never resets the others.

There is no migration code: bump a config's version when its old files can no
longer be used, and they will be reset.
"""

import copy
import json
import os
import tempfile
from pathlib import Path

VERSION_KEY = 'config_version'


def read(path, version):
    """Reads a config file without modifying it.

    Parameters
    ----------
    path: str or Path
        Config file.
    version: int
        Expected format version.

    Returns
    -------
    dict
        The config, without the version key.

    Raises
    ------
    FileNotFoundError
        If the file does not exist.
    ValueError
        If the file is unusable. The message is meant for the user.
    """
    path = Path(path)
    with path.open('r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except ValueError as e:
            raise ValueError('%s could not be read (%s)' % (path.name, e))
    if not isinstance(data, dict):
        raise ValueError('%s is not a JSON object' % path.name)
    if VERSION_KEY not in data:
        raise ValueError('%s has no format version' % path.name)
    if data[VERSION_KEY] != version:
        raise ValueError('%s has format version %s, but version %s is '
                         'expected' % (path.name, data[VERSION_KEY], version))
    del data[VERSION_KEY]
    return data


def load(path, defaults, version, on_reset=None):
    """Reads one of Platform's own config files, never failing because of its
    content.

    Parameters
    ----------
    path: str or Path
        Config file.
    defaults: dict
        Content to use when the file is missing or unusable, and for the keys
        the file does not have. It is never modified.
    version: int
        Expected format version.
    on_reset: callable, optional
        Called with a message for the user when an unusable file is reset.

    Returns
    -------
    dict
        The config, without the version key.
    """
    path = Path(path)
    content = copy.deepcopy(defaults)
    try:
        content.update(read(path, version))
    except FileNotFoundError:
        pass
    except ValueError as e:
        # Unusable file: keep it as a backup and use the defaults
        backup = path.with_name(path.name + '.bak')
        os.replace(path, backup)
        if on_reset is not None:
            on_reset('%s. It was reset to defaults; the previous file was '
                     'kept as %s.' % (e, backup.name))
    return content


def save(path, content, version):
    """Writes a config file atomically, creating its folder if needed.

    Parameters
    ----------
    path: str or Path
        Config file.
    content: dict
        Config to save. Its values must be JSON-serializable.
    version: int
        Format version.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {VERSION_KEY: version}
    data.update(content)
    data[VERSION_KEY] = version
    # Write a temporary file and replace the old one, so a crash during the
    # write never leaves a half-written config
    fd, tmp_path = tempfile.mkstemp(dir=path.parent, prefix=path.name,
                                    suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
