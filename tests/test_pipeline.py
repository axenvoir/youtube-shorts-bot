import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import generate_episode
import render_video
import upload_youtube
import words
from common import EPISODES_DIR, QUEUE_FILE, normalize, read_json


class EpisodeFiles(unittest.TestCase):
    def test_every_episode_is_valid(self):
        for path in EPISODES_DIR.glob("*.json"):
            with self.subTest(path.stem):
                self.assertEqual(generate_episode.validate(read_json(path)), [])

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


class Guards(unittest.TestCase):
    def test_generated_code_is_restricted(self):
        good = 'import React from "react";\nexport const EpisodeScene: React.FC = () => null;'
        self.assertEqual(render_video.check_source(good), [])
        for bad in ('import fs from "fs";', "fetch('https://x')", "const x = Math.random();", "process.env.A"):
            self.assertTrue(render_video.check_source(good + bad), bad)

    def test_similar_topics_are_duplicates(self):
        known = ["Güneş aniden yok olursa ne olur?"]
        self.assertTrue(generate_episode.duplicate_errors("tr-gunes", "Güneş bir anda yok olursa ne olur?", set(), known))
        self.assertEqual(generate_episode.duplicate_errors("tr-kutup", "Kutup ayıları neden üşümez?", set(), known), [])

    def test_description_lists_sources_and_hashtags(self):
        episode = {"title": "T", "description": "D", "sources": ["NASA"], "hashtags": ["#uzay"]}
        self.assertEqual(upload_youtube.build_snippet(episode)["description"], "D\n\nKaynaklar:\n- NASA\n\n#shorts #uzay")


if __name__ == "__main__":
    unittest.main()
