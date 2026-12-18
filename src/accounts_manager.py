"""MEDUSA accounts on this computer and the signed-in session.

MEDUSA accounts are medusabci.com accounts, not OS users: lab members can
share one Windows user, each with their own settings, apps, recordings and
studies (see paths.py). One account is signed in at a time.

Files, all written through config_store:

- paths.session_file(): the signed-in account (user info and the session
  cookie). It is deleted on sign-out, so switching to another account always
  asks for its password.
- paths.account_dir(<alias>)/account.json: id, alias, name and email of each
  account used on this computer. Accounts are matched by their server id, so
  an alias changed on medusabci.com keeps the account's folders.
"""

import shutil

import config_store
import constants
import paths
from user_session import UserSession

# What account.json keeps from the user info returned by medusabci.com
ACCOUNT_FIELDS = ('id', 'alias', 'name', 'email')


class AccountsManager:

    def __init__(self):
        session = config_store.load(
            paths.session_file(), {'user_info': None, 'cookies': []},
            constants.SESSION_VERSION)
        self.current_session = UserSession.from_dict(session) \
            if session['user_info'] is not None else None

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

    def sign_in(self, user_session):
        """Saves a session that has just logged in (UserSession.login)."""
        user_info = user_session.user_info
        alias = user_info['alias']
        # The same account under another alias, changed on medusabci.com
        old_alias = self.find_alias(user_info['id'])
        if old_alias is not None and old_alias != alias:
            self.rename_account(old_alias, alias)
        config_store.save(
            paths.account_dir(alias) / constants.ACCOUNT_FILE,
            {key: user_info[key] for key in ACCOUNT_FIELDS},
            constants.ACCOUNT_VERSION)
        config_store.save(paths.session_file(), user_session.to_dict(),
                          constants.SESSION_VERSION)
        self.current_session = user_session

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
