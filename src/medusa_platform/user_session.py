import json

from medusa_platform import api_client

# Message returned by medusabci.com /api/login/ when the password is correct
# but the account email has not been confirmed yet
ACCOUNT_NOT_CONFIRMED_MSG = 'Account not confirmed. Check your email.'


class UserSession:

    def __init__(self):
        """The medusabci.com session: the signed-in user's info and the
        session cookie that every request sends (api_client)."""
        # User data
        self.user_info = None
        # Session
        self.session = api_client.ApiClient()

    def to_dict(self):
        """User info and session cookies, to save the session as JSON."""
        return {
            'user_info': self.user_info,
            'cookies': [{'name': cookie.name, 'value': cookie.value,
                         'domain': cookie.domain, 'path': cookie.path}
                        for cookie in self.session.cookies],
        }

    @classmethod
    def from_dict(cls, data):
        """Restores a session saved with to_dict()."""
        user_session = cls()
        user_session.user_info = data['user_info']
        for cookie in data['cookies']:
            user_session.session.cookies.set(
                cookie['name'], cookie['value'], domain=cookie['domain'],
                path=cookie['path'])
        return user_session

    def login(self, email, password):
        """Signs in to medusabci.com, which sets the session cookie.

        Raises api_client.WebError: WrongPassword, AccountNotConfirmed,
        TooManyAttempts, or no usable answer.
        """
        data = json.dumps({'email': email, 'password': password})
        resp = self.session.post('/login/', json=data)
        if resp.status_code == 200:
            self.user_info = json.loads(resp.content)
        elif resp.status_code == 401:
            # The server re-sends the confirmation email in this case
            if _json_field(resp, 'msg') == ACCOUNT_NOT_CONFIRMED_MSG:
                raise api_client.AccountNotConfirmed(
                    "Your account isn't confirmed yet. We've sent you a new "
                    "confirmation email: open its link, then sign in.",
                    api_client.details(resp))
            raise api_client.WrongPassword('Incorrect email or password',
                                           api_client.details(resp))
        elif resp.status_code == 429:
            raise api_client.TooManyAttempts(
                'Too many sign-in attempts. Wait a minute and try again.',
                api_client.details(resp))
        else:
            raise api_client.unexpected(resp)

    def get_license_key(self, license_id):
        """Key of a market download (the bundle's token), which the server
        gives only to the account the download was licensed to."""
        data = json.dumps({'license-id': license_id})
        resp = self.session.get('/get-license-key/', json=data)
        # The server checks the session before the licence's owner
        if resp.status_code == 200:
            return json.loads(resp.content)['license_key']
        elif resp.status_code == 400:
            raise api_client.LicensedToAnotherAccount(
                f"This file was downloaded by another MEDUSA account. Market "
                f"downloads are personal: download the app again signed in "
                f"as {self.user_info['alias']}, and install that file.",
                api_client.details(resp))
        elif resp.status_code == 401:
            if not self.session.cookies:
                # Signed in without internet (accounts_manager)
                message = (
                    "You signed in without internet, so this computer has no "
                    "medusabci.com session yet. Sign in again to install "
                    "apps.")
            else:
                message = (
                    "Your sign-in has expired (a password change or a year "
                    "after signing in ends it). Sign in again to install "
                    "apps.")
            raise api_client.SessionExpired(message, api_client.details(resp))
        elif resp.status_code == 404:
            raise api_client.NotAMarketDownload(
                "This file isn't a MEDUSA market download, or its app has "
                "been removed from the market.", api_client.details(resp))
        else:
            raise api_client.unexpected(resp)

    def get_medusa_latest_version_of_apps(self, app_ids, target):
        data = json.dumps({'app_ids': app_ids, 'target': target})
        resp = self.session.post('/get-medusa-apps-versions/', json=data)
        if resp.status_code == 200:
            return json.loads(resp.content)['versions']
        raise api_client.unexpected(resp)


def _json_field(response, field):
    """A field of a JSON answer, or None (some answers are HTML pages)."""
    try:
        return json.loads(response.content).get(field)
    except (ValueError, AttributeError):
        return None
