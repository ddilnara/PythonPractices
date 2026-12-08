from array import array
import json
from datetime import datetime, timezone
from math import sin, tau
from uuid import uuid4

import psycopg2
import pygame

import db
import config
from config import CELL, COLS, ROWS, ROOT
from game import SnakeGame

WIDTH, HEIGHT = 768, 640
BG = "#101823"
PANEL = "#1b2939"
LINE = "#314257"
TEXT = "#ecf3fc"
MUTED = "#a6bbcd"
GREEN = "#5bebae"
FOOD_COLORS = {1: "#ff787e", 2: "#ffd16b", 3: "#bc95ff"}
POWER_COLORS = {"Boost": "#f6ad56", "Slow": "#64d8ff", "Shield": "#76f0c2"}
PENDING_PATH = ROOT / "pending_result.json"
KEYS = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
}


def make_sounds():
    if not pygame.mixer.get_init():
        return {}
    rate, _, _ = pygame.mixer.get_init()
    sounds = {}
    for event, pitch in {"eat": 740, "power": 950, "poison": 220, "shield": 520, "over": 135}.items():
        length = rate // 8
        samples = array("h", (
            int(7000 * (1 - i / length) * sin(tau * pitch * i / rate))
            for i in range(length)
        ))
        sounds[event] = pygame.mixer.Sound(buffer=samples)
    return sounds


class App:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Snake")
        self.clock = pygame.time.Clock()
        self.fonts = {size: pygame.font.SysFont("dejavusans,arial", size) for size in (14, 16, 20, 26, 42, 58)}
        self.sounds = make_sounds()
        self.preferences = config.load()
        self.username = ""
        self.buttons = []
        self.sliders = []
        self.running = True
        self.db_ready = False
        self.pending = self.load_pending()
        self.go("menu")
        if self.pending:
            self.save_pending()

    def go(self, page):
        self.page = page
        self.notice = ""
        if page == "menu":
            pygame.key.start_text_input()
        else:
            pygame.key.stop_text_input()

    def query(self, action, *args):
        try:
            if not self.db_ready:
                db.setup()
                self.db_ready = True
            return action(*args)
        except (psycopg2.Error, OSError) as error:
            self.db_ready = False
            detail = str(error).strip().splitlines()
            print(f"Database: {detail[0] if detail else type(error).__name__}")
            self.notice = "PostgreSQL unavailable. Check the connection and try again."
            return None

    def start(self):
        name = self.username.strip()
        if not name:
            self.notice = "Enter a username to play."
            return
        if self.pending and not self.save_pending():
            return
        best = self.query(db.personal_best, name)
        self.name = name
        self.best = best
        self.game = SnakeGame()
        self.run_id = str(uuid4())
        self.elapsed = 0
        self.go("play")

    def write_result(self, *result):
        db.save_result(*result)
        return True

    def load_pending(self):
        try:
            name, score, level, played_at, run_id = json.loads(PENDING_PATH.read_text(encoding="utf-8"))
            return name, score, level, datetime.fromisoformat(played_at), run_id
        except (OSError, ValueError, TypeError):
            return None

    def save_pending(self):
        if self.query(self.write_result, *self.pending):
            self.pending = None
            try:
                PENDING_PATH.unlink(missing_ok=True)
            except OSError:
                pass
            self.notice = "Result saved to PostgreSQL."
            return True
        self.notice = "Result unsaved. Reconnect PostgreSQL and click Save Result."
        return False

    def finish(self):
        self.go("over")
        self.pending = (self.name, self.game.score, self.game.level, datetime.now(timezone.utc), self.run_id)
        if not self.save_pending():
            try:
                temp = PENDING_PATH.with_suffix(".tmp")
                name, score, level, played_at, run_id = self.pending
                temp.write_text(json.dumps([name, score, level, played_at.isoformat(), run_id]), encoding="utf-8")
                temp.replace(PENDING_PATH)
            except OSError:
                self.notice = "Could not save locally or to PostgreSQL. Retry before quitting."

    def show_leaderboard(self):
        self.go("leaderboard")
        self.rows = self.query(db.leaderboard)

    def show_settings(self):
        self.go("settings")
        self.draft = self.preferences.copy()
        self.draft["snake_color"] = self.preferences["snake_color"].copy()

    def save_settings(self):
        try:
            config.save(self.draft)
        except OSError:
            self.notice = "Could not write settings.json."
            return
        self.preferences = self.draft
        self.go("menu")

    def quit(self):
        if not self.pending or self.load_pending() == self.pending or self.save_pending():
            self.running = False

    def text(self, value, x, y, size=20, color=TEXT, width=None):
        value = str(value)
        font = self.fonts[size]
        if width and font.size(value)[0] > width:
            while value and font.size(value + "…")[0] > width:
                value = value[:-1]
            value += "…"
        self.screen.blit(font.render(value, True, color), (x, y))

    def box(self, rect, color=PANEL, radius=12, border=0):
        pygame.draw.rect(self.screen, color, rect, border, border_radius=radius)

    def button(self, label, x, y, width, action, primary=False):
        rect = pygame.Rect(x, y, width, 44)
        hover = rect.collidepoint(pygame.mouse.get_pos())
        fill = ("#a0ffd3" if hover else GREEN) if primary else ("#30445c" if hover else PANEL)
        self.box(rect, fill)
        font = self.fonts[16]
        self.text(label, rect.centerx - font.size(label)[0] // 2, y + 12, 16, BG if primary else TEXT)
        self.buttons.append((rect, action))

    def header(self, title, subtitle=""):
        self.text(title, 48, 35, 42)
        if subtitle:
            self.text(subtitle, 50, 96, 16, MUTED)

    def draw_menu(self):
        self.header("Snake", "Enter your username and start a run.")
        self.text("USERNAME", 48, 164, 14, MUTED)
        self.box((48, 190, 672, 51))
        self.box((48, 190, 672, 51), LINE, border=1)
        if self.username:
            self.text(self.username, 64, 203, 20, width=638)
        else:
            self.text("Type up to 50 characters", 64, 204, 16, MUTED)
        self.button("Play", 48, 269, 326, self.start, True)
        self.button("Leaderboard", 394, 269, 326, self.show_leaderboard)
        self.button("Settings", 48, 329, 326, self.show_settings)
        self.button("Quit", 394, 329, 326, self.quit)
        if self.pending:
            self.button("Save Result", 48, 384, 326, self.save_pending)
        self.text("Controls", 48, 428, 26)
        self.text("Arrow keys or WASD to steer. Enter to play.", 48, 475, 16, MUTED)
        self.text("Weighted food grows the snake. Poison removes two segments.", 48, 505, 16, MUTED)

    def draw_over(self):
        game = self.game
        self.header("Game Over", game.reason)
        best = max(game.score, self.best) if self.best is not None else "Unavailable"
        for index, (label, value) in enumerate((
            ("FINAL SCORE", game.score), ("LEVEL REACHED", game.level), ("PERSONAL BEST", best)
        )):
            x = 48 + index * 228
            self.box((x, 172, 216, 115))
            self.text(label, x + 16, 188, 14, MUTED)
            self.text(value, x + 16, 222, 26)
        self.button("Retry", 48, 322, 326, self.start, True)
        self.button("Main Menu", 394, 322, 326, lambda: self.go("menu"))
        if self.pending:
            self.button("Save Result", 48, 380, 326, self.save_pending)

    def draw_leaderboard(self):
        self.header("Leaderboard", "Top 10 all-time scores")
        self.box((48, 137, 672, 397))
        columns = (66, 132, 391, 477, 565)
        for x, label in zip(columns, ("Rank", "Username", "Score", "Level", "Date")):
            self.text(label, x, 151, 16, GREEN)
        if self.rows == []:
            self.text("No results yet.", 66, 202, 16, MUTED)
        for rank, (name, score, level, played_at) in enumerate(self.rows or [], 1):
            y = 177 + 34 * (rank - 1)
            if rank % 2:
                self.box((56, y, 656, 34), "#223247", 4)
            values = (rank, name, score, level, played_at.strftime("%Y-%m-%d"))
            for x, value, width in zip(columns, values, (58, 247, 76, 76, 142)):
                self.text(value, x, y + 7, 16, width=width)
        self.button("Back", 48, 547, 154, lambda: self.go("menu"))
        if self.rows is None:
            self.button("Refresh", 220, 547, 154, self.show_leaderboard)

    def toggle(self, key):
        self.draft[key] = not self.draft[key]

    def draw_settings(self):
        self.header("Settings", "Choose a color and set your display and audio preferences.")
        for index, (label, key) in enumerate((("Grid overlay", "grid"), ("Sound", "sound"))):
            y = 141 + index * 60
            self.text(label, 48, y + 10)
            self.button("On" if self.draft[key] else "Off", 550, y, 170, lambda key=key: self.toggle(key))
        self.text("Snake color", 48, 270, 26)
        color = self.draft["snake_color"]
        self.box((553, 336, 151, 143), color)
        self.box((553, 336, 151, 143), LINE, border=1)
        for index, (label, channel_color) in enumerate(zip("RGB", ("#ff777d", GREEN, "#6faaff"))):
            y = 337 + index * 57
            self.text(label, 48, y - 2, 16)
            self.text(color[index], 461, y - 2, 16)
            rect = pygame.Rect(92, y - 4, 350, 28)
            self.box((rect.x, y + 9, rect.width, 4), LINE)
            knob = rect.x + round(color[index] * (rect.width - 1) / 255)
            pygame.draw.circle(self.screen, channel_color, (knob, y + 11), 8)
            self.sliders.append((rect, index))
        self.button("Save & Back", 48, 546, 200, self.save_settings, True)

    def draw_game(self):
        game = self.game
        now = pygame.time.get_ticks()
        best = self.best if self.best is not None else "—"
        for x, label, value in (
            (48, "SCORE", game.score), (217, "LEVEL", game.level),
            (386, "PERSONAL BEST", best), (555, "FOOD TIMER", f"{max(0, game.food[2] - now) / 1000:.1f}s" if game.food else "—")
        ):
            self.box((x, 25, 165, 63))
            self.text(label, x + 12, 32, 14, MUTED)
            self.text(value, x + 12, 53, 20)
        left, top = 48, 114
        self.box((left - 4, top - 4, COLS * CELL + 8, ROWS * CELL + 8), LINE, 7)
        self.box((left, top, COLS * CELL, ROWS * CELL), "#131e2b", 2)

        def cell_rect(cell):
            x, y = cell
            return pygame.Rect(left + x * CELL, top + y * CELL, CELL, CELL)

        if self.preferences["grid"]:
            for x in range(1, COLS):
                offset = left + x * CELL
                pygame.draw.line(self.screen, "#243246", (offset, top), (offset, top + ROWS * CELL - 1))
            for y in range(1, ROWS):
                offset = top + y * CELL
                pygame.draw.line(self.screen, "#243246", (left, offset), (left + COLS * CELL - 1, offset))
        for block in game.blocks:
            rect = cell_rect(block).inflate(-2, -2)
            self.box(rect, "#4d6178", 4)
            pygame.draw.line(self.screen, "#8294a7", rect.midleft, rect.midright, 2)
        if game.food:
            cell, weight, _ = game.food
            rect = cell_rect(cell)
            pygame.draw.circle(self.screen, FOOD_COLORS[weight], rect.center, 10)
            self.text(weight, rect.x + 7, rect.y + 3, 14, BG)
        if game.poison:
            rect = cell_rect(game.poison[0]).inflate(-3, -3)
            self.box(rect, "#a5324c", 5)
            self.text("X", rect.x + 5, rect.y + 2, 14)
        if game.power:
            cell, power, _ = game.power
            rect = cell_rect(cell).inflate(-2, -2)
            self.box(rect, POWER_COLORS[power], 5)
            self.text({"Boost": "+", "Slow": "–", "Shield": "S"}[power], rect.x + 5, rect.y + 1, 16, BG)
        for cell in reversed(game.snake):
            self.box(cell_rect(cell).inflate(-2, -2), self.preferences["snake_color"], 5)
        head = cell_rect(game.snake[0]).inflate(-2, -2)
        self.box(head, "#ffffff" if game.shield else "#a6bbcd", 5, 2)
        effect = f"{game.effect} {max(0, game.effect_until - now) / 1000:.1f}s" if game.effect else ""
        shield = "Shield ready" if game.shield else ""
        status = "  |  ".join(part for part in (effect, shield) if part)
        self.text("+ Boost    – Slow    S Shield    X Poison", 48, 570, 16, MUTED)
        self.text(status, 470, 570, 16, GREEN, 250)

    def draw(self):
        self.screen.fill(BG)
        self.buttons.clear()
        self.sliders.clear()
        if self.page == "play":
            self.draw_game()
        else:
            getattr(self, "draw_" + self.page)()
        self.text(self.notice, 48, 609, 14, MUTED, 672)
        pygame.display.flip()

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.TEXTINPUT and self.page == "menu":
            self.username = (self.username + "".join(c for c in event.text if c.isprintable()))[:50]
        elif event.type == pygame.KEYDOWN:
            if self.page == "menu":
                if event.key == pygame.K_BACKSPACE:
                    self.username = self.username[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.start()
            elif self.page == "play" and event.key in KEYS:
                self.game.turn(KEYS[event.key])
            elif self.page == "leaderboard" and event.key == pygame.K_ESCAPE:
                self.go("menu")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, index in self.sliders:
                if rect.collidepoint(event.pos):
                    self.set_color(rect, index, event.pos[0])
                    return
            for rect, action in self.buttons:
                if rect.collidepoint(event.pos):
                    action()
                    break
        elif event.type == pygame.MOUSEMOTION and event.buttons[0]:
            for rect, index in self.sliders:
                if rect.collidepoint(event.pos):
                    self.set_color(rect, index, event.pos[0])
                    break

    def set_color(self, rect, index, x):
        value = round((x - rect.x) * 255 / (rect.width - 1))
        self.draft["snake_color"][index] = max(0, min(255, value))

    def tick_game(self, dt):
        now = pygame.time.get_ticks()
        self.game.update_items(now)
        self.elapsed += dt
        interval = 1000 / self.game.speed()
        while self.elapsed >= interval:
            self.elapsed -= interval
            event = self.game.step(now)
            if self.preferences["sound"] and event in self.sounds:
                self.sounds[event].play()
            if event == "over":
                self.finish()
                return
            interval = 1000 / self.game.speed()

    def run(self):
        while self.running:
            dt = self.clock.tick(60)
            self.draw()
            page = self.page
            for event in pygame.event.get():
                self.handle(event)
                if page != self.page:
                    break
            if self.running and page == self.page == "play":
                self.tick_game(dt)
        pygame.quit()


if __name__ == "__main__":
    App().run()
