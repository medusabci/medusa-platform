"""Key behaviours of accounts_manager.py (TODO.md P1, step 4)."""

import pytest

import paths
from accounts_manager import AccountsManager
from user_session import UserSession


def logged_in(account_id, alias):
    """A session as UserSession.login() leaves it, without the network."""
    user_session = UserSession()
    user_session.user_info = {'id': account_id, 'alias': alias,
                              'name': 'Alice', 'email': 'alice@example.org',
                              'affiliation': 'GIB'}
    user_session.session.cookies.set('session', 'signed-token',
                                     domain='www.medusabci.com', path='/')
    return user_session


@pytest.fixture
def legacy_dirs(tmp_path, monkeypatch):
    """Redirects src/accounts/ (apps until P2) into tmp_path."""
    monkeypatch.setattr(paths, 'legacy_account_dir',
                        lambda account: tmp_path / 'src_accounts' / account)


def test_removing_an_account_keeps_user_data_and_apps(legacy_dirs):
    accounts = AccountsManager()
    accounts.sign_in(logged_in(7, 'alice'))
    for folder in (paths.data_dir('alice') / 'recordings',
                   paths.legacy_account_dir('alice') / 'apps' / 'my_app'):
        folder.mkdir(parents=True)
    accounts.remove_account()
    assert not paths.account_dir('alice').exists()
    assert not accounts.signed_in
    assert (paths.data_dir('alice') / 'recordings').is_dir()
    assert (paths.legacy_account_dir('alice') / 'apps' / 'my_app').is_dir()


def test_an_alias_changed_on_the_web_renames_the_account(legacy_dirs):
    accounts = AccountsManager()
    accounts.sign_in(logged_in(7, 'alice'))
    paths.data_dir('alice').mkdir(parents=True)
    paths.legacy_account_dir('alice').mkdir(parents=True)
    accounts.sign_out()
    # Same server id, new alias
    accounts.sign_in(logged_in(7, 'alice_lab'))
    for get_dir in (paths.account_dir, paths.data_dir,
                    paths.legacy_account_dir):
        assert get_dir('alice_lab').is_dir()
        assert not get_dir('alice').exists()


def test_signing_out_deletes_the_session(legacy_dirs):
    accounts = AccountsManager()
    accounts.sign_in(logged_in(7, 'alice'))
    # The session survives a restart, cookie included
    restarted = AccountsManager()
    assert restarted.account == 'alice'
    assert restarted.current_session.session.cookies.get(
        'session', domain='www.medusabci.com') == 'signed-token'
    restarted.sign_out()
    assert not paths.session_file().exists()
    assert not AccountsManager().signed_in
