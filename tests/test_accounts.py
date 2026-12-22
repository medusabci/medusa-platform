"""Key behaviours of accounts_manager.py (TODO.md P1 step 4, P16 step 2)."""

import pytest

from medusa_platform import api_client
from medusa_platform import config_store
from medusa_platform import constants
from medusa_platform import paths
from medusa_platform.accounts_manager import AccountsManager

EMAIL = 'alice@example.org'
PASSWORD = 'correct horse battery'


@pytest.fixture
def legacy_dirs(tmp_path, monkeypatch):
    """Redirects src/accounts/ (apps until P2) into tmp_path."""
    monkeypatch.setattr(paths, 'legacy_account_dir',
                        lambda account: tmp_path / 'src_accounts' / account)


@pytest.fixture
def alice(medusabci):
    """medusabci.com with Alice's account (server id 7)."""
    medusabci.add_account(7, 'alice', EMAIL, PASSWORD)
    return medusabci


def signed_in_once():
    """Alice, signed in online once on this computer and then signed out."""
    accounts = AccountsManager()
    assert accounts.sign_in(EMAIL, PASSWORD) is False
    accounts.sign_out()
    return accounts


def test_removing_an_account_keeps_user_data_and_apps(legacy_dirs, alice):
    accounts = AccountsManager()
    accounts.sign_in(EMAIL, PASSWORD)
    for folder in (paths.data_dir('alice') / 'recordings',
                   paths.legacy_account_dir('alice') / 'apps' / 'my_app'):
        folder.mkdir(parents=True)
    accounts.remove_account()
    assert not paths.account_dir('alice').exists()
    assert not accounts.signed_in
    assert (paths.data_dir('alice') / 'recordings').is_dir()
    assert (paths.legacy_account_dir('alice') / 'apps' / 'my_app').is_dir()
    # Its password check is gone too: signing in here needs internet again
    alice.online = False
    with pytest.raises(api_client.Offline, match='first sign-in'):
        accounts.sign_in(EMAIL, PASSWORD)


def test_an_alias_changed_on_the_web_renames_the_account(legacy_dirs, alice):
    accounts = AccountsManager()
    accounts.sign_in(EMAIL, PASSWORD)
    paths.data_dir('alice').mkdir(parents=True)
    paths.legacy_account_dir('alice').mkdir(parents=True)
    accounts.sign_out()
    # Same server id, new alias
    alice.accounts[EMAIL]['user_info']['alias'] = 'alice_lab'
    accounts.sign_in(EMAIL, PASSWORD)
    for get_dir in (paths.account_dir, paths.data_dir,
                    paths.legacy_account_dir):
        assert get_dir('alice_lab').is_dir()
        assert not get_dir('alice').exists()


def test_signing_out_deletes_the_session(alice):
    accounts = AccountsManager()
    accounts.sign_in(EMAIL, PASSWORD)
    # The session survives a restart, cookie included
    restarted = AccountsManager()
    assert restarted.account == 'alice'
    assert restarted.current_session.session.cookies.get(
        'session', domain='www.medusabci.com') == 'signed-token'
    restarted.sign_out()
    assert not paths.session_file().exists()
    assert not AccountsManager().signed_in


def test_an_account_used_here_signs_in_without_internet(alice):
    accounts = signed_in_once()
    alice.online = False
    assert accounts.sign_in(' Alice@Example.org', PASSWORD) is True
    assert accounts.account == 'alice'
    assert accounts.signed_in_offline
    # No server cookie: only an online sign-in gets one
    assert not accounts.current_session.session.cookies
    # It stays signed in after a restart, like an online sign-in
    assert AccountsManager().account == 'alice'
    # The password itself is never saved
    account_file = paths.account_dir('alice') / constants.ACCOUNT_FILE
    assert PASSWORD not in account_file.read_text(encoding='utf-8')


def test_offline_sign_in_refuses_wrong_passwords_and_unknown_accounts(alice):
    accounts = signed_in_once()
    alice.online = False
    with pytest.raises(api_client.WrongPassword, match='Without internet'):
        accounts.sign_in(EMAIL, 'wrong password')
    with pytest.raises(api_client.Offline, match='first sign-in'):
        accounts.sign_in('bob@example.org', PASSWORD)
    # An account used here before password checks were saved
    account_file = paths.account_dir('alice') / constants.ACCOUNT_FILE
    account = config_store.read(account_file, constants.ACCOUNT_VERSION)
    del account['password_check']
    config_store.save(account_file, account, constants.ACCOUNT_VERSION)
    with pytest.raises(api_client.Offline, match='first sign-in'):
        accounts.sign_in(EMAIL, PASSWORD)
    assert not accounts.signed_in


def test_a_wrong_password_from_the_server_is_final(alice):
    accounts = signed_in_once()
    # Changed on the web: the server's answer wins over the saved check
    alice.accounts[EMAIL]['password'] = 'a new password'
    with pytest.raises(api_client.WrongPassword):
        accounts.sign_in(EMAIL, PASSWORD)
    assert not accounts.signed_in
