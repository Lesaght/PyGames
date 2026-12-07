import pygame

from .constants import (
    PADDLE_WIDTH, PADDLE_HEIGHT, PADDLE_SPEED, WINDOW_HEIGHT, FIELD_TOP,
)
from .ui.colors import INK


class Paddle:
    def __init__(self, x, color=INK):
        center_y = FIELD_TOP + (WINDOW_HEIGHT - FIELD_TOP) // 2
        self.rect = pygame.Rect(x, center_y - PADDLE_HEIGHT // 2,
                                PADDLE_WIDTH, PADDLE_HEIGHT)
        self.speed = PADDLE_SPEED
        self.score = 0
        self.color = color

    def move_up(self):
        if self.rect.top > FIELD_TOP:
            self.rect.y -= self.speed

    def move_down(self):
        if self.rect.bottom < WINDOW_HEIGHT:
            self.rect.y += self.speed

    def move(self, dy):
        self.rect.y = max(FIELD_TOP, min(WINDOW_HEIGHT - self.rect.height,
                                         self.rect.y + int(dy)))

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)
