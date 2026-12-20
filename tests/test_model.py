import unittest

from pinpon.model import (
    BAT_Y,
    HALF_BAT,
    LEVELS,
    MAX_LIVES,
    RADIUS,
    WIDTH,
    Match,
    reflected_x,
)
from pinpon.session import Session
from pinpon.view import View


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.m = Match("local", 300, 51)
        self.m.countdown = 0

    def step(self):
        self.m.step(0, 0, -1, -1)

    def test_walls_preserve_overshoot_and_ball_radius(self):
        ball = self.m.ball
        ball.x, ball.vx = WIDTH - RADIUS - 1, 360
        self.step()
        self.assertAlmostEqual(ball.x, WIDTH - RADIUS - 2)
        self.assertEqual(ball.vx, -360)
        self.assertEqual(self.m.events, ["wall"])
        self.assertEqual(reflected_x(-2), 12)
        self.assertEqual(reflected_x(3 * (WIDTH - 2 * RADIUS) + RADIUS), WIDTH - RADIUS)

    def test_both_bats_bounce_only_once_at_high_speed(self):
        for paddle in (self.m.bottom, self.m.top):
            ball = self.m.ball
            ball.x = paddle.x - HALF_BAT + 2
            ball.y = paddle.y + paddle.direction * (RADIUS + 1)
            ball.speed = 430
            ball.aim(0, -paddle.direction)
            self.step()
            self.assertLess(ball.vx, 0)
            self.assertGreater(ball.vy * paddle.direction, 0)
            self.assertEqual(ball.speed, 430)
            self.step()
        self.assertEqual(self.m.rally, 2)
        self.assertEqual(self.m.events, ["bottom", "top"])

    def test_late_paddle_cannot_save_a_miss(self):
        self.m.ball.y = self.m.bottom.y
        self.m.ball.aim(0, 1)
        for _ in range(25):
            self.step()
        self.assertEqual(self.m.bottom.lives, 2)
        self.assertEqual(self.m.top.lives, 3)
        self.assertGreater(self.m.countdown, 0)
        self.assertEqual(self.m.events, ["miss"])

    def test_heart_rewards_last_hitter_once_and_is_capped(self):
        for i in range(5):
            self.m.bounce(self.m.bottom if i % 2 == 0 else self.m.top)
        self.assertTrue(0 < self.m.heart < WIDTH)
        self.m.ball.x, self.m.ball.y = self.m.heart, 150
        self.m.collect()
        self.assertEqual(self.m.bottom.lives, MAX_LIVES)
        self.assertEqual(self.m.top.lives, 3)
        self.assertEqual(self.m.heart, -1)
        self.m.heart = self.m.ball.x
        self.m.collect()
        self.assertEqual(self.m.bottom.lives, MAX_LIVES)
        self.assertEqual(self.m.events.count("life"), 1)

    def test_uncollected_heart_expires_and_resets_after_miss(self):
        self.m.rally = 4
        self.m.bounce(self.m.bottom)
        for paddle in [self.m.top, self.m.bottom, self.m.top]:
            self.m.bounce(paddle)
        self.assertEqual(self.m.heart, -1)
        self.m.heart = 100
        self.m.miss(self.m.top)
        self.assertEqual(self.m.heart, -1)
        self.assertEqual(self.m.rally, 0)
        self.assertEqual(self.m.best, 8)

    def test_win_freezes_physics(self):
        self.m.top.lives = 1
        self.m.ball.y, self.m.ball.vy = -RADIUS, -100
        self.step()
        self.assertEqual(self.m.winner, "bottom")
        for _ in range(180):
            self.step()
        self.assertEqual(self.m.top.lives, 0)
        self.assertEqual(self.m.events, ["win"])

    def test_rival_cannot_teleport_or_leave_court(self):
        for level in LEVELS:
            m = Match(level, 300, 57)
            m.countdown = 0
            m.ball.aim(1.2, -1)
            for _ in range(600):
                previous = m.top.x
                m.step(1, -1, -1, 0)
                if m.countdown > 0:
                    self.assertEqual(m.top.x, WIDTH / 2)  # New serve resets both paddles
                else:
                    self.assertLessEqual(abs(m.top.x - previous), m.rival.speed / 120 + 1e-8)
                self.assertTrue(HALF_BAT <= m.top.x <= WIDTH - HALF_BAT)

    def test_paddle_clamps_at_both_rails(self):
        self.m.countdown = 1.65  # Test movement independently of point resets.
        for _ in range(120):
            self.m.step(-1, 1, -1, -1)
        self.assertEqual((self.m.bottom.x, self.m.top.x), (HALF_BAT, WIDTH - HALF_BAT))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.s = Session(0, False, 23)
        self.s.activate("local", False)

    def test_pause_blur_and_restart_clear_input(self):
        s = self.s
        s.keys["a"] = True
        s.top_target = 300
        s.advance(0.1)
        self.assertLess(s.match.bottom.x, WIDTH / 2)
        self.assertGreater(s.match.top.x, WIDTH / 2)
        s.blur()
        at = s.match.countdown
        s.advance(5)
        self.assertEqual(s.match.countdown, at)
        self.assertFalse(s.keys)
        self.assertEqual(s.top_target, -1)
        s.activate("resume", False)
        s.advance(0.1)
        self.assertLess(s.match.countdown, at)
        s.match.bottom.lives = 1
        s.match.best = 7
        s.match.countdown = 0
        s.match.ball.y = 310
        s.advance(0.05)
        self.assertEqual(s.screen, "over")
        s.activate("replay", False)
        self.assertEqual(s.record, 7)
        self.assertEqual(s.match.bottom.lives, 3)
        self.assertEqual(s.match.best, 0)
        self.assertEqual(s.match.top.y, BAT_Y)
        self.assertEqual(s.screen, "play")

    def test_fixed_step_matches_at_30_60_120_hz(self):
        results = []
        for rate in (30, 60, 120):
            s = Session(0, False, 79)
            s.activate("hard", False)
            for _ in range(rate * 4):
                s.advance(1 / rate)
            results.append((s.match.ball.x, s.match.ball.y, s.match.bottom.lives, s.match.countdown))
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1], results[2])

    def test_buttons_never_overlap_and_follow_screen_state(self):
        v = View(self.s, None)
        for w, h in [(1280, 720), (390, 844), (844, 390), (320, 568), (400, 400)]:
            v.resize(w, h)
            for action in ["home", "help", "home", "solo", "easy", "pause", "resume", "local"]:
                self.s.activate(action, v.portrait)
                v.layout()
                for i, b in enumerate(v.buttons):
                    self.assertEqual(v.hit(b.x + b.w / 2, b.y + b.h / 2), b.action)
                    self.assertTrue(0 <= b.x <= v.w - b.w and 0 <= b.y <= v.h - b.h)
                    for other in v.buttons[i + 1 :]:
                        self.assertTrue(
                            b.x + b.w <= other.x
                            or other.x + other.w <= b.x
                            or b.y + b.h <= other.y
                            or other.y + other.h <= b.y,
                            (b.action, other.action, w, h),
                        )


if __name__ == "__main__":
    unittest.main()
