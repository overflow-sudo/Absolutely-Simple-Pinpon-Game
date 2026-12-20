"""Shared, resolution-independent pixel art and hit areas for both renderers."""

from pinpon.art import ACCENTS, GLYPHS, ICONS, LOGO
from pinpon.model import HALF_BAT, MAX_LIVES, WIDTH

INK = "#180e3c"
MILK = "#fff6dc"
GOLD = "#ffdc62"
PINK = "#ff658a"
BLUE = "#54ebf9"
LILAC = "#c5b4ff"
TOP_COLORS = ["#203060", "#202d5f", "#212b5e", "#21285d", "#21265c", "#222359", "#23205a", "#241d58"]
BOTTOM_COLORS = ["#412053", "#3e2054", "#3a1e55", "#371d56", "#331c57", "#2f1b56", "#2c1b56", "#291a56"]
LEVEL_NAMES = {"easy": "KOLAY", "normal": "ORTA", "hard": "ZOR", "local": "İKİ OYUNCU"}


def runs(rows):
    """Coalesce adjacent pixels so each horizontal stroke costs one fill."""
    spans = []
    for y in range(len(rows)):
        line = rows[y] + "0"
        start = -1
        for x in range(len(line)):
            if line[x] == "1":
                if start < 0:
                    start = x
            elif start >= 0:
                spans.append([start, y, x - start])
                start = -1
    return spans


def glyph(letter):
    rows = []
    accents = ACCENTS.get(letter, [])
    for row in accents + [0] + GLYPHS[letter]:
        line = ""
        for bit in [16, 8, 4, 2, 1]:
            line += "1" if row & bit else "0"
        rows.append(line)
    strokes = runs(rows)
    for stroke in strokes:
        stroke[1] -= len(accents) + 1
    return strokes


class Button:
    def __init__(self, action, label, x, y, w, h, icon, style):
        self.action = action
        self.label = label
        self.x = int(x - w / 2)
        self.y = int(y - h / 2)
        self.w = w
        self.h = h
        self.icon = icon
        self.style = style

    def contains(self, x, y):
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


class View:
    def __init__(self, session, surface):
        self.session = session
        self.surface = surface
        self.font = {}
        for letter in GLYPHS:
            self.font[letter] = glyph(letter)
        self.icons = {}
        for name in ICONS:
            self.icons[name] = runs(ICONS[name])
        self.logo = runs(LOGO)
        self.full = False
        self.buttons = []
        self.resize(1280, 720)

    def resize(self, width, height):
        self.width = max(1, width)
        self.height = max(1, height)
        self.layout()

    def add(self, action, label, x, y, icon="", style="purple", w=204, h=35):
        self.buttons.append(Button(action, label, x, y, w, h, icon, style))

    def layout(self):
        s = self.session
        game = s.match
        self.portrait = self.height > self.width
        min_w = 272
        min_h = 360
        if game:
            min_w = 432
            min_h = game.height + 60
        scale = min(self.width / min_w, self.height / min_h)
        self.w = int(self.width / scale + 0.5)
        self.h = int(self.height / scale + 0.5)
        self.cx = self.w // 2
        self.cy = self.h // 2
        self.left = self.cx - WIDTH // 2
        self.top = self.cy - game.height // 2 + 11 if game else 0
        self.tall = game is not None and self.top >= 105
        tool_size = 46 if self.tall else 25
        tool_y = self.top - (79 if self.tall else 23)
        tool_right = self.left + WIDTH - tool_size // 2
        self.buttons = []
        x = self.cx
        y = self.cy
        if s.screen == "home":
            self.add("solo", "TEK OYUNCU", x, y + 14, "solo", "gold")
            self.add("local", "İKİ OYUNCU", x, y + 59, "local")
            self.add("help", "NASIL OYNANIR?", x, y + 101, "help", "small", 124, 23)
        elif s.screen == "solo":
            self.add("easy", "KOLAY", x, y - 43, "1")
            self.add("normal", "ORTA", x, y, "2", "gold")
            self.add("hard", "ZOR", x, y + 43, "3")
            self.add("home", "GERİ", x, y + 87, "back", "small", 86, 23)
        elif s.screen == "help":
            self.add("home", "GERİ", x, y + 100, "back", "gold", 142, 30)
        elif s.screen == "play":
            self.add("pause", "DURAKLAT", tool_right, tool_y, "pause", "tool", tool_size, tool_size)
        else:
            if s.screen == "paused":
                self.add("resume", "DEVAM ET", x, y - 17, "play", "gold")
                self.add("replay", "YENİDEN", x, y + 27, "replay")
            else:
                self.add("replay", "YENİDEN", x, y + 12, "replay", "gold")
            self.add("home", "ANA MENÜ", x, y + 64, "home", "small", 108, 24)
        if game:
            size = tool_size
            ty = tool_y
            tx = tool_right - 2 * (size + 5)
        else:
            tx = self.w - 63
            ty = 26
            size = 28
        self.add(
            "sound",
            "SESİ AÇ" if s.muted else "SESİ KAPAT",
            tx,
            ty,
            "muted" if s.muted else "sound",
            "tool",
            size,
            size,
        )
        self.add(
            "full",
            "TAM EKRANDAN ÇIK" if self.full else "TAM EKRAN",
            tx + size + 5,
            ty,
            "exit" if self.full else "full",
            "tool",
            size,
            size,
        )

    def hit(self, x, y):
        for button in self.buttons:
            if button.contains(x, y):
                return button.action
        return ""

    def navigate(self, key):
        s = self.session
        if key == "escape":
            if s.screen == "play":
                return "pause"
            if s.screen == "paused":
                return "resume"
            if s.screen != "home":
                return "home"
        if s.screen == "play":
            if key == "space":
                return "pause"
            return ""
        if key == "enter" or key == "space":
            if s.focus:
                return s.focus
            return "normal" if s.screen == "solo" else self.buttons[0].action
        if key in ["up", "down", "left", "right"]:
            actions = []
            for button in self.buttons:
                if button.style != "tool":
                    actions.append(button.action)
            direction = -1 if key in ["up", "left"] else 1
            index = 1 if s.screen == "solo" else 0
            if s.focus in actions:
                index = (actions.index(s.focus) + direction + len(actions)) % len(actions)
            s.focus = actions[index]
        return ""

    def box(self, x, y, w, h, color):
        self.surface.box(int(x), int(y), int(w), int(h), color)

    def panel(self, x, y, w, h, color, cut=3):
        self.box(x + cut, y, w - 2 * cut, h, color)
        self.box(x, y + cut, w, h - 2 * cut, color)
        if cut > 2:
            self.box(x + 1, y + 1, w - 2, h - 2, color)

    def stamp(self, strokes, x, y, scale, color, bold=0):
        for span in strokes:
            self.box(x + span[0] * scale, y + span[1] * scale, span[2] * scale + bold, scale, color)

    def icon(self, name, x, y, color, scale=1):
        shape = ICONS[name]
        self.stamp(
            self.icons[name], x - len(shape[0]) * scale // 2, y - len(shape) * scale // 2, scale, color
        )

    def text(self, value, x, y, color=MILK, scale=1, spacing=1, bold=0):
        advance = 5 * scale + spacing
        left = x - (advance * len(value) - spacing + bold) // 2
        for ch in value:
            self.stamp(self.font[ch], left, y - 7 * scale // 2, scale, color, bold)
            left += advance

    def title(self):
        unit = min(6, (self.w - 24) // len(LOGO[0]))
        left = self.cx - (unit * len(LOGO[0])) // 2
        y = self.cy - 87 - unit * 4
        # Separate passes keep the silhouette continuous at inside corners.
        for layer in [
            [9, 3, INK],
            [5, 3, INK],
            [0, 3, INK],
            [7, 1, "#aa2865"],
            [4, 1, "#ff5277"],
            [1, 1, "#ff904d"],
        ]:
            for row in self.logo:
                pad = layer[1]
                self.box(
                    left + row[0] * unit - pad,
                    y + row[1] * unit + layer[0] - pad,
                    row[2] * unit + pad * 2,
                    unit + pad * 2,
                    layer[2],
                )
        colors = [
            "#ffffff",
            "#fffceb",
            "#fffceb",
            "#fff9d1",
            "#fff1ac",
            "#ffe47e",
            "#ffdc67",
            "#ffcd4a",
            "#ffb446",
        ]
        for row in self.logo:
            self.box(left + row[0] * unit, y + row[1] * unit, row[2] * unit, unit, colors[row[1]])
        label = "ABSOLUTELY SIMPLE"
        self.text(label, self.cx, y - 15, INK, 1, 3)
        self.text(label, self.cx, y - 16, MILK, 1, 3)
        for d in [-1, 1]:
            self.icon("star", self.cx + 79 * d, y - 16, GOLD)
            self.box(self.cx + 86 * d - (19 if d < 0 else 0), y - 16, 19, 1, GOLD)
        pulse = int(self.session.time * 2) % 4
        self.icon("star", left + 4, y + 3, "#ffffff", 2 if pulse == 0 else 1)
        self.icon("star", self.w - left - 3, y + unit * 9 - 3, "#ffffff", 2 if pulse == 2 else 1)

    def button(self, b):
        focused = self.session.focus == b.action
        x = b.x
        y = b.y - (2 if focused else 0)
        w = b.w
        h = b.h
        cx = x + w // 2
        cy = y + h // 2
        small = b.style in ["small", "tool"]
        gold = b.style == "gold"
        fg = INK if gold else MILK
        accent = INK if gold else LILAC
        if focused:
            self.panel(x - 2, y - 2, w + 4, h + 6, MILK, 5)
        self.panel(x, y, w, h + (2 if small else 3), INK, 4)
        if small:
            self.panel(x + 1, y + 1, w - 2, h - 2, "#ba9bff" if focused else "#8970cd")
            self.panel(x + 2, y + 2, w - 4, h - 4, "#503396" if focused else "#2e1d60", 2)
        else:
            self.panel(x + 2, y + 2, w - 4, h - 4, "#e57432" if gold else "#482593")
            self.panel(x + 2, y + 2, w - 4, h - 8, "#fff9bb" if gold else "#c2a0ff")
            self.panel(x + 3, y + 4, w - 6, h - 11, "#ffdf53" if gold else "#7951d2", 2)
            self.box(x + 4, cy, w - 8, h // 2 - 7, "#ffcc42" if gold else "#693bc0")
            self.box(x + 6, y + 4, 10, 1, "#fffbe7" if gold else "#ead8ff")
            self.box(x + 4, y + h - 5, w - 8, 1, "#ffae37" if gold else "#572daf")
            cy -= 1
        if b.style == "tool":
            self.icon(b.icon, cx, cy, fg, 3 if w >= 40 else 2)
        elif b.style == "small":
            self.icon(b.icon, x + 14, cy, GOLD)
            self.text(b.label, cx + 7, cy, fg, 1, 1)
        else:
            if b.icon in ["1", "2", "3"]:
                for i in range(3):
                    self.box(
                        x + 12 + 6 * i, cy + 4 - i * 5, 4, 5 + i * 5, fg if i < int(b.icon) else "#aa8bce"
                    )
            else:
                self.icon(b.icon, x + 21, cy, fg, 2)
            self.text(b.label, cx + 5, cy + 1, fg, 2, 3, 1)
            self.icon("play", x + w - 14, cy, accent)

    def menu(self):
        s = self.session
        x = self.cx
        y = self.cy
        digits = str(s.record)
        self.panel(15, 13, 76 + len(digits) * 6, 24, INK)
        self.icon("trophy", 28, 25, GOLD)
        self.text("REKOR", 57, 25, MILK, 1, 2)
        self.text(digits, 83 + 3 * len(digits), 25, GOLD)
        if s.screen == "home":
            self.title()
        elif s.screen == "solo":
            self.dialog(226, 238)
            self.text("ZORLUK SEÇ", x, y - 91, MILK, 2, 3, 1)
        else:
            self.dialog(254, 264)
            self.text("NASIL OYNANIR?", x, y - 105, GOLD, 2, 2, 1)
            self.text("ALT RAKET     A / D", x, y - 74, PINK, 1, 2)
            self.text("ÜST RAKET   SOL / SAĞ", x, y - 56, BLUE, 1, 2)
            self.text("DOKUN VEYA SÜRÜKLE", x, y - 34, MILK, 1, 2)
            self.text("DURAKLAT    ESC / BOŞLUK", x, y - 17)
            self.box(x - 98, y, 196, 1, "#6e4ba5")
            self.text("TOPU KAÇIRIRSAN BİR CAN GİDER.", x, y + 16)
            self.text("RAKİBİN CANI BİTERSE KAZANIRSIN.", x, y + 31)
            self.text("HER 5 VURUŞTA BİR KALP ÇIKAR.", x, y + 51, GOLD)
            self.text("TOPLA YAKALA. +1 CAN / EN ÇOK 4", x, y + 66, GOLD)

    def dialog(self, width, height):
        x = self.cx - width // 2
        y = self.cy - height // 2
        self.panel(x - 3, y - 3, width + 6, height + 9, INK, 6)
        self.panel(x, y, width, height, "#aa86fa", 4)
        self.panel(x + 2, y + 2, width - 4, height - 4, "#291854", 3)

    def paint(self):
        if self.session.match:
            self.court()
        else:
            self.menu()
        for b in self.buttons:
            self.button(b)

    def lives(self, player, x, y, color, name):
        self.text(name, x + 19, y, color, 2 if self.tall else 1, 2)
        scale = 2 if self.tall else 1
        for i in range(MAX_LIVES):
            self.icon("heart", x + 51 + 11 * scale * i, y, color if player.lives > i else "#534577", scale)

    def bat(self, paddle, highlight, shade):
        x = self.left + int(paddle.x) - HALF_BAT
        y = self.top + int(paddle.y) - (7 if paddle.direction > 0 else 0)
        w = HALF_BAT * 2
        game = self.session.match
        self.panel(x - 1, y - 1, w + 2, 11, INK)
        self.panel(x, y, w, 8, shade, 2)
        self.panel(x, y, w, 6, highlight, 2)
        self.box(x + 3, y + 1, w - 6, 1, MILK)
        for edge in [x + 5, x + w - 7]:
            self.box(edge, y + 2, 2, 5, shade)
        if paddle is game.last_hit and game.flash > 0:
            self.box(x + 2, y + 1, w - 4, 4, "#ffffff")
            t = 1 - game.flash / 0.15
            for i in range(-3, 4):
                self.box(
                    x + HALF_BAT + i * (5 + 8 * t),
                    y + 3 + paddle.direction * (7 + t * (30 - 6 * abs(i))),
                    3,
                    3,
                    MILK if i % 2 else highlight,
                )

    def court(self):
        s = self.session
        game = s.match
        h = game.height
        x = self.left
        y = self.top
        mid = y + h // 2
        cx = self.cx
        self.panel(x - 9, y - 39, WIDTH + 18, h + 51, INK, 6)
        self.lives(game.bottom, x, y - 23, PINK, "SEN" if game.rival else "P1")
        self.lives(game.top, x + (136 if self.tall else 106), y - 23, BLUE, "BOT" if game.rival else "P2")
        self.text("RALLİ", x + (310 if self.tall else 232), y - 23, LILAC, 2 if self.tall else 1)
        self.text(str(game.rally), x + (373 if self.tall else 275), y - 23, GOLD, 2)
        if self.tall:
            self.panel(x - 9, y - 102, 178, 46, INK, 5)
            self.icon("trophy", x + 15, y - 79, GOLD, 2)
            self.text("REKOR " + str(s.record), x + 96, y - 79, MILK, 2)
        # Split rail lights, recessed playing surface, center line and serve circle.
        self.box(x - 4, y - 4, WIDTH + 8, h + 8, "#7352b6")
        self.box(x - 2, y - 2, WIDTH + 4, h + 4, "#261957")
        for i in range(8):
            band = h // 16
            self.box(x, y + i * band, WIDTH, band, TOP_COLORS[i])
            self.box(x, y + h - (i + 1) * band, WIDTH, band, BOTTOM_COLORS[i])
        for i in range(20, WIDTH, 20):
            self.box(x + i, y, 1, h, "#32285f")
        for i in range(10, h, 20):
            self.box(x, y + i, WIDTH, 1, "#32285f")
        for i in range(8, WIDTH, 12):
            self.box(x + i, mid - 1, 7, 2, "#886bc0")
        for side in [-1, 1]:
            edge = y if side < 0 else y + h - 1
            color = BLUE if side < 0 else PINK
            self.box(x - 2, edge, WIDTH + 4, 1, color)
            for px in [x - 3, x + WIDTH + 1]:
                self.box(px, edge - (26 if side > 0 else 0), 3, 27, color)
                self.box(px, mid - 10, 3, 20, LILAC)
            for i in range(-24, 25):
                arc = int((24 * 24 - i * i) ** 0.5)
                self.box(cx + i, mid + side * arc, 1, 2, "#7058a6")
                self.box(cx + side * arc, mid + i, 2, 1, "#7058a6")
        self.bat(game.top, BLUE, "#198bd7")
        self.bat(game.bottom, PINK, "#be326f")
        if game.heart >= 0:
            hx = x + int(game.heart)
            self.panel(hx - 12, mid - 12, 24, 24, INK, 5)
            self.icon("heart", hx, mid, PINK if int(s.time * 4) % 2 else GOLD, 2)
            self.box(hx - 5, mid - 5, 3, 2, MILK)
        if not game.winner:
            for i in range(0, len(game.trail), 2):
                point = game.trail[i]
                radius = i // 4 + 1
                self.box(
                    x + point[0] - radius,
                    y + point[1] - radius,
                    radius * 2,
                    radius * 2,
                    ["#57417c", "#a65790", "#ff965c"][radius - 1],
                )
            bx = x + int(game.ball.x)
            by = y + int(game.ball.y)
            self.panel(bx - 6, by - 6, 12, 12, "#ff963f", 3)
            self.panel(bx - 5, by - 5, 10, 10, GOLD, 3)
            self.panel(bx - 4, by - 4, 8, 8, "#fffefa", 2)
        if game.life_flash > 0:
            self.text("+1", cx, mid - 44 + int(game.life_flash * 38), GOLD, 2)
        if s.screen == "paused":
            self.dialog(226, 198)
            self.text("DURAKLATILDI", cx, self.cy - 67, GOLD, 2, 2, 1)
        elif s.screen == "over":
            self.dialog(240, 202)
            if game.rival:
                label = "KAZANDIN!" if game.winner == "bottom" else "KAYBETTİN"
            else:
                label = "OYUNCU 1 KAZANDI" if game.winner == "bottom" else "OYUNCU 2 KAZANDI"
            self.text(label, cx, self.cy - 66, GOLD, 2, 2, 1)
            self.text("EN İYİ RALLİ  " + str(game.best), cx, self.cy - 35, MILK, 1, 2)
        elif game.countdown > 0:
            self.panel(cx - 28, mid - 64, 56, 43, INK, 5)
            self.text(str(int(game.countdown / 0.56) + 1), cx, mid - 43, GOLD, 4, 1, 1)
            self.text(LEVEL_NAMES[game.level], cx, mid + 43, MILK, 1, 2)
            self.text("A / D", cx, y + h - 42, PINK)
            if not game.rival:
                self.text("SOL / SAĞ", cx, y + 42, BLUE)
        if self.h - (y + h) >= 52:
            self.panel(cx - 115, y + h + 16, 230, 36, INK)
            self.text("RAKETİ SÜRÜKLE", cx, y + h + 34, MILK, 2, 3)
