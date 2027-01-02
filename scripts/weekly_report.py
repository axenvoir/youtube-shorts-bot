#!/usr/bin/env python3
"""Weekly Turkish report: progress to monetization, results per video and theme, videos waiting for approval."""
from __future__ import annotations

import datetime as dt
import sys
from collections import defaultdict

from common import EPISODES_DIR, QUEUE_FILE, env, read_json
from youtube_auth import service

ANALYTICS_DELAY_DAYS = 3  # YouTube Analytics is complete only after two to three days
MIN_VIEWS_TO_JUDGE = 100  # below this, retention and theme averages are noise
THEME_NAMES = {"space": "Uzay", "animals": "Hayvanlar", "engineering": "Mühendislik", "": "Diğer"}

# Ad revenue needs the subscribers plus ONE of the two view goals (reported values from 1 February 2027).
GOAL_SUBSCRIBERS = 1_000
GOAL_SHORTS_VIEWS_90_DAYS = 20_000_000
GOAL_WATCH_HOURS_365_DAYS = 8_000

NEEDS_NEW_TOKEN = """## Haftalık rapor hazırlanamadı

YouTube izni rapor için yeterli değil veya süresi dolmuş. `README.md` içindeki **YouTube iznini yenileme** adımlarını uygula.
"""


def number(value: float) -> str:
    return f"{round(value):,}".replace(",", ".")


def percent(value: float) -> str:
    return f"%{value:.1f}".replace(".", ",")


def fetch_videos(youtube) -> tuple[dict, list[dict]]:
    """Return channel statistics and every upload, private ones included."""
    channel = youtube.channels().list(part="statistics,contentDetails", mine=True).execute()["items"][0]
    playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, page = [], None
    while True:
        answer = youtube.playlistItems().list(
            part="contentDetails", playlistId=playlist, maxResults=50, pageToken=page
        ).execute()
        ids += [item["contentDetails"]["videoId"] for item in answer["items"]]
        page = answer.get("nextPageToken")
        if not page:
            break
    videos = []
    for i in range(0, len(ids), 50):
        answer = youtube.videos().list(part="snippet,status,statistics", id=",".join(ids[i:i + 50])).execute()
        videos += [
            {
                "id": v["id"],
                "title": v["snippet"]["title"],
                "privacy": v["status"]["privacyStatus"],
                "total_views": int(v.get("statistics", {}).get("viewCount", 0)),
            }
            for v in answer["items"]
        ]
    return channel["statistics"], videos


def query(analytics, start: dt.date, end: dt.date, metrics: str, **options) -> list[dict]:
    answer = analytics.reports().query(
        ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(), metrics=metrics, **options
    ).execute()
    names = [column["name"] for column in answer["columnHeaders"]]
    return [dict(zip(names, row)) for row in answer.get("rows", [])]


def fetch_progress(analytics, end: dt.date) -> tuple[float, float]:
    """Return (engaged Shorts views in 90 days, long-form watch hours in 365 days)."""
    rows = query(
        analytics, end - dt.timedelta(days=364), end, "engagedViews,estimatedMinutesWatched",
        dimensions="day,creatorContentType",
    )
    since = (end - dt.timedelta(days=89)).isoformat()
    shorts = sum(r["engagedViews"] for r in rows if r["creatorContentType"].lower() == "shorts" and r["day"] >= since)
    minutes = sum(r["estimatedMinutesWatched"] for r in rows if r["creatorContentType"].lower() == "videoondemand")
    return shorts, minutes / 60


def fetch_week(analytics, end: dt.date) -> dict[str, dict]:
    rows = query(
        analytics, end - dt.timedelta(days=6), end, "views,averageViewPercentage,subscribersGained",
        dimensions="video", sort="-views", maxResults=200,
    )
    return {row["video"]: row for row in rows}


def themes_by_video() -> dict[str, str]:
    themes = {}
    for item in read_json(QUEUE_FILE)["queue"]:
        if url := item.get("youtube_url"):
            themes[url.rsplit("=", 1)[-1]] = read_json(EPISODES_DIR / f"{item['slug']}.json")["theme"]
    return themes


def build_report(
    statistics: dict, videos: list[dict], week: dict[str, dict], progress: tuple[float, float] | None,
    themes: dict[str, str], end: dt.date,
) -> str:
    def cell(title: str) -> str:
        return title.replace("|", "/")

    out = [f"# Haftalık rapor: {end - dt.timedelta(days=6):%d.%m.%Y} – {end:%d.%m.%Y}", "", "## Reklam geliri hedefi", ""]
    subscribers = int(statistics.get("subscriberCount", 0))
    goals = [("Abone (zorunlu)", subscribers, GOAL_SUBSCRIBERS)]
    if progress:
        goals += [
            ("Shorts izlenmesi, 90 gün", progress[0], GOAL_SHORTS_VIEWS_90_DAYS),
            ("*veya* uzun video saati, 365 gün", progress[1], GOAL_WATCH_HOURS_365_DAYS),
        ]
    out += ["| Hedef | Şu an | Gereken | Tamamlanan |", "|---|---|---|---|"]
    out += [f"| {name} | {number(now)} | {number(goal)} | {percent(100 * now / goal)} |" for name, now, goal in goals]
    if not progress:
        out += ["", "İzlenme hedeflerinin verisi bu hafta alınamadı."]

    rows = sorted(
        ((v, week[v["id"]]) for v in videos if v["id"] in week), key=lambda pair: pair[1]["views"], reverse=True
    )
    out += ["", "## Bu hafta", ""]
    if rows:
        views = sum(r["views"] for _, r in rows)
        gained = sum(r["subscribersGained"] for _, r in rows)
        out += [
            f"**{number(views)}** izlenme, **{number(gained)}** yeni abone.", "",
            "| Video | İzlenme | İzlenen kısım | Yeni abone | Toplam izlenme |", "|---|---|---|---|---|",
        ]
        out += [
            f"| [{cell(v['title'])}](https://www.youtube.com/watch?v={v['id']}) | {number(r['views'])} "
            f"| {percent(r['averageViewPercentage'])} | {number(r['subscribersGained'])} | {number(v['total_views'])} |"
            for v, r in rows[:20]
        ]
    else:
        out += ["Bu hafta izlenme verisi yok."]

    groups: dict[str, list[dict]] = defaultdict(list)
    for video, row in rows:
        if row["views"] >= MIN_VIEWS_TO_JUDGE:
            groups[themes.get(video["id"], "")].append(row)
    if len(groups) > 1:
        out += ["", "## Konulara göre", "", "| Konu | Video | Video başına izlenme | İzlenen kısım |", "|---|---|---|---|"]
        for theme, items in sorted(groups.items(), key=lambda g: -sum(r["views"] for r in g[1]) / len(g[1])):
            out.append(
                f"| {THEME_NAMES[theme]} | {len(items)} | {number(sum(r['views'] for r in items) / len(items))} "
                f"| {percent(sum(r['averageViewPercentage'] for r in items) / len(items))} |"
            )
        out += ["", f"En az {MIN_VIEWS_TO_JUDGE} izlenmeli videolar sayılır. Grup başına 5 videodan azsa sonuç çıkarma."]

    if waiting := [v for v in videos if v["privacy"] == "private"]:
        out += ["", f"## Onayını bekleyen {len(waiting)} gizli video", ""]
        out += [f"- [{v['title']}](https://studio.youtube.com/video/{v['id']}/edit)" for v in waiting]
    return "\n".join(out) + "\n"


def publish(text: str) -> None:
    print(text, flush=True)
    if summary := env("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as file:
            file.write(text)


def main() -> int:
    from google.auth.exceptions import RefreshError
    from googleapiclient.errors import HttpError

    end = dt.date.today() - dt.timedelta(days=ANALYTICS_DELAY_DAYS)
    try:
        statistics, videos = fetch_videos(service("youtube", "v3"))
        analytics = service("youtubeAnalytics", "v2")
        week = fetch_week(analytics, end)
    except (RefreshError, HttpError) as exc:
        print(exc, file=sys.stderr)
        if isinstance(exc, HttpError) and exc.status_code not in (401, 403):
            raise
        publish(NEEDS_NEW_TOKEN + f"\nYouTube'un yanıtı: `{' '.join(str(exc).split())[:300]}`\n")
        return 1
    try:
        progress = fetch_progress(analytics, end)
    except HttpError as exc:  # the rest of the report is still useful
        print(f"[report] Progress unavailable: {exc}", file=sys.stderr)
        progress = None
    publish(build_report(statistics, videos, week, progress, themes_by_video(), end))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
