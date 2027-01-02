"""YouTube sign-in shared by the uploader, the weekly report and the token helper."""
from __future__ import annotations

from common import env

# What get_youtube_token.py asks for. Tokens made before the weekly report only hold the first one.
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def service(name: str, version: str):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    names = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    if missing := [n for n in names if not env(n)]:
        raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")
    client_id, client_secret, refresh_token = map(env, names)
    # No scopes here: the refreshed token then keeps whatever the user granted, old or new.
    credentials = Credentials(
        token=None, refresh_token=refresh_token, token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id, client_secret=client_secret,
    )
    return build(name, version, credentials=credentials, cache_discovery=False)
