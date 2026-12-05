import pygame

WIDTH, HEIGHT = 800, 700

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BACKGROUND = (20, 25, 40)
PANEL = (35, 45, 65)
BLUE = (40, 110, 220)
LIGHT_BLUE = (70, 150, 255)
GRAY = (170, 180, 195)
GREEN = (40, 210, 120)
RED = (230, 65, 65)
YELLOW = (255, 215, 0)

CAR_COLORS = {
    "Blue": (0, 100, 255),
    "Red": (230, 50, 50),
    "Green": (30, 200, 100),
    "Yellow": (255, 215, 0),
    "Purple": (160, 70, 230)
}

DIFFICULTIES = ["Easy", "Normal", "Hard"]


def draw_text(screen, text, size, color, x, y, center=True):
    font = pygame.font.SysFont("Arial", size)
    image = font.render(str(text), True, color)

    if center:
        rect = image.get_rect(center=(x, y))
    else:
        rect = image.get_rect(topleft=(x, y))

    screen.blit(image, rect)


class Button:

    def __init__(self, text, x, y, width=260, height=55):
        self.text = text
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()

        color = LIGHT_BLUE if self.rect.collidepoint(mouse) else BLUE

        pygame.draw.rect(
            screen, color, self.rect, border_radius=10
        )

        draw_text(
            screen,
            self.text,
            24,
            WHITE,
            self.rect.centerx,
            self.rect.centery
        )

    def clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


def main_menu(screen, clock):

    buttons = [
        Button("Play", 270, 240),
        Button("Leaderboard", 270, 310),
        Button("Settings", 270, 380),
        Button("Quit", 270, 450)
    ]

    actions = ["play", "leaderboard", "settings", "quit"]

    while True:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return "quit"

            for button, action in zip(buttons, actions):
                if button.clicked(event):
                    return action

        screen.fill(BACKGROUND)

        draw_text(screen, "RACER", 75, WHITE, 400, 110)
        draw_text(screen, "Advanced Driving", 28, GRAY, 400, 175)

        for button in buttons:
            button.draw(screen)

        draw_text(screen, "TSIS 3", 20, GRAY, 400, 620)

        pygame.display.flip()
        clock.tick(60)


def username_screen(screen, clock):

    username = ""

    start_button = Button("Start Race", 270, 370)
    back_button = Button("Back", 270, 440)

    input_rect = pygame.Rect(220, 260, 360, 60)

    while True:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return None

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    return ""

                elif event.key == pygame.K_RETURN:
                    if username.strip():
                        return username.strip()

                elif event.key == pygame.K_BACKSPACE:
                    username = username[:-1]

                elif len(username) < 18:
                    if event.unicode.isprintable():
                        username += event.unicode

            if start_button.clicked(event) and username.strip():
                return username.strip()

            if back_button.clicked(event):
                return ""

        screen.fill(BACKGROUND)

        draw_text(screen, "ENTER YOUR NAME", 42, WHITE, 400, 150)

        pygame.draw.rect(
            screen, PANEL, input_rect, border_radius=8
        )

        pygame.draw.rect(
            screen, LIGHT_BLUE, input_rect, 2, border_radius=8
        )

        draw_text(
            screen,
            username if username else "Username",
            26,
            WHITE if username else GRAY,
            400,
            290
        )

        start_button.draw(screen)
        back_button.draw(screen)

        pygame.display.flip()
        clock.tick(60)


def settings_screen(screen, clock, settings, save_settings):

    sound_button = Button("", 270, 180)
    color_button = Button("", 270, 260)
    difficulty_button = Button("", 270, 340)
    back_button = Button("Back", 270, 550)

    colors = list(CAR_COLORS.keys())

    while True:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return "quit"

            if sound_button.clicked(event):
                settings["sound"] = not settings["sound"]
                save_settings(settings)

            if color_button.clicked(event):

                index = colors.index(settings["car_color"])

                settings["car_color"] = colors[
                    (index + 1) % len(colors)
                ]

                save_settings(settings)

            if difficulty_button.clicked(event):

                index = DIFFICULTIES.index(
                    settings["difficulty"]
                )

                settings["difficulty"] = DIFFICULTIES[
                    (index + 1) % len(DIFFICULTIES)
                ]

                save_settings(settings)

            if back_button.clicked(event):
                return "menu"

        screen.fill(BACKGROUND)

        draw_text(screen, "SETTINGS", 50, WHITE, 400, 90)

        sound = "ON" if settings["sound"] else "OFF"

        sound_button.text = f"Sound: {sound}"
        color_button.text = f"Color: {settings['car_color']}"
        difficulty_button.text = f"Difficulty: {settings['difficulty']}"

        sound_button.draw(screen)
        color_button.draw(screen)
        difficulty_button.draw(screen)
        back_button.draw(screen)

        car = pygame.Rect(375, 420, 50, 90)

        pygame.draw.rect(
            screen,
            CAR_COLORS[settings["car_color"]],
            car,
            border_radius=8
        )

        pygame.draw.rect(
            screen, WHITE,
            (car.x + 8, car.y + 15, 34, 20)
        )

        pygame.display.flip()
        clock.tick(60)


def leaderboard_screen(screen, clock, scores):

    back_button = Button("Back", 270, 610)

    while True:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return "quit"

            if back_button.clicked(event):
                return "menu"

        screen.fill(BACKGROUND)

        draw_text(screen, "TOP 10 PLAYERS", 45, WHITE, 400, 70)

        pygame.draw.rect(
            screen, PANEL,
            (70, 125, 660, 460),
            border_radius=12
        )

        draw_text(screen, "Rank", 22, GRAY, 120, 150)
        draw_text(screen, "Name", 22, GRAY, 300, 150)
        draw_text(screen, "Score", 22, GRAY, 500, 150)
        draw_text(screen, "Distance", 22, GRAY, 650, 150)

        if not scores:
            draw_text(
                screen, "No scores yet", 26, GRAY, 400, 350
            )

        for i, item in enumerate(scores):

            y = 190 + i * 38

            color = YELLOW if i == 0 else WHITE

            draw_text(screen, i + 1, 22, color, 120, y)

            draw_text(
                screen, item["name"], 22, color, 300, y
            )

            draw_text(
                screen, item["score"], 22, color, 500, y
            )

            draw_text(
                screen,
                f"{item['distance']} m",
                22,
                color,
                650,
                y
            )

        back_button.draw(screen)

        pygame.display.flip()
        clock.tick(60)


def game_over_screen(screen, clock, result):

    retry_button = Button("Retry", 270, 460)
    menu_button = Button("Main Menu", 270, 530)

    while True:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return "quit"

            if retry_button.clicked(event):
                return "retry"

            if menu_button.clicked(event):
                return "menu"

        screen.fill(BACKGROUND)

        title = "RACE FINISHED!" if result["finished"] else "GAME OVER"

        color = GREEN if result["finished"] else RED

        draw_text(screen, title, 52, color, 400, 100)

        draw_text(
            screen,
            f"Player: {result['name']}",
            26, WHITE, 400, 200
        )

        draw_text(
            screen,
            f"Score: {result['score']}",
            32, YELLOW, 400, 255
        )

        draw_text(
            screen,
            f"Distance: {result['distance']} m",
            26, WHITE, 400, 310
        )

        draw_text(
            screen,
            f"Coins: {result['coins']}",
            26, WHITE, 400, 360
        )

        retry_button.draw(screen)
        menu_button.draw(screen)

        pygame.display.flip()
        clock.tick(60)