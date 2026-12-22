import json

import api_client
import exceptions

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
        """Login request to MEDUSA

        Parameters
        ----------
        email: str
            User email
        password: str
            User password
        """
        data = json.dumps({'email': email, 'password': password})
        resp = self.session.post('/login/', json=data)
        # Response handling
        if resp.status_code == 200:
            self.user_info = json.loads(resp.content)
        elif resp.status_code == 401:
            # Forward the server message only for unconfirmed accounts, so
            # the user knows they have to confirm their email. Any other 401
            # keeps the generic message
            try:
                msg = json.loads(resp.content).get('msg')
            except (ValueError, AttributeError):
                msg = None
            if msg == ACCOUNT_NOT_CONFIRMED_MSG:
                raise exceptions.AuthenticationError(msg)
            raise exceptions.AuthenticationError()
        else:
            raise Exception("\n\n" + resp.text)

    def get_license_key(self, license_id):
        data = json.dumps({'license-id': license_id})
        resp = self.session.get('/get-license-key/', json=data)
        # Response handling
        if resp.status_code == 200:
            return json.loads(resp.content)['license_key']
        elif resp.status_code in {400}:
            raise exceptions.AuthenticationError(
                "Access denied. You do not have permission to install this "
                "app because the license was issued for another user. Please "
                "download it from the official website using your account.")
        elif resp.status_code in {401}:
            raise exceptions.AuthenticationError(
                "Access denied. You do not have permission to install this "
                "app. Please download it from the official website using your "
                "account.")
        elif resp.status_code == 404:
            raise exceptions.NotFoundError(
                "This download is not licensed by MEDUSA. Please obtain "
                "the app from the official website.")
        else:
            raise Exception(f"Unexpected error from server "
                            f"({resp.status_code}): {resp.text}")

    def get_medusa_latest_version_of_apps(self, app_ids, target):
        data = json.dumps({'app_ids': app_ids, 'target': target})
        resp = self.session.post('/get-medusa-apps-versions/', json=data)
        # Response handling
        if resp.status_code == 200:
            return json.loads(resp.content)['versions']
        else:
            raise Exception("\n\n" + resp.text)
