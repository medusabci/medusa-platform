"""The only HTTP client in Platform: the medusabci.com API, the GitHub
releases API and web pages (TODO.md P16).

- TLS certificates are always verified. main.py makes Python use the Windows
  certificate store (truststore), so proxies with their own certificate
  authority, common in hospitals and universities, validate.
- Every request has a timeout, so a dead network can't freeze the window.
- Transport failures and server errors (5xx) raise WebError subclasses. Their
  str() is a message for the user; `details` is for the log.

TODO P10: moves to accounts/api_client.py.
"""

from urllib.parse import urlsplit

import requests

BASE_URL = 'https://www.medusabci.com/api'

# Seconds: to connect, and for each read of the answer
TIMEOUT = (5, 20)


class WebError(Exception):
    """A request that got no usable answer."""

    def __init__(self, message, details=''):
        super().__init__(message)
        self.message = message
        self.details = details


class Offline(WebError):
    """No connection: the name lookup or the connection failed."""


class TimedOut(WebError):
    """The server didn't answer within TIMEOUT."""


class InsecureConnection(WebError):
    """The server's certificate couldn't be verified. Never retried without
    verification: the request may carry the password or the session."""


class ServerUnavailable(WebError):
    """The server answered with an error of its own (5xx)."""


def _site(url):
    host = urlsplit(url).hostname or url
    return host.removeprefix('www.')


class ApiClient(requests.Session):
    """A requests.Session that applies the rules above. Paths starting with
    '/' are relative to BASE_URL."""

    def request(self, method, url, *, timeout=TIMEOUT, **kwargs):
        if 'verify' in kwargs:
            raise ValueError('TLS verification cannot be changed')
        if timeout is None:
            raise ValueError('Every request needs a timeout')
        if url.startswith('/'):
            url = BASE_URL + url
        site = _site(url)
        details = f'{method} {url}'
        try:
            response = super().request(method, url, timeout=timeout,
                                       verify=True, **kwargs)
        # SSLError and ConnectTimeout are also ConnectionErrors: order matters
        except requests.exceptions.SSLError as e:
            raise InsecureConnection(
                f"Couldn't make a secure connection to {site}. A proxy or a "
                f"Wi-Fi sign-in page may be intercepting it: open a web page "
                f"to sign in to the network, or ask your IT department.",
                f'{details}: {e}') from e
        except requests.exceptions.Timeout as e:
            raise TimedOut(
                f"{site} didn't answer. Try again in a few minutes.",
                f'{details}: {e}') from e
        except requests.exceptions.ConnectionError as e:
            raise Offline(
                f"Can't connect to {site}. Check your internet connection.",
                f'{details}: {e}') from e
        if response.status_code >= 500:
            details = f'{details}: HTTP {response.status_code}'
            ref = _server_reference(response)
            if ref is not None:
                raise ServerUnavailable(
                    f'{site} had an internal error. Try again later. If it '
                    f'keeps happening, tell us reference {ref}.',
                    f'{details}, reference {ref}')
            raise ServerUnavailable(
                f"{site} isn't available right now. Try again later.",
                details)
        return response


def _server_reference(response):
    """The reference medusabci.com gives for its internal errors, if any."""
    try:
        ref = response.json().get('ref')
    except (ValueError, AttributeError):
        return None
    return str(ref) if ref else None


def get(url, **kwargs):
    """A request that needs no medusabci.com session (GitHub, web pages)."""
    return ApiClient().get(url, **kwargs)
