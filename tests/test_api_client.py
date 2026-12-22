"""The web client (TODO.md P16):
- never sends a request without TLS verification or without a timeout. The
  password and the session cookie travel in these requests, so a silent
  downgrade would expose them;
- turns every answer of medusabci.com into an error with a clear message.
"""

import pytest
import requests
from requests.adapters import BaseAdapter

from medusa_platform import api_client
from medusa_platform.user_session import UserSession


class FakeServer(BaseAdapter):
    """Stands in for the network: records each request with its options, and
    answers with the status code `answer` and `body`, or raises `answer` if
    it's an exception."""

    def __init__(self, answer=200, body=b'{}'):
        super().__init__()
        self.answer = answer
        self.body = body
        self.sent = []

    def send(self, request, **options):
        self.sent.append((request, options))
        if isinstance(self.answer, Exception):
            raise self.answer
        response = requests.Response()
        response.status_code = self.answer
        response._content = self.body
        response.request = request
        response.url = request.url
        return response

    def close(self):
        pass


def connect(client, answer=200, body=b'{}'):
    server = FakeServer(answer, body)
    client.mount('https://', server)
    return server


def test_certificate_error_is_never_retried():
    user_session = UserSession()
    server = connect(user_session.session,
                     requests.exceptions.SSLError('certificate verify failed'))
    with pytest.raises(api_client.InsecureConnection):
        user_session.login('user@example.org', 'password')
    assert len(server.sent) == 1


def test_every_request_verifies_certificates_with_a_timeout():
    client = api_client.ApiClient()
    server = connect(client)
    client.get('/get-license-key/')
    client.post('https://api.github.com/repos/medusabci/medusa-platform')
    assert server.sent[0][0].url == \
        api_client.BASE_URL + '/get-license-key/'
    for _, options in server.sent:
        # True, or a certificate bundle from REQUESTS_CA_BUNDLE
        assert options['verify']
        assert options['timeout'] == api_client.TIMEOUT
    with pytest.raises(ValueError):
        client.get('/get-license-key/', verify=False)
    with pytest.raises(ValueError):
        client.get('/get-license-key/', timeout=None)
    assert len(server.sent) == 2


# medusabci.com's answers (medusa-web app/api/routes.py): 401 and 500 are
# JSON; 400, 404 and 429 are HTML pages
HTML = b'<!doctype html><html><body><h1>Error</h1></body></html>'
LOGIN, LICENCE, VERSIONS = 'sign-in', 'licence', 'app versions'
ANSWERS = [
    # (request, status, body, error, words of its message)
    (LOGIN, 401, b'{"msg": "Incorrect user or password"}',
     api_client.WrongPassword, 'Incorrect email or password'),
    (LOGIN, 401, b'{"msg": "Account not confirmed. Check your email."}',
     api_client.AccountNotConfirmed, 'confirmation email'),
    (LOGIN, 429, HTML, api_client.TooManyAttempts, 'Wait a minute'),
    (LOGIN, 500, b'{"error": "Internal error", "ref": "a1b2c3"}',
     api_client.ServerUnavailable, 'reference a1b2c3'),
    (LOGIN, 503, HTML, api_client.ServerUnavailable, "isn't available"),
    (LOGIN, 418, HTML, api_client.UnexpectedAnswer, 'HTTP 418'),
    (LICENCE, 400, HTML, api_client.LicensedToAnotherAccount,
     'signed in as alice'),
    (LICENCE, 401, b'{"msg": "Unauthorized"}', api_client.SessionExpired,
     'has expired'),
    (LICENCE, 404, HTML, api_client.NotAMarketDownload,
     "isn't a MEDUSA market download"),
    (VERSIONS, 400, HTML, api_client.UnexpectedAnswer, 'HTTP 400'),
]


def ask(user_session, request):
    if request == LOGIN:
        user_session.login('alice@example.org', 'password')
    elif request == LICENCE:
        user_session.get_license_key('token')
    else:
        user_session.get_medusa_latest_version_of_apps(['my_app'], None)


def signed_in_session(cookie=True):
    user_session = UserSession()
    user_session.user_info = {'id': 7, 'alias': 'alice', 'name': 'Alice',
                              'email': 'alice@example.org'}
    if cookie:
        user_session.session.cookies.set('session', 'signed-token',
                                         domain='www.medusabci.com', path='/')
    return user_session


@pytest.mark.parametrize('request_, status, body, error, words', ANSWERS)
def test_every_answer_gives_a_clear_error(request_, status, body, error,
                                          words):
    user_session = signed_in_session()
    connect(user_session.session, status, body)
    with pytest.raises(error) as raised:
        ask(user_session, request_)
    message = str(raised.value)
    assert words in message
    # Never the server's page
    assert '<' not in message and 'html' not in message.lower()
    # The details say which request got which answer, for the log
    assert f'HTTP {status}' in raised.value.details


def test_an_offline_session_is_told_to_sign_in_again():
    # Signed in without internet: no cookie (accounts_manager)
    user_session = signed_in_session(cookie=False)
    connect(user_session.session, 401, b'{"msg": "Unauthorized"}')
    with pytest.raises(api_client.SessionExpired, match='without internet'):
        user_session.get_license_key('token')
