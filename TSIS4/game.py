import random

import pygame

from config import COLS, ROWS, FOOD_TIME, POWER_TIME, EFFECT_TIME

DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
CELLS = {(x, y) for x in range(COLS) for y in range(ROWS)}
POWERS = ("Boost", "Slow", "Shield")


def advance(cell, direction):
    return cell[0] + direction[0], cell[1] + direction[1]


def reachable(start, free):
    visited = {start}
    pending = [start]
    while pending:
        cell = pending.pop()
        for direction in DIRECTIONS:
            neighbor = advance(cell, direction)
            if neighbor in free and neighbor not in visited:
                visited.add(neighbor)
                pending.append(neighbor)
    return visited


class SnakeGame:
    def __init__(self):
        x, y = COLS // 2, ROWS // 2
        self.snake = [(x, y), (x - 1, y), (x - 2, y)]
        self.direction = self.next_direction = (1, 0)
        self.score, self.level = 0, 1
        self.blocks = set()
        self.food = self.poison = self.power = None
        self.shield = False
        self.effect = None
        self.effect_until = 0
        self.reason = ""
        now = pygame.time.get_ticks()
        self.next_poison = now + random.randint(1500, 3500)
        self.next_power = now + random.randint(2500, 5000)
        self.spawn_food(now)

    def free_cell(self):
        occupied = set(self.snake) | self.blocks
        occupied.update(item[0] for item in (self.food, self.poison, self.power) if item)
        free = sorted(CELLS - occupied)
        return random.choice(free) if free else None

    def spawn_food(self, now):
        self.food = None
        cell = self.free_cell()
        if cell is not None:
            self.food = (cell, random.randint(1, 3), now + FOOD_TIME)

    def update_items(self, now):
        if self.food is None or now >= self.food[2]:
            self.spawn_food(now)
        if self.poison and now >= self.poison[1]:
            self.poison = None
            self.next_poison = now + random.randint(2000, 4500)
        if self.poison is None and now >= self.next_poison:
            cell = self.free_cell()
            if cell is not None:
                self.poison = (cell, now + 6500)
        if self.power and now >= self.power[2]:
            self.power = None
            self.next_power = now + random.randint(1500, 3500)
        if self.power is None and now >= self.next_power:
            cell = self.free_cell()
            if cell is not None:
                self.power = (cell, random.choice(POWERS), now + POWER_TIME)
        if self.effect and now >= self.effect_until:
            self.effect = None

    def turn(self, direction):
        if direction != (-self.direction[0], -self.direction[1]):
            self.next_direction = direction

    def speed(self):
        base = 8 + (self.level - 1) * 2
        return base * {"Boost": 1.5, "Slow": 0.6}.get(self.effect, 1)

    def place_blocks(self):
        head = self.snake[0]
        forbidden = set(self.snake)
        forbidden.update(item[0] for item in (self.food, self.poison, self.power) if item)
        forbidden.update(
            (x, y) for x, y in CELLS
            if abs(x - head[0]) + abs(y - head[1]) <= 3
        )
        body = set(self.snake[1:])
        free = CELLS - body
        original_area = reachable(head, free)
        candidates = sorted(CELLS - forbidden)
        random.shuffle(candidates)
        self.blocks = set()
        for cell in candidates:
            remaining = free - self.blocks - {cell}
            if reachable(head, remaining) == original_area - self.blocks - {cell}:
                self.blocks.add(cell)
            if len(self.blocks) == min(24, 4 + self.level * 2):
                break

    def collision(self, head):
        if head not in CELLS:
            return "Wall collision"
        if head in self.blocks:
            return "Obstacle collision"
        grows = self.food and head == self.food[0]
        body = self.snake if grows else self.snake[:-1]
        return "Self collision" if head in body else ""

    def step(self, now):
        direction = self.next_direction
        head = advance(self.snake[0], direction)
        crash = self.collision(head)
        event = None
        if crash and self.shield and crash != "Obstacle collision":
            self.shield = False
            event = "shield"
            for turn in ((-direction[1], direction[0]), (direction[1], -direction[0])):
                alternative = advance(self.snake[0], turn)
                if turn != (-self.direction[0], -self.direction[1]) and not self.collision(alternative):
                    direction, head, crash = turn, alternative, ""
                    break
            if crash:
                return event
        if crash:
            self.reason = crash
            return "over"

        self.direction = self.next_direction = direction
        self.snake.insert(0, head)
        if self.food and head == self.food[0]:
            self.score += self.food[1]
            level = 1 + self.score // 3
            self.food = None
            if level != self.level:
                self.level = level
                if level >= 3:
                    self.place_blocks()
            self.spawn_food(now)
            if len(self.snake) + len(self.blocks) == len(CELLS):
                self.reason = "Arena complete"
                return "over"
            return "eat"

        self.snake.pop()
        if self.poison and head == self.poison[0]:
            self.poison = None
            self.next_poison = now + random.randint(2000, 4500)
            del self.snake[max(1, len(self.snake) - 2):]
            if len(self.snake) <= 1:
                self.reason = "Poison"
                return "over"
            event = "poison"
        if self.power and head == self.power[0]:
            power = self.power[1]
            self.power = None
            self.next_power = now + random.randint(1500, 3500)
            if power == "Shield":
                self.shield = True
            else:
                self.effect, self.effect_until = power, now + EFFECT_TIME
            event = "power"
        return event
