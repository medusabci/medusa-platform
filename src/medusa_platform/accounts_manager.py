"""MEDUSA accounts on this computer and the signed-in session.

MEDUSA accounts are medusabci.com accounts, not OS users: lab members can
share one Windows user, each with their own settings, apps, recordings and
studies (see paths.py). One account is signed in at a time.

Files, all written through config_store:

- paths.session_file(): the signed-in account (user info and the session
  cookie). It is deleted on sign-out, so switching to another account always
  asks for its password.
- paths.account_dir(<alias>)/account.json: id, alias, name and email of each
  account used on this computer, and a check of the password it last signed
  in with online. Accounts are matched by their server id, so an alias
  changed on medusabci.com keeps the account's folders.

Signing in tries medusabci.com first. When it gives no answer (no internet,
which is the normal state in many hospitals), accounts already used on this
computer sign in with that password check (TODO.md P16, principle 7).
"""

import base64
import hashlib
import hmac
import os
import shutil

from medusa_platform import api_client
from medusa_platform import config_store
from medusa_platform import constants
from medusa_platform import paths
from medusa_platform.user_session import UserSession

# What account.json keeps from the user info returned by medusabci.com
ACCOUNT_FIELDS = ('id', 'alias', 'name', 'email')

# Failures with no answer from the server: only then is the password checked
# on this computer. An answer (wrong password, unconfirmed account) is final
NO_ANSWER = (api_client.Offline, api_client.TimedOut,
             api_client.InsecureConnection, api_client.ServerUnavailable)

# About 0.1 s per sign-in, and per guess for anyone who copies account.json
SCRYPT_COST = {'n': 2 ** 15, 'r': 8, 'p': 1}

OFFLINE_WRONG_PASSWORD = (
    'Incorrect email or password. Without internet, use the password you '
    'last signed in with on this computer.')
FIRST_SIGN_IN = 'The first sign-in on a computer needs internet.'


def password_check(password, salt=None, n=SCRYPT_COST['n'],
                   r=SCRYPT_COST['r'], p=SCRYPT_COST['p']):
    """A check of the password, saved to verify it offline: a scrypt hash
    with a random salt. The password itself is never saved."""
    salt = os.urandom(16) if salt is None else salt
    digest = hashlib.scrypt(password.encode('utf-8'), salt=salt, n=n, r=r,
                            p=p, maxmem=256 * n * r, dklen=32)
    return {'scrypt': {'n': n, 'r': r, 'p': p},
            'salt': base64.b64encode(salt).decode('ascii'),
            'hash': base64.b64encode(digest).decode('ascii')}


def password_matches(password, check):
    salt = base64.b64decode(check['salt'])
    expected = password_check(password, salt, **check['scrypt'])
    return hmac.compare_digest(expected['hash'], check['hash'])


class AccountsManager:

    def __init__(self):
        session = config_store.load(
            paths.session_file(), {'user_info': None, 'cookies': []},
            constants.SESSION_VERSION)
        self.current_session = UserSession.from_dict(session) \
            if session['user_info'] is not None else None
        # True after sign_in() signed in without internet
        self.signed_in_offline = False

    @property
    def signed_in(self):
        return self.current_session is not None

    @property
    def account(self):
        """Alias of the signed-in account."""
        return self.current_session.user_info['alias']

    def config_file(self, name):
        """Path of a config file of the signed-in account."""
        return paths.account_dir(self.account) / name

    def sign_in(self, email, password):
        """Signs in to medusabci.com, or, when it gives no answer, with the
        password the account last signed in with on this computer.

        Without internet, the session has no server cookie, which only an
        online sign-in gets: a market install then asks to sign in again.

        Returns
        -------
        offline: bool
            True if it signed in without internet.

        Raises
        ------
        api_client.WebError
            The server's refusal (wrong password, account not confirmed, too
            many attempts), a wrong password offline, or no answer for an
            account never signed in on this computer.
        """
        user_session = UserSession()
        try:
            user_session.login(email, password)
        except NO_ANSWER as e:
            user_session.user_info = self.check_offline(email, password, e)
            offline = True
        else:
            self.save_account(user_session.user_info, password)
            offline = False
        config_store.save(paths.session_file(), user_session.to_dict(),
                          constants.SESSION_VERSION)
        self.current_session = user_session
        self.signed_in_offline = offline
        return offline

    def save_account(self, user_info, password):
        """Saves account.json after an online sign-in."""
        alias = user_info['alias']
        # The same account under another alias, changed on medusabci.com
        old_alias = self.find_alias(user_info['id'])
        if old_alias is not None and old_alias != alias:
            self.rename_account(old_alias, alias)
        account = {key: user_info[key] for key in ACCOUNT_FIELDS}
        account['password_check'] = password_check(password)
        config_store.save(paths.account_dir(alias) / constants.ACCOUNT_FILE,
                          account, constants.ACCOUNT_VERSION)

    @staticmethod
    def check_offline(email, password, no_answer):
        """User info of the account used on this computer with this email,
        if the password matches its check. no_answer is the error that
        stopped the online sign-in."""
        for account_file in paths.accounts_dir().glob(
                '*/' + constants.ACCOUNT_FILE):
            try:
                account = config_store.read(account_file,
                                            constants.ACCOUNT_VERSION)
            except ValueError:
                continue
            if account.get('email', '').casefold() != \
                    email.strip().casefold():
                continue
            check = account.get('password_check')
            if check is None:
                # Used here before checks were saved: as if never signed in
                break
            if not password_matches(password, check):
                raise api_client.WrongPassword(OFFLINE_WRONG_PASSWORD)
            return {key: account[key] for key in ACCOUNT_FIELDS}
        raise type(no_answer)(f'{no_answer} {FIRST_SIGN_IN}',
                              no_answer.details) from no_answer

    def sign_out(self):
        paths.session_file().unlink(missing_ok=True)
        self.current_session = None

    def remove_account(self):
        """Signs out and removes the account's internal state from this
        computer: its settings and installed apps. Its user data (apps in
        development, recordings, studies) is never removed."""
        account_dir = paths.account_dir(self.account)
        self.sign_out()
        if account_dir.exists():
            shutil.rmtree(account_dir)

    @staticmethod
    def find_alias(account_id):
        """Alias of the account folder whose account.json has this server
        id, or None."""
        for account_file in paths.accounts_dir().glob(
                '*/' + constants.ACCOUNT_FILE):
            try:
                info = config_store.read(account_file,
                                         constants.ACCOUNT_VERSION)
            except ValueError:
                continue
            if info.get('id') == account_id:
                return account_file.parent.name
        return None

    @staticmethod
    def rename_account(old_alias, new_alias):
        """Renames every folder of an account whose alias changed."""
        # TODO P2: remove paths.legacy_account_dir with the old apps folder
        folders = [(get_dir(old_alias), get_dir(new_alias))
                   for get_dir in (paths.account_dir, paths.data_dir,
                                   paths.legacy_account_dir)]
        # Check first, so a clash never leaves the account half renamed
        for old_dir, new_dir in folders:
            if old_dir.exists() and new_dir.exists():
                raise FileExistsError(
                    'The alias of this account changed from "%s" to "%s", '
                    'but %s already exists. Rename or move it and sign in '
                    'again.' % (old_alias, new_alias, new_dir))
        for old_dir, new_dir in folders:
            if old_dir.exists():
                old_dir.rename(new_dir)
