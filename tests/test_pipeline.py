import datetime as dt
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import generate_episode
import render_video
import run_daily
import upload_youtube
import weekly_report
import words
from common import EPISODES_DIR, QUEUE_FILE, normalize, read_json, write_json


class EpisodeFiles(unittest.TestCase):
    def test_every_queued_episode_is_valid(self):
        for item in read_json(QUEUE_FILE)["queue"]:
            if item["status"] == "queued":
                with self.subTest(item["slug"]):
                    self.assertEqual(generate_episode.validate(read_json(EPISODES_DIR / f"{item['slug']}.json")), [])

    def test_queue_matches_episode_files(self):
        queue = read_json(QUEUE_FILE)["queue"]
        slugs = [item["slug"] for item in queue]
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertEqual(set(slugs), {path.stem for path in EPISODES_DIR.glob("*.json")})
        for item in queue:
            self.assertEqual(item["title"], read_json(EPISODES_DIR / f"{item['slug']}.json")["title"])


class Timing(unittest.TestCase):
    def test_normalize_handles_turkish_i(self):
        self.assertEqual(normalize("İNTERNETİN"), normalize("internetin"))
        self.assertEqual(normalize("IŞIK,"), normalize("ışık"))

    def test_align_fills_words_whisper_missed(self):
        times = words.align(["Bir", "kara", "deliğe", "düşsen"], [("bir", 0.2, 0.4), ("düşsen", 1.4, 1.8)], 0, 2)
        self.assertEqual((times[0], times[3]), ((0.2, 0.4), (1.4, 1.8)))
        self.assertTrue(0.4 <= times[1][0] < times[1][1] <= times[2][0] < times[2][1] <= 1.4)

    def test_align_without_whisper_covers_the_audio(self):
        times = words.align(["bir", "iki", "üç"], [], 0.2, 3.2)
        self.assertEqual(times[0][0], 0.2)
        self.assertLessEqual(times[-1][1], 3.2)

    def test_subtitles_never_cross_a_sentence(self):
        timed = [{"text": t, "line": n, "start": i, "end": i + 1} for i, (t, n) in enumerate([("a", 0), ("b", 0), ("c", 1)])]
        groups = render_video.build_subtitles(timed)
        self.assertEqual([[w["text"] for w in g["words"]] for g in groups], [["a", "b"], ["c"]])

    def test_beats_are_contiguous(self):
        beats = render_video.build_beats([{"text": "a", "start": 0.2}, {"text": "b", "start": 2}, {"text": "c", "start": 2.1}], 120)
        self.assertEqual([(b["start"], b["end"]) for b in beats], [(0, 60), (60, 75), (75, 120)])


class Approval(unittest.TestCase):
    def test_upload_is_private_even_when_public_is_requested(self):
        service, media = mock.MagicMock(), mock.MagicMock()
        insert = service.videos.return_value.insert
        insert.return_value.next_chunk.return_value = (None, {"id": "abc", "status": {"privacyStatus": "private"}})
        episode = read_json(next(EPISODES_DIR.glob("*.json")))
        with mock.patch.object(upload_youtube, "service", return_value=service), \
                mock.patch("googleapiclient.http.MediaFileUpload", media), \
                mock.patch.dict(os.environ, {"YOUTUBE_PRIVACY": "public"}):
            self.assertEqual(upload_youtube.upload(Path("x.mp4"), episode), "abc")
        self.assertEqual(insert.call_args.kwargs["body"]["status"]["privacyStatus"], "private")

    def test_run_records_the_upload_and_writes_the_checklist(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue, log, summary = (Path(tmp) / n for n in ("queue.json", "log.md", "summary.md"))
            write_json(queue, {"queue": [{"slug": "s", "topic": "Konu", "title": "Başlık", "status": "queued"}]})
            log.write_text("", encoding="utf-8")
            episode = {"title": "Başlık", "lines": ["Bir cümle."], "sources": ["NASA"]}
            with mock.patch.multiple(run_daily, QUEUE_FILE=queue, LOG_FILE=log, refill_queue=mock.Mock(),
                                     produce=mock.Mock(return_value=(Path("x.mp4"), episode, ["Sahne 8: yazı kesik"]))), \
                    mock.patch.object(upload_youtube, "upload", return_value="abc"), \
                    mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary), "SKIP_UPLOAD": "false"}):
                self.assertEqual(run_daily.main(), 0)
                self.assertEqual(run_daily.uploaded_topics(), {"konu"})
            self.assertEqual(read_json(queue)["queue"][0]["status"], "uploaded")
            note = summary.read_text(encoding="utf-8")
            self.assertIn("studio.youtube.com/video/abc/edit", note)
            self.assertIn("- [ ] ⚠️ Sahne 8: yazı kesik", note)

    def render(self, reviews):
        """Run render_scene with a fake model, renderer and reviewer."""
        def run_node(args):
            if args[0] == "remotion":
                Path(args[4]).touch()
            return mock.Mock(returncode=0)

        episode = {"title": "T", "visual_hint": "V", "theme": "space"}
        lines = [{"text": "a", "start": 0, "end": 1}]
        words_ = [{"text": "a", "line": 0, "start": 0, "end": 1}]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.multiple(
            render_video, gemini_text=mock.Mock(return_value="export const EpisodeScene"), _run_node=run_node,
            SCENE_FILE=Path(tmp) / "s.tsx", find_empty_beats=mock.Mock(return_value=[]), contact_sheet=mock.Mock(),
            review=mock.Mock(side_effect=reviews),
        ):
            video, remarks = render_video.render_scene(episode, words_, lines, 2, Path(tmp))
        return video.name, remarks

    def test_remarks_belong_to_the_chosen_take(self):
        self.assertEqual(self.render([["a"], ["b", "c"], ["d", "e"]]), ("take1.mp4", ["a"]))
        self.assertEqual(self.render([["a"], []]), ("take2.mp4", []))

    def test_failed_review_is_reported(self):
        name, remarks = self.render([None])
        self.assertEqual(name, "take1.mp4")
        self.assertIn("yapılamadı", remarks[0])


class WeeklyReport(unittest.TestCase):
    END = dt.date(2027, 1, 10)

    def test_progress_counts_only_the_right_views(self):
        analytics = mock.MagicMock()
        analytics.reports.return_value.query.return_value.execute.return_value = {
            "columnHeaders": [{"name": n} for n in ("day", "creatorContentType", "engagedViews", "estimatedMinutesWatched")],
            "rows": [
                ["2027-01-09", "shorts", 500, 100],
                ["2026-10-13", "shorts", 40, 10],
                ["2026-10-12", "shorts", 900, 10],  # one day too old
                ["2026-05-01", "videoOnDemand", 30, 120],
            ],
        }
        self.assertEqual(weekly_report.fetch_progress(analytics, self.END), (540, 2.0))

    def test_report_lists_results_and_waiting_videos(self):
        videos = [
            {"id": "a", "title": "Uzay | Bir", "privacy": "public", "total_views": 12345},
            {"id": "b", "title": "Arı", "privacy": "public", "total_views": 200},
            {"id": "c", "title": "Gizli", "privacy": "private", "total_views": 0},
        ]
        week = {
            "a": {"views": 1500, "averageViewPercentage": 71.25, "subscribersGained": 4},
            "b": {"views": 150, "averageViewPercentage": 40, "subscribersGained": 0},
        }
        report = weekly_report.build_report(
            {"subscriberCount": "50"}, videos, week, (540, 2), {"a": "space", "b": "animals"}, self.END
        )
        self.assertIn("| Abone (zorunlu) | 50 | 1.000 | %5,0 |", report)
        self.assertIn("| [Uzay / Bir](https://www.youtube.com/watch?v=a) | 1.500 | %71,2 | 4 | 12.345 |", report)
        self.assertLess(report.index("| Uzay | 1 |"), report.index("| Hayvanlar | 1 |"))
        self.assertIn("studio.youtube.com/video/c/edit", report)

    def test_empty_channel(self):
        report = weekly_report.build_report({}, [], {}, None, {}, self.END)
        self.assertIn("Bu hafta izlenme verisi yok.", report)

    def test_every_theme_has_a_name(self):
        self.assertEqual(set(weekly_report.THEME_NAMES) - {""}, set(generate_episode.THEMES))
        self.assertEqual(len(weekly_report.themes_by_video()) >= 1, True)


class Guards(unittest.TestCase):
    def test_generated_code_is_restricted(self):
        good = 'import React from "react";\nexport const EpisodeScene: React.FC = () => null;'
        self.assertEqual(render_video.check_source(good), [])
        for bad in ('import fs from "fs";', "fetch('https://x')", "const x = Math.random();", "process.env.A"):
            self.assertTrue(render_video.check_source(good + bad), bad)

    def test_every_drawing_is_in_the_prompt(self):
        source = render_video.ART_FILE.read_text(encoding="utf-8")
        names = set(re.findall(r"export const ([A-Z]\w+): React", source)) - {"Solid"}
        listed = set(re.findall(r"^- `<(\w+)>`", render_video.art_library(), re.M))
        self.assertEqual(listed, names)
        self.assertGreater(len(names), 40)

    def test_text_stays_in_its_slots(self):
        def problems(beat):
            return render_video.check_source(f"export const EpisodeScene = () => <BeatLayer>{beat}</BeatLayer>")

        pill = '<CalloutPill slot="{}" />'.format
        self.assertEqual(problems("<svg></svg>" + pill("top") + pill("left") + pill("right") + "<StatusStamp />"), [])
        for bad in ("<svg><text>A</text></svg>", "<svg>" + pill("top") + "</svg>", pill("top") + pill("top"),
                    pill("top") + "<DialGauge />", pill("bottom") + pill("left")):
            self.assertEqual(len(problems(bad)), 1, bad)

    def test_similar_topics_are_duplicates(self):
        known = ["Güneş aniden yok olursa ne olur?"]
        self.assertTrue(generate_episode.duplicate_errors("tr-gunes", "Güneş bir anda yok olursa ne olur?", set(), known))
        self.assertEqual(generate_episode.duplicate_errors("tr-kutup", "Kutup ayıları neden üşümez?", set(), known), [])

    def test_description_lists_sources_and_hashtags(self):
        episode = {"title": "T", "description": "D", "sources": ["NASA"], "hashtags": ["#uzay"]}
        self.assertEqual(upload_youtube.build_snippet(episode)["description"], "D\n\nKaynaklar:\n- NASA\n\n#shorts #uzay")


if __name__ == "__main__":
    unittest.main()
