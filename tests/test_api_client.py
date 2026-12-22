"""The web client never sends a request without TLS verification or without a
timeout (TODO.md P16). The password and the session cookie travel in these
requests, so a silent downgrade would expose them."""

import pytest
import requests
from requests.adapters import BaseAdapter

import api_client
from user_session import UserSession


class FakeServer(BaseAdapter):
    """Stands in for the network: records each request with its options, and
    answers with the status code `answer`, or raises it if it's an
    exception."""

    def __init__(self, answer=200):
        super().__init__()
        self.answer = answer
        self.sent = []

    def send(self, request, **options):
        self.sent.append((request, options))
        if isinstance(self.answer, Exception):
            raise self.answer
        response = requests.Response()
        response.status_code = self.answer
        response._content = b'{}'
        response.request = request
        response.url = request.url
        return response

    def close(self):
        pass


def connect(client, answer=200):
    server = FakeServer(answer)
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
