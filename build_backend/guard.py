"""Build backend that refuses to build MEDUSA Platform.

MEDUSA Platform is not installed with pip. Users install it with the MEDUSA
installer; developers clone the repository and run it in developer mode (see
README.md). pip, `uv build` and any other PEP 517 frontend reach this module
through [build-system] in pyproject.toml, and get a clear error instead of a
broken install.

TODO P10: pass editable builds (PEP 660) through to hatchling, which developer
mode and the installer's `uv sync` use; wheel and sdist builds stay refused.
"""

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
get_requires_for_build_editable = _refuse
prepare_metadata_for_build_editable = _refuse
build_editable = _refuse
