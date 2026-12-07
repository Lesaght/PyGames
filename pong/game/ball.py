import pygame

from .constants import (
    BALL_SIZE, BALL_SPEED_X, BALL_SPEED_Y,
    WINDOW_WIDTH, WINDOW_HEIGHT, FIELD_TOP,
)
from .physics import get_initial_ball_velocity, handle_wall_collision
from .ui.colors import INK


class Ball:
    TRAIL_LENGTH = 6

    def __init__(self):
        self.trail = []
        self.reset()

    def reset(self, direction=None):
        """Reset the ball to the center.

        direction: -1 to serve to the left, +1 to serve to the right,
        None for a random direction.
        """
        center_y = FIELD_TOP + (WINDOW_HEIGHT - FIELD_TOP) // 2
        self.rect = pygame.Rect(WINDOW_WIDTH // 2 - BALL_SIZE // 2,
                                center_y - BALL_SIZE // 2,
                                BALL_SIZE, BALL_SIZE)
        speed_x, self.speed_y = get_initial_ball_velocity(BALL_SPEED_X, BALL_SPEED_Y)
        if direction is not None:
            speed_x = abs(speed_x) * (1 if direction > 0 else -1)
        self.speed_x = speed_x
        self.trail.clear()

    def move(self):
        self.trail.append(self.rect.center)
        if len(self.trail) > self.TRAIL_LENGTH:
            self.trail.pop(0)

        self.rect.x += self.speed_x
        self.rect.y += self.speed_y

        bottom = WINDOW_HEIGHT - BALL_SIZE
        self.speed_y = handle_wall_collision(
            self.rect.y, self.speed_y, bottom, top=FIELD_TOP)
        # Keep the whole ball inside the court even on a fast bounce.
        self.rect.y = max(FIELD_TOP, min(bottom, self.rect.y))

    def draw(self, screen):
        # Flat solid ball: a printed dot, no glow.
        pygame.draw.rect(screen, INK, self.rect)
