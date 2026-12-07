import os

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# Window settings
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
FPS = 60

# The scoreboard occupies the top strip; the ball and paddles stay below it.
FIELD_TOP = 142

# Paddle settings
PADDLE_WIDTH = 15
PADDLE_HEIGHT = 90
PADDLE_SPEED = 5
PADDLE_MARGIN = 50

# Ball settings
BALL_SIZE = 15
BALL_SPEED_X = 4  # Reduced from 7
BALL_SPEED_Y = 4  # Reduced from 7
BALL_MAX_SPEED_X = 11
BALL_SPEED_X_INCREMENT = 0.4
BALL_MAX_SPEED_Y = 8
BALL_MIN_SPEED_Y = 2

# Score settings
SCORE_FONT_SIZE = 64
WINNING_SCORE = 5

# AI difficulty presets.
# max_speed   - pixels per frame the AI paddle can move
# reaction    - frames the AI needs to react to a new direction
# error       - max aiming error in pixels (sampled every rally)
# mistake     - per-frame chance to freeze for a moment
# deadzone    - pixels around the target where the AI stops moving
AI_DIFFICULTIES = {
    "EASY": {
        "max_speed": 2.4,
        "reaction": 22,
        "error": 85,
        "mistake": 0.018,
        "deadzone": 14,
    },
    "NORMAL": {
        "max_speed": 3.2,
        "reaction": 16,
        "error": 62,
        "mistake": 0.010,
        "deadzone": 10,
    },
    "HARD": {
        "max_speed": 4.8,
        "reaction": 6,
        "error": 20,
        "mistake": 0.0015,
        "deadzone": 5,
    },
}
