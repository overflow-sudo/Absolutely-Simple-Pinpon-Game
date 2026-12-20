"""Headless adapter tests and cross-runtime deterministic replay."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from pinpon.desktop import Desktop, load_preferences
from pinpon.session import TONES, Session

ROOT = Path(__file__).resolve().parents[1]


class DesktopTest(unittest.TestCase):
    def test_input_sound_and_clean_exit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "prefs.json"
            path.write_text("bad json", encoding="utf-8")
            app = Desktop(path)
            self.assertEqual(set(app.tones), set(TONES))
            app.tick(0.016)
            app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
            app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
            self.assertEqual(app.session.match.level, "normal")
            app.tick(0.016)
            app.handle(pygame.event.Event(pygame.WINDOWFOCUSLOST))
            self.assertEqual(app.session.screen, "paused")
            app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m))
            app.session.record = 12
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            app.run()
            self.assertFalse(pygame.get_init())
            self.assertEqual(load_preferences(path), (12, True))


@unittest.skipUnless(shutil.which("node"), "Install Node.js to compare both builds")
class ReplayTest(unittest.TestCase):
    def test_shared_engine_matches_browser_for_all_modes(self):
        script = (
            (ROOT / "web/game.js").read_text("utf-8")
            + """
const results = [];
for (const level of ["easy", "normal", "hard", "local"]) {
  const s = new Pinpon.Session(0, false, 7331);
  s.activate(level, level === "local");
  const m = s.match;
  for (let i = 0; i < 2400; ++i) {
    s.keys.right = i % 60 < 10;
    s.bottom_target = m.ball.x;
    if (i > 180) s.top_target = m.ball.x;
    s.advance(1/60);
    if (i % 30 === 0) results.push([m.ball.x, m.ball.y, m.top.x, m.bottom.x,
       m.top.lives, m.bottom.lives, m.rally, s.record, s.sounds.join(","), s.screen]);
    s.sounds = [];
  }
}
console.log(JSON.stringify(results));
"""
        )
        data = subprocess.run(["node"], text=True, input=script, check=True, capture_output=True)
        actual = iter(json.loads(data.stdout))
        for level in ["easy", "normal", "hard", "local"]:
            s = Session(0, False, 7331)
            s.activate(level, level == "local")
            m = s.match
            for i in range(2400):
                s.keys["right"] = i % 60 < 10
                s.bottom_target = m.ball.x
                if i > 180:
                    s.top_target = m.ball.x
                s.advance(1 / 60)
                if i % 30 == 0:
                    row = next(actual)
                    for j, value in enumerate([m.ball.x, m.ball.y, m.top.x, m.bottom.x]):
                        self.assertAlmostEqual(row[j], value, places=6, msg=(level, i, j))
                    self.assertEqual(
                        row[4:],
                        [
                            m.top.lives,
                            m.bottom.lives,
                            m.rally,
                            s.record,
                            ",".join(s.sounds),
                            s.screen,
                        ],
                    )
                s.sounds = []
        self.assertIsNone(next(actual, None))
