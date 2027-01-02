#!/usr/bin/env python3
"""One-time helper to obtain a YouTube OAuth2 refresh token locally.

Usage:
  1. In Google Cloud Console, enable "YouTube Data API v3" and "YouTube Analytics API".
  2. Create OAuth 2.0 Client ID (Desktop app) and download client_secret.json.
  3. Run: python3 scripts/get_youtube_token.py client_secret.json
  4. Save the printed values as GitHub Actions Secrets:
       - YOUTUBE_CLIENT_ID
       - YOUTUBE_CLIENT_SECRET
       - YOUTUBE_REFRESH_TOKEN
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

from youtube_auth import SCOPES


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/get_youtube_token.py <client_secret.json>", file=sys.stderr)
        return 1

    secret_file = Path(sys.argv[1])
    if not secret_file.is_file():
        print(f"File not found: {secret_file}", file=sys.stderr)
        return 1

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    raw = json.loads(secret_file.read_text(encoding="utf-8"))
    info = raw.get("installed") or raw.get("web") or {}

    print("\n=== Save these as GitHub Repository Secrets ===")
    print(f"YOUTUBE_CLIENT_ID={info.get('client_id', '')}")
    print(f"YOUTUBE_CLIENT_SECRET={info.get('client_secret', '')}")
    print(f"YOUTUBE_REFRESH_TOKEN={creds.refresh_token}")
    print("===============================================\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
