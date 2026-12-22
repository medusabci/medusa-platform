"""Build backend that only builds MEDUSA Platform in editable mode.

MEDUSA Platform is not installed with pip. Users install it with the MEDUSA
installer; developers clone the repository and run it in developer mode (see
README.md). Both run ``uv sync``, which installs Platform in editable mode:
the environment points at ``src/`` and the code runs in place. Those builds
pass through to hatchling.

Any other build (a wheel or an sdist: ``pip install .``, ``pip install
medusa-platform``, ``uv build``) gets a clear error instead of a broken
install. ``pip install -e .`` is an editable build too, and works: a build
backend can't tell which tool asks.
"""

from hatchling import build as hatchling

MESSAGE = ('MEDUSA Platform cannot be installed with pip. Users: use the '
           'MEDUSA installer. Developers: clone the repository and follow the '
           'developer setup in README.md.')


def _refuse(*args, **kwargs):
    raise RuntimeError(MESSAGE)


# PEP 517 hooks (wheel and sdist)
get_requires_for_build_wheel = _refuse
prepare_metadata_for_build_wheel = _refuse
build_wheel = _refuse
get_requires_for_build_sdist = _refuse
build_sdist = _refuse

# PEP 660 hooks (editable)
get_requires_for_build_editable = hatchling.get_requires_for_build_editable
prepare_metadata_for_build_editable = \
    hatchling.prepare_metadata_for_build_editable
build_editable = hatchling.build_editable
