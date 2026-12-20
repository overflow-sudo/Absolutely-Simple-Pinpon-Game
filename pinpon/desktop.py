"""Pygame adapter. All game decisions and hit areas live in the shared modules."""

import json
import math
import random
from array import array
from pathlib import Path

import pygame

from pinpon.session import TONES, Session
from pinpon.view import View

SCENE = Path(__file__).resolve().parents[1] / "web" / "rooftop.webp"
KEYS = {
    pygame.K_a: "a",
    pygame.K_d: "d",
    pygame.K_LEFT: "left",
    pygame.K_RIGHT: "right",
    pygame.K_UP: "up",
    pygame.K_DOWN: "down",
    pygame.K_ESCAPE: "escape",
    pygame.K_RETURN: "enter",
    pygame.K_SPACE: "space",
}


def load_preferences(path):
    try:
        data = json.loads(path.read_text("utf-8"))
        if isinstance(data, dict):
            return max(0, int(data.get("record", 0))), data.get("muted") is True
    except (TypeError, ValueError, OSError, OverflowError):
        pass
    return 0, False


def sound_bank():
    """Bake triangle waves with a short attack and exponential decay once."""
    if not pygame.mixer.get_init():
        return {}
    rate, _, channels = pygame.mixer.get_init()
    result = {}
    for name, (notes, ms) in TONES.items():
        samples = array("h")
        n = rate * ms // 1000
        for hz in notes:
            for i in range(n):
                wave = 4 * abs((hz * i / rate) % 1 - 0.5) - 1
                envelope = min(1, i / (0.004 * rate)) * math.exp(-5 * i / n)
                samples.extend([int(wave * 6500 * envelope)] * channels)
        result[name] = pygame.mixer.Sound(buffer=samples)
    return result


class Desktop:
    def __init__(self, preferences=None):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.clock = pygame.time.Clock()
        self.window_size = (1120, 630)
        self.window = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
        pygame.display.set_caption("Absolutely Simple Pinpon Game")
        self.original = pygame.image.load(SCENE).convert()
        self.tones = sound_bank()
        self.preferences = preferences or Path.home() / ".pinpon.json"
        self.session = Session(*load_preferences(self.preferences), random.randint(1, 2147483646))
        self.view = View(self.session, self)
        self.running = True
        self.dragging = ""
        self.backdrop_key = None
        self.relayout()

    def save(self):
        options = {"record": self.session.record, "muted": self.session.muted}
        try:
            self.preferences.write_text(json.dumps(options), encoding="utf-8")
        except OSError:
            pass  # Read-only home directories are supported.

    def relayout(self):
        width, height = self.window.get_size()
        self.view.resize(width, height)
        self.overlay = pygame.Surface((self.view.w, self.view.h), pygame.SRCALPHA)
        self.scaled = pygame.Surface((width, height), pygame.SRCALPHA)
        dim = self.session.screen != "home"
        if self.backdrop_key != (width, height, dim):
            self.backdrop_key = (width, height, dim)
            ow, oh = self.original.get_size()
            scale = max(width / ow, height / oh)
            crop = pygame.Rect(0, 0, round(width / scale), round(height / scale))
            crop.x = int((ow - crop.width) * (0.86 if height > width else 0.5))
            crop.centery = oh // 2
            self.background = pygame.transform.smoothscale(self.original.subsurface(crop), (width, height))
            if dim:
                self.background.fill((175, 162, 216), special_flags=pygame.BLEND_RGB_MULT)
        self.last_paint = None

    def box(self, x, y, width, height, color):
        self.overlay.fill(color, (x, y, width, height))

    def paint(self):
        s = self.session
        stamp = (s.screen, s.focus, int(s.time * 2) if s.screen == "home" else 0)
        if stamp == self.last_paint and s.screen != "play":
            return
        self.last_paint = stamp
        self.overlay.fill((0, 0, 0, 0))
        self.view.paint()
        pygame.transform.scale(self.overlay, self.window.get_size(), self.scaled)
        self.window.blit(self.background, (0, 0))
        self.window.blit(self.scaled, (0, 0))
        pygame.display.flip()

    def activate(self, action):
        if not action:
            return
        if action == "full":
            if self.view.full:
                self.window = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
            else:
                self.window_size = self.window.get_size()
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            self.view.full = not self.view.full
        else:
            self.session.activate(action, self.view.portrait)
            if action != "sound":
                self.dragging = ""
        self.relayout()

    def pointer(self, event):
        x = event.pos[0] * self.view.w / self.window.get_width()
        y = event.pos[1] * self.view.h / self.window.get_height()
        action = self.view.hit(x, y)
        s = self.session
        if event.type == pygame.MOUSEMOTION:
            s.focus = action
        elif event.button != 1:
            return
        elif event.type == pygame.MOUSEBUTTONUP:
            if self.dragging:
                setattr(s, self.dragging, -1)
                self.dragging = ""
        elif action:
            self.activate(action)
        elif s.screen == "play":
            top = not s.match.rival and y < self.view.top + s.match.height / 2
            self.dragging = "top_target" if top else "bottom_target"
        if self.dragging:
            setattr(s, self.dragging, max(0, x - self.view.left))

    def handle(self, event):
        s = self.session
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.WINDOWRESIZED:
            self.relayout()
        elif event.type == pygame.WINDOWEXPOSED:
            self.last_paint = None
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.dragging = ""
            s.blur()
            self.relayout()
        elif event.type in (pygame.KEYDOWN, pygame.KEYUP):
            key = KEYS.get(event.key)
            if key:
                s.keys[key] = event.type == pygame.KEYDOWN
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    self.activate("sound")
                elif event.key in (pygame.K_f, pygame.K_F11):
                    self.activate("full")
                elif key:
                    self.activate(self.view.navigate(key))
        elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
            self.pointer(event)

    def tick(self, dt):
        previous = self.session.screen
        self.session.advance(dt)
        if previous != self.session.screen:
            self.dragging = ""
            self.relayout()
        for name in self.session.sounds:
            if name in self.tones and not self.session.muted:
                self.tones[name].play()
        self.session.sounds = []
        self.paint()

    def run(self):
        try:
            while self.running:
                dt = self.clock.tick(120 if self.session.screen == "play" else 30) / 1000
                for event in pygame.event.get():
                    self.handle(event)
                if self.running:
                    self.tick(dt)
        finally:
            self.save()
            pygame.quit()
