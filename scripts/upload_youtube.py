"""Upload a Short via the YouTube Data API v3, always as private: a person publishes it in YouTube Studio."""
from __future__ import annotations

from pathlib import Path

from youtube_auth import service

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


def upload(video: Path, episode: dict) -> str:
    """Upload as private and return the video id."""
    from googleapiclient.http import MediaFileUpload

    request = service("youtube", "v3").videos().insert(
        part="snippet,status",
        body={
            "snippet": build_snippet(episode),
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
        },
        media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
    )
    response = None
    while response is None:
        _, response = request.next_chunk(num_retries=5)
    print(f"[upload] {response['id']} ({response['status']['privacyStatus']})", flush=True)
    return response["id"]
