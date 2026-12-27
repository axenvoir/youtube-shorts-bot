#!/usr/bin/env python3
"""Upload a vertical video (YouTube Short) via YouTube Data API v3.

Reads OAuth credentials from environment variables:
  - YOUTUBE_CLIENT_ID
  - YOUTUBE_CLIENT_SECRET
  - YOUTUBE_REFRESH_TOKEN

Example:
  python3 scripts/upload_youtube.py \
    --video renders/hold-breath-3-min.mp4 \
    --metadata renders/hold-breath-3-min.txt \
    --privacy public
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def parse_metadata_file(path: Path) -> tuple[str, str, list[str]]:
    """Parse Title, Description, and Hashtags from our packaging .txt format."""
    text = path.read_text(encoding="utf-8")

    title_match = re.search(r"Title:\s*\n(.+?)(?:\n\n|\Z)", text, re.S)
    desc_match = re.search(r"Description:\s*\n(.+?)(?:\n\n(?:Sources:|Hashtags:|---)|\Z)", text, re.S)
    tags_match = re.search(r"Hashtags:\s*\n(.+?)(?:\n\n|\n---|\Z)", text, re.S)

    title = title_match.group(1).strip() if title_match else path.stem
    description = desc_match.group(1).strip() if desc_match else ""
    hashtags_raw = tags_match.group(1).strip() if tags_match else "#shorts"

    tags = [t.lstrip("#").strip() for t in hashtags_raw.split() if t.startswith("#")]
    if not tags:
        tags = ["shorts", "science", "humanbody"]

    # Ensure #shorts is present in description for Shorts classification
    if "#shorts" not in description.lower():
        description = f"{description}\n\n{' '.join('#' + t for t in tags)}".strip()
    elif hashtags_raw not in description:
        description = f"{description}\n\n{hashtags_raw}".strip()

    return title[:100], description[:5000], tags[:15]


def get_youtube_service():
    client_id = (os.environ.get("YOUTUBE_CLIENT_ID") or "").strip()
    client_secret = (os.environ.get("YOUTUBE_CLIENT_SECRET") or "").strip()
    refresh_token = (os.environ.get("YOUTUBE_REFRESH_TOKEN") or "").strip()

    missing = [
        name
        for name, val in [
            ("YOUTUBE_CLIENT_ID", client_id),
            ("YOUTUBE_CLIENT_SECRET", client_secret),
            ("YOUTUBE_REFRESH_TOKEN", refresh_token),
        ]
        if not val
    ]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=TOKEN_URI,
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload_video(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    privacy: str = "public",
    category_id: str = "27",
) -> str:
    if not video_path.is_file():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    youtube = get_youtube_service()
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id,
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
            "license": "youtube",
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        chunksize=4 * 1024 * 1024,
        resumable=True,
    )
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Uploading... {int(status.progress() * 100)}%", flush=True)

    video_id = response["id"]
    url = f"https://www.youtube.com/watch?v={video_id}"
    print(f"UPLOAD_OK id={video_id} url={url} privacy={privacy}", flush=True)
    return video_id


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload a YouTube Short via Data API v3.")
    parser.add_argument("--video", required=True, type=Path, help="Path to the .mp4 video file")
    parser.add_argument("--metadata", type=Path, help="Path to packaging .txt file")
    parser.add_argument("--title", help="Override video title")
    parser.add_argument("--description", help="Override video description")
    parser.add_argument("--tags", help="Comma-separated tags (without #)")
    parser.add_argument(
        "--privacy",
        choices=["public", "unlisted", "private"],
        default="public",
        help="YouTube privacy status (default: public)",
    )
    parser.add_argument(
        "--category",
        default="27",
        help="YouTube category ID (default: 27 Education)",
    )
    args = parser.parse_args()

    title, description, tags = ("", "", ["shorts"])
    if args.metadata:
        title, description, tags = parse_metadata_file(args.metadata)
    if args.title:
        title = args.title.strip()[:100]
    if args.description:
        description = args.description.strip()[:5000]
    if args.tags:
        tags = [t.strip().lstrip("#") for t in args.tags.split(",") if t.strip()]

    if not title:
        raise ValueError("Title is required (pass --metadata or --title).")

    try:
        upload_video(
            video_path=args.video,
            title=title,
            description=description,
            tags=tags,
            privacy=args.privacy,
            category_id=args.category,
        )
    except HttpError as exc:
        print(f"YouTube API error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
