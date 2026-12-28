"""Pond Hopper. Install: pip install pygame-ce    Run: python pond_hopper.py
Arrows/WASD move, M mutes all sound, N toggles music."""
import math
from array import array
from pathlib import Path

import pygame

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

W, H, T, HUD = 520, 480, 40, 36
screen = pygame.display.set_mode((W, H + HUD))
pygame.display.set_caption("Pond Hopper")
board = pygame.Surface((W, H))
font = pygame.font.Font(None, 22)
big = pygame.font.Font(None, 40)
BEST_FILE = Path(__file__).with_name("pond_best.txt")

NAMES = ["Sunny Start", "Cherry Blossoms", "Night Drive", "Rainy Day", "Snow Day",
         "Autumn Leaves", "Rainbow Morning", "Extra Life", "Bonus Fly +200", "Grand Finale"]
TINTS = {2: (255, 170, 200, 25), 3: (5, 10, 50, 115), 4: (40, 60, 90, 64),
         5: (225, 240, 255, 50), 6: (190, 100, 20, 46), 10: (70, 20, 110, 38)}

# row, speed, length in tiles, count
LANES = [dict(row=r, v=v, w=n * T, x=[i * (W + n * T) / c for i in range(c)])
         for r, v, n, c in [(1, 45, 3, 3), (2, -55, 2, 4), (3, 75, 4, 2), (4, -40, 3, 4), (5, 55, 2, 3),
                            (7, -70, 2, 2), (8, 60, 1, 3), (9, -95, 1, 2), (10, 45, 2, 2)]]

# ---------- sound ----------
audio_ok = pygame.mixer.get_init() is not None
cache, muted, tune = {}, False, True


def tone(freq, length, volume=0.1):
    if muted or not audio_ok or not freq:
        return
    key = (freq, length, volume)
    if key not in cache:
        rate, _, channels = pygame.mixer.get_init()
        n = int(rate * length)
        data = array("h")
        for i in range(n):
            wave = 2 * abs(2 * ((i * freq / rate) % 1) - 1) - 1
            data.extend([int(32767 * volume * wave * (1 - i / n) ** 2)] * channels)
        cache[key] = pygame.mixer.Sound(buffer=data.tobytes())
    cache[key].play()


def phrases(text):
    return [int(n) for n in text.split()]


A = phrases("72 0 76 79 81 79 76 0 74 0 77 81 79 0 74 0 72 76 79 84 81 0 79 76 77 74 71 74 72 0 0 0")
B = phrases("81 0 81 79 77 0 81 0 79 0 79 76 72 0 76 0 77 79 81 84 83 0 81 79 76 79 77 74 79 0 0 0")
C = phrases("84 0 83 81 79 0 76 79 81 0 77 0 74 77 81 0 79 76 72 76 74 77 79 83 84 0 79 0 72 0 0 0")
D = phrases("76 79 84 0 83 84 79 0 77 81 86 0 84 0 81 0 79 83 86 83 88 0 86 83 84 0 79 76 84 0 0 0")
E = phrases("72 74 76 0 76 77 79 0 79 81 83 0 84 0 79 0 81 81 84 81 79 76 72 0 74 76 77 74 79 0 0 0")
F = phrases("84 0 84 88 86 0 83 0 81 0 81 86 84 0 81 0 79 84 83 81 79 77 76 74 72 76 79 0 84 0 0 0")
SONGS = [(A + B + A + C, [48, 55, 53, 55, 48, 57, 55, 48], 0.19),
         (D + E + D + F, [48, 53, 55, 48, 45, 53, 55, 48], 0.18)]


def hz(note):
    return round(440 * 2 ** ((note - 69) / 12)) if note else 0


# ---------- game ----------
class Game:
    def __init__(self):
        try:
            self.best = int(BEST_FILE.read_text())
        except (OSError, ValueError):
            self.best = 0
        self.clock = self.next_note = self.ended = self.banner = 0
        self.step_no = 0
        self.flow = -1
        self.splash = None
        self.reset()

    def reset(self):
        self.level, self.lives, self.score = 1, 3, 0
        self.pads, self.heart, self.state = [0], False, "ready"
        self.banner = 0
        self.spawn()

    def spawn(self):
        self.flow *= -1
        self.x, self.row, self.top, self.time = 240, 11, 11, 30

    def pad_x(self, i):
        return 240 + (i - (len(self.pads) - 1) / 2) * 100

    def has_fly(self, i):
        return (i + int(self.clock / 4)) % 5 < 3

    def finish(self, state):
        self.state, self.ended = state, pygame.time.get_ticks()
        try:
            BEST_FILE.write_text(str(self.best))
        except OSError:
            pass

    def die(self):
        if 0 < self.row < 6:
            self.splash = (self.x + 20, self.row * T + 20, pygame.time.get_ticks())
        tone(110, 0.35, 0.2)
        self.lives -= 1
        if self.lives < 1:
            self.finish("over")
        else:
            self.spawn()

    def hop(self, dx, dy):
        if self.state != "play":
            if self.state != "ready":
                if pygame.time.get_ticks() - self.ended < 900:
                    return
                self.reset()
            self.state = "play"
            return
        tone(420, 0.08)
        self.x = max(0, min(480, self.x + dx * T))
        self.row = max(0, min(11, self.row + dy))
        if self.row < self.top:
            self.top = self.row
            self.score += 10
        if self.level == 8 and not self.heart and self.row == 6 and abs(self.x - 80) < 25:
            self.heart = True
            self.lives += 1
            tone(1200, 0.3)
        if self.row == 0:
            self.land()

    def land(self):
        for i, filled in enumerate(self.pads):
            if not filled and abs(self.x - self.pad_x(i)) < 25:
                break
        else:
            return self.die()
        tone(880, 0.25, 0.15)
        if self.level == 9 and self.has_fly(i):
            self.score += 200
        self.pads[i] = self.lives
        self.score += 50 + math.ceil(self.time) * 5
        if all(self.pads):
            self.score += 500
            self.best = max(self.best, self.score)
            if self.level == 10:
                return self.finish("won")
            self.level += 1
            self.lives = 3 + self.heart
            self.pads = [0] * math.ceil(self.level / 2)
        self.spawn()

    def update(self, dt):
        self.clock += dt
        self.time -= dt
        self.music()
        speed = 1 + (self.level - 1) * 0.1
        ride = None
        for lane in LANES:
            river = lane["row"] < 6
            v = lane["v"] * speed * (self.flow if river else 1)
            span = W + lane["w"]
            lane["x"] = [(x + v * dt + lane["w"]) % span - lane["w"] for x in lane["x"]]
            if lane["row"] != self.row:
                continue
            if not river:
                if any(self.x + 34 > x and self.x + 6 < x + lane["w"] for x in lane["x"]):
                    return self.die()
                continue
            grace = 14 if lane["row"] in (2, 4) else 4
            for i, x in enumerate(lane["x"]):
                if not self.diving(lane, i) and x - grace < self.x + 20 < x + lane["w"] + grace:
                    ride = v
        if 0 < self.row < 6:
            if ride is None:
                return self.die()
            self.x += ride * dt
            if not -20 <= self.x <= 500:
                return self.die()
        if self.time <= 0:
            self.die()
        self.best = max(self.best, self.score)

    def diving(self, lane, i):
        return lane["row"] in (2, 4) and i == 0 and self.clock % 8 > 7

    def music(self):
        if not tune or self.clock < self.next_note:
            return
        melody, bass, pace = SONGS[(self.level - 1) % 2]
        self.next_note = self.clock + pace
        tone(hz(melody[self.step_no % len(melody)]), 0.22, 0.08)
        if self.step_no % 4 == 0:
            tone(hz(bass[self.step_no // 4 % 8]), 0.5, 0.1)
        self.step_no += 1


# ---------- drawing ----------
def box(color, x, y, w, h, r=0, surf=board):
    pygame.draw.rect(surf, color, (x, y, w, h), border_radius=r)


def oval(color, x, y, a, b, surf=board):
    pygame.draw.ellipse(surf, color, (x - a, y - b, a * 2, b * 2))


def text(surf, msg, f, x, y, color="white"):
    img = f.render(msg, True, color)
    surf.blit(img, img.get_rect(center=(x, y)))


def frog(x, y, lives):
    dark, main = (("#5a7d1e", "#a7d129") if lives >= 3 else
                  ("#a68200", "#ffdd2e") if lives == 2 else ("#8c1c13", "#e8432f"))
    for a, b in [(4, 6), (28, 6), (4, 28), (28, 28)]:
        box(dark, x + a, y + b, 8, 8, 3)
    box(main, x + 9, y + 7, 22, 28, 10)
    for a in (13, 27):
        box("white", x + a - 4, y + 4, 8, 8, 4)
        box("black", x + a - 2, y + 6, 4, 4, 2)


def car(lane, i, x, y):
    w, row = lane["w"], lane["row"]
    img = pygame.Surface((w, T), pygame.SRCALPHA)
    color = ["#f2b134", "#e4572e", "#4cc9f0", "#8e7dbe", "#f4f4f4", "#3bb273"][(row + i) % 6]
    style = (row + i) % 3
    for a in (6, w - 17):
        box("#111111", a, 3, 11, 8, 3, img)
        box("#111111", a, 29, 11, 8, 3, img)
    if row == 9:
        box("#cfe3d4" if i else "#f4f4f4", 1, 6, w - 27, 28, 8, img)
        box("#3a6ea5" if i else "#d1495b", w - 24, 8, 23, 24, 6, img)
        box("#bfe6f0", w - 13, 11, 7, 18, 2, img)
    else:
        box(color, 2, 7, w - 4, 26, 5 if style == 1 else 11, img)
        a = w * (0.45 if style == 2 else 0.24)
        b = w * (0.3 if style == 2 else 0.48)
        box("#333333", a, 10, b, 20, 6, img)
        box("#bfe6f0", a + b - 6, 11, 6, 18, 2, img)
        box(color, a + 5, 12, max(3, b - 12), 16, 3, img)
        if style == 1:
            box("white", 3, 16, a - 4, 3, 0, img)
            box("white", 3, 21, a - 4, 3, 0, img)
    box("#fff6a8", w - 5, 10, 4, 6, 2, img)
    box("#fff6a8", w - 5, 24, 4, 6, 2, img)
    board.blit(pygame.transform.flip(img, True, False) if lane["v"] < 0 else img, (x, y))


def scenery(g):
    board.fill("#3d4248")
    for y in range(40, 240):
        k = (y - 40) / 200
        box((44 + 46 * k, 110 + 64 * k, 143 + 25 * k), 0, y, W, 1)
    for y in range(50, 240, 20):
        points = [(x, y + math.sin(x / 45 + g.clock * 0.8 + y / 30) * 3) for x in range(0, W + 10, 10)]
        pygame.draw.aalines(board, "#8cc9c8", False, points)
    box("#2f6b3a", 0, 0, W, 40)
    box("#c9a86a", 0, 240, W, 40)
    box("#c9a86a", 0, 440, W, 40)
    for x in range(10, W, 50):
        for y in range(319, 440, 40):
            box("#e8e4c9", x, y, 24, 3)
    for i, lives in enumerate(g.pads):
        x = g.pad_x(i)
        box("#2c6e8f", x, 2, 40, 36, 8)
        box("#4caf50", x + 4, 6, 32, 28, 14)
        if lives:
            frog(x, 0, lives)


def objects(g):
    for lane in LANES:
        row, w = lane["row"], lane["w"]
        y = row * T
        for i, x in enumerate(lane["x"]):
            if row in (2, 4):
                for k in range(0, w, T):
                    if g.diving(lane, i):
                        pygame.draw.circle(board, "#bfe6f0", (x + k + 20, y + 20), 9, 1)
                        continue
                    box("#7fb069", x + k + 2, y + 14, 10, 12, 5)
                    box("#2e6b45", x + k + 8, y + 6, 28, 28, 14)
                    warn = i == 0 and g.clock % 8 > 5.5
                    box("#ff4d3d" if warn else "#7fb069", x + k + 17, y + 15, 10, 10, 5)
            elif row < 6:
                box("#8a5a32", x, y + 6, w, 28, 14)
                for k in range(14, w - 30, 34):
                    box("#6b4224", x + k, y + 13, 20, 3, 2)
                box("#d2a06a", x + w - 16, y + 9, 12, 22, 8)
            else:
                car(lane, i, x, y)


def theme(g):
    L, t = g.level, g.clock
    layer = pygame.Surface((W, H), pygame.SRCALPHA)
    if L in TINTS:
        layer.fill(TINTS[L])
    if L == 3:
        for lane in LANES[5:]:
            for x in lane["x"]:
                front = x + lane["w"] + 22 if lane["v"] > 0 else x - 22
                oval((255, 245, 160, 75), front, lane["row"] * T + 20, 24, 9, layer)
    if L == 7:
        colors = [(255, 80, 80), (255, 160, 60), (255, 230, 80), (90, 220, 110), (80, 170, 255), (170, 110, 240)]
        for k, c in enumerate(colors):
            r = 215 - k * 9
            pygame.draw.arc(layer, (*c, 60), (260 - r, 232 - r, r * 2, r * 2), 0, math.pi, 9)
    board.blit(layer, (0, 0))
    if L in (2, 4, 5, 6):
        for k in range(45):
            x = (k * 89 + t * 20 + math.sin(t + k) * 15) % W
            y = (k * 61 + t * (300 if L == 4 else 40)) % H
            if L == 4:
                box("#bfe3ff", x, y, 2, 10)
            elif L == 5:
                oval("white", x, y, 3, 3)
            else:
                pair = ("#ffb7d0", "#ffe3ee") if L == 2 else ("#e8742c", "#f2b134")
                oval(pair[k % 2], x, y, 5, 3)
    if L == 8 and not g.heart:
        oval("#e8233f", 94, 256, 8, 8)
        oval("#e8233f", 106, 256, 8, 8)
        pygame.draw.polygon(board, "#e8233f", [(87, 259), (100, 275), (113, 259)])
    if L == 9:
        for i, filled in enumerate(g.pads):
            if not filled and g.has_fly(i):
                x = g.pad_x(i) + 20 + math.sin(t * 9 + i) * 5
                oval("white", x - 5, 16, 6, 3)
                oval("white", x + 5, 16, 6, 3)
                oval("#111111", x, 20, 4, 6)
    if L == 10:
        for k in range(5):
            p = (t * 0.6 + k / 5) % 1
            for a in range(10):
                pygame.draw.circle(board, ["#ffe066", "#ff6b9d", "#4cc9f0"][k % 3],
                                   (60 + k * 100 + math.cos(a * 0.63) * p * 40,
                                    70 + k % 2 * 180 + math.sin(a * 0.63) * p * 40), 1 + 3 * (1 - p))


def draw(g):
    now = pygame.time.get_ticks()
    scenery(g)
    objects(g)
    if g.state != "over":
        frog(g.x, g.row * T, g.lives)
    theme(g)
    if g.splash and now - g.splash[2] < 900:
        x, y, start = g.splash
        for k in range(3):
            q = ((now - start) / 900 + k / 3) % 1
            pygame.draw.ellipse(board, "#ebfffc", (x - 6 - q * 30, y - 3 - q * 14, 12 + q * 60, 6 + q * 28), 2)
    if g.state == "play":
        g.banner = g.banner or (g.level, now)
        if g.banner[0] != g.level:
            g.banner = (g.level, now)
        if now - g.banner[1] < 2000:
            box("#111111", 110, 245, 300, 30, 8)
            text(board, f"Level {g.level}: {NAMES[g.level - 1]}", font, 260, 260)
    elif g.state != "over" or now - g.ended > 900:
        title = {"ready": "10 levels. Ready?", "over": "Game over", "won": "You win! All 10 levels"}[g.state]
        box("#111111", 60, 200, 400, 110, 12)
        text(board, title, big, 260, 240)
        hint = "Press a move key to " + ("start" if g.state == "ready" else "play again")
        text(board, hint, font, 260, 282)
    screen.fill("#14332b")
    screen.blit(board, (0, HUD))
    info = (f"Level {g.level} of 10    Lives {g.lives}    Score {g.score}    "
            f"Best {g.best}    Time {max(0, math.ceil(g.time))}")
    text(screen, info, font, W / 2, HUD / 2)
    pygame.display.flip()


def main():
    global muted, tune
    game = Game()
    timer = pygame.time.Clock()
    moves = {pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
             pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1)}
    running = True
    while running:
        dt = min(0.05, timer.tick(60) / 1000)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in moves:
                    game.hop(*moves[event.key])
                elif event.key == pygame.K_m:
                    muted = not muted
                elif event.key == pygame.K_n:
                    tune = not tune
        if game.state == "play":
            game.update(dt)
        draw(game)
    pygame.quit()


if __name__ == "__main__":
    main()