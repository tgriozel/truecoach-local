"""
TrueCoach authentication.

Performs an OAuth2 password grant against the TrueCoach API and returns a
requests.Session pre-configured with the Bearer token and required headers.
"""

from __future__ import annotations

from typing import Tuple

import requests

from config import API_BASE, TRUECOACH_EMAIL, TRUECOACH_PASSWORD

TOKEN_PATH = "/oauth/token"


def login() -> Tuple[requests.Session, int]:
    """Authenticate and return (session, user_id).

    The session has Authorization, Role, and X-Requested-With headers set —
    all three are required for workout endpoints to respond with JSON rather
    than 404.
    """
    session = requests.Session()
    resp = session.post(
        f"{API_BASE}{TOKEN_PATH}",
        data={
            "grant_type": "password",
            "username": TRUECOACH_EMAIL,
            "password": TRUECOACH_PASSWORD,
        },
    )
    resp.raise_for_status()
    body = resp.json()
    token = body["access_token"]
    user_id = int(body["user_id"])
    session.headers.update({
        "Authorization": f"Bearer {token}",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Role": "Client",
        "X-Requested-With": "XMLHttpRequest",
    })
    return session, user_id
