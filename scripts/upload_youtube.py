"""Upload a Short via the YouTube Data API v3."""
from __future__ import annotations

from pathlib import Path

from common import env

TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CATEGORY_EDUCATION = "27"


def build_snippet(episode: dict) -> dict:
    hashtags = [t for t in episode["hashtags"] if t.startswith("#")][:5]
    if "#shorts" not in (t.lower() for t in hashtags):
        hashtags = ["#shorts", *hashtags[:4]]
    description = "\n\n".join([
        episode["description"],
        "Kaynaklar:\n" + "\n".join(f"- {s}" for s in episode["sources"]),
        " ".join(hashtags),
    ])
    return {
        "title": episode["title"][:100],
        "description": description[:4900],
        "tags": [t.lstrip("#") for t in hashtags],
        "categoryId": CATEGORY_EDUCATION,
        "defaultLanguage": "tr",
        "defaultAudioLanguage": "tr",
    }


def _service():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    names = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    if missing := [n for n in names if not env(n)]:
        raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")
    client_id, client_secret, refresh_token = map(env, names)
    credentials = Credentials(
        token=None, refresh_token=refresh_token, token_uri=TOKEN_URI,
        client_id=client_id, client_secret=client_secret, scopes=SCOPES,
    )
    return build("youtube", "v3", credentials=credentials, cache_discovery=False)


def upload(video: Path, episode: dict, privacy: str) -> str:
    """Upload and return the watch URL."""
    from googleapiclient.http import MediaFileUpload

    request = _service().videos().insert(
        part="snippet,status",
        body={
            "snippet": build_snippet(episode),
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
        },
        media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
    )
    response = None
    while response is None:
        _, response = request.next_chunk(num_retries=5)
    url = f"https://www.youtube.com/watch?v={response['id']}"
    print(f"[upload] {url} ({response['status']['privacyStatus']})", flush=True)
    return url
