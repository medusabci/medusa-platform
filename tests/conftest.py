"""Shared test setup.

Only key functions are tested: those whose bugs would be silent or would
destroy data (see TODO.md P6). Every test runs:
- with MEDUSA_HOME pointing at a temporary folder, so no test touches the
  real ~/MEDUSA or %LOCALAPPDATA%;
- as on a PC with no internet;
- with Qt offscreen, so no window opens;
- logging from INFO, as Platform does (logs.configure).
"""

import logging
import os
import socket

import pytest

os.environ['QT_QPA_PLATFORM'] = 'offscreen'

_LOCAL_HOSTS = {None, '', 'localhost', '127.0.0.1', '::1',
                b'localhost', b'127.0.0.1', b'::1'}
_getaddrinfo = socket.getaddrinfo


@pytest.fixture(autouse=True)
def medusa_home(tmp_path, monkeypatch):
    """Redirects every Platform root into a temporary folder."""
    home = tmp_path / 'medusa_home'
    monkeypatch.setenv('MEDUSA_HOME', str(home))
    return home


@pytest.fixture(autouse=True)
def log_level():
    """Records from INFO, as in Platform: what the user must read is info
    and up."""
    root = logging.getLogger()
    level = root.level
    root.setLevel(logging.INFO)
    yield
    root.setLevel(level)


@pytest.fixture(autouse=True)
def no_internet(monkeypatch):
    """Every host name but this PC's fails to resolve, so requests and urllib
    raise the same connection errors as on a PC with no internet. Local
    sockets (TCP to child processes) still work."""
    def getaddrinfo(host, *args, **kwargs):
        if host not in _LOCAL_HOSTS:
            raise socket.gaierror(socket.EAI_NONAME, f'No internet in tests ({host})')
        return _getaddrinfo(host, *args, **kwargs)
    monkeypatch.setattr(socket, 'getaddrinfo', getaddrinfo)


class FakeMedusabci:
    """medusabci.com's sign-in. While `online`, it answers from `accounts`
    as /api/login/ does. Once not, sign-in reaches the network, which tests
    don't have, and gets api_client.Offline."""

    def __init__(self):
        self.accounts = {}
        self.online = True

    def add_account(self, account_id, alias, email, password):
        self.accounts[email] = {
            'password': password,
            'user_info': {'id': account_id, 'alias': alias, 'name': 'Alice',
                          'email': email, 'affiliation': 'GIB'}}


@pytest.fixture
def medusabci(monkeypatch):
    from medusa_platform import api_client
    from medusa_platform.user_session import UserSession

    server = FakeMedusabci()
    real_login = UserSession.login

    def login(self, email, password):
        if not server.online:
            return real_login(self, email, password)
        account = server.accounts.get(email)
        if account is None or account['password'] != password:
            raise api_client.WrongPassword('Incorrect email or password')
        self.user_info = dict(account['user_info'])
        self.session.cookies.set('session', 'signed-token',
                                 domain='www.medusabci.com', path='/')

    monkeypatch.setattr(UserSession, 'login', login)
    return server


@pytest.fixture(scope='session')
def qapp():
    """The QApplication, created once: Qt allows one per process."""
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])
