import pygame
import random
import math
from array import array
from ui import draw_text, CAR_COLORS

WIDTH, HEIGHT = 800, 700

ROAD_LEFT = 190
ROAD_RIGHT = 610
ROAD_WIDTH = ROAD_RIGHT - ROAD_LEFT

LANES = [260, 400, 540]

FINISH_DISTANCE = 5000

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (65, 65, 65)
GREEN = (25, 130, 50)
RED = (230, 45, 45)
YELLOW = (255, 215, 0)
SILVER = (192, 192, 192)
ORANGE = (255, 140, 0)
PURPLE = (170, 70, 230)
CYAN = (0, 220, 255)
DARK = (20, 25, 40)

COIN_COLORS = {
    1: YELLOW,
    2: SILVER,
    3: ORANGE
}

POWER_COLORS = {
    "Nitro": CYAN,
    "Shield": PURPLE,
    "Repair": GREEN
}

DIFFICULTY_SPEED = {
    "Easy": 3,
    "Normal": 5,
    "Hard": 7
}

DIFFICULTY_INTERVAL = {
    "Easy": 2000,
    "Normal": 1500,
    "Hard": 1000
}


def create_sound(frequency, duration):

    if not pygame.mixer.get_init():
        return None

    sample_rate, _, channels = pygame.mixer.get_init()

    samples = array("h")

    for i in range(int(sample_rate * duration)):

        value = int(
            3000 * math.sin(
                2 * math.pi * frequency * i / sample_rate
            )
        )

        for _ in range(channels):
            samples.append(value)

    return pygame.mixer.Sound(buffer=samples.tobytes())


def play_sound(sound, settings):

    if settings["sound"] and sound is not None:
        sound.play()


def draw_car(screen, rect, color):

    pygame.draw.rect(
        screen, color, rect, border_radius=9
    )

    pygame.draw.rect(
        screen, WHITE,
        (rect.x + 8, rect.y + 15, rect.width - 16, 20),
        border_radius=3
    )

    pygame.draw.rect(
        screen, DARK,
        (rect.x + 8, rect.bottom - 28, rect.width - 16, 15),
        border_radius=3
    )

    for y in [rect.y + 12, rect.bottom - 27]:

        pygame.draw.rect(
            screen, BLACK, (rect.x - 4, y, 6, 20)
        )

        pygame.draw.rect(
            screen, BLACK, (rect.right - 2, y, 6, 20)
        )


def safe_lanes(objects, player):

    available = []

    for lane in LANES:

        spawn_area = pygame.Rect(lane - 55, -160, 110, 260)

        blocked = any(
            spawn_area.colliderect(obj["rect"])
            for obj in objects
        )

        if not blocked and not spawn_area.colliderect(player):
            available.append(lane)

    return available


def create_traffic(objects, player):

    lanes = safe_lanes(objects, player)

    if len(lanes) < 2:
        return None

    lane = random.choice(lanes)

    return {
        "rect": pygame.Rect(lane - 25, -100, 50, 90),
        "kind": "traffic",
        "color": random.choice([RED, ORANGE, PURPLE, SILVER])
    }


def create_obstacle(objects, player):

    lanes = safe_lanes(objects, player)

    if len(lanes) < 2:
        return None

    lane = random.choice(lanes)

    kind = random.choice([
        "barrier",
        "oil",
        "pothole",
        "bump",
        "moving_barrier",
        "nitro_strip"
    ])

    return {
        "rect": pygame.Rect(lane - 40, -60, 80, 40),
        "kind": kind,
        "direction": random.choice([-1, 1])
    }


def create_coin(objects, player):

    lanes = safe_lanes(objects, player)

    if not lanes:
        return None

    lane = random.choice(lanes)

    weight = random.choice([1, 2, 3])

    return {
        "rect": pygame.Rect(lane - 12, -30, 24, 24),
        "weight": weight
    }


def create_powerup(objects, player):

    lanes = safe_lanes(objects, player)

    if not lanes:
        return None

    lane = random.choice(lanes)

    kind = random.choice(["Nitro", "Shield", "Repair"])

    return {
        "rect": pygame.Rect(lane - 18, -40, 36, 36),
        "kind": kind,
        "time": pygame.time.get_ticks()
    }


def draw_obstacle(screen, obstacle):

    rect = obstacle["rect"]
    kind = obstacle["kind"]

    if kind in ["barrier", "moving_barrier"]:

        pygame.draw.rect(
            screen, ORANGE, rect, border_radius=4
        )

        for x in range(rect.left + 5, rect.right - 5, 20):

            pygame.draw.line(
                screen,
                WHITE,
                (x, rect.top + 5),
                (x + 10, rect.bottom - 5),
                5
            )

    elif kind == "oil":

        pygame.draw.ellipse(screen, BLACK, rect)

        pygame.draw.ellipse(
            screen, PURPLE, rect.inflate(-25, -15), 2
        )

    elif kind == "pothole":

        pygame.draw.ellipse(screen, DARK, rect)

        pygame.draw.ellipse(screen, BLACK, rect, 4)

    elif kind == "bump":

        pygame.draw.rect(
            screen, YELLOW, rect, border_radius=4
        )

        for x in range(rect.left + 5, rect.right - 5, 15):

            pygame.draw.line(
                screen,
                BLACK,
                (x, rect.top),
                (x, rect.bottom),
                5
            )

    elif kind == "nitro_strip":

        pygame.draw.rect(
            screen, CYAN, rect, border_radius=4
        )

        draw_text(
            screen, "BOOST", 16, BLACK,
            rect.centerx, rect.centery
        )


def draw_road(screen, road_offset):

    screen.fill(GREEN)

    pygame.draw.rect(
        screen, GRAY,
        (ROAD_LEFT, 0, ROAD_WIDTH, HEIGHT)
    )

    pygame.draw.line(
        screen, WHITE,
        (ROAD_LEFT + 5, 0),
        (ROAD_LEFT + 5, HEIGHT),
        5
    )

    pygame.draw.line(
        screen, WHITE,
        (ROAD_RIGHT - 5, 0),
        (ROAD_RIGHT - 5, HEIGHT),
        5
    )

    for x in [330, 470]:

        for y in range(-100, HEIGHT, 100):

            pygame.draw.rect(
                screen, WHITE,
                (x, int(y + road_offset), 6, 50)
            )


def run_game(screen, clock, username, settings):

    player = pygame.Rect(375, 560, 50, 90)

    traffic = []
    obstacles = []
    coins = []
    powerups = []

    coins_score = 0
    bonus_score = 0
    distance = 0
    score = 0

    road_offset = 0

    active_power = None
    power_end = 0
    slow_end = 0

    checkpoint = 0
    checkpoint_end = 0

    base_speed = DIFFICULTY_SPEED[settings["difficulty"]]

    base_interval = DIFFICULTY_INTERVAL[
        settings["difficulty"]
    ]

    last_traffic = pygame.time.get_ticks()
    last_obstacle = last_traffic
    last_coin = last_traffic
    last_power = last_traffic

    coin_sound = create_sound(750, 0.08)
    power_sound = create_sound(1100, 0.15)
    crash_sound = create_sound(150, 0.25)

    running = True
    finished = False

    while running:

        dt = min(clock.tick(60) / 1000, 0.05)

        now = pygame.time.get_ticks()

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return None

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

        if not running:
            break

        if active_power == "Nitro" and now >= power_end:
            active_power = None

        progress = int(distance // 500)

        enemy_speed = base_speed + coins_score // 5 + progress * 0.4

        road_speed = 5 + progress * 0.2

        player_speed = 6

        if active_power == "Nitro":
            road_speed *= 1.7
            player_speed = 9

        if now < slow_end:
            road_speed *= 0.5
            player_speed *= 0.5

        keys = pygame.key.get_pressed()

        if keys[pygame.K_LEFT]:
            player.x -= int(player_speed * dt * 60)

        if keys[pygame.K_RIGHT]:
            player.x += int(player_speed * dt * 60)

        player.x = max(
            ROAD_LEFT + 12,
            min(player.x, ROAD_RIGHT - player.width - 12)
        )

        distance += road_speed * dt * 12

        distance = min(distance, FINISH_DISTANCE)

        road_offset = (
            road_offset + road_speed * dt * 60
        ) % 100

        new_checkpoint = int(distance // 1000)

        if new_checkpoint > checkpoint:

            checkpoint = new_checkpoint
            checkpoint_end = now + 2000
            bonus_score += 100

        interval = max(
            450,
            base_interval - progress * 100
        )

        objects = traffic + obstacles + coins + powerups

        if now - last_traffic >= interval:

            car = create_traffic(objects, player)

            if car is not None:
                traffic.append(car)

            last_traffic = now

        objects = traffic + obstacles + coins + powerups

        if now - last_obstacle >= interval + 300:

            obstacle = create_obstacle(objects, player)

            if obstacle is not None:
                obstacles.append(obstacle)

            last_obstacle = now

        objects = traffic + obstacles + coins + powerups

        if now - last_coin >= 900:

            coin = create_coin(objects, player)

            if coin is not None:
                coins.append(coin)

            last_coin = now

        objects = traffic + obstacles + coins + powerups

        if now - last_power >= 6500 and not powerups:

            power = create_powerup(objects, player)

            if power is not None:
                powerups.append(power)

            last_power = now

        for car in traffic[:]:

            car["rect"].y += int(enemy_speed * dt * 60)

            if car["rect"].top > HEIGHT:
                traffic.remove(car)

        for obstacle in obstacles[:]:

            rect = obstacle["rect"]

            rect.y += int(road_speed * dt * 60)

            if obstacle["kind"] == "moving_barrier":

                rect.x += int(
                    2 * obstacle["direction"] * dt * 60
                )

                if rect.left <= ROAD_LEFT + 15:
                    rect.left = ROAD_LEFT + 15
                    obstacle["direction"] = 1

                if rect.right >= ROAD_RIGHT - 15:
                    rect.right = ROAD_RIGHT - 15
                    obstacle["direction"] = -1

            if rect.top > HEIGHT:
                obstacles.remove(obstacle)

        for coin in coins[:]:

            coin["rect"].y += int(road_speed * dt * 60)

            if coin["rect"].top > HEIGHT:
                coins.remove(coin)

            elif player.colliderect(coin["rect"]):

                coins_score += coin["weight"]

                coins.remove(coin)

                play_sound(coin_sound, settings)

        for power in powerups[:]:

            power["rect"].y += int(road_speed * dt * 60)

            expired = now - power["time"] >= 7000

            if expired or power["rect"].top > HEIGHT:

                powerups.remove(power)

            elif player.colliderect(power["rect"]):

                if active_power is None:

                    kind = power["kind"]

                    if kind == "Nitro":

                        active_power = "Nitro"
                        power_end = now + 5000

                    elif kind == "Shield":

                        active_power = "Shield"

                    elif kind == "Repair":

                        hazards = [
                            obj for obj in traffic + obstacles
                            if obj["rect"].top < player.bottom
                            and obj["kind"] != "nitro_strip"
                        ]

                        if hazards:

                            nearest = min(
                                hazards,
                                key=lambda obj: math.hypot(
                                    obj["rect"].centerx - player.centerx,
                                    obj["rect"].centery - player.centery
                                )
                            )

                            if nearest in traffic:
                                traffic.remove(nearest)
                            else:
                                obstacles.remove(nearest)

                    bonus_score += 50

                    powerups.remove(power)

                    play_sound(power_sound, settings)

        for car in traffic[:]:

            if player.colliderect(car["rect"]):

                if active_power == "Shield":

                    active_power = None
                    traffic.remove(car)

                else:

                    play_sound(crash_sound, settings)

                    running = False
                    break

        if running:

            for obstacle in obstacles[:]:

                if not player.colliderect(obstacle["rect"]):
                    continue

                kind = obstacle["kind"]

                if kind in ["oil", "bump"]:

                    slow_end = now + 2000

                    obstacles.remove(obstacle)

                elif kind == "nitro_strip":

                    if active_power is None:

                        active_power = "Nitro"
                        power_end = now + 3000
                        bonus_score += 25

                    obstacles.remove(obstacle)

                elif active_power == "Shield":

                    active_power = None

                    obstacles.remove(obstacle)

                else:

                    play_sound(crash_sound, settings)

                    running = False
                    break

        if distance >= FINISH_DISTANCE and running:

            finished = True
            bonus_score += 500
            running = False

        score = coins_score * 10 + int(distance) + bonus_score

        draw_road(screen, road_offset)

        for car in traffic:

            draw_car(
                screen,
                car["rect"],
                car["color"]
            )

        for obstacle in obstacles:

            draw_obstacle(screen, obstacle)

        for coin in coins:

            weight = coin["weight"]

            pygame.draw.circle(
                screen,
                COIN_COLORS[weight],
                coin["rect"].center,
                12
            )

            draw_text(
                screen,
                weight,
                16,
                BLACK,
                coin["rect"].centerx,
                coin["rect"].centery
            )

        for power in powerups:

            rect = power["rect"]
            kind = power["kind"]

            pygame.draw.circle(
                screen,
                POWER_COLORS[kind],
                rect.center,
                18
            )

            draw_text(
                screen,
                kind[0],
                24,
                WHITE,
                rect.centerx,
                rect.centery
            )

        draw_car(
            screen,
            player,
            CAR_COLORS[settings["car_color"]]
        )

        if active_power == "Shield":

            pygame.draw.ellipse(
                screen,
                PURPLE,
                player.inflate(20, 20),
                4
            )

        if active_power == "Nitro":

            pygame.draw.polygon(
                screen,
                CYAN,
                [
                    (player.centerx - 10, player.bottom),
                    (player.centerx + 10, player.bottom),
                    (player.centerx, player.bottom + 35)
                ]
            )

        pygame.draw.rect(
            screen, DARK, (0, 0, ROAD_LEFT, HEIGHT)
        )

        pygame.draw.rect(
            screen, DARK,
            (ROAD_RIGHT, 0, WIDTH - ROAD_RIGHT, HEIGHT)
        )

        draw_text(
            screen, "RACER", 32, WHITE, 95, 40
        )

        draw_text(
            screen, username, 20, WHITE, 95, 85
        )

        draw_text(
            screen, f"Score: {score}", 22, YELLOW, 95, 140
        )

        draw_text(
            screen,
            f"Distance: {int(distance)} m",
            18, WHITE, 95, 190
        )

        draw_text(
            screen,
            f"Left: {int(FINISH_DISTANCE - distance)} m",
            18, WHITE, 95, 225
        )

        draw_text(
            screen,
            f"Checkpoint: {checkpoint}/5",
            17, WHITE, 95, 270
        )

        draw_text(
            screen,
            f"Coins: {coins_score}",
            23, YELLOW, 705, 40
        )

        draw_text(
            screen,
            f"Speed: {road_speed * 12:.0f}",
            20, WHITE, 705, 90
        )

        draw_text(
            screen,
            f"Enemy: {enemy_speed:.1f}",
            20, WHITE, 705, 125
        )

        draw_text(
            screen,
            settings["difficulty"],
            22, WHITE, 705, 165
        )

        draw_text(
            screen,
            "POWER-UP",
            21, WHITE, 705, 240
        )

        if active_power == "Nitro":

            remaining = max(0, (power_end - now) / 1000)

            draw_text(
                screen, "Nitro", 23, CYAN, 705, 280
            )

            draw_text(
                screen,
                f"{remaining:.1f} sec",
                20, WHITE, 705, 315
            )

        elif active_power == "Shield":

            draw_text(
                screen, "Shield", 23, PURPLE, 705, 280
            )

            draw_text(
                screen, "Until hit", 18, WHITE, 705, 315
            )

        else:

            draw_text(
                screen, "None", 20, SILVER, 705, 280
            )

        if now < slow_end:

            draw_text(
                screen, "SLOW DOWN", 18, ORANGE, 705, 380
            )

        pygame.draw.rect(
            screen, WHITE,
            (25, 330, 140, 18),
            2
        )

        progress_width = int(
            136 * distance / FINISH_DISTANCE
        )

        pygame.draw.rect(
            screen, GREEN,
            (27, 332, progress_width, 14)
        )

        draw_text(
            screen,
            f"{distance / FINISH_DISTANCE * 100:.0f}%",
            18, WHITE, 95, 370
        )

        draw_text(screen, "N - Nitro", 17, CYAN, 705, 480)
        draw_text(screen, "S - Shield", 17, PURPLE, 705, 515)
        draw_text(screen, "R - Repair", 17, GREEN, 705, 550)

        draw_text(
            screen, "ESC - End race", 17, WHITE, 95, 650
        )

        if now < checkpoint_end:

            draw_text(
                screen,
                f"CHECKPOINT {checkpoint}",
                32, YELLOW, 400, 110
            )

        pygame.display.flip()

    return {
        "name": username,
        "score": score,
        "distance": int(distance),
        "coins": coins_score,
        "finished": finished
    }