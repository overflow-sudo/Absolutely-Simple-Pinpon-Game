"""Fixed-step rules shared by both platforms. No display, clock or I/O dependencies."""

WIDTH = 400
HALF_BAT = 33
BAT_Y = 20
RADIUS = 5
STEP = 1 / 120
MAX_LIVES = 4
LEVELS = ["easy", "normal", "hard"]


def clamp(value, low, high):
    return min(high, max(low, value))


def reflected_x(x):
    """Fold a projected position through any number of wall bounces."""
    span = WIDTH - 2 * RADIUS
    phase = abs(x - RADIUS) % (span * 2)
    return RADIUS + min(phase, span * 2 - phase)


class Paddle:
    def __init__(self, y, direction):
        self.x = WIDTH / 2
        self.y = y  # Inside edge of the paddle
        self.direction = direction  # Outgoing vertical direction
        self.lives = 3

    def move(self, axis, target, speed):
        distance = axis * speed * STEP
        if target >= 0:
            distance = clamp(target - self.x, -speed * STEP, speed * STEP)
        self.x = clamp(self.x + distance, HALF_BAT, WIDTH - HALF_BAT)


class Ball:
    def __init__(self, height, slope, direction):
        self.x = WIDTH / 2
        self.y = height / 2
        self.speed = 218
        self.aim(slope, direction)

    def aim(self, slope, direction):
        # Constrain shallow angles so even edge shots cross the table.
        self.vy = direction * self.speed / (1 + slope * slope) ** 0.5
        self.vx = self.vy * direction * slope

    def crosses(self, paddle, previous_y):
        plane = paddle.y + paddle.direction * RADIUS
        return (
            self.vy * paddle.direction < 0
            and (previous_y - plane) * paddle.direction >= 0
            and (self.y - plane) * paddle.direction <= 0
            and abs(self.x - paddle.x) <= HALF_BAT + RADIUS - 1
        )


class Rival:
    """React at intervals, predict rebounds, and commit to a fallible target."""

    def __init__(self, level):
        index = LEVELS.index(level)
        self.delay = [0.24, 0.15, 0.085][index]
        self.speed = [155, 225, 295][index]
        self.error = [55, 44, 34][index]
        self.lookahead = [0.55, 0.86, 1][index]
        self.bias = 0
        self.cooldown = 0
        self.target = WIDTH / 2

    def update(self, match):
        ball = match.ball
        self.cooldown -= STEP
        if self.cooldown <= 0:
            self.cooldown = self.delay
            if ball.vy < 0:
                travel = (ball.y - BAT_Y - RADIUS) / -ball.vy
                aim = reflected_x(ball.x + ball.vx * travel * self.lookahead)
                self.target = aim + self.bias
            else:
                self.target = WIDTH / 2 + (ball.x - WIDTH / 2) * 0.22
        match.top.move(0, max(0, self.target), self.speed)


class Match:
    """One match. The level 'local' assigns the top paddle to a second player."""

    def __init__(self, level, height, seed):
        self.level = level
        self.height = height
        self.seed = seed
        self.bottom = Paddle(height - BAT_Y, -1)
        self.top = Paddle(BAT_Y, 1)
        self.rival = None if level == "local" else Rival(level)
        self.winner = ""
        self.best = 0
        self.events = []
        self.serve(1)

    def random(self):
        # Small reproducible generator for replays in Python and JavaScript.
        self.seed = (self.seed * 16807) % 2147483647
        return self.seed / 2147483647

    def serve(self, direction):
        self.top.x = WIDTH / 2
        self.bottom.x = WIDTH / 2
        slope = (0.36 + self.random() * 0.55) * (-1 if self.random() < 0.5 else 1)
        self.ball = Ball(self.height, slope, direction)
        self.countdown = 1.65
        self.rally = 0
        self.heart = -1
        self.last_hit = None
        self.trail = []
        self.flash = 0
        self.life_flash = 0
        if self.rival:
            self.rival.cooldown = 0
            self.rival.target = WIDTH / 2
            self.choose_bias()

    def choose_bias(self):
        # Sharp angles and long rallies are harder to read, even on hard.
        spread = self.rival.error + abs(self.ball.vx) / 36 + max(0, self.ball.speed - 220) / 30
        self.rival.bias = (2 * self.random() - 1) * spread

    def bounce(self, paddle):
        ball = self.ball
        ball.y = paddle.y + RADIUS * paddle.direction
        offset = (ball.x - paddle.x) / HALF_BAT
        slope = clamp(offset * 1.35 + ball.vx / ball.speed * 0.32, -1.65, 1.65)
        ball.speed = min(430, ball.speed + 13)
        ball.aim(slope, paddle.direction)
        self.rally += 1
        self.best = max(self.best, self.rally)
        self.last_hit = paddle
        self.flash = 0.15
        self.events.append("top" if paddle.direction > 0 else "bottom")
        if self.rival and paddle.direction < 0:
            self.choose_bias()
        if self.rally % 5 == 0:
            self.heart = 60 + self.random() * (WIDTH - 120)
        elif self.rally % 5 == 3:
            self.heart = -1

    def collect(self):
        if self.heart < 0 or self.last_hit is None or self.last_hit.lives >= MAX_LIVES:
            return
        dx = self.ball.x - self.heart
        dy = self.ball.y - self.height / 2
        if dx * dx + dy * dy <= (RADIUS + 11) ** 2:
            self.last_hit.lives += 1
            self.heart = -1
            self.life_flash = 0.6
            self.events.append("life")

    def miss(self, paddle):
        paddle.lives -= 1
        if paddle.lives == 0:
            self.winner = "bottom" if paddle.direction > 0 else "top"
            self.events.append("lose" if self.rival and self.winner == "top" else "win")
        else:
            self.events.append("miss")
            self.serve(-paddle.direction)

    def step(self, bottom_axis, top_axis, bottom_target, top_target):
        if self.winner:
            return
        self.bottom.move(bottom_axis, bottom_target, 335)
        if not self.rival:
            self.top.move(top_axis, top_target, 335)
        if self.countdown > 0:
            self.countdown -= STEP
            if self.countdown <= 0:
                self.events.append("serve")
            return
        if self.rival:
            self.rival.update(self)
        self.flash = max(0, self.flash - STEP)
        self.life_flash = max(0, self.life_flash - STEP)
        ball = self.ball
        self.trail.append([ball.x, ball.y])
        if len(self.trail) > 12:
            self.trail.pop(0)
        previous_y = ball.y
        ball.x += ball.vx * STEP
        ball.y += ball.vy * STEP
        if ball.x < RADIUS or ball.x > WIDTH - RADIUS:
            ball.x = reflected_x(ball.x)
            ball.vx = -ball.vx
            self.events.append("wall")
        paddle = self.top if ball.vy < 0 else self.bottom
        if ball.crosses(paddle, previous_y):
            self.bounce(paddle)
        self.collect()
        if ball.y < -RADIUS or ball.y > self.height + RADIUS:
            self.miss(paddle)
