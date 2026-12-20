"""Screen transitions, player input, sound cues and fixed-step timekeeping."""

from pinpon.model import LEVELS, STEP, Match, clamp

# Frequency sequences in Hz, milliseconds per note. Rendered locally, no sound files.
TONES = {
    "tap": [[440, 660], 45],
    "start": [[392, 523, 659, 784], 62],
    "serve": [[740, 988], 48],
    "bottom": [[523, 659], 40],
    "top": [[392, 494], 40],
    "wall": [[294], 40],
    "miss": [[330, 247, 165], 105],
    "life": [[659, 784, 988, 1319], 75],
    "win": [[523, 659, 784, 1047, 784, 1047], 125],
    "lose": [[392, 349, 294, 196], 155],
    "pause": [[494, 330], 70],
}


class Session:
    def __init__(self, record, muted, seed):
        self.record = record
        self.muted = muted
        self.seed = seed
        self.match = None
        self.screen = "home"
        self.focus = ""
        self.sounds = []
        self.time = 0
        self.clear_inputs()

    def clear_inputs(self):
        self.keys = {}
        self.bottom_target = -1
        self.top_target = -1
        self.elapsed = 0

    def change(self, screen):
        self.screen = screen
        self.focus = ""
        self.clear_inputs()

    def start(self, level, height):
        self.seed = (self.seed * 48271) % 2147483647
        self.match = Match(level, height, self.seed)
        self.change("play")
        self.sounds.append("start")

    def activate(self, action, portrait):
        if action == "sound":
            self.muted = not self.muted
        elif action == "solo" or action == "help":
            self.change(action)
        elif action in LEVELS or action == "local":
            self.start(action, 460 if portrait else 300)
            return
        elif action == "home":
            self.match = None
            self.change("home")
        elif action == "replay":
            self.start(self.match.level, self.match.height)
            return
        elif action == "pause" and self.screen == "play":
            self.change("paused")
            self.sounds.append("pause")
            return
        elif action == "resume" and self.screen == "paused":
            self.change("play")
        self.sounds.append("tap")

    def blur(self):
        self.clear_inputs()
        if self.screen == "play":
            self.change("paused")

    def advance(self, seconds):
        self.time += seconds
        if self.screen != "play":
            return
        game = self.match
        self.elapsed += clamp(seconds, 0, 0.1)
        keys = self.keys
        bottom = int(keys.get("d", False)) - int(keys.get("a", False))
        top = int(keys.get("right", False)) - int(keys.get("left", False))
        if game.rival and bottom == 0:
            bottom = top
        while self.elapsed >= STEP:
            self.elapsed -= STEP
            game.step(bottom, top, self.bottom_target, self.top_target)
            if game.winner:
                self.change("over")
                break
        self.record = max(self.record, game.best)
        for event in game.events:
            self.sounds.append(event)
        game.events = []
