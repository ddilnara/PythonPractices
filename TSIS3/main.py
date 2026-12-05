import pygame

from ui import (
    main_menu,
    username_screen,
    settings_screen,
    leaderboard_screen,
    game_over_screen,
    CAR_COLORS,
    DIFFICULTIES
)

from persistence import (
    load_settings,
    save_settings,
    load_leaderboard,
    save_score
)

from racer import run_game

pygame.mixer.pre_init(44100, -16, 2, 512)

pygame.init()

WIDTH, HEIGHT = 800, 700

screen = pygame.display.set_mode((WIDTH, HEIGHT))

pygame.display.set_caption("TSIS 3 - Racer")

clock = pygame.time.Clock()

settings = load_settings()

if settings["car_color"] not in CAR_COLORS:
    settings["car_color"] = "Blue"

if settings["difficulty"] not in DIFFICULTIES:
    settings["difficulty"] = "Normal"

save_settings(settings)

running = True

while running:

    action = main_menu(screen, clock)

    if action == "quit":

        running = False

    elif action == "settings":

        result = settings_screen(
            screen,
            clock,
            settings,
            save_settings
        )

        if result == "quit":
            running = False

    elif action == "leaderboard":

        result = leaderboard_screen(
            screen,
            clock,
            load_leaderboard()
        )

        if result == "quit":
            running = False

    elif action == "play":

        username = username_screen(screen, clock)

        if username is None:

            running = False

        elif username:

            retry = True

            while retry and running:

                result = run_game(
                    screen,
                    clock,
                    username,
                    settings
                )

                if result is None:

                    running = False
                    break

                save_score(
                    result["name"],
                    result["score"],
                    result["distance"]
                )

                action = game_over_screen(
                    screen,
                    clock,
                    result
                )

                if action == "retry":

                    retry = True

                elif action == "menu":

                    retry = False

                elif action == "quit":

                    retry = False
                    running = False

pygame.quit()